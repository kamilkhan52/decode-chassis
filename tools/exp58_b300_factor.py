"""EXP58 (preregistered 12 Dec 03:30, experiments/EXP58_qwen35_hgx_b300_factor.md): Qwen-family uplift on HGX B300 from the
aggregated InferenceX Qwen3.5-397B runs (TP 2-8, plain + MTP), measured lengths.
(a) gate: median |predicted / measured - 1| TPOT of the aggregated model (calibrate_gpu.predict) on plain 8k/1k B300 runs;
(b) run-by-run alpha per (framework, precision) group, aggregated prediction, best draft depth 1-3 (as exp53_alpha_check);
(c) factor at u = 35 and 50 tok/s per user per precision: measured frontier (plain + MTP pooled, Pareto, strictly in range)
    ÷ model throughput in the bracketing runs' own layouts (TP, EP, dp-attention), aggregated (agg=True, the run's lengths),
    batch bisected at TPOT = 1/u, best depth 0-3 at alpha; model value interpolated with the measured weights.
Run: python3 -B tools/exp58_b300_factor.py      Output: results/EXP58/factor.json
"""
import json
import math
import statistics as st
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402
from model.gpu_step import step_time, max_batch  # noqa: E402

C.set_lengths("measured")
P0 = fitted_params()
OUT = ROOT / "results" / "EXP58"


def sel(r):
    return r["model"] == "qwen35_397b" and r["hw"] == "b300" and not r["disagg"] and (r["isl"], r["osl"]) == (8192, 1024)


def pred_tpot(r, P, d):
    return step_time(r["hw"], r["model"], r["prec"], r["tp"], r["ep"], r["dpattn"], r["batch"], r["ctx"], P, agg=True,
                     isl=round(r["isl_eff"]), osl=round(r["osl_eff"]), draft=d).tpot


def pred(r, P, spec):
    return min(pred_tpot(r, P, d) for d in (1, 2, 3)) if spec else pred_tpot(r, P, 0)


def bias(rows, P, spec):
    return st.median(math.log(pred(r, P, spec) / r["tpot"]) for r in rows)


def alpha_match(a, b):
    b0 = bias(a, P0, False)
    lo, hi = 0.2, 0.95
    for _ in range(30):
        mid = (lo + hi) / 2
        if bias(b, replace(P0, mtp_alpha=mid), True) > b0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2, math.exp(b0)


def tput(r):
    return 8 * r["batch"] / r["tpot"] / r["tp"]          # per 8-GPU server, as EXP55's frontier


def pareto(rows):
    pts = sorted(rows, key=lambda r: (1 / r["tpot"], tput(r)))
    front = []
    for r in sorted(pts, key=lambda r: -1 / r["tpot"]):        # fastest first; keep if more throughput than all faster
        if not front or tput(r) > tput(front[-1]):
            front.append(r)
    return sorted(front, key=lambda r: 1 / r["tpot"])


def model_at(r, u, P):
    """Model tokens/s per server at u tok/s per user in run r's layout and lengths, aggregated, best depth 0-3."""
    best = 0.0
    ctx_max = round(r["isl_eff"] + r["osl_eff"])
    bmax = max_batch("b300", r["model"], r["prec"], r["tp"], r["dpattn"], ctx_max)
    for d in (0, 1, 2, 3):
        f = lambda b: step_time("b300", r["model"], r["prec"], r["tp"], r["ep"], r["dpattn"], b, r["ctx"], P, agg=True,
                                isl=round(r["isl_eff"]), osl=round(r["osl_eff"]), draft=d).tpot
        if bmax < 1 or f(1.0) > 1 / u:
            continue
        lo, hi = 1.0, float(bmax)
        if f(hi) <= 1 / u:
            lo = hi
        else:
            for _ in range(40):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if f(mid) <= 1 / u else (lo, mid)
        best = max(best, 8 * lo / f(lo) / r["tp"])
    return best


def main():
    plain = [dict(r, spec=False) for r in C.load_points("none") if sel(r)]
    mtp = [dict(r, spec=True) for r in C.load_points("mtp") if sel(r)]
    out = dict(n_plain=len(plain), n_mtp=len(mtp), gate={}, alpha={}, factors={})
    errs = [pred(r, P0, False) / r["tpot"] - 1 for r in plain]
    out["gate"] = dict(median_abs_err=st.median(abs(e) for e in errs), median_signed=st.median(errs), n=len(errs),
                       passes=st.median(abs(e) for e in errs) <= 0.25)
    print("gate", out["gate"], flush=True)
    groups = {}
    for r in plain + mtp:
        groups.setdefault((r["framework"], r["prec"]), []).append(r)
    for g, rows in sorted(groups.items()):
        a, b = [r for r in rows if not r["spec"]], [r for r in rows if r["spec"]]
        if len(a) >= 3 and len(b) >= 3:
            am, b0 = alpha_match(a, b)
            out["alpha"]["|".join(g)] = dict(n_plain=len(a), n_mtp=len(b), alpha_match=am, bias_plain=b0)
            print("alpha", g, len(a), len(b), round(am, 3), round(b0, 3), flush=True)
    al = [v["alpha_match"] for v in out["alpha"].values()]
    alpha_used = st.median(al) if al else 0.6
    out["alpha_used"] = alpha_used
    for prec in ("fp4", "fp8"):
        rows = [r for r in plain + mtp if r["prec"] == prec]
        if not rows:
            continue
        fr = pareto(rows)
        row = dict(slowest=1 / fr[0]["tpot"], fastest=1 / fr[-1]["tpot"],
                   frontier=[dict(u=1 / r["tpot"], tok_s=tput(r), tp=r["tp"], ep=r["ep"], dpattn=r["dpattn"], spec=r["spec"],
                                  framework=r["framework"], conc=r["conc"]) for r in fr])
        for u in (35, 50):
            br = None
            for r0, r1 in zip(fr, fr[1:]):
                if 1 / r0["tpot"] <= u <= 1 / r1["tpot"]:
                    br = (r0, r1)
            if br is None:
                row[str(u)] = None
                continue
            r0, r1 = br
            u0, u1 = 1 / r0["tpot"], 1 / r1["tpot"]
            w = (u - u0) / (u1 - u0)
            meas = tput(r0) * (1 - w) + tput(r1) * w
            res = {}
            for name, a in (("alpha_used", alpha_used), ("alpha_0.6", 0.6)):
                P = replace(P0, mtp_alpha=a)
                m0, m1 = model_at(r0, u, P), model_at(r1, u, P)
                mod = m0 * (1 - w) + m1 * w
                res[name] = dict(alpha=a, model=mod, model_layouts=[m0, m1], factor=meas / mod if mod else None)
            row[str(u)] = dict(measured=meas, bracket=[dict(u=u0, tp=r0["tp"], ep=r0["ep"], dpattn=r0["dpattn"], spec=r0["spec"]),
                                                       dict(u=u1, tp=r1["tp"], ep=r1["ep"], dpattn=r1["dpattn"], spec=r1["spec"])],
                               **res)
            print(prec, u, round(meas), {k: (round(v["model"]), v["factor"] and round(v["factor"], 3)) for k, v in res.items()},
                  row[str(u)]["bracket"], flush=True)
        out["factors"][prec] = row
    (OUT / "factor.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()

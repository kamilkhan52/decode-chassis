"""EXP59: where the speculative-decoding (MTP) shortfall is, and which part of the step carries the GPU's plain uplift.
Step 1: per group and bin of batch per GPU, median predicted / measured time per token for plain and MTP runs (alpha 0.708,
best depth 1-3) and model gain / measured gain. Step 2: refit one parameter on the plain large-batch runs (batch per GPU >= 20)
of each Blackwell 8k/1k group so their median error is zero (M eta_mem, C eta_gemm, A attention efficiencies, F fixed times),
then predict the MTP large-batch runs. Output results/EXP59/spec_gain.json.  Run: python3 -B tools/exp59_spec_gain.py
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
from model.gpu_step import step_time  # noqa: E402

C.set_lengths("measured")
ALPHA = 0.708
P0 = replace(fitted_params(), mtp_alpha=ALPHA)
BINS = [(0, 2), (2, 20), (20, 80), (80, 1e9)]
BIG = 20.0


def pred(r, P, depths=(1, 2, 3)):
    def t(d):
        return step_time(r["hw"], r["model"], r["prec"], r["tp"], r["ep"], r["dpattn"], r["batch"], r["ctx"], P, draft=d).tpot
    return min(t(d) for d in depths) if r["spec"] else t(0)


def med(rows, P, **kw):
    return math.exp(st.median(math.log(pred(r, P, **kw) / r["tpot"]) for r in rows))


def scaled(P, which, k):
    """k > 1 makes the named part faster."""
    if which == "M":
        return replace(P, eta_mem=P.eta_mem * k)
    if which == "C":
        return replace(P, eta_gemm=P.eta_gemm * k)
    if which == "A":
        return replace(P, eta_attn=P.eta_attn * k, eta_attn_ultra=P.eta_attn_ultra * k, eta_attn_trt=P.eta_attn_trt * k,
                       eta_attn_hopper=P.eta_attn_hopper * k)
    return replace(P, tau_layer=P.tau_layer / k, tau_coll=P.tau_coll / k, tau_a2a=P.tau_a2a / k)


def fit(rows, which):
    """log-bisect k in [1/30, 30] so the plain median error is 1; None if the part cannot reach it."""
    lo, hi = math.log(1 / 30), math.log(30)
    f = lambda x: math.log(med(rows, scaled(P0, which, math.exp(x))))
    flo, fhi = f(lo), f(hi)
    if flo * fhi > 0:
        return None
    for _ in range(40):
        mid = (lo + hi) / 2
        if f(mid) * flo > 0:
            lo = mid
        else:
            hi = mid
    return math.exp((lo + hi) / 2)


def main():
    pts = [dict(r, spec=False) for r in C.load_points("none")] + [dict(r, spec=True) for r in C.load_points("mtp")]
    groups = {}
    for r in pts:
        if r["disagg"] and r["osl"] == 1024 and r["isl"] in (1024, 8192):
            groups.setdefault((r["hw"], r["framework"], r["model"], r["prec"], str(r["isl"])), []).append(r)
    out = {"alpha": ALPHA, "bins": {}, "mechanism": {}, "pooled": {}}
    pool = {}
    for g, rows in sorted(groups.items()):
        a, b = [r for r in rows if not r["spec"]], [r for r in rows if r["spec"]]
        if len(a) < 3 or len(b) < 3:
            continue
        key = "|".join(g)
        out["bins"][key] = {}
        for lo, hi in BINS:
            aa = [r for r in a if lo <= r["batch"] / r["tp"] < hi]
            bb = [r for r in b if lo <= r["batch"] / r["tp"] < hi]
            if aa and bb:
                ma, mb = med(aa, P0), med(bb, P0)
                out["bins"][key][f"{lo}-{hi:g}"] = dict(n_plain=len(aa), n_mtp=len(bb), plain=ma, mtp=mb, shortfall=ma / mb)
                if g[4] == "8192" and g[0] in ("b200", "b300", "gb200", "gb300"):
                    pool.setdefault((g[1], g[2], f"{lo}-{hi:g}"), []).append(ma / mb)
        aa = [r for r in a if r["batch"] / r["tp"] >= BIG]
        bb = [r for r in b if r["batch"] / r["tp"] >= BIG]
        if g[4] == "8192" and g[0] in ("b200", "b300", "gb200", "gb300") and len(aa) >= 2 and len(bb) >= 2:
            m = dict(n_plain=len(aa), n_mtp=len(bb), base=dict(plain=med(aa, P0), mtp=med(bb, P0)))
            for w in "MCAF":
                k = fit(aa, w)
                if k is None:
                    m[w] = None
                    continue
                Pk = scaled(P0, w, k)
                m[w] = dict(k=k, plain=med(aa, Pk), mtp=med(bb, Pk),
                            mtp_by_depth={d: med(bb, Pk, depths=(d,)) for d in (1, 2, 3)})
            out["mechanism"][key] = m
            print(key, {w: (None if m[w] is None else (round(m[w]["k"], 2), round(m[w]["mtp"], 3))) for w in "MCAF"},
                  "base", round(m["base"]["plain"], 2), round(m["base"]["mtp"], 2), flush=True)
    for (fw, mk, bn), v in sorted(pool.items()):
        out["pooled"][f"{fw}|{mk}|{bn}"] = dict(n_groups=len(v), median=st.median(v), lo=min(v), hi=max(v))
    (ROOT / "results/EXP59").mkdir(exist_ok=True)
    (ROOT / "results/EXP59/spec_gain.json").write_text(json.dumps(out, indent=1))
    for k, v in out["pooled"].items():
        print(k, v["n_groups"], round(v["median"], 2), round(v["lo"], 2), round(v["hi"], 2))


if __name__ == "__main__":
    main()

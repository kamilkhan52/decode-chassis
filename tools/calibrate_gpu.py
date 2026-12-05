"""EXP01: fit model/gpu_step.py to InferenceX measured TPOT (see experiments/EXP01_gpu_decode_calibration.md).

Usage: python3 -B tools/calibrate_gpu.py            -> writes results/EXP01/{fit.json,points.csv}
"""
from __future__ import annotations

import csv
import json
import math
import pathlib
import sys

import numpy as np
from scipy.optimize import least_squares

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from model.gpu_step import HW, MODEL_KEY, Params, max_batch, step_time  # noqa: E402

RAW = ROOT / "data" / "external" / "inferencex_2026-12-04"
OUT = ROOT / "results" / "EXP01"
# EXP06: "measured" uses the mean lengths implied by the latencies and a whole-request Little's law for the decode
# batch (review of EXP03, findings 4-5). "nominal" reproduces EXP01-EXP04.
LENGTHS = "nominal"
if "--measured-lengths" in sys.argv:
    LENGTHS, OUT = "measured", ROOT / "results" / "EXP06"


def set_lengths(mode: str) -> None:
    global LENGTHS
    assert mode in ("nominal", "measured")
    LENGTHS = mode
NVIDIA = set(HW)
FIT_NAMES = ["eta_mem", "eta_gemm", "eta_attn", "eta_attn_hopper", "eta_prefill", "eta_link", "tau_layer", "tau_coll",
             "tau_a2a"]
if "--prereg" in sys.argv:   # the 7-parameter model exactly as preregistered
    FIT_NAMES = ["eta_mem", "eta_gemm", "eta_attn", "eta_prefill", "eta_link", "tau_layer", "tau_coll"]
if "--ultra" in sys.argv:    # Plan 3.8 exploratory: own decode-attention efficiency for Blackwell Ultra (B300/GB300)
    FIT_NAMES.append("eta_attn_ultra")
if "--overlap" in sys.argv:  # Plan 3.8 exploratory: fraction of collective time hidden under compute
    FIT_NAMES.append("overlap")
if "--trt-attn" in sys.argv:  # Plan 3.8 exploratory: own decode-attention efficiency for TensorRT-LLM runs
    FIT_NAMES.append("eta_attn_trt")
TIE = "--free-prefill" not in sys.argv     # default: prefill and decode GEMMs share one efficiency
if TIE:
    FIT_NAMES.remove("eta_prefill")


def load_points(spec: str = "none") -> list[dict]:
    """InferenceX NVIDIA runs with the given speculative method ("none" for EXP01, "mtp" for EXP03)."""
    rows = {}
    for f in sorted(RAW.glob("bench_*.json")):
        for x in json.loads(f.read_text()):
            if x["hardware"] not in NVIDIA or x["spec_method"] != spec:
                continue
            mk = MODEL_KEY.get(x["model"])
            met = x["metrics"]
            if mk is None or not met.get("median_tpot") or not x.get("isl") or not x.get("osl"):
                continue
            workers = max(x["decode_num_workers"] or 0, 1) if x["disagg"] else 1
            key = (x["hardware"], x["framework"], x["model"], x["precision"], x["disagg"], x["decode_tp"],
                   x["decode_ep"], x["decode_dp_attention"], workers, x["num_prefill_gpu"] if x["disagg"] else 0,
                   x["conc"], x["isl"], x["osl"])
            r = dict(hw=x["hardware"], framework=x["framework"], model=mk, prec=x["precision"], disagg=x["disagg"],
                     tp=x["decode_tp"], ep=x["decode_ep"], dpattn=bool(x["decode_dp_attention"]), workers=workers,
                     conc=x["conc"], isl=x["isl"], osl=x["osl"], tpot=met["median_tpot"], ttft=met["median_ttft"],
                     tput_gpu=met.get("output_tput_per_gpu"), date=x.get("date", ""), spec=spec,
                     mean_tpot=met.get("mean_tpot"), mean_ttft=met.get("mean_ttft"), mean_e2el=met.get("mean_e2el"))
            if key not in rows or r["date"] > rows[key]["date"]:
                rows[key] = r
    pts = list(rows.values())
    for r in pts:
        measured = (LENGTHS == "measured" and r["mean_tpot"] and r["mean_e2el"] and r["mean_ttft"] is not None
                    and r["mean_e2el"] > r["mean_ttft"])
        if measured:
            # Mean output length from the latencies; input scaled by the same sampling ratio (EXP06).
            n_out = min((r["mean_e2el"] - r["mean_ttft"]) / r["mean_tpot"] + 1, r["osl"])
            r["osl_eff"] = n_out
            r["isl_eff"] = r["isl"] * n_out / r["osl"]
            # Little's law over the whole request: decode sequences in flight = conc x decode time / e2e latency.
            b = r["conc"] / r["workers"] * (n_out - 1) * r["mean_tpot"] / r["mean_e2el"]
        else:
            r["osl_eff"], r["isl_eff"] = r["osl"], r["isl"]
            # Little's law: of the conc requests in flight, the fraction in the decode phase is the share of time
            # each request spends decoding. Then cap by what fits in HBM.
            dec = r["osl"] * r["tpot"]
            frac = dec / (dec + r["ttft"])
            b = r["conc"] / r["workers"] * frac
        bmax = max_batch(r["hw"], r["model"], r["prec"], r["tp"], r["dpattn"], round(r["isl_eff"] + r["osl_eff"]))
        r["batch"] = min(b, bmax) if bmax > 0 else b
        r["kv_capped"] = bmax > 0 and b > bmax
        r["ctx"] = r["isl_eff"] + r["osl_eff"] / 2
    return pts


def predict(r: dict, P: Params):
    if P.eta_attn_trt > 0 and "trt" in r["framework"]:
        from dataclasses import replace as _rep
        P = _rep(P, eta_attn=P.eta_attn_trt)
    return step_time(r["hw"], r["model"], r["prec"], r["tp"], r["ep"], r["dpattn"], r["batch"], r["ctx"], P,
                     agg=not r["disagg"], isl=round(r["isl_eff"]), osl=round(r["osl_eff"]))


def to_params(v) -> Params:
    d = dict(zip(FIT_NAMES, np.exp(v)))
    if TIE:
        d["eta_prefill"] = d["eta_gemm"]
    if "eta_attn_hopper" not in d:
        d["eta_attn_hopper"] = d["eta_attn"]
    if "tau_a2a" not in d:
        d["tau_a2a"] = d["tau_coll"]
    if LENGTHS == "measured":    # EXP06 prereg: keep EXP03's hidden-size overhead exponent fixed during the refit
        d["tau_hidden_exp"] = json.loads((ROOT / "results" / "EXP03" / "tau_scaling.json").read_text())["tau_hidden_exp"]
    return Params(**d)


def group_weights(pts):
    """Each (hardware, model, serving mode) group counts equally, so the many aggregated Llama rows do not
    drown out the disaggregated DeepSeek rows that the chassis comparison depends on. Off with --unweighted."""
    if "--unweighted" in sys.argv:
        return np.ones(len(pts))
    key = lambda r: (r["hw"], r["model"], r["disagg"])
    n = {}
    for r in pts:
        n[key(r)] = n.get(key(r), 0) + 1
    w = np.array([1 / math.sqrt(n[key(r)]) for r in pts])
    return w / w.mean()


def residuals(v, pts, w=None):
    P = to_params(v)
    res = np.array([math.log(predict(r, P).tpot / r["tpot"]) for r in pts])
    return res if w is None else res * w


def is_holdout(r) -> str:
    if r["model"] == "qwen35_397b":          # added after the fit (anchor check, docs/anchor_rtx_pro_6000.md)
        return "holdout_qwen35"
    if r["hw"] == "gb300":
        return "holdout_gb300"
    if r["model"] == "gpt_oss_120b":
        return "holdout_gptoss"
    return "train"


def err_stats(res):
    a = np.abs(np.expm1(np.abs(res)))   # |pred/meas - 1| on the larger side
    return dict(n=int(len(res)), median_abs_err=float(np.median(a)) if len(a) else None,
                p90_abs_err=float(np.percentile(a, 90)) if len(a) else None,
                median_log_bias=float(np.median(res)) if len(res) else None)


def main():
    pts = load_points()
    if "--decode-only" in sys.argv:          # EXP06 fallback 1: disaggregated (decode-only) runs only
        pts = [r for r in pts if r["disagg"]]
    train = [r for r in pts if is_holdout(r) == "train"]
    v0 = np.log([getattr(Params(), k) or 0.4 for k in FIT_NAMES])
    bounds = dict(eta_attn_trt=(0.05, 1.0), eta_attn_ultra=(0.05, 1.0), overlap=(1e-3, 1.0), eta_mem=(0.05, 1.0), eta_gemm=(0.05, 1.0), eta_attn=(0.05, 1.0), eta_attn_hopper=(0.05, 1.0), tau_a2a=(1e-7, 1e-3), eta_prefill=(0.05, 1.0),
                  eta_link=(0.05, 1.0), tau_layer=(1e-7, 1e-3), tau_coll=(1e-7, 1e-3))
    lo = np.log([bounds[k][0] for k in FIT_NAMES])
    hi = np.log([bounds[k][1] for k in FIT_NAMES])
    fit = least_squares(residuals, v0, args=(train, group_weights(train)), bounds=(lo, hi), loss="soft_l1", f_scale=0.2)
    P = to_params(fit.x)
    OUT.mkdir(parents=True, exist_ok=True)
    tag = (("_trtattn" if "--trt-attn" in sys.argv else "") + ("_overlap" if "--overlap" in sys.argv else "") + ("_ultra" if "--ultra" in sys.argv else "") + ("_decode_only" if "--decode-only" in sys.argv else "") + ("" if TIE else "_free_prefill") + ("_prereg" if "--prereg" in sys.argv else "")
           + ("_unweighted" if "--unweighted" in sys.argv else ""))
    groups = {}
    with open(OUT / f"points{tag}.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["set", "hw", "framework", "model", "prec", "disagg", "tp", "ep", "dpattn", "workers", "conc",
                    "isl", "osl", "batch", "kv_capped", "tpot_meas_ms", "tpot_pred_ms", "t_nonexpert_ms",
                    "t_expert_ms", "t_attn_ms", "t_comm_ms", "t_fixed_ms", "t_prefill_ms", "bounds"])
        for r in pts:
            s = predict(r, P)
            res = math.log(s.tpot / r["tpot"])
            g = is_holdout(r)
            groups.setdefault(g, []).append(res)
            groups.setdefault(f"{g}:{r['hw']}:{r['model']}:{'disagg' if r['disagg'] else 'agg'}", []).append(res)
            w.writerow([g, r["hw"], r["framework"], r["model"], r["prec"], r["disagg"], r["tp"], r["ep"], r["dpattn"],
                        r["workers"], r["conc"], r["isl"], r["osl"], round(r["batch"], 1), r["kv_capped"],
                        round(r["tpot"] * 1e3, 3), round(s.tpot * 1e3, 3), round(s.t_nonexpert * 1e3, 3),
                        round(s.t_expert * 1e3, 3), round(s.t_attn * 1e3, 3), round(s.t_comm * 1e3, 3),
                        round(s.t_fixed * 1e3, 3), round(s.t_prefill_share * 1e3, 3),
                        ";".join(f"{k}={v}" for k, v in s.bound.items())])
    out = dict(params=P.as_dict(), tied_prefill=TIE, n_free=len(FIT_NAMES), success=bool(fit.success), cost=float(fit.cost),
               stats={k: err_stats(np.array(v)) for k, v in sorted(groups.items())})
    (OUT / f"fit{tag}.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["params"], indent=1))
    for k, v in sorted(out["stats"].items()):
        print(f"{k:<55} n={v['n']:4d} median|err|={v['median_abs_err']:.2f} p90={v['p90_abs_err']:.2f} "
              f"bias={v['median_log_bias']:+.2f}")


if __name__ == "__main__":
    main()

"""EXP06 acceptance test (experiments/EXP06_symmetric_recalibration.md): (a) B300 DeepSeek-R1 FP4 8k/1k decode-only
median |error| <= 15 % (MTP and non-MTP); (b) model B300 frontier at 35 tok/s per user within +-20 % of measured; (c) GB300
held-out non-MTP median no worse than EXP01's; (d) training median no worse than EXP01's + 2 points.
Usage: python3 -B tools/exp06_accept.py results/EXP06/fit.json  -> prints and writes accept.json next to the fit"""
import json
import pathlib
import sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from model.gpu_step import step_time  # noqa: E402


def errs(pts, P, mtp):
    out = []
    for r in pts:
        ds = (1, 2, 3) if mtp else (0,)
        t = min(step_time("b300", "deepseek_v3", "fp4", r["tp"], r["ep"], r["dpattn"], r["batch"], r["ctx"], P, draft=d).tpot
                for d in ds)
        out.append(t / r["tpot"] - 1)
    return out


def check(fit, mtp_fit, lengths):
    C.set_lengths(lengths)
    GB.use_calibration(fit, mtp_fit)
    P = GB.fitted_params()
    sel = lambda pts: [r for r in pts if r["hw"] == "b300" and r["model"] == "deepseek_v3" and r["prec"] == "fp4"
                       and r["disagg"] and r["isl"] == 8192 and r["osl"] == 1024]
    e = errs(sel(C.load_points("none")), P, False) + errs(sel(C.load_points("mtp")), P, True)
    import run_exp03 as R
    R.measured_frontier.__dict__.pop("pts", None)
    g = R.gpu_side("deepseek_v3", "fp4", 35, P)
    st = json.loads(pathlib.Path(fit).read_text())["stats"]
    return dict(alpha=P.mtp_alpha, eta_attn=P.eta_attn, n_b300_8k=len(e), b300_8k_median_abs_err=float(np.median(np.abs(e))),
                b300_8k_errors=[round(x, 3) for x in sorted(e)],
                model_tok_s_35=g["gpu_model_tok_s"], measured_tok_s_35=g["gpu_measured_tok_s"],
                model_over_measured=g["gpu_model_tok_s"] / g["gpu_measured_tok_s"],
                gb300_holdout=st["holdout_gb300"]["median_abs_err"], train=st["train"]["median_abs_err"])


if __name__ == "__main__":
    fit = sys.argv[1]
    new = check(fit, str(pathlib.Path(fit).parent / "mtp_fit.json"), "measured")
    old = check(str(ROOT / "results/EXP01/fit.json"), str(ROOT / "results/EXP03/mtp_fit.json"), "nominal")
    res = dict(new=new, exp01=old)
    res["pass"] = dict(a=new["b300_8k_median_abs_err"] <= 0.15, b=abs(new["model_over_measured"] - 1) <= 0.20,
                       c=new["gb300_holdout"] <= old["gb300_holdout"] + 1e-9, d=new["train"] <= old["train"] + 0.02)
    (pathlib.Path(fit).parent / "accept.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))

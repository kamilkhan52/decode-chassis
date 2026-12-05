"""EXP03: fit the MTP acceptance parameter alpha (experiments/EXP03_mtp_both_sides_fixed_design.md).

EXP01 efficiencies and overheads are frozen. alpha is fitted on HGX B300 DeepSeek-R1 FP4 disaggregated MTP runs;
GB300, GB200 and B200 disaggregated FP4 MTP runs are held out. Each run is predicted with the draft depth d in {1,2,3}
that gives the lowest TPOT (we do not know the depth each run used).

Usage: python3 -B tools/fit_mtp.py   -> results/EXP03/mtp_fit.json, results/EXP03/mtp_points.csv
"""
from __future__ import annotations

import csv
import json
import math
import pathlib
import sys
from dataclasses import replace

import numpy as np
from scipy.optimize import minimize_scalar

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402
from model.gpu_step import step_time  # noqa: E402

OUT = ROOT / "results" / "EXP03"
if "--exp06" in sys.argv:     # measured lengths and the EXP06 refit (pass the fit file after --exp06)
    import model.gpu_baseline as GB
    C.set_lengths("measured")
    _fit = pathlib.Path(sys.argv[sys.argv.index("--exp06") + 1]).resolve()
    OUT = _fit.parent                       # mtp_fit.json is written next to the fit it belongs to
    GB.use_calibration(_fit, OUT / "mtp_fit.json")
DRAFTS = (1, 2, 3)


def select(pts, hw):
    return [r for r in pts if r["hw"] == hw and r["model"] == "deepseek_v3" and r["prec"] == "fp4" and r["disagg"]]


def predict(r, P):
    best = None
    for d in DRAFTS:
        s = step_time(r["hw"], r["model"], r["prec"], r["tp"], r["ep"], r["dpattn"], r["batch"], r["ctx"], P, draft=d)
        if best is None or s.tpot < best.tpot:
            best = s
    return best


def stats(res):
    a = np.abs(np.expm1(np.abs(res)))
    return dict(n=len(res), median_abs_err=float(np.median(a)), p90_abs_err=float(np.percentile(a, 90)),
                median_log_bias=float(np.median(res)))


def main():
    P0 = fitted_params()
    mtp = C.load_points("mtp")
    base = C.load_points("none")
    train = select(mtp, "b300")

    def loss(alpha):
        P = replace(P0, mtp_alpha=alpha)
        res = [math.log(predict(r, P).tpot / r["tpot"]) for r in train]
        return float(np.sum(np.array(res) ** 2))

    fit = minimize_scalar(loss, bounds=(0.05, 0.98), method="bounded")
    P = replace(P0, mtp_alpha=float(fit.x))
    OUT.mkdir(parents=True, exist_ok=True)
    out = dict(alpha=float(fit.x), accept_by_depth={d: (1 - fit.x ** (d + 1)) / (1 - fit.x) for d in DRAFTS}, stats={})
    with open(OUT / "mtp_points.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["set", "hw", "framework", "tp", "ep", "dpattn", "workers", "conc", "isl", "osl", "batch",
                    "tpot_meas_ms", "tpot_pred_ms", "draft", "accept", "t_draft_ms"])
        for hw in ("b300", "gb300", "gb200", "b200"):
            for spec, pts in (("mtp", mtp), ("none", base)):
                res = []
                for r in select(pts, hw):
                    s = predict(r, P) if spec == "mtp" else step_time(r["hw"], r["model"], r["prec"], r["tp"], r["ep"],
                                                                     r["dpattn"], r["batch"], r["ctx"], P)
                    res.append(math.log(s.tpot / r["tpot"]))
                    if spec == "mtp":
                        w.writerow(["train" if hw == "b300" else "holdout", hw, r["framework"], r["tp"], r["ep"],
                                    r["dpattn"], r["workers"], r["conc"], r["isl"], r["osl"], round(r["batch"], 1),
                                    round(r["tpot"] * 1e3, 3), round(s.tpot * 1e3, 3), s.draft, round(s.accept, 3),
                                    round(s.t_draft * 1e3, 3)])
                if res:
                    out["stats"][f"{hw}:{spec}"] = stats(np.array(res))
        # Per-hardware alpha, as the uncertainty the prereg asks for if the hold-out fails.
        out["alpha_per_hw"] = {}
        for hw in ("b300", "gb300", "gb200", "b200"):
            rows = select(mtp, hw)
            if not rows:
                continue
            f = minimize_scalar(lambda al: sum(math.log(predict(r, replace(P0, mtp_alpha=al)).tpot / r["tpot"]) ** 2
                                               for r in rows), bounds=(0.05, 0.98), method="bounded")
            out["alpha_per_hw"][hw] = float(f.x)
    (OUT / "mtp_fit.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""Plan 3.2: measured decode-only frontier ÷ model frontier (tokens/s per GPU at equal per-user speed), for every
hardware/model/precision with disaggregated InferenceX runs, with and without the hidden-size overhead scaling.
Usage: python3 -B tools/frontier_factors.py   -> results/EXP03/frontier_factors.csv
"""
from __future__ import annotations

import csv
import pathlib
import sys
from dataclasses import replace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_gpu as C  # noqa: E402
from exp01_report import measured_frontier  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from run_exp02 import interp_frontier  # noqa: E402

SPEEDS = (20, 35, 50, 75)


def main():
    pts = C.load_points("none")
    P1 = fitted_params()
    P0 = replace(P1, tau_hidden_exp=0.0)
    cases = sorted({(r["hw"], r["model"], r["prec"]) for r in pts if r["disagg"] and r["isl"] == 8192 and r["osl"] == 1024})
    out = ROOT / "results" / "EXP03" / "frontier_factors.csv"
    with open(out, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["hw", "model", "prec", "tok_s_user", "meas_tok_s_gpu", "model_exp01_tok_s_gpu", "model_scaled_tok_s_gpu",
                    "factor_exp01", "factor_scaled", "slowest_meas_tok_s_user"])
        for hw, mk, prec in cases:
            front = [(u, g) for u, g, *_ in measured_frontier(pts, hw, mk, prec, 8192, 1024)]
            for u in SPEEDS:
                meas = interp_frontier(front, u, strict=True)   # EXP56: in range only
                if not meas:
                    continue
                m0 = best_at_target(hw, mk, prec, 8192 + 512, 8192 + 1024, 1 / u, P0)
                m1 = best_at_target(hw, mk, prec, 8192 + 512, 8192 + 1024, 1 / u, P1)
                g0, g1 = (m0["tok_s_gpu"] if m0 else 0), (m1["tok_s_gpu"] if m1 else 0)
                row = [hw, mk, prec, u, round(meas, 1), round(g0, 1), round(g1, 1),
                       round(meas / g0, 2) if g0 else "", round(meas / g1, 2) if g1 else "", round(front[0][0], 1)]
                w.writerow(row)
                print(*row)


if __name__ == "__main__":
    main()

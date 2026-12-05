"""Plan 3.2: fit one exponent for how fixed overheads scale with hidden size, EXP01 parameters otherwise frozen.

Post-hoc model change (recorded in EXP03 and the decisions note): Qwen3.5 and gpt-oss disaggregated runs, held out
in EXP01, are used here, so they are no longer a hold-out for this parameter. GB300 DeepSeek stays held out.
Usage: python3 -B tools/fit_tau_scaling.py   -> results/EXP03/tau_scaling.json
"""
from __future__ import annotations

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
from model.gpu_step import Params  # noqa: E402

P0 = Params(**json.loads((ROOT / "results" / "EXP01" / "fit.json").read_text())["params"])


def groups(pts):
    g = {}
    for r in pts:
        g.setdefault(f"{C.is_holdout(r)}:{r['hw']}:{r['model']}:{'disagg' if r['disagg'] else 'agg'}", []).append(r)
    return g


def stats(rows, P):
    res = np.array([math.log(C.predict(r, P).tpot / r["tpot"]) for r in rows])
    a = np.abs(np.expm1(np.abs(res)))
    return dict(n=len(rows), median_abs_err=round(float(np.median(a)), 3), median_log_bias=round(float(np.median(res)), 3))


def main():
    pts = C.load_points("none")
    # Decode-only runs only: the chassis comparison is decode-only, and aggregated runs carry a prefill-interference
    # term whose error for sliding-window (gpt-oss) and Gated DeltaNet (Qwen3.5) models is unknown. A fit on all runs
    # is reported too (it gives ~0, pulled by the aggregated H200/B200 gpt-oss and Qwen3.5 runs).
    alls = "--all" in sys.argv
    fit_set = [r for r in pts if C.is_holdout(r) != "holdout_gb300" and (alls or r["disagg"])]
    w = C.group_weights(fit_set)

    def loss(g):
        P = replace(P0, tau_hidden_exp=g)
        res = np.array([math.log(C.predict(r, P).tpot / r["tpot"]) for r in fit_set]) * w
        return float(np.sum(np.sqrt(1 + (res / 0.2) ** 2) - 1))   # soft-L1, as EXP01
    f = minimize_scalar(loss, bounds=(-0.5, 2.0), method="bounded")
    P1 = replace(P0, tau_hidden_exp=float(f.x))
    out = dict(tau_hidden_exp=float(f.x), note="fixed overheads x (hidden/7168)^exp; fit on all non-MTP points except GB300",
               per_group={})
    for k, rows in sorted(groups(pts).items()):
        out["per_group"][k] = dict(before=stats(rows, P0), after=stats(rows, P1))
        print(f"{k:<45} before {out['per_group'][k]['before']}  after {out['per_group'][k]['after']}")
    print("tau_hidden_exp =", f.x)
    (ROOT / "results" / "EXP03" / ("tau_scaling_all_runs.json" if alls else "tau_scaling.json")).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

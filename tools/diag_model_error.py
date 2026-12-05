"""Plan 3.2 diagnosis: is the GPU model's error on Qwen3.5 and gpt-oss explained by model-specific fixed overheads,
by the recurrent-state precision, or by memory efficiency? Refit a few parameters per model on its disaggregated
(decode-only) runs, everything else frozen at EXP01. Writes results/EXP03/diag_model_error.json.
"""
from __future__ import annotations

import copy
import json
import math
import pathlib
import sys
from dataclasses import replace

import numpy as np
from scipy.optimize import least_squares

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_gpu as C  # noqa: E402
import model.gpu_step as G  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402

P0 = fitted_params()


def err(pts, P):
    res = np.array([math.log(C.predict(r, P).tpot / r["tpot"]) for r in pts])
    a = np.abs(np.expm1(np.abs(res)))
    return dict(n=len(res), median_abs_err=round(float(np.median(a)), 3), median_log_bias=round(float(np.median(res)), 3))


def fit(pts, names, P=P0):
    v0 = np.log([getattr(P, k) for k in names])

    def r(v):
        Q = replace(P, **dict(zip(names, np.exp(v))))
        return [math.log(C.predict(x, Q).tpot / x["tpot"]) for x in pts]
    f = least_squares(r, v0, loss="soft_l1", f_scale=0.2, bounds=(np.log(1e-7), np.log(1.0)))
    Q = replace(P, **dict(zip(names, np.exp(f.x))))
    return {k: float(getattr(Q, k)) for k in names}, Q


def main():
    pts = [r for r in C.load_points("none") if r["disagg"]]
    out = {}
    for mk in ("qwen35_397b", "gpt_oss_120b", "deepseek_v3"):
        sel = [r for r in pts if r["model"] == mk]
        o = dict(exp01=err(sel, P0))
        for label, names in (("overheads", ["tau_layer", "tau_coll", "tau_a2a"]),
                             ("eta_mem", ["eta_mem"]),
                             ("overheads+eta_mem", ["tau_layer", "tau_coll", "tau_a2a", "eta_mem"]),
                             ("eta_attn+eta_mem", ["eta_attn", "eta_mem"])):
            vals, Q = fit(sel, names)
            o[label] = dict(params=vals, **err(sel, Q))
        if mk == "qwen35_397b":
            saved = copy.deepcopy(G.W["models"][mk])
            G.W["models"][mk]["linear_state_bytes"] = 2
            o["bf16_state"] = err(sel, P0)
            vals, Q = fit(sel, ["tau_layer", "tau_coll", "tau_a2a"])
            o["bf16_state+overheads"] = dict(params=vals, **err(sel, Q))
            G.W["models"][mk] = saved
        out[mk] = o
        print(mk, json.dumps(o, indent=1))
    (ROOT / "results" / "EXP03").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "EXP03" / "diag_model_error.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

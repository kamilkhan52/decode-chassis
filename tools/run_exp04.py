"""EXP04 runner: EXP03's headline cases on chassis inputs v3 (experiments/EXP04_chassis_inputs_v3.md).

Usage: nice python3 -B tools/run_exp04.py [--workers 4]   -> results/EXP04/cases/*.json, results/EXP04/attr/*.json
Reruns skip finished cases. Reuses tools/run_exp03.py's case logic with the output directory and inputs switched.
"""
from __future__ import annotations

import copy
import pathlib
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "results" / "EXP04"
SPEEDS = [20, 35, 50, 75, 100]

SETTINGS = {  # name: (cost scenario, per-layer overhead us, collective latency factor, memory efficiency)
    "base": ("mid", 20, 1.0, None),
    "gpu_equal_overheads": ("mid", 53, 1.0, None),
    "optimistic_overheads": ("mid", 8, 0.5, None),     # v3: 8 us = lowest sourced (docs/lit/F); EXP03 used 5
    "reference": ("mid", 53, 1.0, 0.62),
    "sober": ("mid", 53, 1.5, 0.62),
    "as_measured_rtx_pro": ("mid", 53, 3.0, 0.49),
    "cheap_parts": ("low", 20, 1.0, None),
    "dear_parts": ("high", 20, 1.0, None),
}
DS_SETTINGS = ["base", "gpu_equal_overheads", "optimistic_overheads", "reference", "sober", "as_measured_rtx_pro",
               "reference_alpha_low", "reference_alpha_high"]
OTHER_SETTINGS = ["base", "gpu_equal_overheads", "reference"]


def _v3_patch(name: str):
    """One v3 change applied to v2 inputs (attribution)."""
    def f(I, V):
        if name == "compute_energy":
            I["silicon"]["fp8_w_per_tflops"] = V["silicon"]["fp8_w_per_tflops"]
        elif name == "gddr7_30":
            I["memory"]["gddr7"]["unit_gbs"] = V["memory"]["gddr7"]["unit_gbs"]
        elif name == "serdes":
            for k in ("serdes_pj_per_bit", "serdes_shoreline_mm"):
                I["fabric"][k] = V["fabric"][k]
        elif name == "lpddr_shoreline":
            I["memory"]["lpddr5x"]["shoreline_mm"] = V["memory"]["lpddr5x"]["shoreline_mm"]
        elif name == "grid":
            I["grid"] = V["grid"]
        elif name in ("v2", "v3"):
            pass
        else:
            raise KeyError(name)
        return V if name == "v3" else I
    return f


ATTR = ["v2", "compute_energy", "gddr7_30", "serdes", "lpddr_shoreline", "grid", "v3"]


def _setup(inputs: dict, out: pathlib.Path):
    import model.chassis as Ch
    import run_exp03 as R
    Ch.INPUTS.clear()
    Ch.INPUTS.update(inputs)
    (out / "cases").mkdir(parents=True, exist_ok=True)
    if not (out / "mtp_fit.json").exists():
        shutil.copy(ROOT / "results" / "EXP03" / "mtp_fit.json", out / "mtp_fit.json")
    R.OUT = out
    R.SETTINGS = SETTINGS
    return R


def job(args):
    kind, model, prec, u, setting = args
    import model.chassis as Ch
    if kind == "main":
        R = _setup(Ch.load_inputs(3), OUT)
    else:  # attribution: v2 plus one v3 change, results/EXP04/attr/<change>/cases
        I = _v3_patch(kind)(copy.deepcopy(Ch.load_inputs(2)), Ch.load_inputs(3))
        R = _setup(I, OUT / "attr" / kind)
    r = R.run_case((model, prec, u, setting))
    b = r["best"]
    return (kind, model, u, setting, round(b["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"], 3) if b else None,
            round(b["tok_s"] / r["gpu_tok_s"], 3) if b else None)


def jobs():
    from run_exp02 import MODELS
    # The v2 attribution case first: it must reproduce EXP03 (0.97x), a check that the switch of inputs works.
    js = [("v2", "deepseek_v3", "fp4", 35, "gpu_equal_overheads")]
    js += [("main", "deepseek_v3", "fp4", u, s) for u in (35, 20, 50, 75, 100) for s in DS_SETTINGS]
    js += [("main", "deepseek_v3", "fp4", 35, s) for s in ("cheap_parts", "dear_parts")]
    js += [(k, "deepseek_v3", "fp4", 35, "gpu_equal_overheads") for k in ATTR if k not in ("v2", "v3")]
    js += [("main", m, p, 35, s) for (m, p) in MODELS if m != "deepseek_v3" for s in OTHER_SETTINGS]
    return js


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(job, jobs()):
            print(*r, flush=True)


if __name__ == "__main__":
    main()

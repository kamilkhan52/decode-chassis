"""EXP03 sensitivity (post hoc, after the main run): FP8 compute energy at the technology envelope's sourced values
(data/tech_envelope.yaml fp8_energy_per_flop_compute_only: 0.18-0.30 pJ/FLOP, typical 0.23) instead of
chassis_inputs.yaml's 0.10/0.15/0.22 W per TFLOPS. DeepSeek-R1 FP4, 35 and 75 tok/s per user, four settings.
Usage: nice python3 -B tools/exp03_sens_compute_energy.py  -> results/EXP03/sens_compute_energy/<level>/cases/*.json
"""
from __future__ import annotations

import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
LEVELS = {"typical_0.23": 0.23, "high_0.30": 0.30}


def job(args):
    level, u, setting = args
    import model.chassis as Ch
    import run_exp03 as R
    w = LEVELS[level]
    Ch.INPUTS["silicon"]["fp8_w_per_tflops"] = {"low": w, "mid": w, "high": w, "tag": "envelope"}
    import shutil
    out = ROOT / "results" / "EXP03" / "sens_compute_energy" / level
    (out / "cases").mkdir(parents=True, exist_ok=True)
    if not (out / "mtp_fit.json").exists():
        shutil.copy(R.OUT / "mtp_fit.json", out / "mtp_fit.json")
    R.OUT = out
    r = R.run_case(("deepseek_v3", "fp4", u, setting))
    b = r["best"]
    return (level, u, setting, round(b["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"], 2) if b else None,
            round(b["tok_s"] / r["gpu_tok_s"], 2) if b else None, b and f"{b['chips']}x{b['units']} {b['flop_per_byte']}F/B {b['power_kw']}kW d{b['draft']}")


if __name__ == "__main__":
    jobs = [(lv, u, s) for lv in LEVELS for u in (35, 75)
            for s in ("base", "gpu_equal_overheads", "optimistic_overheads", "reference")]
    with ProcessPoolExecutor(4) as ex:
        res = list(ex.map(job, jobs))
    for r in res:
        print(*r)
    (ROOT / "results" / "EXP03" / "sens_compute_energy" / "summary.json").write_text(json.dumps(res, indent=1))

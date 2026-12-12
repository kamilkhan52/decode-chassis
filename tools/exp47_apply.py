"""EXP47 reading rule applied: the Qwen3 real-traffic numbers that stand, per family and 24k window. For each window the
B300 traffic factor is AISim's native one (EXP45 arm C) or the like-for-like one (EXP47 variant B, our step-model table at
the reference batch), whichever gives the LOWER chassis number (preregistered asymmetric rule). Length-matched steady ratio
from results/EXP45/length_rescore.json. Output results/EXP47/applied.json.  Run: python3 -B tools/exp47_apply.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
lm = json.loads((ROOT / "results/EXP45/length_rescore.json").read_text())["families"]
b = json.loads((ROOT / "results/EXP47/b300_table.json").read_text())
gpu = json.loads((ROOT / "results/EXP45/armC_gpu.json").read_text())
out = dict(b300_factor_aisim={t: gpu[t]["gpu_factor"] for t in ("bltraceA", "blcoder")},
           b300_factor_table_B={t: b["B"][f"factor_{t}"] for t in ("bltraceA", "blcoder")},
           b300_factor_table_A={t: b["A"][f"factor_{t}"] for t in ("bltraceA", "blcoder")}, families={})
for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
    row = json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["replay"]["adjustments"]
    f = {}
    for t in ("bltraceA", "blcoder"):
        cf = row[f"slowest|{t}"]["chassis_factor"]
        steady = lm[fam]["qwen3"][f"C|{t}"]["steady"]
        v_ai = steady * cf / out["b300_factor_aisim"][t]
        v_tb = steady * cf / out["b300_factor_table_B"][t]
        f[t] = dict(steady_length_matched=steady, chassis_factor=cf, with_aisim_b300=v_ai, with_table_b300=v_tb,
                    applied=min(v_ai, v_tb), basis="table B300 (EXP47)" if v_tb < v_ai else "AISim B300 (EXP45)")
    out["families"][fam] = f
    print(fam, {t: (round(v["with_aisim_b300"], 3), round(v["with_table_b300"], 3), round(v["applied"], 3)) for t, v in f.items()})
(ROOT / "results/EXP47/applied.json").write_text(json.dumps(out, indent=1))

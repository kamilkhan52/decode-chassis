"""Phase 7: carry the Qwen3-235B real-traffic ratios (EXP45 arm C) to the GB300 NVL72 rack.
B300 ÷ NVL72 per four-year $ on Qwen3 = the R1 value of EXP41 (measured frontiers; results/PHASE7/rack_carryover.json)
× (B300 ÷ GB300 tokens per GPU on Qwen3) ÷ (the same on R1), both from NVIDIA's TensorRT-LLM 1.2.1 perf page (same benchmark,
FP4, DEP4, maximum load; B300 and GB300 beta) [vendor spec]. Cost per GPU and energy terms are unchanged from EXP41.
Output results/PHASE7/rack_qwen3.json.  Run: python3 -B tools/phase7_rack_qwen.py
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = "https://nvidia.github.io/TensorRT-LLM/1.2.1/developer-guide/perf-overview.html"
PAGE = {"r1": {"b300": {"1k/1k": 6046, "1k/8k": 6235, "1k/32k": 2177, "8k/1k": 1489},
               "gb300": {"1k/1k": 4981, "1k/8k": 6842, "1k/32k": 2904, "8k/1k": 1599}},
        "qwen3": {"b300": {"1k/1k": 8143, "1k/8k": 4938, "1k/32k": 1922, "8k/1k": 1730},
                  "gb300": {"1k/1k": 8430, "1k/8k": 5110, "1k/32k": 1841, "8k/1k": 1791}}}


def main():
    rc = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["b300_over_nvl72_r1_35"]
    out = dict(source=SRC, b300_over_nvl72_r1=rc, per_length={})
    for L in ("8k/1k", "1k/8k"):
        q = PAGE["qwen3"]["b300"][L] / PAGE["qwen3"]["gb300"][L]
        r = PAGE["r1"]["b300"][L] / PAGE["r1"]["gb300"][L]
        out["per_length"][L] = dict(qwen3_b300_over_gb300=q, r1_b300_over_gb300=r, scale=q / r)
    s = out["per_length"]["8k/1k"]["scale"]          # the comparison's own length; 1k/8k reported as a check
    out["scale_used"] = s
    out["b300_over_nvl72_qwen3"] = {k: v * s for k, v in rc.items()}
    arm = {}
    for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
        v = json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["corrected_qwen3"]
        arm[fam] = dict(over_b300=v, over_nvl72={k: v * b for k, b in out["b300_over_nvl72_qwen3"].items()})
    out["designs"] = arm
    (ROOT / "results/PHASE7/rack_qwen3.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

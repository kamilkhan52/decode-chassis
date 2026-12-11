"""Phase 7 synthesis: carry the EXP44 designs (DeepSeek-R1 on real traffic, AISim hook in v5.7 mode) to the rack level
against GB300 NVL72 with EXP41's measured B300 ÷ NVL72 tokens per four-year $ on R1 at 35 tok/s per user (typical power).
The B300's four-year cost does not change with evaluator v5.7 (its energy basis was already the provisioned 14 kW).
Uses, per family, the best corrected_r1 over all hook rows so far (seeds and later checkpoints).
Output: results/PHASE7/rack_carryover.json   [model, sim]
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAM = {"hbm3e": "HBM3E per chip", "hbm4": "HBM4 per chip", "gddr7_fanout": "GDDR7 via chiplets",
       "gddr7": "GDDR7 on the chip"}


def main():
    rows = [json.loads(l) for l in (ROOT / "results/EXP44/hook/hook.jsonl").open()]
    conv = json.loads((ROOT / "results/EXP41/analysis.json").read_text())["b300_over_nvl72_per_4yr_usd"]
    f = {k: conv[f"{k}_typical"]["deepseek_v3_35"] for k in ("low", "mid", "high")}
    out = {"b300_over_nvl72_r1_35": f, "designs": {}}
    for fam, name in FAM.items():
        ok = [r for r in rows if r.get("family") == fam and r.get("corrected_r1")]
        if not ok:
            continue
        b = max(ok, key=lambda r: r["corrected_r1"])
        v = b["corrected_r1"]
        out["designs"][fam] = dict(name=name, checkpoint=b["checkpoint"], program=b["program"], design=b["design"],
                                   over_b300_r1_traffic=v, blend_traffic=b.get("corrected"),
                                   over_nvl72={k: round(v * x, 4) for k, x in f.items()})
    p = ROOT / "results/PHASE7/rack_carryover.json"
    p.write_text(json.dumps(out, indent=1))
    for fam, d in out["designs"].items():
        print(fam, d["checkpoint"], d["over_b300_r1_traffic"], d["over_nvl72"])


if __name__ == "__main__":
    main()

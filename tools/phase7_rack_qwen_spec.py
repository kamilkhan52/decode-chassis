"""Phase 7 carry-over (12 Dec 03:30): Qwen3-235B ratios with speculative decoding on both sides (EXP57 primary and the
R1-factor bound; EXP54 part B replays) carried to the GB300 NVL72 rack with results/PHASE7/rack_qwen3.json's B300 ÷ NVL72 on
Qwen3 (low / mid / high rack price). Assumes the NVL72 gains from speculation in the same proportion as the B300 (EXP41's R1
frontiers had MTP on both). Output results/PHASE7/rack_qwen3_spec.json.  Run: python3 -B tools/phase7_rack_qwen_spec.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    rk = json.loads((ROOT / "results/PHASE7/rack_qwen3.json").read_text())["b300_over_nvl72_qwen3"]
    a57 = json.loads((ROOT / "results/EXP57/applied.json").read_text())["families"]
    pb = json.loads((ROOT / "results/EXP54/partB.json").read_text())
    out = dict(b300_over_nvl72_qwen3=rk, families={}, replayed={})
    for fam, v in a57.items():
        for tr, x in v.items():
            out["families"].setdefault(fam, {})[tr] = {
                basis: {k: x[key] * b for k, b in rk.items()}
                for basis, key in (("primary", "primary"), ("r1_bound", "gpu_favourable_r1"))}
    for name, row in pb.items():
        for tr, x in row["applied"].items():
            out["replayed"].setdefault(name, {})[tr] = {
                basis: {k: x[key] * b for k, b in rk.items()}
                for basis, key in (("primary", "applied_primary"), ("r1_bound", "applied_r1_bound"))}
    (ROOT / "results/PHASE7/rack_qwen3_spec.json").write_text(json.dumps(out, indent=1))
    for grp in ("families", "replayed"):
        for k, v in out[grp].items():
            print(grp, k, {tr: {b: f"{y['low']:.2f}–{y['high']:.2f} (mid {y['mid']:.2f})" for b, y in z.items()} for tr, z in v.items()})


if __name__ == "__main__":
    main()

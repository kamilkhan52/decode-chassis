"""EXP40 (a): what relieving the 768-pair switch tray costs the two switched G5 leaders.

Throughput is unchanged by every option, so each score scales with the four-year cost ratio. Hardware and
four-year cost at mid inputs come from results/EXP37/analysis.json (switched case); the hook-corrected scores from
EXP35/EXP37 (GDDR7 0.5818, custom 0.4831 x HGX B300 per four-year dollar). Lane prices: data/chassis_inputs.yaml
switch_usd_per_lane (low/mid/high), mechanical_usd (10U enclosure, sleds, cabling).
Output: results/EXP40/switch_tray.json
"""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
INP = yaml.safe_load(open(ROOT / "data" / "chassis_inputs.yaml"))


def find(d, key):
    if isinstance(d, dict):
        if key in d:
            return d[key]
        for v in d.values():
            r = find(v, key)
            if r is not None:
                return r
    return None


LANE = find(INP, "switch_usd_per_lane")
MECH = find(INP, "mechanical_usd")
HOOK = {"gddr7": 0.5818, "custom_dram": 0.4831}
USED_LANES = 384            # 32 x 12 (GDDR7) and 16 x 24 (custom): both leaders
WHOLE_CHIP_LANES = 2 * 256  # option A with whole chips priced: two 25.6 Tb/s (256-lane) chips
EXTRA_TRAY_FRAC = 0.10      # one more 1U fabric tray: 10% of the 10U mechanical allowance [estimate]


def main():
    a = json.load(open(ROOT / "results" / "EXP37" / "analysis.json"))
    out = {"inputs": {"switch_usd_per_lane": {k: LANE[k] for k in ("low", "mid", "high")},
                      "mechanical_usd": {k: MECH[k] for k in ("low", "mid", "high")},
                      "used_lanes": USED_LANES, "whole_chip_lanes_option_A": WHOLE_CHIP_LANES,
                      "extra_tray_fraction_of_mechanical": EXTRA_TRAY_FRAC}, "leaders": {}}
    for fam in ("gddr7", "custom_dram"):
        hw = a[fam]["switch"]["hardware"]
        c4 = hw["four_year_usd"]
        rows = {}
        for s in ("low", "mid", "high"):
            # the evaluator's fabric line at this lane price, holding the rest of the four-year cost at mid
            base = c4 + USED_LANES * (LANE[s] - LANE["mid"])
            d_a_lane = 0.0 + EXTRA_TRAY_FRAC * MECH[s]
            d_a_chip = (WHOLE_CHIP_LANES - USED_LANES) * LANE[s] + EXTRA_TRAY_FRAC * MECH[s]
            rows[s] = {
                "four_year_usd": round(base),
                "A_per_lane": {"delta_usd": round(d_a_lane), "score_factor": round(base / (base + d_a_lane), 4)},
                "A_whole_chips": {"delta_usd": round(d_a_chip), "score_factor": round(base / (base + d_a_chip), 4)},
                "B_2U_switch_two_rows": {"delta_usd": 0, "score_factor": 1.0},
                "C_dense_1U": {"delta_usd": 0, "score_factor": 1.0},
            }
        mid = rows["mid"]
        out["leaders"][fam] = {
            "four_year_usd_mid": round(c4), "fabric_usd_mid": hw["parts"]["fabric"], "hook_score": HOOK[fam],
            "by_lane_price": rows,
            "hook_score_A_whole_chips_mid": round(HOOK[fam] * mid["A_whole_chips"]["score_factor"], 4),
            "hook_score_A_per_lane_mid": round(HOOK[fam] * mid["A_per_lane"]["score_factor"], 4),
        }
    worst = min(r["A_whole_chips"]["score_factor"] for L in out["leaders"].values()
                for r in [L["by_lane_price"]["mid"]])
    out["gate"] = {"rule": "add a paid-lane rule if option A with whole chips moves either leader by > 5% at mid",
                   "worst_mid_change": round(1 - worst, 4), "triggered": (1 - worst) > 0.05}
    (ROOT / "results" / "EXP40").mkdir(parents=True, exist_ok=True)
    (ROOT / "results" / "EXP40" / "switch_tray.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

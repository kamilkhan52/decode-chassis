"""S3 helper: which assumption carries a design's score? For a design (JSON or a program file) report
* its score, and the score with each parameter that sits at an envelope bound moved to the envelope's typical value
  (one at a time, then all together), re-optimising nothing;
* why it fails under all-unfavourable inputs (power, die, package or board), and its power with unfavourable energy;
* the score under each single scenario family moved to its unfavourable value (prices only, energy only).

Usage: nice python3 -B tools/s3_sensitivity.py PROGRAM.py|DESIGN.json [OUT.json]
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import evaluator as E  # noqa: E402

DEVICE_KEYS = {"die_capacity_gbit": "dram_die_capacity_Gb", "bit_density_gbit_mm2": "ddr5_bit_density_Gb_per_mm2",
               "bandwidth_per_die_gbs": "dram_activation_limited_bandwidth_per_die_GBps"}


def load(arg: str) -> dict:
    p = pathlib.Path(arg)
    return E.validate(json.loads(p.read_text()) if p.suffix == ".json" else E.load_design(str(p)))


def typical_moves(d: dict) -> dict[str, dict]:
    env = E.envelope()
    moves = {}
    if d["memory"] == "custom_dram":
        from search.device import PKG
        keys = dict(DEVICE_KEYS, d2d_tbps_per_mm=PKG[d["device"]["package"]]["shore"])
        for k, name in keys.items():
            e = env[name]
            v = d["device"][k]
            low_bound = k != "bandwidth_per_die_gbs" and v <= e["low"] * 1.02   # any bandwidth up to the ceiling is allowed
            if abs(v - e["typical"]) > 1e-9 and (v >= e["high"] * 0.98 or low_bound):
                x = copy.deepcopy(d)
                x["device"][k] = e["typical"]
                moves[f"device.{k} {v} -> typical {e['typical']}"] = x
    for which in ([d] + ([d["second_memory"]] if d.get("second_memory") else [])):
        if which.get("pin_rate_gbps") is not None:
            spec = E.MEM[which["memory"]]
            e = env[spec["rate"]]
            t = e["typical"] * spec.get("rate_scale", 1)
            if which["pin_rate_gbps"] > t + 1e-9:
                x = copy.deepcopy(d)
                (x if which is d else x["second_memory"])["pin_rate_gbps"] = t
                moves[f"{which['memory']} pin rate {which['pin_rate_gbps']} -> typical {t}"] = x
    if len(moves) > 1:
        x = copy.deepcopy(d)
        for m in moves.values():
            if d["memory"] == "custom_dram":
                for k in x["device"]:
                    if m["device"][k] != d["device"][k]:
                        x["device"][k] = m["device"][k]
        moves["all of the above"] = x
    return moves


def main():
    d = load(sys.argv[1])
    out = dict(design=d)
    s = E.score(d)
    out["score"] = s
    print(f"score {s['combined_score']:.4f}  power {s.get('power_kw')} kW (provisioned {s.get('power_kw_provisioned')})")
    out["typical"] = {}
    for name, x in typical_moves(d).items():
        try:
            r = E.score(E.validate(x))
            out["typical"][name] = dict(score=r["combined_score"], error=r.get("error"))
            print(f"  {name:60s} -> {r['combined_score']:.4f} {r.get('error', '')}")
        except ValueError as e:
            out["typical"][name] = dict(score=0.0, error=str(e))
            print(f"  {name:60s} -> invalid: {e}")
    b_hi, I_hi = E.build_design(d, "high", 1.0, "mid")
    out["unfavourable_tech_feasible"] = b_hi is not None
    if b_hi is None:
        out["unfavourable_tech_why"] = E._why_infeasible(d, I_hi, "high")
        print("  unfavourable technology inputs: infeasible:", out["unfavourable_tech_why"])
    for tag, kw in (("prices_high", dict(price_scen="high")), ("prices_low", dict(price_scen="low"))):
        r = E.score(d, **kw)
        out[tag] = r["combined_score"]
        print(f"  {tag}: {r['combined_score']:.4f}")
    out["nre"] = nre_adjusted(d, s)
    for k, v in out["nre"].items():
        print(f"  four-year + NRE, {k}: " + ", ".join(f"{n} {x:.3f}" for n, x in v.items()))
    if len(sys.argv) > 2:
        pathlib.Path(sys.argv[2]).write_text(json.dumps(out, indent=1, default=str))


# Total NRE (logic die incl. software, custom DRAM die, large organic package), USD: docs/lit/H_nre_custom_chip_and_dram.md
# [estimate built on press/analyst anchors]. Commodity-memory designs still need the logic die (and no DRAM die).
NRE_USD = {"custom_dram": dict(low=123e6, mid=330e6, high=775e6), "commodity": dict(low=80e6, mid=200e6, high=450e6)}
VOLUMES = (1000, 5000, 20000)


def nre_adjusted(d: dict, s: dict) -> dict:
    """Score with NRE spread over a production volume: every workload ratio scales by four-year cost / (four-year
    cost + NRE per box), so the geometric mean does too (Decisions 2026-12-04: S3 reports the four-year-plus-NRE ratio)."""
    if not s.get("combined_score"):
        return {}
    c4 = s["price_usd"] + s["power_kw"] * E.PER_KW_4YR
    kind = "custom_dram" if d["memory"] == "custom_dram" else "commodity"
    return {f"NRE {lvl} ${v / 1e6:.0f}M": {f"{n:,} boxes": s["combined_score"] * c4 / (c4 + v / n) for n in VOLUMES}
            for lvl, v in NRE_USD[kind].items()}


if __name__ == "__main__":
    main()

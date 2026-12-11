#!/usr/bin/env python3
"""Fixed EXP35 leader sensitivity and one AISim follow-up, with atomic output on each finished cell."""
from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from model import fabric
from search import evaluator as E
E.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)


OUT = ROOT / "results" / "EXP37"
SOURCE = ROOT / "results" / "EXP35" / "analysis.json"


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")
    tmp.replace(path)


def hardware(design):
    b, inputs = E.build_design(design)
    if b is None:
        return None
    dev = b["device"]
    f = dev.get("fabric")
    four_year = b["price_usd"] + b["power_w"] / 1e3 * E.PER_KW_4YR
    result = dict(price_usd=b["price_usd"], four_year_usd=four_year, parts=b["parts"], power_w=b["power_w"],
                  provisioned_w=E.provisioned_power_w(design), lane_peak_gbs=inputs["fabric"]["lane_gbs"])
    if f:
        F = inputs["fabric"]
        direct = F["direct"]
        active_lanes = 2 * f.links * f.lanes_per_link     # both endpoints of each bidirectional lane-link
        short_savings = (active_lanes * 2 * f.lane_bytes_s * 8 * 1e-12
                         * (F["serdes_pj_per_bit"]["mid"] - direct["xsr_pj_per_bit"]["mid"]))
        copper = direct["copper_usd_per_lane_link"]
        copper_band = {k: active_lanes // 2 * cost for k, cost in copper.items()}
        margin = inputs["system"]["oem_margin"]["mid"]
        four_year_band = {k: four_year + (cost - copper_band["mid"]) * (1 + margin)
                          for k, cost in copper_band.items()}
        result.update(path=asdict(f), lane_links=active_lanes // 2,
                      chassis_collectives=asdict(f.collective(f.shape[1] if f.kind == "fullmesh_groups"
                                                             else design["chips"],
                                                             f.shape[1] if f.kind == "fullmesh_groups"
                                                             else design["chips"])),
                      copper_cost_band=copper_band, four_year_copper_price_band=four_year_band,
                      screened_xsr_savings_w=short_savings if f.loss_db <= direct["xsr_max_loss_db"] else None)
    return result


def cell(design, central, matched=False):
    E.SERVING_TERM = True
    train = E.score(design, single_stage=matched, include_layouts=True)
    held = E.score(design, cases=E.HELDOUT, single_stage=matched)
    E.SERVING_TERM = False
    try:
        steady = E.score(design, single_stage=matched, include_layouts=True)
    finally:
        E.SERVING_TERM = True
    sensitivities = {}
    if design.get("fabric"):
        for tag, latency in (("low_hop", 0.5), ("high_hop", 1.1)):
            sensitivities[tag] = E.score(design, fabric_hop_us=latency)["combined_score"]
    for key, expected in central.items():
        if train[key] != expected:
            raise RuntimeError(f"archived switch score mismatch for {key}: {train[key]} != {expected}")
    return dict(design=design, train=train, heldout=held, steady=steady, hardware=hardware(design),
                sensitivity=sensitivities)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hook", action="store_true")
    p.add_argument("--recompute", action="store_true")
    args = p.parse_args()
    source = json.loads(SOURCE.read_text())["hook_best"]
    if args.hook:
        from g5_hook_watch import hook

        analysis = json.loads((OUT / "analysis.json").read_text())
        choices = {k: v for k, v in analysis["gddr7"].items() if k in fabric.OPTIONS[1:] and v["hardware"]}
        key, winner = max(choices.items(), key=lambda kv: (kv[1]["train"]["combined_score"],
                                                          -kv[1]["hardware"]["price_usd"]))
        try:
            h = hook(winner["design"], include_layout_rows=True)
        except (Exception, SystemExit) as e:
            h = dict(error=f"{type(e).__name__}: {e}")
        result = dict(fabric=key, design=winner["design"], switched_score=source["gddr7"]["corrected"], **h)
        write(OUT / "hook.json", result)
        print({k: v for k, v in result.items() if k != "layouts"}, flush=True)
        return

    path = OUT / "analysis.json"
    results = json.loads(path.read_text()) if path.exists() and not args.recompute else {}
    for family, reference in source.items():
        if family == "gddr7+lpddr5x":
            continue
        per = results.setdefault(family, {})
        for kind in (*fabric.OPTIONS, "single_stage_switch"):
            if kind in per:
                continue
            d = E.validate({**reference["design"], "fabric": "switch" if kind == "single_stage_switch" else kind})
            archival = {"combined_score": reference["v54"]} if kind == "switch" else {}
            value = cell(d, archival, matched=kind == "single_stage_switch")
            if kind == "switch" and value["steady"]["combined_score"] != reference["v53"]:
                raise RuntimeError(f"{family} steady switch score differs from EXP35")
            per[kind] = value
            write(path, results)
            h = per[kind]["hardware"]
            print(f"{family} {kind}: {per[kind]['train']['combined_score']:.4f}, "
                  f"held out {per[kind]['heldout']['combined_score']:.4f}, "
                  f"four year cost {h['four_year_usd']:.0f}" if h else f"{family} {kind}: infeasible", flush=True)


if __name__ == "__main__":
    main()

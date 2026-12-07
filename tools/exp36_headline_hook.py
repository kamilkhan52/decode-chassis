#!/usr/bin/env python3
"""EXP36: the G5 hook (AISim, busiest group charged, layout re-pick) on the EXP06 headline chassis.
Usage: python3 -B tools/exp36_headline_hook.py  (not under nice; see tools/g5_hook_watch.py) -> results/EXP36/hook.json"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import g5_hook_watch as W  # noqa: E402

HEADLINE = dict(memory="gddr7", pin_rate_gbps=30, units_per_chip=16, capacity_gb_per_unit=3, flop_per_byte=750,
                serdes_lanes=16, chips=24)
OUT = ROOT / "results" / "EXP36" / "hook.json"
OUT.parent.mkdir(parents=True, exist_ok=True)
d = W.E.validate(HEADLINE)
h = W.hook(d)
h.update(design=d, headline_per_purchase_usd=1.01,
         corrected_headline=round(1.01 * h["anchor_scale"] * h["best_factor"], 3) if h["best_factor"] else None)
lay = json.loads((W.F.CACHE / h["hook_hash"] / "serving_slowest.json").read_text())
h["evaluator_layout"], h["evaluator_layout_factor"] = lay.get("layout"), lay.get("factor")
OUT.write_text(json.dumps(h, indent=1, default=float))
print(json.dumps({k: v for k, v in h.items() if k != "design"}, indent=1, default=float))

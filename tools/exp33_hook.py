#!/usr/bin/env python3
"""EXP33: G4 fidelity hook on the v5.3 seed designs (first use outside EXP31): serving_slowest at the evaluator's layout,
then the EXP31 layout re-pick. Output results/EXP33/hook.json. Usage: nice python3 -B tools/exp33_hook.py"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))
import exp31_layouts as XL          # imports fidelity_run, which pins v5.1 for EXP31's cache
from search import device as dv
from search import evaluator as E
E.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
from search import fidelity as F
from exp30_split_grid import design
from fidelity_run import write
dv.RULESET = "v5.3"
E.SERVING_TERM = False          # EXP33 ran on v5.3, before the v5.4 serving term
dv._floorplan_cached.cache_clear()
OUT = ROOT / "results" / "EXP33" / "hook.json"
a29 = json.loads((ROOT / "results/EXP29/analysis.json").read_text())
SEEDS = {"custom_1x2_40x16": design(("1x2", 16, 40, 16, 300.0)),
         "custom_2x2_40x16": design(("2x2", 16, 40, 16, 300.0)),
         "custom_1die_32x20": design(("1x1", 16, 32, 20, 300.0)),
         "gddr7_leader": a29["gddr7_leader"]["design"]}
out = json.loads(OUT.read_text()) if OUT.exists() else {}
for name, d in SEEDS.items():
    if name in out and out[name].get("best_factor") is not None:
        continue
    r = F.run_check("serving_slowest", d)
    XL.seeds = lambda: SEEDS                      # run_design looks the design up by name only for printing
    lay = XL.run_design(name, d)
    out[name] = dict(score=E.score(E.validate(d))["combined_score"], prereg_factor=r["factor"],
                     layout=r["layout"], adjustments=r["adjustments"], best_layout=lay["best_layout"],
                     best_factor=lay["best_factor"], corrected_best_layout=lay["corrected_best_layout"],
                     rows=lay["rows"])
    write(OUT, out)
    print(name, out[name]["score"], round(r["factor"], 3), lay["best_layout"], round(lay["best_factor"], 3),
          lay["corrected_best_layout"], flush=True)
g = out["gddr7_leader"]["corrected_best_layout"]
out["ratios_to_gddr7_best_layout"] = {k: round(v["corrected_best_layout"] / g, 4) for k, v in out.items()
                                      if isinstance(v, dict) and "corrected_best_layout" in v}
write(OUT, out)
print(json.dumps(out["ratios_to_gddr7_best_layout"], indent=1))

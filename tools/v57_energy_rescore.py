"""Evaluator v5.7 energy basis (EXP43 adversarial review finding 3): re-score the EXP43 route bests and robust variants,
the five v5.6 search seeds and the G5 leaders with the chassis charged energy and facility on its provisioned power
(as the B300 is on its 14 kW rating), beside the v5.6 basis (mid-input draw). Output results/EXP43/v57_energy_rescore.json
[model]. Run: python3 -B tools/v57_energy_rescore.py"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
from search import evaluator as E  # noqa: E402

A = json.loads((ROOT / "results" / "EXP43" / "analysis.json").read_text())
designs = {f"route_{k}": v["design"] for k, v in A["routes"].items()}
designs |= {f"robust_{k}": v["design"] for k, v in A.get("routes_robust", {}).items()}
for p in sorted((ROOT / "search" / "seeds" / "v56").glob("*.py")):
    spec = importlib.util.spec_from_file_location(p.stem, p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    designs[f"seed_{p.stem}"] = m.design()
out = {}
for k, d in designs.items():
    row = {}
    for on in (False, True):
        E.ENERGY_ON_PROVISIONED = on
        E.JOINT_PERIMETER = False  # energy-only comparison; perimeter rule in tools/v57_refine.py
        r = E.score(json.loads(json.dumps(d)))
        row["v57" if on else "v56"] = r["combined_score"]
        row.update(power_kw=r.get("power_kw"), power_kw_provisioned=r.get("power_kw_provisioned"),
                   price_usd=r.get("price_usd"), r1_v57=r.get("ratio_deepseek_v3_35") if on else row.get("r1_v57"))
    row["change"] = round(row["v57"] / row["v56"] - 1, 4) if row["v56"] else None
    out[k] = row
    print(k, row, flush=True)
E.ENERGY_ON_PROVISIONED = True
(ROOT / "results" / "EXP43" / "v57_energy_rescore.json").write_text(json.dumps(out, indent=1))

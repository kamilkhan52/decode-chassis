"""EXP40 (a): re-score the EXP37 fixed G5 leaders (switched and direct fabrics) on evaluator v5.4 and v5.5
(the switch-tray rule). Output: results/EXP40/v55_rescore.json"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import evaluator as E  # noqa: E402

HOOK = {"gddr7": 0.5818, "custom_dram": 0.4831}   # EXP35/EXP37 AISim-corrected switched scores


def main():
    a = json.loads((ROOT / "results" / "EXP37" / "analysis.json").read_text())
    out = {}
    for fam in ("gddr7", "custom_dram"):
        for fab in ("switch", "torus2d", "mesh2d", "fullmesh_groups"):
            d = copy.deepcopy(a[fam][fab]["design"])
            if fab != "switch":
                d["fabric"] = fab
            row = {}
            for v, on in (("v5.4", False), ("v5.5", True)):
                E.SWITCH_TRAY_RULE = on
                E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
                s = E.score(E.validate(d))
                b, _ = E.build_design(E.validate(d))
                h = E.score(E.validate(d), E.HELDOUT)
                row[v] = {"combined_score": s["combined_score"], "heldout": h["combined_score"],
                          "fabric_usd": round(b["parts"]["fabric"]), "mechanical_usd": round(b["parts"]["mechanical"]),
                          "four_year_usd": round(b.get("four_year_usd", 0) or 0)}
            row["ratio_v55_v54"] = round(row["v5.5"]["combined_score"] / row["v5.4"]["combined_score"], 4)
            row["heldout_ratio_v55_v54"] = (round(row["v5.5"]["heldout"] / row["v5.4"]["heldout"], 4)
                                            if row["v5.4"]["heldout"] else None)
            if fab == "switch":
                row["hook_v54"] = HOOK[fam]
                row["hook_v55_scaled"] = round(HOOK[fam] * row["ratio_v55_v54"], 4)
            out[f"{fam}/{fab}"] = row
    E.SWITCH_TRAY_RULE = True
    E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
    for fam in ("gddr7", "custom_dram"):   # K1 retention of each direct fabric against the switch, per version
        for fab in ("torus2d", "mesh2d", "fullmesh_groups"):
            r, sw = out[f"{fam}/{fab}"], out[f"{fam}/switch"]
            r["retention"] = {v: {"search": round(r[v]["combined_score"] / sw[v]["combined_score"], 4),
                                  "heldout": round(r[v]["heldout"] / sw[v]["heldout"], 4) if sw[v]["heldout"] else None} for v in ("v5.4", "v5.5")}
    (ROOT / "results" / "EXP40" / "v55_rescore.json").write_text(json.dumps(out, indent=1))
    for k, r in out.items():
        print(k, r["v5.4"]["combined_score"], "->", r["v5.5"]["combined_score"], r["ratio_v55_v54"],
              r["v5.4"]["fabric_usd"], "->", r["v5.5"]["fabric_usd"], r.get("hook_v55_scaled", ""), r.get("retention", ""))


if __name__ == "__main__":
    main()

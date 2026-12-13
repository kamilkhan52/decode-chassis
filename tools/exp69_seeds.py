"""EXP69: write the stage-1 seeds from the stage-0 grids (results/EXP69/grid_*.jsonl) into search/seeds/exp69/ and record
them in results/EXP69/seeds.json. Islands as preregistered: best known HBM3E, HBM4 and GDDR7-via-chiplets designs; the best
extension-grid design if it beats its family's known best; the custom 1x2 leader (search/seeds/g5); the best dense-die custom
design (DDR5-class datapath, 51.2 GB/s per die) of the custom grid.
Run: python3 -B tools/exp69_seeds.py
"""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT, SEEDS = ROOT / "results" / "EXP69", ROOT / "search" / "seeds" / "exp69"
TEMPLATE = '"""Seed for the EXP69 search (v5.8 speculation objective): {what}; v5.8 score {score}."""\n\n\n' \
           "# EVOLVE-BLOCK-START\ndef design():\n    return {design!r}\n# EVOLVE-BLOCK-END\n"


def rows(name):
    p = OUT / f"grid_{name}.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def main():
    from search import evaluator as E
    E.enable_spec()
    known, ext, custom = rows("known"), rows("ext"), rows("custom")
    picks = []
    best = {}
    for fam in ("hbm3e", "hbm4", "gddr7_fanout"):
        best[fam] = max((r for r in known if r["design"]["memory"] == fam), key=lambda r: r["combined_score"])
    for fam, tag, what in (("hbm3e", "a_hbm3e", "best known HBM3E design"), ("hbm4", "b_hbm4", "best known HBM4 design"),
                           ("gddr7_fanout", "c_gddr7_chiplets", "best known GDDR7-via-chiplets design")):
        picks.append((tag, what, best[fam]["design"]))
    for fam in ("hbm3e", "hbm4"):
        xs = [r for r in ext if r["design"]["memory"] == fam and r.get("combined_score", 0) > best[fam]["combined_score"]]
        if xs:
            x = max(xs, key=lambda r: r["combined_score"])
            picks.append((f"d_{fam}_ext", f"best extension-grid {fam.upper()} design (beats the known best)", x["design"]))
    spec = importlib.util.spec_from_file_location("s", ROOT / "search/seeds/g5/b_custom_1x2_40x16.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    picks.append(("e_custom_1x2", "custom memory, 1x2 split logic, 40 dies x 16 chips (EXP33 leader)", m.design()))
    dense = [r for r in custom if r.get("v58", {}).get("combined_score", 0) > 0
             and r["design"]["device"]["bandwidth_per_die_gbs"] <= 51.2]
    if dense:
        x = max(dense, key=lambda r: r["v58"]["combined_score"])
        picks.append(("f_custom_dense", "custom memory with a dense DDR5-class die (51.2 GB/s per die)", x["design"]))
    SEEDS.mkdir(parents=True, exist_ok=True)
    rec = []
    for tag, what, d in picks:
        s = E.score(E.validate(json.loads(json.dumps(d))))
        (SEEDS / f"{tag}.py").write_text(TEMPLATE.format(what=what, score=s["combined_score"], design=d))
        chk = E.evaluate(str(SEEDS / f"{tag}.py"))
        assert chk["combined_score"] == s["combined_score"], (tag, chk)
        rec.append(dict(seed=tag, what=what, design=d, score=s["combined_score"],
                        gb_per_tbs=round(s["capacity_tb"] * 1e3 / s["bandwidth_tbs"], 1), price_usd=s["price_usd"],
                        ratios={k[6:]: v for k, v in s.items() if k.startswith("ratio_")}))
        print(tag, s["combined_score"], rec[-1]["gb_per_tbs"], "GB/TBs", d)
    (OUT / "seeds.json").write_text(json.dumps(rec, indent=1))


if __name__ == "__main__":
    main()

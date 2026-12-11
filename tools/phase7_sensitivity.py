"""Phase 7 synthesis: sensitivity of the four best designs (EXP44 seeds, evaluator v5.7, steady model) to
(a) the workload: model, context length and per-user speed (every search and held-out case, per-case ratio ÷ B300);
(b) memory price: every memory $/GB × 0.5, 0.75, 1.5, 2 (price_shock; the B300's price is held);
(c) all cost inputs at their low or high scenario (price_scen); (d) memory sold without the chip maker's margin.
Tokens per four-year $ ÷ HGX B300 [model, search/evaluator.py v5.7]. Grid, not a search (AGENTS: sensitivity sweeps may be grids).
Output: results/PHASE7/sensitivity.json (rewritten after each design, so a rerun skips finished designs).
Run: nice python3 -B tools/phase7_sensitivity.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import evaluator as E  # noqa: E402

OUT = ROOT / "results/PHASE7/sensitivity.json"
CASES = E.SEARCH + E.HELDOUT


def tag(c):
    return f"{c[0]}_{c[2]}" + (f"_{c[3] // 1024}k" if len(c) > 3 else "")


def run(d):
    r = {}
    s = E.score(d, cases=CASES)
    r["per_workload"] = {tag(c): s.get(f"ratio_{tag(c)}", s.get(f"ratio_{c[0]}_{c[2]}")) for c in CASES}
    r["per_workload_raw"] = {k: v for k, v in s.items() if k.startswith("ratio_")}
    r["search_score"] = E.score(d)["combined_score"]
    r["memory_price"] = {str(x): E.score(d, price_shock=x)["combined_score"] for x in (0.5, 0.75, 1.5, 2.0)}
    r["price_scen"] = {p: E.score(d, price_scen=p)["combined_score"] for p in ("low", "high")}
    old = E.MEMORY_MARGIN
    try:
        E.MEMORY_MARGIN = False
        r["no_memory_margin"] = E.score(d)["combined_score"]
    finally:
        E.MEMORY_MARGIN = old
    return r


def main():
    designs = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    out = json.loads(OUT.read_text()) if OUT.exists() else {}
    for fam, x in designs.items():
        if fam in out:
            continue
        out[fam] = dict(name=x["name"], design=x["design"], **run(E.validate(x["design"])))
        OUT.write_text(json.dumps(out, indent=1))
        print(fam, out[fam]["search_score"], out[fam]["memory_price"], out[fam]["price_scen"],
              out[fam]["no_memory_margin"], flush=True)


if __name__ == "__main__":
    main()

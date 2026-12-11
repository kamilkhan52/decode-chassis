#!/usr/bin/env python3
"""EXP35 analysis: the preregistered tests on the final population (or the newest checkpoint with --checkpoint).

1. Search value per family: best v5.4 >= 1.05x the seed's v5.4, held-out retention >= 0.9.
2. Family ruling from the hook only: a family leads if its best hook-corrected score >= 1.10x every other family's best.
3. Parity: any hook-corrected >= 1.0.
4. Diversity: >= 2 memory families among the ten best distinct designs by v5.4.
Usage: python3 -B tools/exp35_analyze.py [RUN_DIR] [--checkpoint]  -> RUN_DIR/analysis.json
"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import g5_hook_watch as W  # noqa: E402  (sets ruleset v5.3; the evaluator's serving term stays on = v5.4)
from search import evaluator as E  # noqa: E402
E.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)

SEEDS = {"gddr7": "a_gddr7_leader.py", "custom_dram:1x2": "b_custom_1x2_40x16.py",
         "custom_dram:1x1": "c_custom_1die_32x20.py", "gddr7+lpddr5x": "d_gddr7_lpddr5x.py"}


def island_family(d: dict) -> str:
    f = W.family(d)
    return f"{f}:{d.get('logic_split', '1x1')}" if d["memory"] == "custom_dram" else f


def main():
    run = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else
                       ROOT / "results" / "EXP35").resolve()
    if "--checkpoint" in sys.argv:
        cks = sorted((run / "openevolve" / "checkpoints").glob("checkpoint_*"), key=lambda p: int(p.name.split("_")[1]))
        pdir, tag = cks[-1] / "programs", cks[-1].name
    else:
        pdir, tag = run / "final_population" / "programs", "final_population"
    E.SERVING_TERM = True
    seeds = {}
    for fam, f in SEEDS.items():
        d = E.validate(E.load_design(str(ROOT / "search" / "seeds" / "g5" / f)))
        seeds[fam] = dict(v54=E.score(d)["combined_score"], heldout=E.score(d, cases=E.HELDOUT)["combined_score"])
    progs = W.load_programs(pdir)
    designs, seen = [], set()
    for p in sorted(progs, key=lambda p: -p["metrics"]["combined_score"]):
        d = W.design_of(p["code"])
        if d is None:
            continue
        k = W.F.canonical(d)
        if k in seen:
            continue
        seen.add(k)
        designs.append(dict(id=p["id"], iteration=p.get("iteration_found"), v54=p["metrics"]["combined_score"],
                            family=W.family(d), island_family=island_family(d), design=d))
    best = {}
    for x in designs:
        best.setdefault(x["island_family"], x)
    test1 = {}
    for fam, s in seeds.items():
        b = best.get(fam)
        if not b:
            test1[fam] = dict(found=False)
            continue
        ho = E.score(b["design"], cases=E.HELDOUT)["combined_score"]
        gain = b["v54"] / s["v54"]
        ret = (ho / s["heldout"]) / gain if gain > 0 and s["heldout"] > 0 else None
        test1[fam] = dict(seed_v54=s["v54"], best_v54=b["v54"], gain=round(gain, 4), best_heldout=ho,
                          seed_heldout=s["heldout"], retention=ret and round(ret, 4),
                          passes=gain >= 1.05 and (ret or 0) >= 0.9, design=b["design"], iteration=b["iteration"])
    hook_rows = []
    hp = run / "hook" / "hook.jsonl"
    if hp.exists():
        hook_rows = [json.loads(x) for x in hp.read_text().splitlines() if x.strip()]
    hbest = {}
    for r in hook_rows:
        if r.get("corrected") and r["corrected"] > hbest.get(r["family"], {}).get("corrected", 0):
            hbest[r["family"]] = r
    ruling = None
    if hbest:
        top = max(hbest.values(), key=lambda r: r["corrected"])
        others = [r["corrected"] for f, r in hbest.items() if f != top["family"]]
        lead = all(top["corrected"] >= 1.10 * o for o in others) if others else None
        ruling = dict(top_family=top["family"], top_corrected=top["corrected"],
                      others={f: r["corrected"] for f, r in hbest.items() if f != top["family"]},
                      leads=lead, parity=[r for r in hook_rows if (r.get("corrected") or 0) >= 1.0] != [])
    top10 = designs[:10]
    res = dict(source=tag, n_programs=len(progs), n_distinct_feasible=len(designs), seeds=seeds, test1=test1,
               hook_best={f: {k: r[k] for k in ("checkpoint", "v54", "v53", "best_layout", "best_factor", "corrected",
                                                 "design")} for f, r in hbest.items()},
               test2_3=ruling, test4=dict(families_top10=sorted({x["family"] for x in top10}),
                                          passes=len({x["family"] for x in top10}) >= 2),
               top10=[{k: x[k] for k in ("v54", "island_family", "iteration", "design")} for x in top10])
    (run / ("analysis.json" if tag == "final_population" else "analysis_checkpoint.json")).write_text(
        json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("source", "n_programs", "n_distinct_feasible", "test2_3", "test4")},
                     indent=1, default=float))
    for f, t in test1.items():
        print(f, {k: v for k, v in t.items() if k != "design"})


if __name__ == "__main__":
    main()

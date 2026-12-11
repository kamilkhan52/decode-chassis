#!/usr/bin/env python3
"""EXP44 analysis (experiments/EXP44_search_v56_memory_per_chip.md, amendments 1-3): preregistered tests on the final
population (or the newest checkpoint with --checkpoint), evaluator v5.7.

1. Search value per island family: best v5.7 >= 1.05x the seed's, held-out retention >= 0.9.
2. Family ruling from the hook only (corrected; R1-only `corrected_r1` reported beside it): a family leads if its best
   >= 1.10x every other family's best.
3. Parity: any hook-corrected >= 1.0 -> held-out and price re-scoring, adversarial review, novelty check.
4. Exploit screen: top-10 designs using a direct fabric with more than 32 lanes per chip are flagged (cable-pair rule for
   direct fabrics not yet in the evaluator, EXP43 review finding 6) and not ranked.
Usage: python3 -B tools/exp44_analyze.py [RUN_DIR] [--checkpoint]  -> RUN_DIR/analysis.json
"""
from __future__ import annotations

import json
import os
import pathlib
import sys

os.environ["HOOK_EVALUATOR"] = "v5.7"
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import g5_hook_watch as W  # noqa: E402  (v5.7 mode: switch-tray rule, energy basis and joint perimeter on)
from search import evaluator as E  # noqa: E402

SEEDS = {"hbm3e": "a_hbm3e.py", "hbm4": "b_hbm4.py", "gddr7_fanout:<=32": "c_gddr7_chiplets_32.py",
         "gddr7_fanout:>32": "d_gddr7_chiplets_64.py", "gddr7": "e_gddr7_leader.py"}


def island_family(d: dict) -> str:
    f = W.family(d)
    if d["memory"] == "gddr7_fanout":
        return f"{f}:{'<=32' if d['units_per_chip'] <= 32 else '>32'}"
    return f


def flagged(d: dict) -> bool:
    return d.get("fabric", "switch") != "switch" and d.get("serdes_lanes", 0) > 32


def main():
    run = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else
                       ROOT / "results" / "EXP44").resolve()
    if "--checkpoint" in sys.argv:
        cks = sorted((run / "openevolve" / "checkpoints").glob("checkpoint_*"), key=lambda p: int(p.name.split("_")[1]))
        pdir, tag = cks[-1] / "programs", cks[-1].name
    else:
        pdir, tag = run / "final_population" / "programs", "final_population"
    E.SERVING_TERM = True
    assert E.ENERGY_ON_PROVISIONED and E.JOINT_PERIMETER and E.SWITCH_TRAY_RULE
    seeds = {}
    for fam, f in SEEDS.items():
        d = E.validate(E.load_design(str(ROOT / "search" / "seeds" / "v57" / f)))
        seeds[fam] = dict(v57=E.score(d)["combined_score"], heldout=E.score(d, cases=E.HELDOUT)["combined_score"])
    progs = W.load_programs(pdir)
    designs, seen = [], set()
    for p in sorted(progs, key=lambda p: -p["metrics"]["combined_score"]):
        d = W.design_of(p["code"])
        if d is None or p["metrics"]["combined_score"] <= 0:
            continue
        k = W.F.canonical(d)
        if k in seen:
            continue
        seen.add(k)
        designs.append(dict(id=p["id"], iteration=p.get("iteration_found"), v57=p["metrics"]["combined_score"],
                            family=W.family(d), island_family=island_family(d), flagged=flagged(d), design=d))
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
        gain = b["v57"] / s["v57"]
        ret = (ho / s["heldout"]) / gain if gain > 0 and s["heldout"] > 0 else None
        test1[fam] = dict(seed_v57=s["v57"], best_v57=b["v57"], gain=round(gain, 4), best_heldout=ho,
                          seed_heldout=s["heldout"], retention=ret and round(ret, 4), flagged=b["flagged"],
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
        ruling = dict(top_family=top["family"], top_corrected=top["corrected"], top_corrected_r1=top.get("corrected_r1"),
                      others={f: (r["corrected"], r.get("corrected_r1")) for f, r in hbest.items() if f != top["family"]},
                      leads=all(top["corrected"] >= 1.10 * o for o in others) if others else None,
                      parity=[r for r in hook_rows if (r.get("corrected") or 0) >= 1.0] != [])
    top10 = designs[:10]
    res = dict(source=tag, n_programs=len(progs), n_distinct_feasible=len(designs), seeds=seeds, test1=test1,
               hook_best={f: {k: r.get(k) for k in ("checkpoint", "v53", "best_layout", "best_factor", "corrected",
                                                     "corrected_r1", "design")} for f, r in hbest.items()},
               test2_3=ruling, test4=dict(flagged_top10=[x["design"] for x in top10 if x["flagged"]]),
               top10=[{k: x[k] for k in ("v57", "island_family", "iteration", "flagged", "design")} for x in top10])
    (run / ("analysis.json" if tag == "final_population" else "analysis_checkpoint.json")).write_text(
        json.dumps(res, indent=1, default=float))
    print(json.dumps({k: res[k] for k in ("source", "n_programs", "n_distinct_feasible", "test2_3")}, indent=1,
                     default=float))
    for f, t in test1.items():
        print(f, {k: v for k, v in t.items() if k != "design"})


if __name__ == "__main__":
    main()

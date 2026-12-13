#!/usr/bin/env python3
"""EXP69 stage 1 analysis (experiments/EXP69_speculation_aware_search.md): the preregistered tests on the final population
(or the newest checkpoint with --checkpoint), re-scored here under the v5.8 objective.

1. Search value per family: best >= 1.03x the stage-0 grid best, held-out retention >= 0.9 against that grid best.
2. Parity: designs >= 1.0.
3. Matched memory in the custom family: best custom design has more GB per TB/s than the 1x2 seed (18.8) and beats the
   custom baseline by >= 5 %.
4. Exploit screen: the top-10 designs with the features a reviewer should check (second memory, custom die at a bound, lanes).
Usage: python3 -B tools/exp69_analyze_run.py [RUN_DIR] [--checkpoint]  -> results/EXP69/analysis.json
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402
import exp69_heldout as H  # noqa: E402

OUT = ROOT / "results" / "EXP69"


def canon(d):
    return json.dumps(d, sort_keys=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    run = pathlib.Path(args[0]).resolve() if args else OUT / "run"
    if "--checkpoint" in sys.argv:
        cks = sorted((run / "openevolve" / "checkpoints").glob("checkpoint_*"), key=lambda p: int(p.name.split("_")[1]))
        pdir, tag = cks[-1] / "programs", cks[-1].name
    else:
        pdir, tag = run / "final_population" / "programs", "final_population"
    E.enable_spec()
    table = json.loads((OUT / "stage0.json").read_text())["table"]
    designs, seen, bad = [], set(), 0
    for f in sorted(pdir.glob("*.json")):
        p = json.loads(f.read_text())
        tmp = OUT / "_prog.py"
        tmp.write_text(p["code"])
        try:
            d = E.validate(E.load_design(str(tmp)))
        except Exception:  # noqa: BLE001
            bad += 1
            continue
        k = canon(d)
        if k in seen:
            continue
        seen.add(k)
        s = E.score(d)
        if s["combined_score"] <= 0:
            continue
        if abs(s["combined_score"] - p["metrics"].get("combined_score", 0)) > 1e-3:
            raise SystemExit(f"score mismatch for {f.name}: run {p['metrics'].get('combined_score')} now {s['combined_score']}")
        designs.append(dict(id=p["id"], iteration=p.get("iteration_found"), score=s["combined_score"], family=d["memory"],
                            gb_per_tbs=round(s["capacity_tb"] * 1e3 / s["bandwidth_tbs"], 1), price_usd=s["price_usd"],
                            ratios={x[6:]: v for x, v in s.items() if x.startswith("ratio_")},
                            feasible_unfavourable=s["feasible_unfavourable"], design=d))
    (OUT / "_prog.py").unlink(missing_ok=True)
    designs.sort(key=lambda x: -x["score"])
    calls = [json.loads(l) for l in (run / "llm_calls.jsonl").read_text().splitlines() if l.strip()]
    out = dict(source=tag, n_programs=len(list(pdir.glob("*.json"))), n_distinct_feasible=len(designs), unparsable=bad,
               proposer_calls=len(calls), proposer_ok=sum(1 for c in calls if c.get("ok")),
               descriptive_only=sum(1 for c in calls if c.get("ok")) < 60, families={})
    sm = run / "summary.json"
    if sm.exists():
        out["stop_reason"] = json.loads(sm.read_text()).get("stop_reason")
    for fam, base in table.items():
        fd = [x for x in designs if x["family"] == fam]
        row = dict(grid_best=base["v58_best"], n=len(fd))
        if fd:
            b = fd[0]
            hb, h0 = H.heldout(b["design"]), H.heldout(base["v58_best_design"])
            gain = b["score"] / base["v58_best"]
            ret = H.retention(hb, h0)
            row.update(search_best=b["score"], gain=round(gain, 4), heldout_mean=hb["heldout_mean"],
                       grid_best_heldout_mean=h0["heldout_mean"], retention=round(ret, 4),
                       passes_test1=gain >= 1.03 and ret >= 0.9, best=b, heldout_sets=hb["sets"])
        out["families"][fam] = row
    out["test2_parity"] = [x for x in designs if x["score"] >= 1.0]
    c = out["families"].get("custom_dram", {})
    if c.get("best"):
        out["test3_custom_matched_memory"] = dict(
            best_gb_per_tbs=c["best"]["gb_per_tbs"], seed_gb_per_tbs=18.8, gain=c["gain"],
            passes=c["best"]["gb_per_tbs"] > 18.8 and c["gain"] >= 1.05)

    def flags(d):
        fl = []
        if d.get("second_memory"):
            fl.append("second memory")
        if d["memory"] == "custom_dram":
            fl.append("custom die")
        if d.get("fabric", "switch") != "switch" and d["serdes_lanes"] > 32:
            fl.append("direct fabric with more than 32 lanes")
        if d.get("capacity_gb_per_unit") == 24 and d["memory"] == "hbm4":
            fl.append("HBM4 at 24 GB stacks")
        return fl
    out["test4_top10"] = [dict(score=x["score"], family=x["family"], flags=flags(x["design"]), design=x["design"],
                               iteration=x["iteration"]) for x in designs[:10]]
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("source", "n_programs", "n_distinct_feasible", "proposer_ok", "stop_reason")
                      if k in out}))
    for fam, r in out["families"].items():
        print(fam, {k: r.get(k) for k in ("grid_best", "search_best", "gain", "retention", "passes_test1", "n")},
              r.get("best", {}).get("design"))
    print("parity:", [(x["score"], x["design"]) for x in out["test2_parity"]])
    print("test3:", out.get("test3_custom_matched_memory"))


if __name__ == "__main__":
    main()

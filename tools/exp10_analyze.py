"""Analyze a completed OpenEvolve checkpoint and evaluate the preregistered comparisons.

* every program of the last checkpoint -> distinct designs, memory family of each;
* the top five distinct designs, the best design of each memory family and every seed are re-scored with
  `search.evaluator.heldout()` (held-out workloads, price-only low/high vectors, +50 % DRAM shock, launch-day attention,
  all-favourable / all-unfavourable inputs);
* the preregistered tests: value (best >= 1.10 x best seed and retention >= 0.9, where retention = (held-out GM of best /
  of best seed) / (search score of best / of best seed)), S3 candidates (score >= 1.0 and held-out >= 0.9), diversity
  (>= 2 memory families among the top ten distinct designs);
* edge-of-envelope flags (exploit hunt) and proposal failures from llm_calls.jsonl.

Usage: nice python3 -B tools/exp10_analyze.py results/EXP10 [SEED.py ...]   -> <run>/analysis.json and a printed table.
Use --rescore under a changed evaluator to re-rank every distinct design and record rejected programs.
Seeds default to search/seeds/*.py (EXP10's islands). Runs serially (one process): it shares the Mac's 4-worker cap.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys
import tempfile
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import evaluator as E  # noqa: E402
from exp05_analyze import cost_lines, edge_flags, ratios  # noqa: E402


def key(d: dict) -> str:
    return json.dumps(d, sort_keys=True)


def family(d: dict) -> str:
    f = d["memory"] + (f":{d['device']['package']}" if d["memory"] == "custom_dram" else "")
    if d.get("second_memory"):
        f += f"+{d['second_memory']['memory']}({d.get('placement', 'kv')})"
    return f


def design_from_code(code: str) -> dict:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(code)
    try:
        return E.validate(E.load_design(f.name))
    finally:
        os.unlink(f.name)


def edges(d: dict) -> list[str]:
    out = edge_flags(d)
    s2 = d.get("second_memory")
    if s2:
        spec = E.MEM[s2["memory"]]
        hi = E.envelope()[spec["rate"]]["high"] * spec.get("rate_scale", 1)
        if s2["pin_rate_gbps"] >= hi * 0.98:
            out.append(f"second_memory.pin_rate_gbps={s2['pin_rate_gbps']} at envelope high {hi}")
    return out


def proposal_stats(run: pathlib.Path) -> dict:
    f = run / "llm_calls.jsonl"
    if not f.exists():
        return {}
    n, bad, kinds, out_tok = 0, 0, Counter(), 0
    for line in f.read_text().splitlines():
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        n += 1
        err = r.get("error") or (not r.get("ok", True) and (r.get("reason") or "not ok"))
        if err:
            bad += 1
            kinds[str(err)[:60]] += 1
        out_tok += int(r.get("output_tokens") or r.get("usage", {}).get("output_tokens", 0) or 0)
    return dict(calls=n, successful=n - bad, failed=bad, failure_kinds=dict(kinds.most_common(5)), output_tokens=out_tok,
                usage_limit=(run / "USAGE_LIMIT").exists())


def rescore(name: str, kind: str, d: dict, extra: dict | None = None) -> dict:
    s = E.score(d)
    h = E.heldout(d)
    r = dict(kind=kind, name=name, family=family(d), design=d, search=s["combined_score"], search_ratios=ratios(s),
             heldout_workloads=h["heldout_workloads"]["combined_score"], heldout_ratios=ratios(h["heldout_workloads"]),
             prices_low=h["prices_low"]["combined_score"], prices_high=h["prices_high"]["combined_score"],
             dram_shock=h["dram_shock_1p5"]["combined_score"],
             launch_day={k[len("launch_day_attention_"):]: v["combined_score"] for k, v in h.items()
                         if k.startswith("launch_day_attention_")},
             all_favourable=h["all_favourable"]["combined_score"], all_unfavourable=h["all_unfavourable"]["combined_score"],
             power_kw=s.get("power_kw"), power_kw_provisioned=s.get("power_kw_provisioned"),
             capacity_tb=s.get("capacity_tb"), bandwidth_tbs=s.get("bandwidth_tbs"), cost=cost_lines(d), edges=edges(d),
             **(extra or {}))
    if "dram_pre2025" in h:
        r["dram_pre2025"] = h["dram_pre2025"]["combined_score"]
    ld = " ".join(f"{v:.3f}" for v in r["launch_day"].values())
    print(f"{kind:6s} {name[:26]:26s} {r['family'][:30]:30s} search {r['search']:.3f} held-out {r['heldout_workloads']:.3f} "
          f"low {r['prices_low']:.3f} high {r['prices_high']:.3f} shock {r['dram_shock']:.3f} launch {ld}", flush=True)
    return r


def analyze(run: pathlib.Path, seed_files: list[pathlib.Path], rerank: bool = False, output: str = "analysis.json",
            typical_cap: float | None = None):
    checkpoint = run / "final_population"
    if not (checkpoint / "metadata.json").is_file():
        checkpoints = (run / "openevolve" / "checkpoints").glob("checkpoint_*")
        checkpoint = max(checkpoints, key=lambda path: int(path.name.split("_")[1]))
    progs = []
    for f in sorted((checkpoint / "programs").glob("*.json")):
        p = json.loads(f.read_text())
        progs.append(dict(score=p.get("metrics", {}).get("combined_score", 0) or 0, code=p["code"],
                          island=p.get("metadata", {}).get("island"), iteration=p.get("iteration_found"), id=p.get("id")))
    progs.sort(key=lambda p: -p["score"])
    distinct, rejected, seen = [], [], set()
    for p in progs:
        if p["score"] <= 0:
            continue
        saved = dict(id=p["id"], iteration=p["iteration"], as_run_score=p["score"])
        try:
            d = design_from_code(p["code"])
        except (KeyError, TypeError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            rejected.append(dict(saved, error=str(exc)))
            continue
        if key(d) in seen:
            continue
        seen.add(key(d))
        score = p["score"]
        if rerank:
            result = E.score(d)
            score = result["combined_score"]
            if score <= 0:
                rejected.append(dict(saved, family=family(d), design=d, error=result.get("error") or "zero score"))
                continue
        distinct.append(dict(saved, score=score, island=p["island"], design=d, family=family(d)))
    distinct.sort(key=lambda p: -p["score"])
    fam_counts = Counter(x["family"] for x in distinct)
    top10_fams = sorted({x["family"] for x in distinct[:10]})
    best_of_family = {}
    for x in distinct:
        best_of_family.setdefault(x["family"], x)
    print(f"{len(progs)} programs, {len(distinct)} distinct feasible designs, checkpoint {checkpoint.name}")
    print("families (distinct designs):", dict(fam_counts))
    rows = []
    for s in seed_files:
        try:
            rows.append(rescore(s.stem, "seed", E.validate(E.load_design(str(s)))))
        except (KeyError, TypeError, ValueError, RuntimeError, subprocess.TimeoutExpired) as exc:
            rejected.append(dict(seed=str(s), error=str(exc)))
    picked = {key(x["design"]) for x in distinct[:5]}
    for i, x in enumerate(distinct[:5]):
        rows.append(rescore(f"top{i + 1} it{x['iteration']} isl{x['island']}", "top", x["design"],
                            dict(iteration=x["iteration"], island=x["island"], program_id=x["id"])))
    for f, x in best_of_family.items():
        if key(x["design"]) not in picked:
            rows.append(rescore(f"family best it{x['iteration']}", "family", x["design"],
                                dict(iteration=x["iteration"], island=x["island"], program_id=x["id"])))
    seed_best = max((r for r in rows if r["kind"] == "seed" and r["search"] > 0), key=lambda r: r["search"])
    best = max((r for r in rows if r["kind"] == "top"), key=lambda r: r["search"])
    s_ratio = best["search"] / seed_best["search"]
    h_ratio = best["heldout_workloads"] / seed_best["heldout_workloads"] if seed_best["heldout_workloads"] else None
    retention = h_ratio / s_ratio if h_ratio is not None else None
    # EXP14 (session 10): "a second memory pays" = best two-memory design >= 1.05 x the best single-memory design, with
    # held-out retention >= 0.9 relative to it. Best-of-family rows cover both (every family's best is re-scored).
    two = [r for r in rows if r["kind"] != "seed" and r["design"].get("second_memory")]
    one = [r for r in rows if r["kind"] != "seed" and not r["design"].get("second_memory")]
    two_mem = None
    if two and one:
        b2, b1 = max(two, key=lambda r: r["search"]), max(one, key=lambda r: r["search"])
        sr = b2["search"] / b1["search"] if b1["search"] else None
        hr = b2["heldout_workloads"] / b1["heldout_workloads"] if b1["heldout_workloads"] else None
        ret = hr / sr if (sr and hr is not None) else None
        two_mem = dict(best_two=b2["search"], best_two_family=b2["family"], best_one=b1["search"],
                       best_one_family=b1["family"], search_ratio=round(sr, 4) if sr else None,
                       retention=round(ret, 3) if ret is not None else None,
                       pays=bool(sr is not None and sr >= 1.05 and ret is not None and ret >= 0.9))
    cands = [dict(name=r["name"], family=r["family"], search=r["search"], heldout=r["heldout_workloads"])
             for r in rows if r["kind"] != "seed" and r["search"] >= 1.0 and r["heldout_workloads"] >= 0.9]
    verdict = dict(best=best["search"], best_family=best["family"], best_heldout=best["heldout_workloads"],
                   seed_best=seed_best["search"], seed_best_name=seed_best["name"],
                   seed_best_heldout=seed_best["heldout_workloads"], threshold=round(1.10 * seed_best["search"], 4),
                   search_ratio=round(s_ratio, 4), heldout_ratio=round(h_ratio, 4) if h_ratio else None,
                   retention=round(retention, 3) if retention is not None else None,
                   adds_value=bool(best["search"] >= 1.10 * seed_best["search"] and retention is not None and retention >= 0.9),
                   s3_candidates=cands, second_memory=two_mem, top10_families=top10_fams, diversity_ok=len(top10_fams) >= 2,
                   top10_memory_types=sorted({x["design"]["memory"] for x in distinct[:10]}),
                   n_programs=len(progs), n_distinct=len(distinct), family_counts=dict(fam_counts),
                   proposals=proposal_stats(run))
    if typical_cap is not None:
        typical = [p for p in distinct if p["design"].get("device", {}).get("package") == "standard"
                   and p["design"]["device"]["d2d_tbps_per_mm"] <= typical_cap]
        typical_best = None
        if typical:
            p = typical[0]
            typical_best = rescore("best typical-link custom DRAM", "subset", p["design"],
                                   dict(iteration=p["iteration"], island=p["island"], program_id=p["id"]))
            typical_best["feasible_unfavourable"] = E.score(p["design"])["feasible_unfavourable"]
        verdict["typical_standard_link"] = dict(cap_tbps_per_mm=typical_cap, n_distinct=len(typical), best=typical_best)
    (run / output).write_text(json.dumps(dict(verdict=verdict, rows=rows, top10=distinct[:10],
                                             reranked=rerank, rejected=rejected), indent=1, default=str))
    print(json.dumps(verdict, indent=1, default=str))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=pathlib.Path, nargs="?", default=ROOT / "results" / "EXP10")
    parser.add_argument("seeds", type=pathlib.Path, nargs="*")
    parser.add_argument("--rescore", action="store_true")
    parser.add_argument("--output", default=os.environ.get("ANALYSIS_NAME", "analysis.json"))
    parser.add_argument("--typical-cap", type=float, help="Report the best standard-package custom DRAM below this density")
    args = parser.parse_args()
    seeds = args.seeds or sorted((ROOT / "search" / "seeds").glob("*.py"))
    analyze(args.run, seeds, args.rescore, args.output, args.typical_cap)

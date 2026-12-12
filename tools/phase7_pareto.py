"""Phase 7: Pareto frontier on evaluator v5.7. Re-scores every design that was feasible in the EXP43 grids (v5.6; v5.7 is
only stricter: energy on provisioned power and the joint HBM + SerDes perimeter), plus the v5.7 refined bests, and keeps all
workload ratios. A plain re-score of known grids, not a search.

  python3 -B tools/phase7_pareto.py score [workers]   -> results/PHASE7/pareto_v57.jsonl (rerun skips scored designs)
  python3 -B tools/phase7_pareto.py frontier          -> results/PHASE7/pareto_v57.json

Frontiers (each per memory family and overall; a point is on the frontier if no other design is at least as good on both
axes and better on one):
  capacity:  combined score (tokens per four-year $ ÷ HGX B300, four workloads) against chassis memory capacity (TB);
  models:    DeepSeek-R1 ratio against Qwen3-235B ratio (35 tok/s per user), the model dependence found by EXP45;
  price:     combined score against chassis purchase price (lower is better).
All values steady model [model]; real-traffic factors are separate (EXP44 hook, EXP45).
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
OUT = ROOT / "results" / "PHASE7"
ROWS = OUT / "pareto_v57.jsonl"
FAMS = ("hbm3e", "hbm4", "gddr7_fanout", "gddr7")
KEEP = ("combined_score", "price_usd", "power_kw", "power_kw_provisioned", "die_mm2", "bandwidth_tbs", "capacity_tb",
        "feasible_unfavourable", "error")


def key(d):
    return json.dumps(d, sort_keys=True)


def run(d):
    from search import evaluator as E
    E.ENERGY_ON_PROVISIONED, E.JOINT_PERIMETER = True, True
    try:
        r = E.score(E.validate(dict(d)))
    except (Exception, SystemExit) as e:  # noqa: BLE001
        r = dict(combined_score=0.0, error=f"{type(e).__name__}: {e}"[:200])
    return dict(design=d, **{k: r[k] for k in KEEP if k in r}, **{k: v for k, v in r.items() if k.startswith("ratio_")})


def candidates():
    seen = set()
    for f in FAMS:
        for line in (ROOT / f"results/EXP43/grid_{f}.jsonl").read_text().splitlines():
            r = json.loads(line)
            if r.get("combined_score", 0) > 0 and key(r["design"]) not in seen:
                seen.add(key(r["design"]))
                yield r["design"]
    ref = json.loads((ROOT / "results/EXP43/v57_refine.json").read_text())
    for f, v in ref.items():
        for t in [v["best"]] + v.get("top5", []):
            if key(t["design"]) not in seen:
                seen.add(key(t["design"]))
                yield t["design"]


def score(workers):
    OUT.mkdir(parents=True, exist_ok=True)
    done = {key(json.loads(l)["design"]) for l in ROWS.read_text().splitlines()} if ROWS.exists() else set()
    todo = [d for d in candidates() if key(d) not in done]
    print("todo", len(todo), "done", len(done), flush=True)
    with Pool(workers) as pool, ROWS.open("a") as f:
        for i, r in enumerate(pool.imap_unordered(run, todo, chunksize=32)):
            f.write(json.dumps(r) + "\n")
            if i % 1000 == 0:
                f.flush()
                print(i, flush=True)


def front(rows, x, y, x_low_better=False):
    """Non-dominated rows on (x, y), y higher is better; x higher is better unless x_low_better."""
    sx = (lambda r: -r[x]) if x_low_better else (lambda r: r[x])
    pts = sorted(rows, key=lambda r: (-sx(r), -r[y]))
    out, best = [], -1e9
    for r in pts:
        if r[y] > best:
            out.append(r)
            best = r[y]
    return out


def slim(r, x, y):
    d = r["design"]
    return dict(x=r[x], y=r[y], score=r["combined_score"], r1=r.get("ratio_deepseek_v3_35"), qwen3=r.get("ratio_qwen3_235b_35"),
                llama=r.get("ratio_llama31_70b_35"), v32=r.get("ratio_deepseek_v32_35_128k"), price_usd=r.get("price_usd"),
                capacity_tb=r.get("capacity_tb"), bandwidth_tbs=r.get("bandwidth_tbs"), power_kw_provisioned=r.get("power_kw_provisioned"),
                robust=r.get("feasible_unfavourable"),
                design=f"{d['chips']} chips x {d['units_per_chip']} {d['memory']} x {d['capacity_gb_per_unit']} GB, "
                       f"{d['flop_per_byte']:.0f} FLOP/B, {d['serdes_lanes']} lanes, {d.get('fabric', 'switch')}, "
                       f"{d.get('logic_dies', 1)} die(s)", raw=d)


def frontier():
    rows = [json.loads(l) for l in ROWS.read_text().splitlines()]
    ok = [r for r in rows if r.get("combined_score", 0) > 0]
    out = dict(n_scored=len(rows), n_feasible=len(ok), by_family={}, overall={})
    specs = {"capacity": ("capacity_tb", "combined_score", False), "models": ("ratio_deepseek_v3_35", "ratio_qwen3_235b_35", False),
             "price": ("price_usd", "combined_score", True)}
    groups = {f: [r for r in ok if r["design"]["memory"] == f] for f in FAMS}
    for name, rs in list(groups.items()) + [("overall", ok)]:
        tgt = out["overall"] if name == "overall" else out["by_family"].setdefault(name, {})
        tgt["n_feasible"] = len(rs)
        if not rs:
            continue
        b = max(rs, key=lambda r: r["combined_score"])
        tgt["best"] = slim(b, "capacity_tb", "combined_score")
        tgt["best_robust"] = slim(max((r for r in rs if r.get("feasible_unfavourable")), key=lambda r: r["combined_score"],
                                      default=b), "capacity_tb", "combined_score")
        for k, (x, y, low) in specs.items():
            rr = [r for r in rs if r.get(x) is not None and r.get(y) is not None]
            tgt[k] = [slim(r, x, y) for r in front(rr, x, y, low)]
    # best design at or above each capacity, overall (what memory capacity costs in score)
    caps = sorted({round(r["capacity_tb"], 2) for r in ok})
    out["best_at_capacity"] = []
    for c in (0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 8.0):
        rr = [r for r in ok if r["capacity_tb"] >= c]
        if rr:
            b = max(rr, key=lambda r: r["combined_score"])
            out["best_at_capacity"].append(dict(min_capacity_tb=c, **slim(b, "capacity_tb", "combined_score")))
    out["capacity_range_tb"] = [caps[0], caps[-1]] if caps else None
    (OUT / "pareto_v57.json").write_text(json.dumps(out, indent=1, default=float))
    for f, v in out["by_family"].items():
        if "best" in v:
            print(f, v["n_feasible"], "best", round(v["best"]["score"], 4), v["best"]["design"], "| capacity front",
                  [(round(p["x"], 2), round(p["y"], 3)) for p in v["capacity"]][:8])
    print("best at capacity", [(p["min_capacity_tb"], round(p["score"], 3), p["design"]) for p in out["best_at_capacity"]])


if __name__ == "__main__":
    if sys.argv[1] == "score":
        score(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    else:
        frontier()

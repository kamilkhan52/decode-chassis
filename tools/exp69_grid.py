"""EXP69 dry run: score known and not-yet-gridded designs under the v5.8 speculation objective (search/evaluator.py,
enable_spec()). Plain grids, not a search: they give the search its seeds and the baseline it must beat.

  part "known": every v5.7-feasible design of results/PHASE7/pareto_v57.jsonl with v5.7 score >= 0.3;
  part "ext":   HBM3E / HBM4 designs the EXP43 grid did not cover: full-mesh groups and 2-D mesh fabrics, every chip count
                2..16, 5 and 7 stacks, 64 lanes, intermediate compute per byte.
Run (not under nice): python3 -B tools/exp69_grid.py known|ext [workers]
Output: results/EXP69/grid_<part>.jsonl (rerun skips scored designs)
"""
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
PART = sys.argv[1]
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
OUT = ROOT / "results" / "EXP69" / f"grid_{PART}.jsonl"
KEEP = ("combined_score", "price_usd", "power_kw", "power_kw_provisioned", "die_mm2", "bandwidth_tbs", "capacity_tb",
        "feasible_unfavourable", "error")


def key(d):
    return json.dumps(d, sort_keys=True)


def init():
    from search import evaluator as E
    E.enable_spec()


def run(d):
    from search import evaluator as E
    try:
        r = E.score(E.validate(dict(d)))
    except (Exception, SystemExit) as e:  # noqa: BLE001
        r = dict(combined_score=0.0, error=f"{type(e).__name__}: {e}"[:160])
    return dict(design=d, **{k: v for k, v in r.items() if k in KEEP or k.startswith("ratio_")})


def population():
    rows = [json.loads(l) for l in (ROOT / "results/PHASE7/pareto_v57.jsonl").read_text().splitlines()]
    if PART == "known":
        return [r["design"] for r in rows if r.get("combined_score", 0) >= 0.3]
    seen = {key(r["design"]) for r in rows}
    pop = []
    for mem, cap, u, chips, fab, lanes, fpb, ld in itertools.product(
            ("hbm3e", "hbm4"), (24, 36), range(1, 9), range(2, 17), ("switch", "torus2d", "mesh2d", "fullmesh_groups"),
            (8, 16, 32, 64), (150.0, 200.0, 250.0, 300.0, 400.0, 500.0), (1, 2)):
        d = dict(memory=mem, pin_rate_gbps=8.0, capacity_gb_per_unit=cap, units_per_chip=u, serdes_lanes=lanes,
                 chips=chips, flop_per_byte=fpb)
        if fab != "switch":
            d["fabric"] = fab
        if ld == 2:
            d["logic_dies"] = 2
        if key(d) not in seen:
            pop.append(d)
    # most informative first (the job may be stopped early): 64 lanes or a full mesh, chip counts near the leaders
    pop.sort(key=lambda d: (not (d["serdes_lanes"] == 64 or d.get("fabric") == "fullmesh_groups"),
                            d["chips"] not in (4, 6, 8, 9, 10, 12, 16)))
    return pop


def main():
    pop = population()
    done = {key(json.loads(l)["design"]) for l in OUT.read_text().splitlines()} if OUT.exists() else set()
    todo = [d for d in pop if key(d) not in done]
    print(PART, "todo", len(todo), "done", len(done), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with Pool(WORKERS, initializer=init) as pool, OUT.open("a") as f:
        for i, r in enumerate(pool.imap_unordered(run, todo, chunksize=16)):
            f.write(json.dumps(r) + "\n")
            if i % 500 == 0:
                f.flush()
                print(i, flush=True)


if __name__ == "__main__":
    main()

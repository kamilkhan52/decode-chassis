"""EXP43 step 2: plain grids (not a search) over each memory route at the evaluator v5.6 reference setting.

Usage: python3 -B tools/exp43_grid.py <route> [workers]   route = hbm3e | hbm4 | gddr7_fanout | gddr7
Appends one JSON line per design to results/EXP43/grid_<route>.jsonl; a rerun skips designs already there.
"""
from __future__ import annotations

import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP43"

FPB = [150, 200, 250, 300, 350, 400, 450, 500, 560]
GRID = {
    "hbm3e": dict(rate=[8.0], units=[1, 2, 3, 4, 6, 8], chips=[4, 6, 8, 10, 12, 16, 20, 24, 32, 48, 64], cap=[24, 36],
                  fpb=FPB, lanes=[8, 12, 16, 24, 32], dies=[1, 2], fabric=["switch", "torus2d"]),
    "hbm4": dict(rate=[8.0], units=[1, 2, 3, 4, 6, 8], chips=[2, 4, 6, 8, 10, 12, 16, 20, 24, 32], cap=[24, 36],
                 fpb=FPB, lanes=[8, 12, 16, 24, 32], dies=[1, 2], fabric=["switch", "torus2d"]),
    "gddr7_fanout": dict(rate=[28.0], units=[16, 20, 24, 28, 32, 36, 40, 48, 56, 64], chips=[6, 8, 10, 12, 14, 16, 20, 24, 32],
                         cap=[2, 3, 4, 6], fpb=FPB[1:7], lanes=[8, 12, 16, 24], dies=[1, 2], fabric=["switch", "torus2d"]),
    "gddr7": dict(rate=[30.0, 28.0], units=[4, 8, 12, 16], chips=[16, 24, 32, 48, 64, 96, 128], cap=[3, 4, 6],
                  fpb=FPB[1:7], lanes=[4, 8, 12, 16], dies=[1], fabric=["switch", "torus2d"]),
}
BW_TBS = (20.0, 110.0)      # chassis memory bandwidth window; outside it nothing came close in EXP05-EXP35


def designs(route: str):
    from search.evaluator import MEM
    g = GRID[route]
    for rate, u, n, cap, fpb, lanes, dies, fab in itertools.product(*(g[k] for k in ("rate", "units", "chips", "cap", "fpb", "lanes", "dies", "fabric"))):
        if route == "gddr7" and (cap == 6) != (rate == 28.0):
            continue
        bw = n * u * MEM[route]["bits"] * rate / 8 / 1e3
        if not BW_TBS[0] <= bw <= BW_TBS[1]:
            continue
        d = dict(memory=route, pin_rate_gbps=rate, capacity_gb_per_unit=cap, units_per_chip=u, serdes_lanes=lanes,
                 chips=n, flop_per_byte=float(fpb))
        if dies == 2:
            d["logic_dies"] = 2
        if fab != "switch":
            d["fabric"] = fab
        yield d


def run(d: dict) -> dict:
    from search import evaluator as E
    E.ENERGY_ON_PROVISIONED = False  # EXP43 ran on v5.6 (v5.7 charges energy on provisioned power)
    E.JOINT_PERIMETER = False
    try:
        r = E.score(E.validate(d))
    except Exception as e:  # noqa: BLE001
        r = dict(combined_score=0.0, error=f"{type(e).__name__}: {e}"[:200])
    keep = ("combined_score", "error", "price_usd", "power_kw", "power_kw_provisioned", "die_mm2", "bandwidth_tbs",
            "capacity_tb", "feasible_unfavourable")
    return dict(design=d, **{k: r[k] for k in keep if k in r}, **{k: v for k, v in r.items() if k.startswith("ratio_")})


def main():
    route, workers = sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 2
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"grid_{route}.jsonl"
    done = {json.dumps(json.loads(l)["design"], sort_keys=True) for l in path.read_text().splitlines()} if path.exists() else set()
    todo = [d for d in designs(route) if json.dumps(d, sort_keys=True) not in done]
    print(route, "todo", len(todo), "done", len(done), flush=True)
    with Pool(workers) as pool, path.open("a") as f:
        for i, r in enumerate(pool.imap_unordered(run, todo, chunksize=16)):
            f.write(json.dumps(r) + "\n")
            if i % 500 == 0:
                f.flush()
                print(i, flush=True)


if __name__ == "__main__":
    main()

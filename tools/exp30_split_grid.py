"""EXP30: regression of evaluator v5.1 against EXP29's v5 archive scores, then the split-logic grid on the survivor's die.
Output: results/EXP30/analysis.json. Usage: nice python3 -B tools/exp30_split_grid.py
"""
from __future__ import annotations

import itertools
import json
import pathlib
import sys
import time
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import evaluator as ev  # noqa: E402
ev.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
ev.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
ev.SERVING_TERM = False  # EXP30 ran before the v5.4 serving term (EXP34)
from exp29_rescore import v5_score, short  # noqa: E402
from s3_sensitivity import nre_adjusted  # noqa: E402

OUT = ROOT / "results" / "EXP30"
GDDR7 = 0.5591


def design(p):
    sp, rate, u, c, fpb = p
    surv = json.loads((ROOT / "results/EXP14/s3_best_survivor.json").read_text())["design"]
    return {**surv, "device": dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25,
                                   bandwidth_per_die_gbs=120.0, link_rate_gts=rate),
            "units_per_chip": u, "chips": c, "flop_per_byte": fpb, "serdes_lanes": 24, "logic_split": sp}


def point(p):
    row = dict(zip(("split", "rate", "units", "chips", "fpb"), p))
    try:
        v = ev.validate(design(p))
    except ValueError as e:
        return dict(row, score=0.0, error=str(e)[:120])
    s = ev.score(v)
    return dict(row, score=s["combined_score"], error=(s.get("error") or "")[:120])


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    a29 = json.loads((ROOT / "results/EXP29/analysis.json").read_text())
    mism = []
    for r in a29["archive_rows"]:
        sc, s, v = v5_score(r["design_v42"])
        if abs(sc - r["v5"]) >= 5e-5:
            mism.append(dict(v5=r["v5"], v51=sc, design=r["design_v42"]))
    print(f"regression: {len(a29['archive_rows']) - len(mism)}/{len(a29['archive_rows'])} archive rows identical",
          flush=True)
    pts = list(itertools.product(("1x1", "1x2", "2x2", "1x4"), (16, 24), range(24, 65, 4),
                                 (12, 14, 16, 18, 20, 24), (200.0, 225.0, 250.0, 300.0, 350.0)))
    with ProcessPoolExecutor(max_workers=3) as pool:
        grid = list(pool.map(point, pts, chunksize=20))
    print(f"grid {len(grid)} points, {time.time() - t0:.0f} s", flush=True)
    feas = sorted((g for g in grid if g["score"] > 0), key=lambda g: -g["score"])
    best_by_split = {}
    for g in feas:
        best_by_split.setdefault(g["split"], g)
    detail = {}
    for sp, g in best_by_split.items():
        v = ev.validate(design((g["split"], g["rate"], g["units"], g["chips"], g["fpb"])))
        s = ev.score(v)
        b, _ = ev.build_design(v)
        h = ev.heldout(v)
        detail[sp] = dict(point=g, score=short(s), heldout_workloads=h["heldout_workloads"]["combined_score"],
                          prices_high=h["prices_high"]["combined_score"], nre=nre_adjusted(v, s),
                          chiplet_area_growth=b.get("chiplet_area_growth"), chiplet_cost_ratio=b.get("chiplet_cost_ratio"),
                          package_mm2=round(b["package_mm2"]), floorplan=b["floorplan"])
    best = feas[0] if feas else None
    bs = best["score"] if best else 0.0
    ruling = ("custom memory with split logic leads G5 (>= 1.10 x GDDR7)" if bs >= 0.615 else
              "seed, not separated from GDDR7" if bs >= GDDR7 else "splits add nothing")
    feas_by_split = {sp: sum(1 for g in feas if g["split"] == sp) for sp in ("1x1", "1x2", "2x2", "1x4")}
    out = dict(evaluator="v5.1 (EXP30)", regression=dict(n=len(a29["archive_rows"]), mismatches=mism),
               grid=dict(n=len(grid), feasible=len(feas), feasible_by_split=feas_by_split, top10=feas[:10]),
               best_by_split=detail, ruling=ruling, all_points=grid, seconds=round(time.time() - t0, 1))
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(dict(regression_mismatches=len(mism), feasible_by_split=feas_by_split,
                          best={k: dict(v["point"], heldout=v["heldout_workloads"],
                                        nre_mid_5000=v["nre"]["NRE mid $330M"]["5,000 boxes"],
                                        growth=v["chiplet_area_growth"]) for k, v in detail.items()},
                          ruling=ruling, seconds=out["seconds"]), indent=1, default=str))


if __name__ == "__main__":
    main()

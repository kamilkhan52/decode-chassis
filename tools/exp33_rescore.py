#!/usr/bin/env python3
"""EXP33: evaluator v5.3 (EXP30 review corrections R1-R7). Regression on the EXP29 archive, the EXP30 grid under v5.3,
the same grid with R2 lifted (named stretch, for comparison with the review's 0.632), and per-split reports with the R3
substrate band, held-out scores, design cost including the split's own design cost (R5) and placement margins (R7).
Output: results/EXP33/analysis.json. Usage: nice python3 -B tools/exp33_rescore.py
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
from search import device as dv  # noqa: E402
from search import evaluator as ev  # noqa: E402
ev.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
ev.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
ev.SERVING_TERM = False  # EXP33 ran on v5.3, before the v5.4 serving term (EXP34)
from exp29_rescore import v5_score, short  # noqa: E402
from exp30_split_grid import design  # noqa: E402
from s3_sensitivity import nre_adjusted, NRE_USD  # noqa: E402

OUT = ROOT / "results" / "EXP33"
GDDR7 = 0.5591
REVIEW = {"R1+R4+R5+R6 (no R2)": 0.632, "R1+R2+R4+R5+R6": 0.613}


def stretch(on: bool):
    dv.PKG_AREA_MAX_V53, dv.PKG_SIDE_MAX_V53 = (10_000, 1e9) if on else (8_100, 105.0)
    dv._floorplan_cached.cache_clear()


def point(args):
    p, lift = args
    stretch(lift)
    row = dict(zip(("split", "rate", "units", "chips", "fpb"), p))
    try:
        v = ev.validate(design(p))
    except ValueError as e:
        return dict(row, score=0.0, error=str(e)[:120])
    s = ev.score(v)
    return dict(row, score=s["combined_score"], error=(s.get("error") or "")[:160])


def report(g, lift):
    stretch(lift)
    p = (g["split"], g["rate"], g["units"], g["chips"], g["fpb"])
    v = ev.validate(design(p))
    s = ev.score(v)
    b, _ = ev.build_design(v)
    h = ev.heldout(v)
    nre = nre_adjusted(v, s)
    c4 = s["price_usd"] + s["power_kw"] * ev.PER_KW_4YR
    extra = dv.SPLIT_DESIGN_USD.get(g["split"], 0.0)
    nre_split = {lvl: {n: s["combined_score"] * c4 / (c4 + (base + extra) / n) for n in (1000, 5000, 20000)}
                 for lvl, base in NRE_USD["custom_dram"].items()} if extra else None
    band = {}
    for k in (0.5, 2.0):
        ev.SUBSTRATE_PREMIUM_SCALE = k
        band[f"premium x{k:g}"] = ev.score(v)["combined_score"]
    ev.SUBSTRATE_PREMIUM_SCALE = 1.0
    fp = b["floorplan"]
    marginal = fp.get("spare_slots", 1) == 0 and (fp.get("reserve_clearance_mm") is not None and
                                                    fp["reserve_clearance_mm"] < 0.5)
    return dict(point=g, design=v, score=short(s), heldout_workloads=h["heldout_workloads"]["combined_score"],
                prices_high=h["prices_high"]["combined_score"], nre=nre, nre_with_split_design=nre_split,
                substrate_band=band, chiplet_area_growth=b.get("chiplet_area_growth"),
                package_mm2=round(b["package_mm2"]), outline_mm=[round(x, 1) for x in fp["outline_mm"]],
                aspect=fp["aspect"], worst_centreline_mm=fp["worst_centreline_mm"], reach_mm=fp.get("reach_mm"),
                spare_slots=fp.get("spare_slots"), reserve_clearance_mm=fp.get("reserve_clearance_mm"),
                marginal=marginal)


def main():
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    assert dv.RULESET == "v5.3"
    a29 = json.loads((ROOT / "results/EXP29/analysis.json").read_text())
    reg = []
    for r in a29["archive_rows"]:
        sc, s, v = v5_score(r["design_v42"])
        reg.append(dict(memory=r["design_v42"]["memory"], v5=r["v5"], v53=sc,
                        same=abs(sc - r["v5"]) < 5e-5, error=(s or {}).get("error", "")[:120]))
    com = [x for x in reg if x["memory"] != "custom_dram"]
    print(f"regression: commodity {sum(x['same'] for x in com)}/{len(com)} identical; custom rows "
          f"{sum(x['v53'] > 0 for x in reg if x['memory'] == 'custom_dram')} feasible", flush=True)
    pts = list(itertools.product(("1x1", "1x2", "2x2", "1x4"), (16, 24), range(24, 65, 4),
                                 (12, 14, 16, 18, 20, 24), (200.0, 225.0, 250.0, 300.0, 350.0)))
    res = {}
    with ProcessPoolExecutor(max_workers=3) as pool:
        for lift in (False, True):
            grid = list(pool.map(point, [(p, lift) for p in pts], chunksize=20))
            feas = sorted((g for g in grid if g["score"] > 0), key=lambda g: -g["score"])
            best = {}
            for g in feas:
                best.setdefault(g["split"], g)
            res["stretch_10000" if lift else "v5.3"] = dict(
                n=len(grid), feasible=len(feas),
                feasible_by_split={sp: sum(1 for g in feas if g["split"] == sp) for sp in ("1x1", "1x2", "2x2", "1x4")},
                top10=feas[:10], best_by_split={sp: report(g, lift) for sp, g in best.items()}, all_points=grid)
            print(("stretch" if lift else "v5.3"), {sp: (r["point"]["units"], r["point"]["chips"], r["point"]["fpb"],
                                                         r["score"]["combined_score"]) for sp, r in
                                                    res["stretch_10000" if lift else "v5.3"]["best_by_split"].items()},
                  flush=True)
    stretch(False)
    top = res["v5.3"]["top10"][0] if res["v5.3"]["top10"] else None
    top_s = res["stretch_10000"]["top10"][0] if res["stretch_10000"]["top10"] else None
    out = dict(evaluator="v5.3 (EXP33)", regression=dict(rows=reg, commodity_identical=sum(x["same"] for x in com),
                                                         commodity_n=len(com)),
               review_comparison={"R1+R2+R4+R5+R6": dict(review=0.613, ours=top and top["score"]),
                                  "R1+R4+R5+R6 (no R2)": dict(review=0.632, ours=top_s and top_s["score"])},
               ruling=("custom >= 1.10 x GDDR7 in steady state" if top and top["score"] >= 0.615 else
                       "custom family not separated from GDDR7" if top and top["score"] >= GDDR7 else
                       "custom family below GDDR7"),
               seconds=round(time.time() - t0, 1), **res)
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps(dict(review_comparison=out["review_comparison"], ruling=out["ruling"], seconds=out["seconds"]),
                     indent=1))


if __name__ == "__main__":
    main()

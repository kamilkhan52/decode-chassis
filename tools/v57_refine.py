"""Evaluator v5.7 (EXP43 adversarial review findings 3 and 5): local re-optimisation of each EXP43 route's best design
with energy on provisioned power and the joint HBM + SerDes perimeter rule. Neighbourhood: logic dies 1-2, chips best
+/- 3, units (HBM stacks 1-8; GDDR7 devices via chiplets 24-64), FLOP/byte 100-300, lanes 16-64, fabric as the best.
A re-score of a known neighbourhood, not a search (EXP44 is the search). Output results/EXP43/v57_refine.json [model].
Run: python3 -B tools/v57_refine.py   (3 workers)"""
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
A = json.loads((ROOT / "results" / "EXP43" / "analysis.json").read_text())


def run(d):
    from search import evaluator as E
    E.ENERGY_ON_PROVISIONED, E.JOINT_PERIMETER = True, True
    try:
        r = E.score(E.validate(dict(d)))
    except (Exception, SystemExit):  # noqa: BLE001
        return 0.0, d, None
    return r.get("combined_score", 0.0), d, {k: r.get(k) for k in ("ratio_deepseek_v3_35", "price_usd", "power_kw",
                                                                    "power_kw_provisioned", "die_mm2", "bandwidth_tbs",
                                                                    "feasible_unfavourable")}


def neighbourhood(route):
    b = A["routes"][route]["design"]
    units = range(1, 9) if route.startswith("hbm") else range(24, 65, 8)
    for ld, chips, u, fpb, lanes in itertools.product((1, 2), range(max(4, b["chips"] - 3), b["chips"] + 4), units,
                                                     (100, 125, 150, 175, 200, 225, 250, 300), (16, 24, 32, 48, 64)):
        d = dict(b, chips=chips, units_per_chip=u, flop_per_byte=float(fpb), serdes_lanes=lanes)
        d.pop("logic_dies", None)
        if ld == 2:
            d["logic_dies"] = 2
        yield d


if __name__ == "__main__":
    out = {}
    for route in ("hbm3e", "hbm4", "gddr7_fanout"):
        with Pool(3) as p:
            rows = [r for r in p.imap_unordered(run, neighbourhood(route), chunksize=8) if r[0] > 0]
        rows.sort(key=lambda r: -r[0])
        robust = [r for r in rows if r[2] and r[2]["feasible_unfavourable"]]
        out[route] = dict(v56_best=A["routes"][route]["combined_score"], n_feasible=len(rows),
                          best=dict(score=rows[0][0], design=rows[0][1], **rows[0][2]) if rows else None,
                          best_robust=dict(score=robust[0][0], design=robust[0][1], **robust[0][2]) if robust else None,
                          top5=[dict(score=s, design=d) for s, d, _ in rows[:5]])
        print(route, json.dumps({k: v for k, v in out[route].items() if k != "top5"}), flush=True)
        (ROOT / "results" / "EXP43" / "v57_refine.json").write_text(json.dumps(out, indent=1))

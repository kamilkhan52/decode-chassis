"""EXP67: merchant HBM accelerator prices against the chassis's assumed selling price (experiments/EXP67_*.md).

Input: results/EXP67/prices_used.json, curated from public sources (rows also in vault assets/prices.csv):
  {"products": {name: {"hbm_gb":, "hbm_tbs":, "module_usd": {"low":, "mid":, "high":}, "sources": [...]}}}
Method (preregistered): price per TB/s of HBM bandwidth per product (module only); median over products (mid), min of lows and
max of highs (band); implied chassis accelerator price = that x the chassis accelerator's bandwidth; implied seller's margin
m = 1 - build cost / implied price (clipped to 0..0.9); the report's standing ratios restated at m with the cost-only formula of
tools/phase7_spec_price.py: ratio(m) = ratio(0.5) x C4(0.5) / C4(m).
Output: results/EXP67/merchant_price.json   Run: python3 -B tools/exp67_merchant_price.py
"""
import copy
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import phase7_spec_price as P  # noqa: E402  (sets evaluator v5.7 flags as Phase 7 did)
from search import evaluator as E  # noqa: E402

IN = ROOT / "results/EXP67/prices_used.json"
OUT = ROOT / "results/EXP67/merchant_price.json"
FAMS = ("hbm3e", "hbm4")


def accel_cost_and_bw(d):
    """Build cost (margin 0) of one compute package incl. its in-package memory, and its HBM bandwidth (TB/s)."""
    def zero(I):
        I["silicon"]["silicon_margin"]["mid"] = 0.0
    with P.A.patched(inputs=zero):
        b0, _ = E.build_design(copy.deepcopy(d), "mid")
    b5, _ = E.build_design(copy.deepcopy(d), "mid")
    n = d["chips"]
    cost = (b0["parts"]["chips"] + b0["parts"]["memory"]) / n
    sell = (b5["parts"]["chips"] + b5["parts"]["memory"]) / n
    return cost, sell, b5["bw_total_tbs"] / n, b5["mem_gb_total"] / n


def main():
    data = json.loads(IN.read_text())
    per_tbs = {}
    for name, p in data["products"].items():
        m = p["module_usd"]
        per_tbs[name] = {k: m[k] / p["hbm_tbs"] for k in ("low", "mid", "high") if m.get(k)}
    mids = [v["mid"] for v in per_tbs.values() if "mid" in v]
    band = dict(low=min(v["low"] for v in per_tbs.values() if "low" in v),
                mid=statistics.median(mids),
                high=max(v["high"] for v in per_tbs.values() if "high" in v))
    st = P.standing()
    res = dict(method=__doc__, per_tbs_by_product={k: {kk: round(vv) for kk, vv in v.items()} for k, v in per_tbs.items()},
               per_tbs_band=dict((k, round(v)) for k, v in band.items()), families={})
    for fam in FAMS:
        d = E.validate(st[fam]["design"])
        cost, sell, bw, gb = accel_cost_and_bw(d)
        base = P.scored(d)
        c1 = P.c4(base)
        fam_out = dict(accel_build_cost_usd=round(cost), accel_price_at_m05_usd=round(sell), accel_hbm_tbs=round(bw, 2),
                       accel_hbm_gb=round(gb), cases={})
        for k, pt in band.items():
            implied = pt * bw
            m = min(0.9, max(0.0, 1 - cost / implied))
            k_m = c1 / P.c4(P.scored(d, 1.0, round(m, 4)))
            ratios = {}
            for wk, v in st[fam]["workloads"].items():
                ratios[wk] = dict(lo=round(v["lo"] * k_m, 3), hi=round(v["hi"] * k_m, 3))
            fam_out["cases"][k] = dict(per_tbs_usd=round(pt), implied_price_usd=round(implied),
                                       implied_over_assumed=round(implied / sell, 2), implied_margin=round(m, 3),
                                       cost_factor=round(k_m, 4), ratios=ratios)
            print(fam, k, "per TB/s", round(pt), "implied", round(implied), "x assumed", round(implied / sell, 2),
                  "m", round(m, 3), "k", round(k_m, 3), flush=True)
        res["families"][fam] = fam_out
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1))
    print("wrote", OUT)


if __name__ == "__main__":
    main()

"""EXP69 stage 0: read the grid re-scores under the v5.8 speculation objective against the v5.7 scores of the same designs.
Run: python3 -B tools/exp69_analyze_grid.py      Output: results/EXP69/stage0.json
"""
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "EXP69"
RATIOS = ("ratio_deepseek_v3_35", "ratio_qwen3_235b_35", "ratio_llama31_70b_35", "ratio_deepseek_v32_35_128k")


def key(d):
    return json.dumps(d, sort_keys=True)


def gb_per_tbs(r):
    return r["capacity_tb"] * 1e3 / r["bandwidth_tbs"]


def brief(r, old=None):
    d = r["design"]
    out = dict(score=r["combined_score"], design=d, gb_per_tbs=round(gb_per_tbs(r), 1), price_usd=r["price_usd"],
               power_kw_provisioned=r["power_kw_provisioned"], capacity_tb=r["capacity_tb"], bandwidth_tbs=r["bandwidth_tbs"],
               ratios={k[6:]: r[k] for k in RATIOS}, feasible_unfavourable=r.get("feasible_unfavourable"))
    if old is not None:
        out["v57_score"] = old.get(key(d), {}).get("combined_score")
    return out


def main():
    old = {}
    for l in (ROOT / "results/PHASE7/pareto_v57.jsonl").read_text().splitlines():
        r = json.loads(l)
        old[key(r["design"])] = r
    known = [json.loads(l) for l in (OUT / "grid_known.jsonl").read_text().splitlines()]
    ext_f = OUT / "grid_ext.jsonl"
    ext = [json.loads(l) for l in ext_f.read_text().splitlines()] if ext_f.exists() else []
    ext = [r for r in ext if r.get("combined_score", 0) > 0]
    out = dict(n_known=len(known), n_ext_feasible=len(ext), families={})
    fams = collections.defaultdict(list)
    for r in known:
        fams[r["design"]["memory"]].append(r)
    for fam, rs in fams.items():
        new_best = max(rs, key=lambda r: r["combined_score"])
        old_best = max(rs, key=lambda r: old[key(r["design"])]["combined_score"])
        o = old[key(old_best["design"])]
        fo = dict(n=len(rs), best_v58=brief(new_best, old), best_v57=dict(brief(old_best, old)),
                  best_v57_gb_per_tbs=round(gb_per_tbs(o), 1), top5_v58=[brief(r, old) for r in sorted(rs, key=lambda r: -r["combined_score"])[:5]])
        # envelope: best score by capacity per unit bandwidth under each objective
        env = collections.defaultdict(lambda: [0.0, 0.0])
        for r in rs:
            g = round(gb_per_tbs(r), 1)
            env[g][0] = max(env[g][0], old[key(r["design"])]["combined_score"])
            env[g][1] = max(env[g][1], r["combined_score"])
        fo["by_gb_per_tbs"] = {str(g): dict(v57=v[0], v58=v[1]) for g, v in sorted(env.items())}
        for field in ("flop_per_byte", "chips", "capacity_gb_per_unit", "units_per_chip"):
            e = collections.defaultdict(lambda: [0.0, 0.0])
            for r in rs:
                g = r["design"][field]
                e[g][0] = max(e[g][0], old[key(r["design"])]["combined_score"])
                e[g][1] = max(e[g][1], r["combined_score"])
            fo[f"by_{field}"] = {str(g): dict(v57=v[0], v58=v[1]) for g, v in sorted(e.items())}
        e = collections.defaultdict(lambda: [0.0, 0.0])
        for r in rs:
            g = (r["design"].get("fabric", "switch"), r["design"]["chips"])
            e[g][0] = max(e[g][0], old[key(r["design"])]["combined_score"])
            e[g][1] = max(e[g][1], r["combined_score"])
        fo["by_fabric_chips"] = {f"{g[0]}|{g[1]}": dict(v57=v[0], v58=v[1]) for g, v in sorted(e.items())}
        out["families"][fam] = fo
    if ext:
        xo = {}
        for fam in ("hbm3e", "hbm4"):
            rs = [r for r in ext if r["design"]["memory"] == fam]
            if not rs:
                continue
            e = collections.defaultdict(lambda: None)
            for r in rs:
                g = (r["design"].get("fabric", "switch"), r["design"]["chips"])
                if e[g] is None or r["combined_score"] > e[g]["combined_score"]:
                    e[g] = r
            xo[fam] = dict(n=len(rs), best=brief(max(rs, key=lambda r: r["combined_score"])),
                           top5=[brief(r) for r in sorted(rs, key=lambda r: -r["combined_score"])[:5]],
                           best_by_fabric_chips={f"{g[0]}|{g[1]}": brief(r) for g, r in sorted(e.items())})
        out["ext"] = xo
    (OUT / "stage0.json").write_text(json.dumps(out, indent=1))
    for fam, fo in out["families"].items():
        b, o = fo["best_v58"], fo["best_v57"]
        print(fam, fo["n"], "| v5.8 best", b["score"], "(v5.7", b["v57_score"], ")", b["gb_per_tbs"], "GB/TBs",
              {k: v for k, v in b["design"].items() if k not in ("memory", "pin_rate_gbps")}, b["ratios"], b["price_usd"])
        print("     v5.7 best", o["v57_score"], "-> v5.8", o["score"], fo["best_v57_gb_per_tbs"], "GB/TBs",
              {k: v for k, v in o["design"].items() if k not in ("memory", "pin_rate_gbps")})
        print("     by GB/TBs", {g: (v["v57"], v["v58"]) for g, v in fo["by_gb_per_tbs"].items()})
        print("     by fpb", {g: (v["v57"], v["v58"]) for g, v in fo["by_flop_per_byte"].items()})
        print("     by fabric|chips", {g: v["v58"] for g, v in fo["by_fabric_chips"].items()})
    for fam, xo in out.get("ext", {}).items():
        print("ext", fam, xo["n"], "best", xo["best"]["score"], xo["best"]["design"], xo["best"]["ratios"])
        print("     by fabric|chips", {g: v["score"] for g, v in xo["best_by_fabric_chips"].items()})


if __name__ == "__main__":
    main()

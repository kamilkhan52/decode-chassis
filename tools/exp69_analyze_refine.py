"""EXP69 stage 0 after the review: one table over one population, refined in compute per byte, and the leaders under the
corrected joint perimeter rule (tools/exp69_rules.py).

Union = old grid (known) + extension grid (ext, v5.7 scores from grid_v57ext) + the compute-per-byte refinement (grid_fpb)
+ the custom grid. Per family: best without drafts (v5.7), that design with drafts (v5.8), best with drafts (v5.8).
Corrected rule: the 60 best v5.8 designs per in-package family, and for the 10 best layouts (ignoring lanes and compute per
byte) lanes 48-64 x compute per byte around the optimum, are re-scored with the corrected rule; leaders per family and per
direct fabric go to results/EXP69/leaders.json.
Run (not under nice): python3 -B tools/exp69_analyze_refine.py [workers]     Output: results/EXP69/refined.json, leaders.json
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP69"
WORKERS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
R = ("ratio_deepseek_v3_35", "ratio_qwen3_235b_35", "ratio_llama31_70b_35", "ratio_deepseek_v32_35_128k")


def key(d):
    return json.dumps(d, sort_keys=True)


def rows(name):
    p = OUT / f"grid_{name}.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def init():
    from search import evaluator as E
    import exp69_rules as X
    E.enable_spec()
    X.install()


def run(d):
    from search import evaluator as E
    try:
        dv = E.validate(json.loads(json.dumps(d)))
        r = E.score(dv)
        out = dict(design=d, score=r["combined_score"], ratios=[r.get(k) for k in R], error=r.get("error"),
                   price_usd=r.get("price_usd"), power_kw_provisioned=r.get("power_kw_provisioned"),
                   feasible_unfavourable=r.get("feasible_unfavourable"), capacity_tb=r.get("capacity_tb"),
                   bandwidth_tbs=r.get("bandwidth_tbs"), die_mm2=r.get("die_mm2"))
        if r["combined_score"] > 0:
            out["package_w_provisioned"] = round(E.provisioned_power_w(dv, per_chip=True)[1])
        return out
    except (Exception, SystemExit) as e:  # noqa: BLE001
        return dict(design=d, score=0.0, error=f"{type(e).__name__}: {e}"[:160])


def main():
    union = {}                                    # key -> dict(design, v57, v58, ratios58)
    old = {key(json.loads(l)["design"]): json.loads(l) for l in (ROOT / "results/PHASE7/pareto_v57.jsonl").read_text().splitlines()}
    for r in rows("known"):
        union[key(r["design"])] = dict(design=r["design"], v57=old[key(r["design"])].get("combined_score", 0.0),
                                       v58=r.get("combined_score", 0.0), ratios=[r.get(k) for k in R], price_usd=r.get("price_usd"))
    v58x = {key(r["design"]): r for r in rows("ext")}
    for r in rows("v57ext"):
        x = v58x[key(r["design"])]
        union[key(r["design"])] = dict(design=r["design"], v57=r.get("v57", {}).get("combined_score", 0.0),
                                       v58=x.get("combined_score", 0.0), ratios=[x.get(k) for k in R], price_usd=x.get("price_usd"))
    for r in rows("fpb") + rows("custom"):
        if "v58" not in r:
            continue
        union[key(r["design"])] = dict(design=r["design"], v57=r["v57"].get("combined_score", 0.0),
                                       v58=r["v58"].get("combined_score", 0.0), ratios=[r["v58"].get(k) for k in R],
                                       price_usd=r["v58"].get("price_usd"), package_w=r.get("package_w_provisioned"),
                                       feasible_unfavourable=r["v58"].get("feasible_unfavourable"))
    out = dict(n_union=len(union), table={}, corrected={})
    fams = ("hbm3e", "hbm4", "gddr7_fanout", "gddr7", "custom_dram")
    for fam in fams:
        us = [u for u in union.values() if u["design"]["memory"] == fam]
        b7, b8 = max(us, key=lambda u: u["v57"]), max(us, key=lambda u: u["v58"])
        out["table"][fam] = dict(n=len(us), v57_best=b7["v57"], v57_best_design=b7["design"], v57_best_under_v58=b7["v58"],
                                 v58_best=b8["v58"], v58_best_design=b8["design"], v58_best_ratios=b8["ratios"],
                                 v58_best_price_usd=b8["price_usd"], v58_best_under_v57=b8["v57"],
                                 v58_best_package_w=b8.get("package_w"),
                                 v58_best_feasible_unfavourable=b8.get("feasible_unfavourable"))
    # corrected joint perimeter rule
    pop, seen = [], set()
    for fam in ("hbm3e", "hbm4", "gddr7_fanout"):
        us = sorted((u for u in union.values() if u["design"]["memory"] == fam), key=lambda u: -u["v58"])
        cand = [u["design"] for u in us[:60]]
        bases = {}
        for u in us:
            b = key({k: v for k, v in u["design"].items() if k not in ("serdes_lanes", "flop_per_byte")})
            if b not in bases:
                bases[b] = u["design"]
            if len(bases) == 10:
                break
        for d in bases.values():
            f0 = int(d["flop_per_byte"])
            for lanes in (48, 49, 52, 56, 60, 63, 64):
                cand += [dict(d, serdes_lanes=lanes, flop_per_byte=float(f)) for f in range(max(100, f0 - 100), f0 + 101, 10)]
        for d in cand:
            if key(d) not in seen:
                seen.add(key(d))
                pop.append(d)
    with Pool(WORKERS, initializer=init) as pool:
        res = pool.map(run, pop, chunksize=8)
    (OUT / "grid_corrected.jsonl").write_text("".join(json.dumps(r) + "\n" for r in res))
    leaders = {}
    for fam in ("hbm3e", "hbm4", "gddr7_fanout"):
        rs = [r for r in res if r["design"]["memory"] == fam and r["score"] > 0]
        b = max(rs, key=lambda r: r["score"])
        as_coded = union.get(key(out["table"][fam]["v58_best_design"]))
        still = next((r for r in res if key(r["design"]) == key(out["table"][fam]["v58_best_design"])), None)
        out["corrected"][fam] = dict(best=b, as_coded_best=as_coded["v58"],
                                     as_coded_best_under_corrected_rule=still["score"] if still else None,
                                     n_scored=len([r for r in res if r["design"]["memory"] == fam]), n_feasible=len(rs))
        if fam != "gddr7_fanout":
            for fab, tag in (("fullmesh_groups", "mesh"), ("torus2d", "torus")):
                fr = [r for r in rs if r["design"].get("fabric") == fab]
                if fr:
                    x = max(fr, key=lambda r: r["score"])
                    leaders[f"{fam}_{tag}"] = x["design"]
                    out["corrected"][fam][f"best_{tag}"] = x
    (OUT / "leaders.json").write_text(json.dumps(leaders, indent=1))
    (OUT / "refined.json").write_text(json.dumps(out, indent=1))
    for fam, t in out["table"].items():
        print(fam, t["n"], "v5.7 best", t["v57_best"], "-> v5.8", t["v57_best_under_v58"], "| v5.8 best", t["v58_best"],
              t["v58_best_ratios"], {k: v for k, v in t["v58_best_design"].items() if k not in ("memory", "pin_rate_gbps", "device")},
              "pkg W", t["v58_best_package_w"], "feas unfav", t["v58_best_feasible_unfavourable"])
    for fam, c in out["corrected"].items():
        b = c["best"]
        print("corrected", fam, b["score"], b["ratios"], {k: v for k, v in b["design"].items() if k not in ("memory", "pin_rate_gbps")},
              "pkg W", b.get("package_w_provisioned"), "| as coded", c["as_coded_best"], "->", c["as_coded_best_under_corrected_rule"],
              "| mesh", c.get("best_mesh", {}).get("score"), "torus", c.get("best_torus", {}).get("score"))


if __name__ == "__main__":
    main()

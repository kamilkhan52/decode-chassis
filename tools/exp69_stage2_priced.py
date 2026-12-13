"""EXP69 stage-2 priced gate (experiments/EXP69_speculation_aware_search.md, amendment 3): does a second memory or a NAND
tier that holds only DeepSeek-V3.2's latent rows pay for itself on the HBM leaders?

For each base leader (results/EXP69/leaders.json) and each variant (stacks kept or reduced by one or two; a second memory:
LPDDR5X, SOCAMM2 or DDR5 RDIMM with "latent" placement; or a NAND tier) the v5.8 score with tools/exp69_rules.py installed:
corrected joint perimeter rule counting the extra interface edge, the pool always paid, each workload taking the better of
using and ignoring it. Decision rule: best variant >= 1.03 x its base.
Run (not under nice): python3 -B tools/exp69_stage2_priced.py [workers]     Output: results/EXP69/stage2_priced.json
"""
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP69"
WORKERS = int(sys.argv[1]) if len(sys.argv) > 1 else 2
SECOND = ([("lpddr5x", 9.6, u, c) for u in (4, 8, 16, 24, 32) for c in (8, 16)]
          + [("socamm2", 9.6, u, c) for u in (1, 2, 4) for c in (96, 192, 256)]
          + [("ddr5_rdimm", 6.4, u, c) for u in (1, 2, 4) for c in (64, 128)])
NAND = [(k, ch, dies) for k in ("ll_slc", "pslc") for ch in (2, 4, 8) for dies in (4, 8)]
R = ("ratio_deepseek_v3_35", "ratio_qwen3_235b_35", "ratio_llama31_70b_35", "ratio_deepseek_v32_35_128k")


def init():
    from search import evaluator as E
    import exp69_rules as X
    E.enable_spec()
    X.install()
    X.STATE["optional_pool"] = True


def run(job):
    from search import evaluator as E
    import exp69_rules as X
    name, d0, second, nand = job
    out = dict(base=name, design=d0, second=second, nand=nand)
    try:
        d = E.validate(dict(d0))
        if second:
            mem, rate, u2, cap = second
            m2 = E._validate_one(dict(memory=mem, pin_rate_gbps=rate, capacity_gb_per_unit=cap), E.envelope(), second=True)
            m2["units_per_chip"] = u2
            d["second_memory"], d["placement"] = m2, "latent"
        X.STATE["nand"] = nand
        r = E.score(d, include_layouts=True)
        out.update(score=r["combined_score"], ratios=[r.get(k) for k in R], error=r.get("error"),
                   price_usd=r.get("price_usd"), power_kw_provisioned=r.get("power_kw_provisioned"),
                   capacity_tb=r.get("capacity_tb"), die_mm2=r.get("die_mm2"),
                   pool_used={k: (v or {}).get("pool_used") for k, v in (r.get("layouts") or {}).items()},
                   kv_limited={k: (v or {}).get("kv_limited") for k, v in (r.get("layouts") or {}).items()})
    except (Exception, SystemExit) as e:  # noqa: BLE001
        out.update(score=0.0, error=f"{type(e).__name__}: {e}"[:200])
    finally:
        X.STATE["nand"] = None
    return out


def main():
    L = json.loads((OUT / "leaders.json").read_text())
    jobs = []
    for name in ("hbm3e_mesh", "hbm3e_torus", "hbm4_mesh"):
        base = L[name]
        for du, lanes in itertools.product((0, 1, 2), sorted({base["serdes_lanes"], 56, 49})):
            d0 = dict(base, units_per_chip=base["units_per_chip"] - du, serdes_lanes=lanes)
            jobs.append((name, d0, None, None))
            jobs += [(name, d0, s, None) for s in SECOND] + [(name, d0, None, n) for n in NAND]
    with Pool(WORKERS, initializer=init) as pool:
        rows = pool.map(run, jobs, chunksize=4)
    out = dict(leaders=L, n=len(rows), by_base={})
    for name in ("hbm3e_mesh", "hbm3e_torus", "hbm4_mesh"):
        rs = [r for r in rows if r["base"] == name]
        base = next(r for r in rs if r["design"] == L[name] and not r["second"] and not r["nand"])
        plain = max((r for r in rs if not r["second"] and not r["nand"]), key=lambda r: r["score"])
        best2 = max((r for r in rs if r["second"]), key=lambda r: r["score"])
        bestn = max((r for r in rs if r["nand"]), key=lambda r: r["score"])
        by_mem = {}
        for r in rs:
            if r["second"] and r["score"] > by_mem.get(r["second"][0], dict(score=0))["score"]:
                by_mem[r["second"][0]] = r
        out["by_base"][name] = dict(base=base, best_without_pool=plain, best_second_memory=best2, best_nand=bestn,
                                    best_by_second_memory=by_mem,
                                    gain_second=round(best2["score"] / base["score"] - 1, 4),
                                    gain_nand=round(bestn["score"] / base["score"] - 1, 4),
                                    passes=max(best2["score"], bestn["score"]) >= 1.03 * base["score"],
                                    n_feasible=sum(1 for r in rs if r["score"] > 0), n=len(rs))
        b = out["by_base"][name]
        print(name, "base", base["score"], "second", best2["score"], best2["second"], best2["design"]["units_per_chip"],
              best2["design"]["serdes_lanes"], best2["ratios"], best2["pool_used"], "| nand", bestn["score"], bestn["nand"],
              "| gains", b["gain_second"], b["gain_nand"], "feasible", b["n_feasible"], "/", b["n"])
    out["rows"] = rows
    (OUT / "stage2_priced.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""EXP09 runner (experiments/EXP09_nand_tier_sparse_kv.md): a NAND latent-KV tier for DeepSeek-V3.2 at long context.
Usage: nice python3 -B tools/run_exp09.py [--workers 2]  -> results/EXP09/cases/*.json, results/EXP09/summary.json
Reruns skip finished cases. Score: tokens/s per dollar of four-year cost (price + 4 years of power and facility), as the
search evaluator (preregistered); also per dollar of purchase price, the metric EXP02-EXP08 actually ranked by; GPU side = search.evaluator.gpu_reference (model-only x DeepSeek-R1's 8k factor, as EXP08).
"""
from __future__ import annotations

import itertools
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

OUT = ROOT / "results" / "EXP09"
OSL, U = 1024, 35
SETTINGS = {"gpu_equal_overheads": (53, 1.0, None), "reference": (53, 1.0, 0.62)}
D_TOKENS = (1024, 4096, 16384, 65536)
ISLS = (131072, 65536)
NAND = [None] + [(k, ch, dpc) for k in ("ll_slc", "slc", "pslc") for ch in (8, 16, 32, 64) for dpc in (1, 2, 4)]


def bases():
    """Restricted base grid around EXP08's winners (GDDR7 always won; LPDDR5X as the capacity-first alternative)."""
    g = itertools.product(["gddr7"], [8, 12, 16], [2, 3, 6], [250, 500, 750], [8], [16, 24, 32, 48])
    lp = itertools.product(["lpddr5x"], [32, 48, 64], [4, 8], [250, 500], [8], [16, 24, 32, 48])
    return list(g) + list(lp)


# Post-hoc sensitivity (added after the preregistered cases, labelled as such): every tier input at its favourable
# envelope value, and selected tokens clustered c rows per page sense.
SENS_NAND = [None] + [(k, ch, dpc, "low", c) for k in ("ll_slc", "pslc") for ch in (8, 16, 32, 64) for dpc in (1, 2, 4)
                      for c in (1, 4)]


def job(args):
    isl, d_tok, setting = args[:3]
    sens = len(args) > 3
    f = OUT / ("sens" if sens else "cases") / f"isl{isl}_D{d_tok}_{setting}.json"
    if f.exists():
        return json.loads(f.read_text())
    import model.chassis as Ch
    from model.gpu_baseline import drafts_for
    from search.evaluator import PER_KW_4YR, GPU_KW, gpu_reference
    I = Ch.load_inputs(3)
    tau, cf, em = SETTINGS[setting]
    P = Ch.chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
    g = gpu_reference("deepseek_v32", "fp4", U, "mid", isl)
    gpu_per = g["tok_s"] / (g["price_usd"] + GPU_KW * PER_KW_4YR)
    gpu_cap = g["tok_s"] / g["price_usd"]          # per dollar of purchase price (the EXP02-EXP08 headline metric)
    best, best_by, best_cap = None, {}, {}
    for (mem, units, cap, fpb, lanes, chips), nand in itertools.product(bases(), SENS_NAND if sens else NAND):
        b = Ch.build(Ch.Design(mem, units, cap, fpb, lanes, chips, nand), "mid", I)
        if b is None:
            continue
        ev = Ch.evaluate(b, "deepseek_v32", "fp4", isl, OSL, 1 / U, P, drafts=drafts_for("deepseek_v32", True),
                         d_tokens=d_tok)
        if not ev:
            continue
        per = ev["tok_s"] / (b["price_usd"] + b["power_w"] / 1e3 * PER_KW_4YR)
        cap_ratio = ev["tok_s"] / b["price_usd"] / gpu_cap
        row = dict(design=b["design"].label(), mem=mem, nand=nand, ratio=round(per / gpu_per, 4),
                   ratio_purchase=round(cap_ratio, 4),
                   throughput=round(ev["tok_s"] / g["tok_s"], 4), tok_s=round(ev["tok_s"]), price_usd=round(b["price_usd"]),
                   power_kw=round(b["power_w"] / 1e3, 2), dram_tb=round(b["mem_gb_total"] / 1e3, 3),
                   nand_tb=round(b["device"]["kv_tier"]["cap"] * chips / 1e12, 2) if nand else 0.0,
                   batch=round(ev["batch"], 1), layout=f"w{ev['width']} pp{ev['pp']} d{ev['draft']}",
                   ms={k: round(v, 2) for k, v in ev["ms"].items()})
        key = "none" if nand is None else (f"{nand[0]}_c{nand[4]}" if sens else nand[0])
        if key not in best_by or row["ratio"] > best_by[key]["ratio"]:
            best_by[key] = row
        if best is None or row["ratio"] > best["ratio"]:
            best = row
        if key not in best_cap or row["ratio_purchase"] > best_cap[key]["ratio_purchase"]:
            best_cap[key] = row
    res = dict(isl=isl, d_tokens=d_tok, setting=setting, gpu_tok_s=round(g["tok_s"]), best=best, best_by_tier=best_by,
               best_by_tier_purchase=best_cap,
               tier_gain=round(best["ratio"] / best_by["none"]["ratio"], 4))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=1))
    return res


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 2
    js = [(isl, d, s) for isl in ISLS for s in SETTINGS for d in D_TOKENS]
    if "--sens" in sys.argv:
        js = [(131072, d, s, "sens") for s in SETTINGS for d in (4096, 65536)]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(job, js))
    for r in res:
        b = r["best"]
        print(f"isl {r['isl']:>6} D {r['d_tokens']:>5} {r['setting']:<20} best {b['ratio']:.3f} ({b['throughput']:.2f}) "
              f"none {r['best_by_tier']['none']['ratio']:.3f}  gain {r['tier_gain']:.3f}  {b['design']}", flush=True)
    (OUT / ("summary_sens.json" if "--sens" in sys.argv else "summary.json")).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()

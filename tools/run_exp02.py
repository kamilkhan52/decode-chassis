"""EXP02 runner: best chassis vs HGX B300 at matched per-user speed (experiments/EXP02_chassis_vs_hgx_b300.md).

Usage: nice python3 -B tools/run_exp02.py [--workers 4]   -> results/EXP02/{summary.csv, best_designs.csv}
Reruns skip cases already in results/EXP02/cases/ (one JSON per case), so a killed run resumes.
"""
from __future__ import annotations

import csv
import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import os
OUT = pathlib.Path(os.environ.get("EXP02_OUT", ROOT / "results" / "EXP02"))
CASES_DIR = OUT / "cases"
MODELS = [("deepseek_v3", "fp4"), ("kimi_k2", "int4"), ("qwen3_235b", "fp8"), ("gpt_oss_120b", "mxfp4"),
          ("llama31_70b", "fp8"), ("qwen35_397b", "fp4")]
SPEEDS = [20, 35, 50]
ISL, OSL = 8192, 1024
SETTINGS = {  # name: (cost scenario, per-layer overhead µs, collective latency factor, attained memory efficiency)
    "base": ("mid", 20, 1.0, None),
    "gpu_equal_overheads": ("mid", 53, 1.0, None),
    "optimistic_overheads": ("mid", 5, 0.5, None),
    "slow_fabric": ("mid", 20, 2.0, None),
    "cheap_parts": ("low", 20, 1.0, None),
    "dear_parts": ("high", 20, 1.0, None),
    # Added after preregistration (anchor check): what the RTX PRO 6000 attains in InferenceX —
    # memory efficiency 0.49 and PCIe all-reduce latency ~3x NVLink, GPU per-layer overhead.
    "as_measured_rtx_pro": ("mid", 53, 3.0, 0.49),
    # Added after review 1: sober reference cases (GPU per-layer overhead; GDDR7 efficiency between HBM's 0.76 and
    # the RTX PRO 6000's 0.49; Ethernet collectives at 1x and 1.5x NVLink latency).
    "reference": ("mid", 53, 1.0, 0.62),
    "sober": ("mid", 53, 1.5, 0.62),
}
# HGX B300 server only. Volume new price (American Compute $400-450k, Oct 2026) as mid, because the chassis is costed
# at volume (review 1, finding 4); $500k (synthesis mid) as high. assets/prices.csv.
GPU_PRICE = {"low": 400e3, "mid": 425e3, "high": 500e3}
GPU_POWER_W = 14000


def measured_frontier(model, prec):
    """Pareto frontier of measured HGX B300 disaggregated decode: (tok/s per user, tok/s per 8-GPU server)."""
    import calibrate_gpu as C
    from exp01_report import pareto
    if not hasattr(measured_frontier, "pts"):
        measured_frontier.pts = C.load_points()
    sel = []
    for r in measured_frontier.pts:
        if (r["hw"], r["model"], r["prec"], r["isl"], r["osl"]) == ("b300", model, prec, ISL, OSL) and r["disagg"]:
            sel.append((1 / r["tpot"], 8 * r["batch"] / r["tpot"] / r["tp"]))
    return [(u, g) for u, g, *_ in pareto(sel)]


def interp_frontier(front, u, strict: bool = False):
    """Throughput at speed u, interpolated linearly between the two bracketing Pareto points (for one layout
    TPOT ~ a + bB, so throughput is close to linear in per-user speed; linear sits above log-linear, which favours
    the GPU; review 1, finding 6). 0 above the measured range. Below the slowest run the default returns that run's
    throughput (a clamp); strict=True returns 0 there (EXP56; decision 12 Dec 02:57: never read a frontier below its
    slowest run)."""
    if not front or u > front[-1][0]:
        return 0.0
    if u < front[0][0] and strict:
        return 0.0
    if u <= front[0][0]:
        return front[0][1]
    for (u0, g0), (u1, g1) in zip(front, front[1:]):
        if u0 <= u <= u1:
            f = (u - u0) / (u1 - u0)
            return g0 * (1 - f) + g1 * f
    return 0.0


def gpu_side(model, prec, u):
    from model.gpu_baseline import best_at_target
    m = best_at_target("b300", model, prec, ISL + OSL / 2, ISL + OSL, 1 / u)
    model_tok = 8 * m["tok_s_gpu"] if m else 0.0
    meas = interp_frontier(measured_frontier(model, prec), u)
    return dict(gpu_tok_s=max(model_tok, meas), gpu_model_tok_s=model_tok, gpu_measured_tok_s=meas,
                # Sensitivity: if the model under-predicts the measured GPU here, assume it under-predicts the
                # chassis by the same factor (same step model, same overhead terms).
                model_correction=max(1.0, meas / model_tok) if model_tok else 1.0,
                gpu_layout=(f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} attn_tp={m['attn_tp']}" if m else ""))


def run_case(args):
    model, prec, u, setting = args
    f = CASES_DIR / f"{model}_{prec}_{u}_{setting}.json"
    if f.exists():
        return json.loads(f.read_text())
    from model.chassis import as_row, build, chassis_params, design_space, evaluate
    scen, tau, cf, em = SETTINGS[setting]
    P = chassis_params(scen, tau_layer_us=tau, coll_factor=cf, eta_mem=em)
    rows = []
    for d in design_space():
        b = build(d, scen)
        if not b:
            continue
        ev = evaluate(b, model, prec, ISL, OSL, 1 / u, P)
        if ev:
            rows.append(as_row(b, ev))
    rows.sort(key=lambda r: -r["tok_s_per_kusd"])
    best_by_mem = {}
    for r in rows:
        best_by_mem.setdefault(r["mem"], r)
    g = gpu_side(model, prec, u)
    gp = GPU_PRICE[scen]
    res = dict(model=model, prec=prec, tok_s_user=u, setting=setting, scen=scen, tau_layer_us=tau, coll_factor=cf,
               eta_mem=em,
               n_feasible=len(rows), best=rows[0] if rows else None, best_by_mem=best_by_mem,
               best_throughput=max(rows, key=lambda r: r["tok_s"]) if rows else None,
               gpu_price_usd=gp, **g,
               gpu_tok_s_per_kusd=g["gpu_tok_s"] / gp * 1e3)
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=1))
    return res


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    jobs = [(m, p, u, s) for (m, p) in MODELS for u in SPEEDS for s in SETTINGS]
    with ProcessPoolExecutor(workers) as ex:
        results = list(ex.map(run_case, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    keys = ["model", "prec", "tok_s_user", "setting", "gpu_tok_s", "gpu_measured_tok_s", "gpu_model_tok_s",
            "gpu_layout", "gpu_price_usd", "gpu_tok_s_per_kusd", "chassis_tok_s", "chassis_price_usd",
            "chassis_tok_s_per_kusd", "ratio_tok_s_per_usd", "ratio_tok_s_per_usd_symmetric", "ratio_tok_s", "ratio_tok_s_per_kw", "chassis_design",
            "chassis_layout", "best_lpddr5x", "best_gddr7", "best_ddr5_rdimm", "best_socamm2"]
    with open(OUT / "summary.csv", "w", newline="") as fh, open(OUT / "best_designs.csv", "w", newline="") as fb:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        wb = None
        for r in results:
            b = r["best"]
            row = {k: r.get(k) for k in keys}
            if b:
                row.update(chassis_tok_s=b["tok_s"], chassis_price_usd=b["price_usd"],
                           chassis_tok_s_per_kusd=b["tok_s_per_kusd"],
                           ratio_tok_s_per_usd=round(b["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"], 3) if r["gpu_tok_s"] else None,
                           ratio_tok_s_per_usd_symmetric=round(b["tok_s_per_kusd"] * r["model_correction"] / r["gpu_tok_s_per_kusd"], 3) if r["gpu_tok_s"] else None,
                           ratio_tok_s=round(b["tok_s"] / r["gpu_tok_s"], 3) if r["gpu_tok_s"] else None,
                           ratio_tok_s_per_kw=round(b["tok_s"] / b["power_kw"] / (r["gpu_tok_s"] / (GPU_POWER_W / 1e3)), 3) if r["gpu_tok_s"] else None,
                           chassis_design=f"{b['chips']}x {b['mem']} {b['units']}u x {b['cap_gb']}GB {b['flop_per_byte']}F/B {b['lanes']}L",
                           chassis_layout=f"w{b['width']} ep{b['ep']} dp={b['dpattn']} attn_tp={b['attn_tp']} pp{b['pp']}")
            for mem in ("lpddr5x", "gddr7", "ddr5_rdimm", "socamm2"):
                bm = r["best_by_mem"].get(mem)
                row[f"best_{mem}"] = round(bm["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"], 3) if bm and r["gpu_tok_s"] else None
            w.writerow(row)
            for bm in r["best_by_mem"].values():
                rec = dict(case=f"{r['model']}|{r['tok_s_user']}|{r['setting']}", **bm)
                if wb is None:
                    wb = csv.DictWriter(fb, fieldnames=list(rec), extrasaction="ignore")
                    wb.writeheader()
                wb.writerow(rec)
    print("wrote", OUT / "summary.csv")


if __name__ == "__main__":
    main()

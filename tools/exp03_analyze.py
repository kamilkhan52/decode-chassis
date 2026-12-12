"""EXP03 analysis (experiments/EXP03_mtp_both_sides_fixed_design.md).

Ratios are chassis ÷ HGX B300 tokens/s per dollar of capital (and per kW, per box, per 4-year cost). For models
without a measured B300 decode-only run the GPU side is model-only and is raised by a measured ÷ model factor:
* "GPU-favourable" (headline): DeepSeek-R1's B300 factor at the same speed (with MTP), as in EXP02; for Qwen3.5 its
  own GB300 FP4 factor (results/EXP03/frontier_factors.csv, Plan 3.2), which is larger.
* "GPU-strongest": the larger of DeepSeek-R1's and Qwen3.5's factors, for every model-only case (a bound).
Writes results/EXP03/analysis.csv and results/EXP03/fixed_vs_best.csv.
"""
from __future__ import annotations

import csv
import glob
import json
import pathlib
import statistics

ROOT = pathlib.Path(__file__).resolve().parents[1]
R = ROOT / "results" / "EXP03"
PER_KW_4YR = 3364 + 2933      # as EXP02 [estimate]
GPU_KW = 14.0
NRE_USD, VOLUMES = 250e6, (2000, 10000)


def qwen_factors():
    """Qwen3.5 GB300 FP4 measured ÷ model factor by target speed, read only inside the measured range (EXP56). Below the
    slowest in-range target speed the factor (not the throughput) of that speed is held; above the fastest, likewise."""
    f = {}
    for r in csv.DictReader(open(R / "frontier_factors.csv")):
        if (r["hw"], r["model"], r["prec"]) == ("gb300", "qwen35_397b", "fp4") and r["factor_scaled"]:
            f[int(r["tok_s_user"])] = float(r["factor_scaled"])
    if not f:
        return {}
    for u in (20, 35, 50, 75, 100):
        if u not in f:
            f[u] = f[min(f)] if u < min(f) else f[max(k for k in f if k < u)]
    return f


def main():
    cases = [json.loads(open(f).read()) for f in sorted(glob.glob(str(R / "cases" / "*.json")))]
    ds = {c["tok_s_user"]: c["model_correction"] for c in cases if c["model"] == "deepseek_v3" and c["setting"] == "base"}
    qf = qwen_factors()
    rows = []
    for c in cases:
        u, b = c["tok_s_user"], c["best"]
        base = dict(model=c["model"], tok_s_user=u, setting=c["setting"])
        if not b:
            rows.append(dict(base, feasible=False))
            continue
        meas = c["gpu_measured_tok_s"] > 0
        f_fav = 1.0 if meas else (qf.get(u, 1) if c["model"] == "qwen35_397b" else ds.get(u, 1.0))
        f_str = 1.0 if meas else max(ds.get(u, 1.0), qf.get(u, 1.0))
        gpu_fav = max(c["gpu_tok_s"], c["gpu_model_tok_s"] * f_fav)
        gpu_str = max(c["gpu_tok_s"], c["gpu_model_tok_s"] * f_str)
        gp = c["gpu_price_usd"]
        ch_k = b["tok_s"] / b["price_usd"]
        parts = {k[4:]: v for k, v in b.items() if k.startswith("usd_")}
        top = sorted(parts.items(), key=lambda kv: -kv[1])[:3]
        rows.append(dict(
            base, feasible=True, gpu_source="measured+model" if meas else "model only",
            gpu_tok_s=round(gpu_fav), gpu_draft=c.get("gpu_draft"), chassis_tok_s=round(b["tok_s"]),
            chassis_price_usd=b["price_usd"], chassis_kw=b["power_kw"], chassis_draft=b.get("draft", 0),
            ratio_gpu_favourable=round(ch_k / (gpu_fav / gp), 2),
            ratio_gpu_strongest=round(ch_k / (gpu_str / gp), 2),
            throughput_ratio=round(b["tok_s"] / gpu_fav, 2),
            tok_s_per_kw_ratio=round(b["tok_s"] / b["power_kw"] / (gpu_fav / GPU_KW), 2),
            ratio_4yr_cost=round((b["tok_s"] / (b["price_usd"] + b["power_kw"] * PER_KW_4YR))
                                 / (gpu_fav / (gp + GPU_KW * PER_KW_4YR)), 2),
            **{f"ratio_4yr_cost_nre_{n // 1000}k": round((b["tok_s"] / (b["price_usd"] + b["power_kw"] * PER_KW_4YR + NRE_USD / n))
                                                          / (gpu_fav / (gp + GPU_KW * PER_KW_4YR)), 2) for n in VOLUMES},
            design=f"{b['chips']} chips x {b['units']} {b['mem']} x {b['cap_gb']:g} GB, {b['flop_per_byte']:g} FLOP/B, "
                   f"{b['lanes']} lanes, die {b['die_mm2']:.0f} mm2",
            layout=f"width {b['width']}, ep {b['ep']}, dp-attn {b['dpattn']}, attn-tp {b['attn_tp']}, pp {b['pp']}, "
                   f"draft {b.get('draft', 0)}",
            top_costs="; ".join(f"{k} ${v / 1e3:.0f}k" for k, v in top),
            step_ms=f"expert {b.get('ms_expert')}, nonexpert {b.get('ms_nonexpert')}, attn {b.get('ms_attn')}, "
                    f"comm {b.get('ms_comm')}, fixed {b.get('ms_fixed')}, draft {b.get('ms_draft')}"))
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(R / "analysis.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print("DeepSeek B300 factors (MTP frontier / model)", ds, "Qwen3.5 GB300 factors", qf)
    for r in sorted(rows, key=lambda r: (r["model"], r["setting"], r["tok_s_user"])):
        if r.get("feasible"):
            print(f"{r['model'][:11]:11} {r['tok_s_user']:3} {r['setting'][:22]:22} fav {r['ratio_gpu_favourable']:5.2f} "
                  f"strong {r['ratio_gpu_strongest']:5.2f} thr {r['throughput_ratio']:5.2f} kW {r['tok_s_per_kw_ratio']:5.2f} "
                  f"4yr {r['ratio_4yr_cost']:5.2f} d={r['chassis_draft']}/{r['gpu_draft']} | {r['design']}")
        else:
            print(f"{r['model'][:11]:11} {r['tok_s_user']:3} {r['setting'][:22]:22} INFEASIBLE")

    # Fixed design vs per-case best.
    fx = {(j["model"], j["tok_s_user"], j["setting"]): j for j in
          (json.loads(open(f).read()) for f in glob.glob(str(R / "fixed" / "*.json")))}
    if fx:
        out = []
        for r in rows:
            j = fx.get((r["model"], r["tok_s_user"], r["setting"]))
            if not j:
                continue
            row = j["row"] or {}
            keep = (row.get("tok_s_per_kusd") / (r["chassis_tok_s"] / r["chassis_price_usd"] * 1e3)
                    if r.get("feasible") and row.get("tok_s") else 0.0)
            out.append(dict(model=r["model"], tok_s_user=r["tok_s_user"], setting=r["setting"],
                            fixed_feasible=j["feasible"], fixed_over_best=round(keep, 3),
                            fixed_ratio_gpu_favourable=round(keep * r["ratio_gpu_favourable"], 2) if r.get("feasible") else "",
                            best_ratio_gpu_favourable=r.get("ratio_gpu_favourable", ""), fixed_design=j["design"]))
        with open(R / "fixed_vs_best.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0]))
            w.writeheader()
            w.writerows(out)
        ks = [o["fixed_over_best"] for o in out if o["fixed_feasible"]]
        print(f"fixed design: {len(ks)}/{len(out)} feasible; median kept {statistics.median(ks):.2f}, min {min(ks):.2f}")


if __name__ == "__main__":
    main()

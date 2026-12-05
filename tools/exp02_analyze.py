"""EXP02 analysis: ratios with and without the GPU-favourable correction, cost breakdowns, verdict inputs.

For models with no measured B300 decode run (all but DeepSeek-R1), the GPU side is model-only. Near the knee the
calibrated model under-predicts measured B300 throughput (DeepSeek-R1: measured / model = 1.27 at 20, 1.58 at 35,
1.76 at 50 tok/s per user). The "GPU-favourable" ratio multiplies the model-only GPU throughput by DeepSeek's factor
at the same speed, so that a model error cannot flatter the chassis. Writes results/EXP02/analysis.csv.
"""
from __future__ import annotations

import csv
import glob
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
CASES = ROOT / "results" / "EXP02" / "cases"
OUT = ROOT / "results" / "EXP02" / "analysis.csv"
# Four-year running cost per kW of IT load [estimate, review 1 finding 2]: electricity $0.08/kWh x PUE 1.2 x 35,040 h
# = $3,364; facility capital ~$11k/kW amortised over 15 years, 4 of them = $2,933.
PER_KW_4YR = 3364 + 2933
GPU_KW = 14.0
# Design, masks, IP and software for a new decode chip [estimate, review 1 finding 3], spread over chassis sold.
NRE_USD = 250e6
VOLUMES = (2000, 10000)


def main():
    cases = [json.loads(open(f).read()) for f in sorted(glob.glob(str(CASES / "*.json")))]
    corr = {c["tok_s_user"]: c["model_correction"] for c in cases if c["model"] == "deepseek_v3" and c["setting"] == "base"}
    rows = []
    for c in cases:
        b = c["best"]
        if not b:
            rows.append(dict(model=c["model"], tok_s_user=c["tok_s_user"], setting=c["setting"], feasible=False))
            continue
        gpu_meas = c["gpu_measured_tok_s"] > 0
        gpu_fav = c["gpu_tok_s"] if gpu_meas else c["gpu_model_tok_s"] * corr.get(c["tok_s_user"], 1.0)
        gpu_per_k = c["gpu_tok_s"] / c["gpu_price_usd"] * 1e3
        gpu_fav_per_k = gpu_fav / c["gpu_price_usd"] * 1e3
        parts = {k[4:]: v for k, v in b.items() if k.startswith("usd_")}
        top = sorted(parts.items(), key=lambda kv: -kv[1])[:3]
        rows.append(dict(
            model=c["model"], tok_s_user=c["tok_s_user"], setting=c["setting"], feasible=True,
            gpu_source="measured+model" if gpu_meas else "model only",
            gpu_tok_s=round(c["gpu_tok_s"]), gpu_tok_s_favourable=round(gpu_fav),
            chassis_tok_s=round(b["tok_s"]), chassis_price_usd=b["price_usd"], chassis_kw=b["power_kw"],
            ratio=round(b["tok_s_per_kusd"] / gpu_per_k, 2),
            ratio_gpu_favourable=round(b["tok_s_per_kusd"] / gpu_fav_per_k, 2),
            ratio_symmetric_upper_bound=round(b["tok_s_per_kusd"] * c["model_correction"] / gpu_per_k, 2) if gpu_meas else "",
            throughput_ratio=round(b["tok_s"] / c["gpu_tok_s"], 2),
            tok_s_per_kw_ratio=round(b["tok_s"] / b["power_kw"] / (gpu_fav / GPU_KW), 2),
            ratio_4yr_cost=round((b["tok_s"] / (b["price_usd"] + b["power_kw"] * PER_KW_4YR))
                                 / (gpu_fav / (c["gpu_price_usd"] + GPU_KW * PER_KW_4YR)), 2),
            **{f"ratio_4yr_cost_nre_{n // 1000}k": round((b["tok_s"] / (b["price_usd"] + b["power_kw"] * PER_KW_4YR + NRE_USD / n))
                                                          / (gpu_fav / (c["gpu_price_usd"] + GPU_KW * PER_KW_4YR)), 2)
               for n in VOLUMES},
            design=f"{b['chips']} chips x {b['units']} {b['mem']} x {b['cap_gb']:g} GB, {b['flop_per_byte']:g} FLOP/B, "
                   f"{b['lanes']} lanes, die {b['die_mm2']:.0f} mm2{' (pad-limited)' if b.get('pad_limited') else ''}",
            layout=f"width {b['width']}, ep {b['ep']}, dp-attn {b['dpattn']}, attn-tp {b['attn_tp']}, pp {b['pp']}",
            mem_tb=b["mem_tb"], bw_tbs=b["bw_tbs"],
            top_costs="; ".join(f"{k} ${v/1e3:.0f}k" for k, v in top),
            best_lpddr5x=round(c["best_by_mem"]["lpddr5x"]["tok_s_per_kusd"] / gpu_per_k, 2) if "lpddr5x" in c["best_by_mem"] else "",
            best_ddr5=round(c["best_by_mem"]["ddr5_rdimm"]["tok_s_per_kusd"] / gpu_per_k, 2) if "ddr5_rdimm" in c["best_by_mem"] else "",
            best_socamm2=round(c["best_by_mem"]["socamm2"]["tok_s_per_kusd"] / gpu_per_k, 2) if "socamm2" in c["best_by_mem"] else "",
            step_ms=f"expert {b.get('ms_expert')}, nonexpert {b.get('ms_nonexpert')}, attn {b.get('ms_attn')}, "
                    f"comm {b.get('ms_comm')}, fixed {b.get('ms_fixed')}"))
    keys = sorted({k for r in rows for k in r}, key=lambda k: list(rows[0]).index(k) if k in rows[0] else 99)
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    print("corrections", corr)
    for r in rows:
        if r.get("feasible") and r["setting"] in ("base", "reference", "sober", "optimistic_overheads", "as_measured_rtx_pro"):
            print(f"{r['model'][:11]:11} {r['tok_s_user']:3} {r['setting'][:20]:20} fav {r['ratio_gpu_favourable']:5.2f} "
                  f"4yr {r['ratio_4yr_cost']:5.2f} nre2k {r['ratio_4yr_cost_nre_2k']:5.2f} nre10k {r['ratio_4yr_cost_nre_10k']:5.2f} "
                  f"thr {r['throughput_ratio']:5.2f} perkW {r['tok_s_per_kw_ratio']:5.2f} {r['gpu_source']:15} | {r['top_costs']}")


if __name__ == "__main__":
    main()

"""EXP04 analysis (experiments/EXP04_chassis_inputs_v3.md): v3 inputs vs EXP03 (v2), attribution, other models.
Ratios are chassis ÷ HGX B300 tokens/s per dollar of capital (as EXP03's headline), plus throughput, per kW and
four-year cost. Model-only GPU cases use EXP03's GPU-favourable rule (DeepSeek's measured ÷ model factor; Qwen3.5 its own).
Writes results/EXP04/analysis.csv, attribution.csv, summary.json and slide_rows.json.
Usage: python3 -B tools/exp04_analyze.py [results/EXP06/run]   (EXP06 adds the symmetric ratio: chassis throughput
       x the GPU's measured / model factor at the same speed, i.e. the model error treated as shared)
"""
from __future__ import annotations

import csv
import glob
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from exp03_analyze import GPU_KW, PER_KW_4YR, qwen_factors  # noqa: E402

R4, R3 = ROOT / "results" / "EXP04", ROOT / "results" / "EXP03"
if len(sys.argv) > 1:
    R4 = (ROOT / sys.argv[1]).resolve()


def load(d):
    return {(c["model"], c["tok_s_user"], c["setting"]): c
            for c in (json.loads(open(f).read()) for f in sorted(glob.glob(str(d / "cases" / "*.json"))))}


def ratios(c, ds_factor, qf):
    b = c["best"]
    if not b:
        return None
    u = c["tok_s_user"]
    meas = c["gpu_measured_tok_s"] > 0
    f = 1.0 if meas else (max(ds_factor.get(u, 1.0), qf.get(u, 1.0)) if c["model"] == "qwen35_397b" else ds_factor.get(u, 1.0))
    gpu = max(c["gpu_tok_s"], c["gpu_model_tok_s"] * f)
    gp = c["gpu_price_usd"]
    sym = ds_factor.get(u, 1.0) if not meas else c["model_correction"]
    return dict(per_usd=b["tok_s"] / b["price_usd"] / (gpu / gp), throughput=b["tok_s"] / gpu,
                symmetric_per_usd=b["tok_s"] * sym / b["price_usd"] / (gpu / gp), symmetric_throughput=b["tok_s"] * sym / gpu,
                gpu_factor=sym,
                per_kw=b["tok_s"] / b["power_kw"] / (gpu / GPU_KW),
                four_year=(b["tok_s"] / (b["price_usd"] + b["power_kw"] * PER_KW_4YR)) / (gpu / (gp + GPU_KW * PER_KW_4YR)),
                gpu_tok_s=gpu, gpu_source="measured+model" if meas else "model only",
                design=f"{b['chips']} chips x {b['units']} {b['mem']} x {b['cap_gb']:g} GB, {b['flop_per_byte']:g} FLOP/B, "
                       f"{b['lanes']} lanes", bw_tbs=b["bw_tbs"], price_usd=b["price_usd"], power_kw=b["power_kw"],
                draft=b.get("draft", 0), comm_ms=b.get("ms_comm"), attn_ms=b.get("ms_attn"),
                fabric_usd=b.get("usd_fabric"))


def main():
    v3, v2 = load(R4), load(R3)
    ds3 = {u: c["model_correction"] for (m, u, s), c in v2.items() if m == "deepseek_v3" and s == "base"}
    ds_own = {u: c["model_correction"] for (m, u, s), c in v3.items() if m == "deepseek_v3" and s == "base"}
    if R4 != ROOT / "results" / "EXP04" and ds_own:     # EXP06: its own (corrected-frontier) DeepSeek factors
        ds3 = ds_own
    qf = qwen_factors()
    rows = []
    for key in sorted(v3):
        m, u, s = key
        r3 = ratios(v3[key], ds3, qf)
        old_key = (m, u, s if s != "optimistic_overheads" else "optimistic_overheads")
        r2 = ratios(v2[old_key], ds3, qf) if old_key in v2 else None
        row = dict(model=m, tok_s_user=u, setting=s, feasible=r3 is not None)
        if r3:
            row.update({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r3.items()})
        if r2:
            row.update(exp03_per_usd=round(r2["per_usd"], 3), exp03_throughput=round(r2["throughput"], 3))
        rows.append(row)
    keys = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(R4 / "analysis.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    attr = []
    for k in ["v2", "compute_energy", "gddr7_30", "serdes", "lpddr_shoreline", "grid"]:
        fs = glob.glob(str(R4 / "attr" / k / "cases" / "deepseek_v3_fp4_35_gpu_equal_overheads.json"))
        if fs:
            r = ratios(json.loads(open(fs[0]).read()), ds3, qf)
            attr.append(dict(change=k, per_usd=round(r["per_usd"], 3), throughput=round(r["throughput"], 3),
                             design=r["design"]))
    v3h = v3.get(("deepseek_v3", 35, "gpu_equal_overheads"))
    if v3h:
        r = ratios(v3h, ds3, qf)
        attr.append(dict(change="v3 (all changes)", per_usd=round(r["per_usd"], 3), throughput=round(r["throughput"], 3),
                         design=r["design"]))
    with open(R4 / "attribution.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["change", "per_usd", "throughput", "design"])
        w.writeheader()
        w.writerows(attr)
    print("ATTRIBUTION (DeepSeek-R1, 35 tok/s per user, GPU-equal overheads, starting from v2):")
    for a in attr:
        print(f"  {a['change']:18s} {a['per_usd']:.3f}  thr {a['throughput']:.3f}  {a['design']}")
    print("\nCASES (v3 per $ / EXP03 per $ / throughput / 4-year):")
    for r in rows:
        if r["feasible"]:
            print(f"  {r['model']:14s} {r['tok_s_user']:3d} {r['setting']:22s} {r['per_usd']:.2f} / {r.get('exp03_per_usd', float('nan')):.2f}"
                  f" / {r['throughput']:.2f} / {r['four_year']:.2f}  sym {r['symmetric_per_usd']:.2f} ({r['symmetric_throughput']:.2f})"
                  f"  {r['design']}  d{r['draft']}")
        else:
            print(f"  {r['model']:14s} {r['tok_s_user']:3d} {r['setting']:22s} infeasible")
    json.dump(dict(rows=rows, attribution=attr), open(R4 / "summary.json", "w"), indent=1)


if __name__ == "__main__":
    main()

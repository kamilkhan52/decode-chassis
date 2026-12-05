"""EXP07 analysis, as fixed in experiments/EXP07_mla_kernel_maturity.md ("Analysis").

Inputs: results/EXP07/gpu/<device>/{meta.json,correctness.json,cases.jsonl} (copied from Cashew) and
results/EXP07/eta/summary.json (part A). Output: results/EXP07/analysis.json and a printed summary.
"""
from __future__ import annotations

import json
import pathlib
import statistics as st

ROOT = pathlib.Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "EXP07"
HEAD_CTX = 8192
CHASSIS_B, GPU_B = (32, 64), (128, 256)
TOL = 0.05
ETA_FIT = 0.318            # EXP01 fitted attention efficiency (Blackwell, mostly TensorRT-LLM)
ETA_HOPPER = 0.60          # EXP01 fitted Hopper attention efficiency
ETA_MEM = 0.76             # EXP01 fitted memory efficiency


def model_ratio_q4_q1(meta, eta_c):
    """Model's t(q_len 4) / t(q_len 1) per sequence at 8k context (model/gpu_step.py attention term, BF16)."""
    byts = HEAD_CTX * 576 * 2
    fl = 128 * HEAD_CTX * (2 * 576 + 2 * 512)
    t = lambda q: max(byts / (meta["spec_bw"] * ETA_MEM), q * fl / (meta["spec_bf16_flops"] * eta_c))  # noqa: E731
    return t(4) / t(1)


def load(dev_dir: pathlib.Path):
    meta = json.loads((dev_dir / "meta.json").read_text())
    corr = json.loads((dev_dir / "correctness.json").read_text())
    rc = dev_dir / "flashmla_recheck.json"       # deviation: FlashMLA's first check used the wrong softmax scale
    if rc.exists():
        r = json.loads(rc.read_text())
        corr.update({f"flashmla_sq{q}": r[f"flashmla_sq{q}_scale_passed"] for q in (1, 2, 3, 4)})
    bad = {k.rsplit("_sq", 1)[0] for k, v in corr.items() if not isinstance(v, (int, float)) or v > TOL}
    cases = [json.loads(x) for x in (dev_dir / "cases.jsonl").read_text().splitlines()]
    cases = [c for c in cases if "t_us" in c and c["kernel"] not in bad]
    return meta, corr, bad, cases


def per_device(dev_dir: pathlib.Path):
    meta, corr, bad, cases = load(dev_dir)
    cell = {}
    for c in cases:
        cell.setdefault((c["B"], c["ctx"], c["sq"]), {})[c["kernel"]] = c
    rows = []
    for (B, ctx, sq), ks in sorted(cell.items()):
        if "triton_generic" not in ks:
            continue
        best_k = min(ks, key=lambda k: ks[k]["t_us"])
        rows.append(dict(B=B, ctx=ctx, sq=sq, best=best_k, t_best_us=ks[best_k]["t_us"],
                         t_generic_us=ks["triton_generic"]["t_us"], R=ks[best_k]["t_us"] / ks["triton_generic"]["t_us"],
                         eta_c_best=ks[best_k]["eta_c_spec"], eta_c_best_gemm=ks[best_k]["eta_c_gemm"],
                         eta_m_best=ks[best_k]["eta_m_spec"], eta_c_generic=ks["triton_generic"]["eta_c_spec"],
                         all={k: round(v["t_us"], 1) for k, v in ks.items()}))
    head = [r for r in rows if r["ctx"] == HEAD_CTX and r["B"] in CHASSIS_B + GPU_B]
    med = lambda xs: round(st.median(xs), 3) if xs else None  # noqa: E731
    out = dict(device=meta["device"], excluded_kernels=sorted(bad), correctness=corr,
               gemm_bf16_tflops=round(meta["gemm_bf16_flops"] / 1e12, 1), copy_gbs=round(meta["copy_bw"] / 1e9, 1),
               R_headline=med([r["R"] for r in head]),
               R_chassis_cells=med([r["R"] for r in head if r["B"] in CHASSIS_B]),
               R_gpu_cells=med([r["R"] for r in head if r["B"] in GPU_B]),
               R_by_sq={sq: med([r["R"] for r in head if r["sq"] == sq]) for sq in (1, 2, 3, 4)},
               best_kernel_counts={k: sum(r["best"] == k for r in head) for k in {r["best"] for r in head}},
               eta_c_best_headline=med([r["eta_c_best"] for r in head]),
               eta_c_best_headline_vs_gemm=med([r["eta_c_best_gemm"] for r in head]),
               eta_c_generic_headline=med([r["eta_c_generic"] for r in head]))
    q = {}
    for r in head:
        q.setdefault(r["B"], {})[r["sq"]] = r["t_best_us"]
    ratios = [v[4] / v[1] for v in q.values() if 1 in v and 4 in v]
    out["draft_depth_ratio_best"] = med(ratios)
    eta_model = ETA_HOPPER if meta["cc"][0] == 9 else ETA_FIT
    out["draft_depth_ratio_model"] = round(model_ratio_q4_q1(meta, eta_model), 3)
    out["rows"] = rows
    return out


def interp(rows, setting, eta):
    pts = sorted((r["eta_attn"], r["per_usd"], r["throughput"]) for r in rows if r["setting"] == setting and r["per_usd"])
    for (e0, p0, t0), (e1, p1, t1) in zip(pts, pts[1:]):
        if e0 <= eta <= e1:
            w = (eta - e0) / (e1 - e0)
            return round(p0 + w * (p1 - p0), 3), round(t0 + w * (t1 - t0), 3)
    return None, None


def main():
    devs = [per_device(d) for d in sorted((RES / "gpu").iterdir()) if (d / "cases.jsonl").exists()]
    res = dict(devices=devs)
    part_a = RES / "eta" / "summary.json"
    h100 = next((d for d in devs if "H100" in d["device"]), None)
    if part_a.exists():
        rows = json.loads(part_a.read_text())
        res["part_a"] = rows
        if h100 and h100["R_headline"]:
            eta_new = round(h100["R_headline"] * ETA_FIT, 4)
            res["eta_new"] = eta_new
            res["new_chip"] = {s: interp(rows, s, eta_new) for s in ("gpu_equal_overheads", "reference")}
        for d in devs:
            if d["R_headline"]:
                d["new_chip_if_this_R"] = {s: interp(rows, s, d["R_headline"] * ETA_FIT)
                                           for s in ("gpu_equal_overheads", "reference")}
    (RES / "analysis.json").write_text(json.dumps(res, indent=1))
    for d in devs:
        print({k: v for k, v in d.items() if k not in ("rows", "correctness")})
    print({k: v for k, v in res.items() if k not in ("devices", "part_a")})


if __name__ == "__main__":
    main()

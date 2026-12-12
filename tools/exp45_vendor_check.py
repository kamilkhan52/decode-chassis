"""EXP45 review check (b), part 2: is the B300 Qwen3-235B reference consistent with NVIDIA's published numbers?

The evaluator's B300 Qwen3 reference (FP8, 35 tok/s per user, 8k/1k) is our step model raised by DeepSeek-R1's measured
÷ model factor (no public measured Qwen3 B300 frontier exists). NVIDIA's TensorRT-LLM 1.2.1 perf page gives B300 output
tok/s per GPU for both models in one benchmark (trtllm-bench throughput, FP4, DEP4, max load, prefill on the same GPUs,
no MTP). Its absolute levels are not comparable with a disaggregated decode reference (prefill shares the GPUs, the
configs are "not peak"), but within one benchmark the Qwen3 ÷ R1 ratio is. Method:
  1. our model's decode-only maximum throughput per GPU (FP4, no MTP, layouts of at most 4 GPUs as DEP4) for both models
     at the page's lengths;
  2. prefill FLOPs per output token from each model's shape (2 x active params x input + causal attention);
  3. fit two shared constants on the R1 column only, vendor = 1 / (1 / (eta x decode_model) + prefill_flops / F);
  4. predict the Qwen3 column with the same constants; vendor ÷ predicted > 1 means the GPU does relatively better on
     Qwen3 than our model says, so the R1-derived factor understates the B300 on Qwen3 (the chassis is flattered).
Also reports the plain decode-dominated ratio check at 1k/8k and 1k/32k (prefill < ~3 % of GPU time there).
Output: results/EXP45/vendor_check.json.  Run: python3 -B tools/exp45_vendor_check.py
"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from model import arch  # noqa: E402
from model import gpu_step as G  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402

SRC = "https://nvidia.github.io/TensorRT-LLM/1.2.1/developer-guide/perf-overview.html"
# [vendor spec] B300 (beta) DEP4 FP4, output tok/s per GPU (page last updated 2026-04-16, commit 376f7e1)
VENDOR = {"deepseek_v3": {(1024, 1024): 6046, (1024, 8192): 6235, (1024, 32768): 2177, (8192, 1024): 1489},
          "qwen3_235b": {(1024, 1024): 8143, (1024, 8192): 4938, (1024, 32768): 1922, (8192, 1024): 1730,
                         (32768, 1024): 383}}
VENDOR_B200 = {"deepseek_v3": {(1024, 1024): 5757, (1024, 8192): 4228, (1024, 32768): 1472, (8192, 1024): 1176},
               "qwen3_235b": {(1024, 1024): 6423, (1024, 8192): 3881, (1024, 32768): 1216, (8192, 1024): 1518,
                              (32768, 1024): 326}}


def prefill_flops(m: dict, isl: int) -> float:
    p = arch.params(m)
    lin = 2 * p.active * isl
    if m["attention"] == "mla":
        dqk, dv = m["qk_nope_head_dim"] + m["qk_rope_head_dim"], m["v_head_dim"]
    else:
        dqk = dv = m["head_dim"]
    att = m["layers"] * isl * isl * m["q_heads"] * (dqk + dv)     # causal: QK^T and PV, 2 FLOPs x isl^2 / 2 each
    return lin + att


def decode_max(model: str, isl: int, osl: int, P) -> dict:
    dom = G.HW["b300"].get("nvl_domain", 8)
    G.HW["b300"]["nvl_domain"] = 4                               # DEP4 as on the page
    try:
        r = best_at_target("b300", model, "fp4", isl + osl / 2, isl + osl, 1.0, P, mtp=False)   # TPOT <= 1 s: max load
    finally:
        G.HW["b300"]["nvl_domain"] = dom
    return r


def main():
    W = arch.load_workloads()["models"]
    P = fitted_params()
    rows = {}
    for mk, tab in VENDOR.items():
        m = W[mk]
        for (isl, osl), v in tab.items():
            d = decode_max(mk, isl, osl, P)
            rows[f"{mk}|{isl}/{osl}"] = dict(model=mk, isl=isl, osl=osl, vendor=v, vendor_b200=VENDOR_B200[mk][(isl, osl)],
                                             decode_model=d["tok_s_gpu"], layout=f"tp{d['tp']} ep{d['ep']} dp={d['dpattn']}",
                                             batch=d["batch"], kv_limited=d["kv_limited"], tok_s_user=d["tok_s_user"],
                                             prefill_flops_per_out_tok=prefill_flops(m, isl) / osl)
    # Fit eta and F on R1 (least squares in log space over a grid; two parameters, four points).
    r1 = [r for r in rows.values() if r["model"] == "deepseek_v3"]

    def pred(r, eta, F):
        return 1 / (1 / (eta * r["decode_model"]) + r["prefill_flops_per_out_tok"] / F)

    best = None
    for i in range(1, 301):
        eta = i / 100
        for j in range(1, 401):
            F = j * 0.05e15
            e = sum(math.log(pred(r, eta, F) / r["vendor"]) ** 2 for r in r1)
            if best is None or e < best[0]:
                best = (e, eta, F)
    _, eta, F = best
    for r in rows.values():
        r["predicted"] = pred(r, eta, F)
        r["vendor_over_predicted"] = r["vendor"] / r["predicted"]
        r["prefill_share_of_time"] = (r["prefill_flops_per_out_tok"] / F) / (1 / r["predicted"])
        r["vendor_over_decode_model"] = r["vendor"] / r["decode_model"]
    # Plain decode-dominated ratio check: (Qwen3 ÷ R1) vendor against model, same lengths.
    ratio = {}
    for L in ("1024/1024", "1024/8192", "1024/32768", "8192/1024"):
        q, d = rows[f"qwen3_235b|{L}"], rows[f"deepseek_v3|{L}"]
        ratio[L] = dict(vendor_b300=q["vendor"] / d["vendor"], vendor_b200=q["vendor_b200"] / d["vendor_b200"],
                        model_decode=q["decode_model"] / d["decode_model"],
                        vendor_over_model=(q["vendor"] / d["vendor"]) / (q["decode_model"] / d["decode_model"]))
    q_res = [r["vendor_over_predicted"] for r in rows.values() if r["model"] == "qwen3_235b"]
    out = dict(source=SRC, provenance="[vendor spec] page numbers; [model] model/gpu_baseline.py decode, prefill FLOPs from data/workloads.yaml",
               fit_on_r1=dict(eta=eta, F_flops=F, r1_residuals={k: v["vendor_over_predicted"] for k, v in rows.items() if v["model"] == "deepseek_v3"}),
               qwen3_vendor_over_predicted=dict(min=min(q_res), max=max(q_res), geomean=math.exp(sum(map(math.log, q_res)) / len(q_res))),
               ratio_check=ratio, rows=rows)
    (ROOT / "results/EXP45/vendor_check.json").write_text(json.dumps(out, indent=1))
    print(f"fit on R1: eta={eta:.2f} F={F/1e15:.2f} PFLOP/s")
    for k, r in rows.items():
        print(f"{k:22s} vendor {r['vendor']:6d} decode_model {r['decode_model']:7.0f} ({r['layout']}, B={r['batch']:.0f}, "
              f"{r['tok_s_user']:.1f} tok/s/user) pred {r['predicted']:6.0f} vendor/pred {r['vendor_over_predicted']:.2f} "
              f"prefill share {r['prefill_share_of_time']:.2f}")
    for L, v in ratio.items():
        print(L, {k: round(x, 3) for k, x in v.items()})
    print("Qwen3 vendor ÷ predicted:", out["qwen3_vendor_over_predicted"])


if __name__ == "__main__":
    main()

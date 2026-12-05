#!/usr/bin/env python3
"""Slide: how much compute decode needs per byte, by model (writes vault slide 07_compute_need.html)."""
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import yaml  # noqa: E402

from model.decode_step import W, attention_intensity, best_throughput, step_bytes, step_flops  # noqa: E402

OUT = pathlib.Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis/deck/slides/07_compute_need.html")
S = yaml.safe_load((ROOT / "data" / "specs.yaml").read_text())["gpu_systems"]["hgx_b300"]
BW = S["hbm_bw_total_tbs"]["value"] * 1e12
CAP = S["hbm_total_tb"]["value"] * 1e12
FP8 = S["fp8_dense_pflops_total"]["value"] * 1e15
commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
NAMES = {"llama31_70b": "Llama-3.1-70B", "llama31_405b": "Llama-3.1-405B", "deepseek_v3": "DeepSeek-V3 / R1",
         "kimi_k2": "Kimi K2", "qwen3_235b": "Qwen3-235B-A22B", "gpt_oss_120b": "gpt-oss-120b"}
rows = []
for k, name in NAMES.items():
    m = W["models"][k]
    r = best_throughput(k, 8192, BW, CAP, 0.05)
    B = r["batch"]
    s, f = step_bytes(k, B, 8192), step_flops(k, B, 8192)
    need = f / 0.05
    att = "MLA (compressed latent)" if m["attention"] == "mla" else "grouped-query"
    rows.append(f"<tr><td>{name}</td><td>{att}</td><td class='n'>{attention_intensity(k):.0f}</td>"
                f"<td class='n'>{B:,}</td><td class='n'>{f/s.bytes:.0f}</td><td class='n'>{need/1e15:.1f}</td>"
                f"<td class='n'>{need/FP8*100:.0f} %</td></tr>")
html = f"""<section class="slide" id="compute-need">
<h2>Light compute is enough for grouped-query mixture-of-experts models; MLA and large dense models need much more</h2>
<p>For each model, the table takes the largest batch an HGX B300-sized memory (64 TB/s, 2.1 TB) can serve at 50 ms per token with 8k-token contexts, and counts the arithmetic that batch needs. Grouped-query models need 6–39 % of a B300's dense FP8 compute. DeepSeek-V3 uses multi-head latent attention (MLA): every query head attends over a shared 576-value latent, so decode does about 480 operations per byte of KV cache <span class="tag">model</span>. A chassis built for it needs roughly GPU-class compute per byte, which removes much of the cost advantage of modest chips. Kimi K2 has half as many heads and needs half as much.</p>
<div class="scroll"><table>
<tr><th>Model</th><th>Attention type</th><th class="n">Attention operations per KV byte</th><th class="n">Batch at 50 ms</th><th class="n">Operations per byte read, whole step</th><th class="n">Compute needed (PFLOP/s)</th><th class="n">Share of HGX B300 dense FP8 (36 PFLOP/s)</th></tr>
{''.join(rows)}
</table></div>
<p><b>What this means:</b> the chassis's compute per byte read must be sized per model family. An HGX B300 has about 560 dense FP8 operations per byte of bandwidth. Grouped-query mixture-of-experts models (Qwen3, gpt-oss) and Llama-70B need 80–120, a fifth of that or less. Large dense models at large batch need about 330, and MLA models 240–500. A dense 405B model is also hard for this reason. Phase 2 will treat this as a design axis, with attention on a separate, compute-richer tier as one option.</p>
<p class="src">Operations counted as 2 × active parameters per token plus attention: 4 × heads × head size per context token for grouped-query attention, and 2 × heads × (512 + 64) + 2 × heads × 512 for weight-absorbed MLA (the FlashMLA form). FP8 weights and KV, uniform expert routing. model/decode_step.py, commit {commit} <span class="tag">model</span>. HGX B300 bandwidth, capacity and dense FP8 (72 PFLOP/s with sparsity, halved) from NVIDIA's HGX page and SemiAnalysis InferenceX, accessed 2026-12-04 <span class="tag">vendor spec</span>.</p>
</section>
"""
OUT.write_text(html)
print("wrote", OUT)

"""Memory-side decode step model (first version; Plan 2.1 groundwork).

One decode step for a batch of B sequences, each with `ctx` tokens of context, reads:
  * every non-expert weight once (attention, dense FFN, shared experts, router, LM head);
  * each routed expert that at least one token in the batch selects, once per MoE layer;
  * each sequence's KV cache once.
With uniform, independent routing, the expected number of distinct experts touched per MoE layer
is E * (1 - (1 - k/E)^B).  Real routing is skewed, which touches fewer experts (better for us);
uniform is the conservative assumption for the memory side.

Step time = bytes / (bandwidth x efficiency).  Per-user speed = 1 / step time.
This version ignores compute, interconnect and parallel mapping; those come in later 2.1 work.
"""
from __future__ import annotations

from dataclasses import dataclass

from model.arch import kv_bytes_per_token, load_workloads, params

W = load_workloads()


@dataclass
class Step:
    batch: int
    weight_bytes: float
    kv_bytes: float

    @property
    def bytes(self) -> float:
        return self.weight_bytes + self.kv_bytes


def distinct_experts(E: int, k: int, B: int) -> float:
    return E * (1.0 - (1.0 - k / E) ** B)


def step_bytes(model_key: str, batch: int, ctx: int, precision: str = "fp8", kv_precision: str = "fp8") -> Step:
    m = W["models"][model_key]
    p = params(m)
    prec = precision if precision in m.get("deploy_precisions", []) else m["native_precision"]
    bpp = W["precisions_bytes_per_param"][prec]
    w = p.non_expert
    if m["type"] == "moe":
        d = distinct_experts(m["routed_experts"], m["active_experts"], batch)
        w += p.n_moe_layers * d * p.expert_params
    kv = batch * ctx * kv_bytes_per_token(m, W["kv_precisions_bytes"][kv_precision], ctx)
    return Step(batch, w * bpp, kv)


def total_bytes_resident(model_key: str, batch: int, ctx: int, precision: str = "fp8",
                         kv_precision: str = "fp8") -> float:
    """Capacity needed: all weights plus the KV cache of every sequence in the batch."""
    m = W["models"][model_key]
    prec = precision if precision in m.get("deploy_precisions", []) else m["native_precision"]
    wbytes = params(m).total * W["precisions_bytes_per_param"][prec]
    return wbytes + batch * ctx * kv_bytes_per_token(m, W["kv_precisions_bytes"][kv_precision], ctx)


def best_throughput(model_key: str, ctx: int, bw_bytes_s: float, cap_bytes: float, tpot_s: float,
                    eff: float = 0.7, precision: str = "fp8", bmax: int = 8192) -> dict:
    """Largest batch that meets the per-user target `tpot_s` and fits in capacity (memory side only).

    Returns the batch, aggregate decode tokens/s, and which limit bound it. If even batch 1 misses the
    target, returns batch 0 and the best achievable per-user speed.
    """
    best = None
    limit = "batch cap"
    for B in range(1, bmax + 1):
        s = step_bytes(model_key, B, ctx, precision)
        t = s.bytes / (bw_bytes_s * eff)
        if t > tpot_s:
            limit = "bandwidth (per-user speed)"
            break
        if total_bytes_resident(model_key, B, ctx, precision) > cap_bytes:
            limit = "capacity"
            break
        best = (B, t)
    if best is None:
        s1 = step_bytes(model_key, 1, ctx, precision)
        return dict(batch=0, tok_s=0.0, limit="cannot reach per-user target even at batch 1",
                    max_user_tok_s=bw_bytes_s * eff / s1.bytes)
    B, t = best
    return dict(batch=B, tok_s=B / tpot_s, step_ms=t * 1e3, limit=limit)


# ----------------------------------------------------------------------------------------------
# Compute side (FLOPs per step).  Matmul FLOPs = 2 x params touched per token.  Attention FLOPs per
# token per context token per layer:
#   GQA/MHA: 4 x q_heads x head_dim         (QK^T and AV)
#   MLA (weight-absorbed decode, as in FlashMLA): 2 x q_heads x (kv_lora + rope) + 2 x q_heads x kv_lora
# The absorbed form attends over the compressed latent, which is why MLA decode does many FLOPs per KV byte.

def attn_flops_per_token(model_key: str, ctx: int) -> float:
    m = W["models"][model_key]
    L = m["layers"]
    if m["attention"] == "mla":
        per = 2 * m["q_heads"] * (m["kv_lora_rank"] + m["qk_rope_head_dim"]) + 2 * m["q_heads"] * m["kv_lora_rank"]
        return L * per * ctx
    per = 4 * m["q_heads"] * m["head_dim"]
    frac = m.get("sliding_layer_fraction", 0.0)
    if frac:
        w = m["sliding_window"]
        return L * per * ((1 - frac) * ctx + frac * min(ctx, w))
    return L * per * ctx


def step_flops(model_key: str, batch: int, ctx: int) -> float:
    m = W["models"][model_key]
    p = params(m)
    matmul = 2 * batch * p.active                 # active excludes the embedding lookup
    return matmul + batch * attn_flops_per_token(model_key, ctx)


def attention_intensity(model_key: str, kv_precision: str = "fp8") -> float:
    """FLOPs per byte of KV read, independent of context length (for full-attention layers)."""
    m = W["models"][model_key]
    ctx = 65536
    kv = ctx * kv_bytes_per_token(m, W["kv_precisions_bytes"][kv_precision], ctx)
    return attn_flops_per_token(model_key, ctx) / kv


if __name__ == "__main__":
    # Sanity: batch-1 bytes per token and the bandwidth one user at 50 tok/s needs (memory side only).
    for k in W["models"]:
        s = step_bytes(k, 1, 8192)
        print(f"{k:<14} batch1 bytes/step {s.bytes/1e9:7.1f} GB  -> one user at 50 tok/s needs "
              f"{s.bytes*50/1e12:6.2f} TB/s at 100% efficiency")
    print('attention FLOP per KV byte (fp8 KV):', {k: round(attention_intensity(k)) for k in W['models']})

"""Architecture arithmetic for the workload set in data/workloads.yaml.

Computes parameter counts (total, active per token, split into attention / dense FFN / experts / embeddings)
and KV-cache bytes per token from the config fields, so nothing is typed by hand. Checked against each
model's published totals by tests/test_arch.py.

Conventions: counts in parameters (not bytes); norms and biases are ignored (<0.1 % for these models);
the DeepSeek-V3 multi-token-prediction module is excluded (it is optional at decode).
"""
from __future__ import annotations

import pathlib
from dataclasses import dataclass

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKLOADS = ROOT / "data" / "workloads.yaml"


def load_workloads(path: pathlib.Path = WORKLOADS) -> dict:
    return yaml.safe_load(path.read_text())


@dataclass
class ParamBreakdown:
    attention: float        # all layers
    dense_ffn: float        # dense FFN layers (dense models: all layers)
    experts_routed: float   # all routed experts, all MoE layers
    experts_shared: float   # shared experts, all MoE layers
    router: float
    embed: float            # input embedding
    lm_head: float
    routed_active: float    # routed expert params touched by ONE token
    n_moe_layers: int
    expert_params: float    # params of one routed expert (one layer)

    @property
    def total(self) -> float:
        return (self.attention + self.dense_ffn + self.experts_routed + self.experts_shared
                + self.router + self.embed + self.lm_head)

    @property
    def active(self) -> float:
        """Parameters read for one token (embedding lookup counted as one row, i.e. ~0)."""
        return (self.attention + self.dense_ffn + self.experts_shared + self.router
                + self.routed_active + self.lm_head)

    @property
    def non_expert(self) -> float:
        """Parameters every decode step reads regardless of batch (attention, dense, shared, head)."""
        return self.attention + self.dense_ffn + self.experts_shared + self.router + self.lm_head


def attn_params_per_layer(m: dict) -> float:
    h = m["hidden"]
    if m["attention"] == "mla":
        nq = m["q_heads"]
        qk = m["qk_nope_head_dim"] + m["qk_rope_head_dim"]
        q = h * m["q_lora_rank"] + m["q_lora_rank"] * nq * qk
        kv = h * (m["kv_lora_rank"] + m["qk_rope_head_dim"]) + m["kv_lora_rank"] * nq * (
            m["qk_nope_head_dim"] + m["v_head_dim"])
        o = nq * m["v_head_dim"] * h
        return q + kv + o
    hd = m["head_dim"]
    full = (h * m["q_heads"] * hd * (2 if m.get("attn_output_gate") else 1) + 2 * h * m["kv_heads"] * hd
            + m["q_heads"] * hd * h)
    if m["attention"] != "gdn_hybrid":
        return full
    # Gated DeltaNet layer: q, k (k_heads x k_dim), v and output gate z (v_heads x v_dim), a and b (v_heads), out.
    kq = m["linear_k_heads"] * m["linear_k_dim"]
    vv = m["linear_v_heads"] * m["linear_v_dim"]
    lin = h * 2 * kq + h * 2 * vv + h * 2 * m["linear_v_heads"] + vv * h
    f = 1 / m["full_attention_interval"]
    return f * full + (1 - f) * lin          # average per layer (callers multiply by the layer count)


def params(m: dict) -> ParamBreakdown:
    h, L = m["hidden"], m["layers"]
    attn = L * attn_params_per_layer(m)
    embed = m["vocab"] * h
    head = 0.0 if m.get("tied_embeddings") else m["vocab"] * h
    if m["type"] == "dense":
        return ParamBreakdown(attn, L * 3 * h * m["ffn"], 0, 0, 0, embed, head, 0, 0, 0)
    n_dense = m.get("dense_layers", 0)
    n_moe = L - n_dense
    e = 3 * h * m["expert_ffn"]
    return ParamBreakdown(
        attention=attn,
        dense_ffn=n_dense * 3 * h * m.get("dense_ffn", 0),
        experts_routed=n_moe * m["routed_experts"] * e,
        experts_shared=n_moe * m.get("shared_experts", 0) * e,
        router=n_moe * h * m["routed_experts"],
        embed=embed,
        lm_head=head,
        routed_active=n_moe * m["active_experts"] * e,
        n_moe_layers=n_moe,
        expert_params=e,
    )


def index_bytes_per_token(m: dict) -> float:
    """DeepSeek sparse attention (DSA): the lightning indexer caches one FP8 key of index_head_dim per token per layer,
    plus a 4-byte scale (Plan 2.6). Zero for every other model."""
    if not m.get("index_topk"):
        return 0.0
    return m["layers"] * (m["index_head_dim"] + m.get("index_scale_bytes", 4))


def kv_bytes_per_token(m: dict, kv_bytes: float = 1.0, context: int | None = None) -> float:
    """KV-cache bytes stored per token of context, summed over layers.

    MLA caches the compressed latent (kv_lora_rank) plus the shared rope key, once per layer.
    For sliding-window layers, the per-token figure is amortised: a sequence of length `context`
    stores min(context, window) tokens in those layers.
    """
    L = m["layers"]
    if m["attention"] == "mla":
        per_layer = (m["kv_lora_rank"] + m["qk_rope_head_dim"]) * kv_bytes
        return L * per_layer + index_bytes_per_token(m)
    per_layer = 2 * m["kv_heads"] * m["head_dim"] * kv_bytes
    if m["attention"] == "gdn_hybrid":       # only the full-attention layers keep a growing KV cache
        return L / m["full_attention_interval"] * per_layer
    frac = m.get("sliding_layer_fraction", 0.0)
    if frac and context:
        w = m["sliding_window"]
        return L * per_layer * ((1 - frac) + frac * min(context, w) / context)
    return L * per_layer


def summary(precision: str = "fp8", kv_precision: str = "fp8") -> list[dict]:
    w = load_workloads()
    bpp = w["precisions_bytes_per_param"]
    kvb = w["kv_precisions_bytes"][kv_precision]
    rows = []
    for key, m in w["models"].items():
        p = params(m)
        prec = precision if precision in m.get("deploy_precisions", []) else m["native_precision"]
        rows.append(dict(
            model=key, precision=prec,
            total_b=p.total / 1e9, active_b=p.active / 1e9, non_expert_b=p.non_expert / 1e9,
            published_total_b=m.get("published_total_params_b"),
            published_active_b=m.get("published_active_params_b"),
            weights_gb=p.total * bpp[prec] / 1e9,
            active_gb=p.active * bpp[prec] / 1e9,
            kv_kb_per_token=kv_bytes_per_token(m, kvb, 32768) / 1e3,
            kv_gb_at_32k=kv_bytes_per_token(m, kvb, 32768) * 32768 / 1e9,
        ))
    return rows


if __name__ == "__main__":
    hdr = ("model", "prec", "total B", "pub", "active B", "pub", "weights GB", "active GB", "KV kB/tok", "KV GB @32k")
    print("{:<14}{:>7}{:>9}{:>7}{:>10}{:>6}{:>12}{:>11}{:>11}{:>12}".format(*hdr))
    for r in summary():
        print("{:<14}{:>7}{:>9.1f}{:>7}{:>10.1f}{:>6}{:>12.0f}{:>11.1f}{:>11.1f}{:>12.2f}".format(
            r["model"], r["precision"], r["total_b"], str(r["published_total_b"]), r["active_b"],
            str(r["published_active_b"] or "-"), r["weights_gb"], r["active_gb"], r["kv_kb_per_token"],
            r["kv_gb_at_32k"]))


def state_bytes_per_seq(m: dict) -> float:
    """Fixed recurrent state per sequence (linear-attention layers); 0 for pure-attention models."""
    if m.get("attention") != "gdn_hybrid":
        return 0.0
    n_lin = m["layers"] * (1 - 1 / m["full_attention_interval"])
    return n_lin * m["linear_v_heads"] * m["linear_k_dim"] * m["linear_v_dim"] * m["linear_state_bytes"]

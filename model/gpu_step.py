"""GPU decode step-time model with compute, collectives and fixed overheads (Plan 2.1 / 2.3, EXP01).

One decode step of one serving *worker* (tp GPUs; experts spread over the same GPUs, expert-parallel or tensor-
parallel; optional data-parallel attention, "dpattn") is split into components that run as separate kernels,
so their times add:

  * non-expert GEMMs (attention projections, dense FFN layers, shared experts, router, LM head)
  * routed-expert GEMMs (only the experts that at least one token in the batch selects are read)
  * attention over the KV cache
  * collectives: tensor-parallel all-reduce (2 per layer) or expert-parallel dispatch + combine (2 per MoE layer)
  * fixed overheads: tau_layer per layer, tau_coll per collective

Each compute component costs max(bytes / (HBM bandwidth x eta_mem), FLOPs / (peak x eta)).
Aggregated serving (prefill and decode on the same GPUs) adds batch x prefill_time(one request) / output_length
to every output token, because prefill iterations stall the running decode batch.

Hardware numbers are dense (no sparsity) per-GPU vendor figures; see HW below for sources.
Free parameters live in `Params` and are fitted by tools/calibrate_gpu.py (EXP01).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

from model.arch import index_bytes_per_token, kv_bytes_per_token, load_workloads, params, state_bytes_per_seq

W = load_workloads()

# Per-GPU dense peak numbers. [vendor spec] unless noted. bw in B/s, cap in bytes, flops in FLOP/s,
# link = NVLink bandwidth per direction in B/s.
#   H100/H200: https://www.nvidia.com/en-us/data-center/h100/ , /h200/  (FP8 1979 TF dense, BF16 989 TF dense)
#   HGX B200 / B300: https://www.nvidia.com/en-us/data-center/hgx/ (system totals / 8; B300 FP4 108 PF dense / 8)
#   GB200 / GB300 NVL72: https://www.nvidia.com/en-us/data-center/gb200-nvl72/ , /gb300-nvl72/ (rack totals / 72)
#   Usable capacities for B300 and GB300 from InferenceX chip pages (data/specs.yaml).
#   scaleout = per-GPU NIC bandwidth per direction (ConnectX-7 400 Gb/s on H100/H200/B200/GB200, ConnectX-8 800 Gb/s
#   on B300 and GB300); nvl_domain = GPUs that share NVLink (8 on HGX, 72 on NVL72).
HW = {
    "h100":  dict(bw=3.35e12, cap=80e9,  fp4=None,   fp8=1.979e15, bf16=0.989e15, link=450e9, scaleout=50e9, hopper=True),
    # H100 NVL (EXP16): NVIDIA H100 datasheet, NVL column. Halve sparse FLOPS and bidirectional bridge BW.
    "h100nvl": dict(bw=3.9e12, cap=94e9, fp4=None, fp8=1.6705e15, bf16=0.8355e15,
                    link=300e9, scaleout=50e9, nvl_domain=2, hopper=True),
    "h200":  dict(bw=4.8e12,  cap=141e9, fp4=None,   fp8=1.979e15, bf16=0.989e15, link=450e9, scaleout=50e9, hopper=True),
    "b200":  dict(bw=8.0e12,  cap=180e9, fp4=9.0e15, fp8=4.5e15,   bf16=2.25e15,  link=900e9, scaleout=50e9, hopper=False),
    "b300":  dict(bw=8.0e12,  cap=268e9, fp4=13.5e15, fp8=4.5e15,  bf16=2.25e15,  link=900e9, scaleout=100e9, hopper=False,
                  ultra=True),
    "gb200": dict(bw=8.0e12,  cap=186e9, fp4=10.0e15, fp8=5.0e15,  bf16=2.5e15,   link=900e9, scaleout=50e9, nvl_domain=72, hopper=False),
    # RTX PRO 6000 Blackwell Server Edition: 96 GB GDDR7, ~1.6 TB/s (CDW listing; workstation edition 1.79 TB/s),
    # 600 W, PCIe 5.0 x16 only (no NVLink). Dense FP4 ~2 PF from NVIDIA's "4,000 AI TOPS" (sparse) [estimate];
    # FP8 and BF16 assumed 1/2 and 1/4 of that [estimate].
    "rtx6000pro": dict(bw=1.6e12, cap=96e9, fp4=2.0e15, fp8=1.0e15, bf16=0.5e15, link=64e9, scaleout=50e9,
                       hopper=False),
    "gb300": dict(bw=8.0e12,  cap=278e9, fp4=15.0e15, fp8=5.0e15,  bf16=2.5e15,   link=900e9, scaleout=100e9, nvl_domain=72, hopper=False,
                  ultra=True),
    # EXP48 (2026-12-11, sensitivity only): NVIDIA Rubin GPU in an HGX Rubin NVL8, mid values of a band
    # (experiments/EXP48_rubin_baseline.md): HBM4 19.2 TB/s (16.25-22), 250 GB usable, NVFP4 50 PF sparse = 25 dense,
    # FP8 12.5 PF [estimate: half FP4], NVLink 6 3.6 TB/s bidirectional = 1.8 TB/s per direction [vendor spec, estimate].
    "rubin": dict(bw=19.2e12, cap=250e9, fp4=25.0e15, fp8=12.5e15, bf16=6.25e15, link=1800e9, scaleout=100e9, hopper=False,
                  ultra=True),
}

MODEL_KEY = {"dsr1": "deepseek_v3", "llama70b": "llama31_70b", "gptoss": "gpt_oss_120b",
             "gptoss120b": "gpt_oss_120b", "qwen3.5": "qwen35_397b"}


@dataclass
class Params:
    eta_mem: float = 0.75      # attained / peak HBM bandwidth in streaming kernels
    eta_gemm: float = 0.5      # attained / peak tensor throughput in decode GEMMs
    eta_attn: float = 0.4      # attained / peak throughput in decode attention (FP8 on Blackwell, else BF16)
    eta_prefill: float = 0.4   # attained / peak tensor throughput in prefill (aggregated serving only)
    eta_link: float = 0.6      # attained / peak NVLink bandwidth in collectives
    tau_layer: float = 20e-6   # fixed time per transformer layer per step (s)
    tau_coll: float = 10e-6    # fixed time per tensor-parallel all-reduce (s)
    tau_a2a: float = 30e-6     # fixed time per expert-parallel dispatch or combine (s)
    eta_attn_hopper: float = 0.4  # as eta_attn, for Hopper (FlashMLA BF16 / FlashAttention kernels)
    mtp_alpha: float = 0.7     # MTP chain acceptance per draft position (EXP03 fit; tools/fit_mtp.py)
    # Fixed overheads scale as (hidden / 7168)^tau_hidden_exp (Plan 3.2: per-model refits give 58 / 37 / 28 us per
    # layer for DeepSeek / Qwen3.5 / gpt-oss, i.e. ~hidden^0.8). 0 = EXP01 (no scaling). tools/fit_tau_scaling.py.
    tau_hidden_exp: float = 0.0
    # Decode-attention efficiency on Blackwell Ultra (B300, GB300), whose special-function units for the softmax
    # exponentials have twice Blackwell's throughput. 0 = same as eta_attn (EXP01-EXP06). Plan 3.8, exploratory.
    eta_attn_ultra: float = 0.0
    # Fraction of collective time hidden under compute, e.g. by two-microbatch overlap (DeepSeek's dual-batch overlap,
    # SGLang TBO, TRT-LLM overlap scheduling). 0 = no overlap (EXP01-EXP06). Plan 3.8, exploratory.
    overlap: float = 0.0
    # Decode-attention efficiency of TensorRT-LLM runs (calibration only; 0 = same as eta_attn). Plan 3.8, exploratory:
    # the large-batch residual is a TensorRT-LLM effect on every Blackwell part, absent from SGLang runs.
    eta_attn_trt: float = 0.0
    # EXP32 (evaluator v5.2): coefficient of variation of context length in the served traffic. > 0 charges each step
    # of a data-parallel attention layout for its busiest group (model/chassis.py evaluate). 0 = steady state with equal
    # contexts (every result before EXP32). Chassis layouts only; the B300 reference is unchanged.
    skew_cv: float = 0.0
    # EXP34 (evaluator v5.4): "trace" charges the busiest data-parallel attention group with the trace-sampled excess
    # of EXP32 form 2 (results/EXP32/excess_table.json, chat and tools traces at equal weight) instead of skew_cv.
    # group_floor > 0 drops data-parallel attention layouts with fewer sequences per group (EXP34 form 3: 20).
    # Defaults ("", 0) leave every earlier result unchanged.
    skew_form: str = ""
    group_floor: float = 0.0
    # EXP59 (12 Dec 2026, exploratory): with speculative drafts a recurrent (linear-attention) layer must advance its state
    # token by token, so the state is read and written once per verified token instead of once per step. False = every
    # result before EXP59. Only models with a recurrent state (Qwen3.5) are affected.
    state_per_token: bool = False

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class Precision:
    """Bytes per parameter and tensor-core rate key for each part of the model."""
    expert_b: float
    expert_rate: str
    other_b: float
    other_rate: str
    kv_b: float


def precision_plan(model: str, prec: str, hw: dict) -> Precision:
    """How public checkpoints are quantised. [estimate] where noted.

    * DeepSeek-R1 FP4 (nvidia/DeepSeek-R1-0528-FP4): routed experts NVFP4, the rest FP8 (as DeepSeek ships it).
    * Llama FP4: all linear layers NVFP4. gpt-oss: experts MXFP4, attention BF16 (as OpenAI ships it).
    * Hopper has no FP4 tensor cores: FP4 weights are dequantised and the math runs at FP8 (DeepSeek, Llama) or
      BF16 (gpt-oss W4A16 kernels).
    * KV cache: FP8 on Blackwell; BF16 on Hopper for MLA (FlashMLA), FP8 for GQA. [estimate]
    """
    fp4_rate = "fp4" if hw["fp4"] else "fp8"
    kv_b = 2.0 if (hw["hopper"] and model in ("deepseek_v3", "deepseek_v32")) else 1.0
    if model == "gpt_oss_120b":
        return Precision(0.53125, fp4_rate if not hw["hopper"] else "bf16", 2.0, "bf16", kv_b)
    if prec == "int4":   # Kimi K2 Thinking ships INT4 (W4A16/W4A8) experts; the rest FP8
        return Precision(0.5625, "fp8", 1.0, "fp8", kv_b)
    if prec == "fp4":
        if model in ("deepseek_v3", "deepseek_v32"):
            return Precision(0.5625, fp4_rate, 1.0, "fp8", kv_b)
        return Precision(0.5625, fp4_rate, 0.5625, fp4_rate, kv_b)
    return Precision(1.0, "fp8", 1.0, "fp8", kv_b)


def attn_decode_flops(m: dict, ctx: float) -> float:
    """Decode attention FLOPs for one new token over ctx cached tokens (all layers)."""
    L = m["layers"]
    if m["attention"] == "mla":   # weight-absorbed form (FlashMLA / TRT-LLM generation kernels)
        per = 2 * m["q_heads"] * (m["kv_lora_rank"] + m["qk_rope_head_dim"]) + 2 * m["q_heads"] * m["kv_lora_rank"]
        if m.get("index_topk"):   # DSA: attend to the top-k selected tokens; the indexer scores every cached token
            idx = 2 * m["index_n_heads"] * m["index_head_dim"]
            return L * (per * min(ctx, m["index_topk"]) + idx * ctx)
        return L * per * ctx
    per = 4 * m["q_heads"] * m["head_dim"]
    if m["attention"] == "gdn_hybrid":   # full layers scan the KV; linear layers update and read a k x v state
        fr = 1 / m["full_attention_interval"]
        lin = 4 * m["linear_v_heads"] * m["linear_k_dim"] * m["linear_v_dim"]
        return L * (fr * per * ctx + (1 - fr) * lin)
    f = m.get("sliding_layer_fraction", 0.0)
    if f:
        return L * per * ((1 - f) * ctx + f * min(ctx, m["sliding_window"]))
    return L * per * ctx


def attn_prefill_flops(m: dict, isl: int) -> float:
    """Causal prefill attention FLOPs for a whole prompt of isl tokens (non-absorbed MLA)."""
    L = m["layers"]
    if m["attention"] == "mla":
        per = 2 * m["q_heads"] * (m["qk_nope_head_dim"] + m["qk_rope_head_dim"]) + 2 * m["q_heads"] * m["v_head_dim"]
    else:
        per = 4 * m["q_heads"] * m["head_dim"]
    f = m.get("sliding_layer_fraction", 0.0)
    full = isl * isl / 2
    if m["attention"] == "gdn_hybrid":
        fr = 1 / m["full_attention_interval"]
        lin = 4 * m["linear_v_heads"] * m["linear_k_dim"] * m["linear_v_dim"]
        return L * (fr * per * full + (1 - fr) * lin * isl)
    if f:
        w = m["sliding_window"]
        return L * per * ((1 - f) * full + f * isl * min(isl, w))
    return L * per * full


def _expected_max_binomial(n: float, p: float, k: int) -> float:
    """Approximate expected maximum of k iid Binomial(n, p) variables (normal approximation)."""
    if k <= 1:
        return n * p
    mu, sd = n * p, math.sqrt(max(n * p * (1 - p), 0.0))
    return min(n, mu + sd * math.sqrt(2 * math.log(k)))


@dataclass
class StepBreakdown:
    t_nonexpert: float
    t_expert: float
    t_attn: float
    t_comm: float
    t_fixed: float
    t_prefill_share: float
    batch: float
    bound: dict
    t_draft: float = 0.0       # MTP drafting passes (EXP03)
    accept: float = 1.0        # tokens emitted per sequence per step (1 without speculative decoding)
    draft: int = 0
    overlap: float = 0.0       # fraction of the collectives hidden under compute (Plan 3.8, exploratory; 0 = EXP01-06)
    t_attn_m1: float = 0.0     # attention reads served by the weight memory (two-memory chip, placement "latent")

    @property
    def t_step(self) -> float:
        hidden = self.overlap * min(self.t_comm, self.t_nonexpert + self.t_expert + self.t_attn)
        return (self.t_nonexpert + self.t_expert + self.t_attn + self.t_comm + self.t_fixed
                + self.t_prefill_share + self.t_draft - hidden)

    @property
    def tpot(self) -> float:
        """Time per output token per sequence (step time divided by accepted tokens per step)."""
        return self.t_step / self.accept


def device(hw_key) -> dict:
    """A device is a key into HW or a dict with the same fields (used for chassis chips)."""
    return HW[hw_key] if isinstance(hw_key, str) else hw_key


def max_batch(hw_key, model_key: str, prec: str, tp: int, dpattn: bool, ctx_max: int,
              mem_fraction: float = 0.9, pp: int = 1, attn_tp: int | None = None) -> float:
    """Largest running batch per worker (per pipeline microbatch if pp > 1) that fits weights plus KV in memory.

    pp > 1: the model's layers are split over pp groups of tp devices each, so each device holds 1/pp of the
    per-group weights, and pp microbatches of this size are in flight (one per stage)."""
    hw, m = device(hw_key), W["models"][model_key]
    p, pr = params(m), precision_plan(model_key, prec, hw)
    other = p.total - p.experts_routed
    a = _attn_width(tp, dpattn, attn_tp)
    w_per_gpu = (p.experts_routed * pr.expert_b / tp + other * pr.other_b / a) / pp
    free = hw["cap"] * mem_fraction - w_per_gpu
    if free <= 0:
        return 0.0
    # Each device keeps its stage's 1/pp of the layers, but for all pp microbatches in flight, so per microbatch
    # the KV (and recurrent state) per device is the full per-sequence amount (review 1, finding 8).
    kv_seq = kv_bytes_per_token(m, pr.kv_b, ctx_max) * ctx_max
    groups = tp // a
    p2 = hw.get("pool2")
    if p2:
        # Two memory types per chip (search S1 system-level widening): the weights live in the first memory, the KV
        # cache in the second. Placement "latent" (DSA only) keeps the index keys with the weights and puts the latent
        # rows in the second memory. Capacity left over in the first memory is not used for KV.
        free2 = p2["cap"] * mem_fraction
        if m["attention"] == "mla" and m.get("index_topk") and p2.get("placement") == "latent":
            idx_seq = index_bytes_per_token(m) * ctx_max
            return groups * min(free / idx_seq, free2 / (kv_seq - idx_seq))
        free = free2
    if m["attention"] == "mla" and hw.get("kv_tier") and m.get("index_topk"):
        # NAND latent-KV tier (EXP09): DRAM keeps the index keys, the tier the latent rows.
        idx_seq = index_bytes_per_token(m) * ctx_max
        from model.nand_tier import FILL
        return groups * min(free / idx_seq, hw["kv_tier"]["cap"] * FILL / (kv_seq - idx_seq))
    if m["attention"] == "mla":
        return groups * free / kv_seq                 # latent KV is replicated on every rank of an attention group
    per_dev = kv_seq / min(a, m["kv_heads"]) + state_bytes_per_seq(m) / a
    return groups * free / per_dev


def _attn_width(tp: int, dpattn: bool, attn_tp: int | None) -> int:
    """Devices that share one attention instance: tp without data-parallel attention; 1 (or attn_tp) with it."""
    if not dpattn:
        return tp
    return attn_tp or 1


def attained_memory_bw(hw: dict, memory_efficiency: float) -> float:
    """Apply DRAM efficiency before an optional serial link and in-flight-window cap."""
    return min(hw["bw"] * memory_efficiency, hw.get("memory_bw_cap", float("inf")))


def step_time(hw_key, model_key: str, prec: str, tp: int, ep: int, dpattn: bool, batch: float,
              ctx: float, P: Params, agg: bool = False, isl: int = 0, osl: int = 1,
              attn_tp: int | None = None, draft: int = 0, _tok: int = 1, _half: bool = False) -> StepBreakdown:
    """attn_tp: with dpattn, the attention can still be tensor-parallel over groups of attn_tp devices
    (SGLang's dp-size < tp-size); those groups then run data-parallel and the MoE is expert-parallel over all.

    draft: MTP draft depth d (EXP03). The step verifies d+1 tokens per sequence (FLOPs, expert touch and collective
    messages scale with batch x (d+1); KV and weights are read once), then the MTP module drafts d tokens in d
    sequential passes of one MoE layer plus the LM head. Accepted tokens per step a = (1 - alpha^(d+1)) / (1 - alpha)."""
    if draft:
        main = step_time(hw_key, model_key, prec, tp, ep, dpattn, batch, ctx, P, agg, isl, osl, attn_tp, 0, _tok=draft + 1)
        hw0 = device(hw_key)
        if hw0.get("pool2", {}).get("overlap"):
            # The draft passes are single-token and sequential: cost them on the plain schedule, whose attention time
            # is real (the overlapped breakdown hides it under the weight reads). Review of the two-memory change.
            hw0 = {**hw0, "pool2": {**hw0["pool2"], "overlap": False}}
        one = step_time(hw0, model_key, prec, tp, ep, dpattn, batch, ctx, P, agg, isl, osl, attn_tp, 0)
        m, hw = W["models"][model_key], device(hw_key)
        p, pr = params(m), precision_plan(model_key, prec, hw)
        L, a_w = m["layers"], _attn_width(tp, dpattn, attn_tp)
        B = max(batch, 1.0)
        rate = hw[pr.other_rate] if pr.other_rate != "fp4" else (hw["fp4"] or hw["fp8"])
        bw = attained_memory_bw(hw, P.eta_mem)
        t_lm = max(p.lm_head * 2.0 / a_w / bw, 2 * B * p.lm_head / tp / (rate * P.eta_gemm))
        eh = 2 * m["hidden"] ** 2                                     # MTP input projection (2h -> h)
        t_eh = max(eh * pr.other_b / a_w / bw, 2 * B * eh / tp / (rate * P.eta_gemm))
        n_moe = max(p.n_moe_layers, 1)
        per_pass = ((one.t_nonexpert - t_lm) / L + t_lm + t_eh + one.t_expert / n_moe
                    + (one.t_attn + one.t_comm + one.t_fixed) / L)
        alpha = P.mtp_alpha
        acc = (1 - alpha ** (draft + 1)) / (1 - alpha) if alpha < 1 else draft + 1.0
        main.t_draft, main.accept, main.draft = draft * per_pass, acc, draft
        # Aggregated serving: each step emits acc tokens per sequence, so acc times as many requests finish (and must be
        # prefilled) per step as without drafts (EXP58 review B1, 12 Dec 2026; zero when not aggregated).
        main.t_prefill_share *= acc
        return main
    hw, m = device(hw_key), W["models"][model_key]
    if hw.get("pool2") and hw.get("kv_tier"):
        raise ValueError("a NAND KV tier and a second memory type cannot be combined")
    p = params(m)
    pr = precision_plan(model_key, prec, hw)
    n = tp
    a = _attn_width(tp, dpattn, attn_tp)
    B = max(batch, 1.0)
    T = B * _tok                      # tokens processed per step (B x (d+1) when verifying MTP drafts)
    bw = attained_memory_bw(hw, P.eta_mem)
    p2 = hw.get("pool2")                    # second memory type holding the KV cache (see max_batch)
    bw_kv = attained_memory_bw(p2, P.eta_mem) if p2 else bw
    rate = {k: hw[k] for k in ("fp8", "bf16")}
    rate["fp4"] = hw["fp4"] or hw["fp8"]
    bound = {}
    t_attn_m1 = 0.0

    # Non-expert weights. LM head kept in BF16. With dpattn every GPU holds them all; otherwise split by tp.
    ne = p.non_expert - p.lm_head
    ne_bytes = ne * pr.other_b + p.lm_head * 2.0
    ne_bytes /= a
    ne_flops = 2 * T * (ne + p.lm_head) / n
    tm, tc = ne_bytes / bw, ne_flops / (rate[pr.other_rate] * P.eta_gemm)
    t_ne = max(tm, tc)
    bound["nonexpert"] = "mem" if tm >= tc else "compute"

    # Routed experts. Distinct experts touched by B tokens; with EP the busiest GPU sets the pace.
    t_ex = 0.0
    if m["type"] == "moe":
        E, k = m["routed_experts"], m["active_experts"]
        q = 1 - (1 - k / E) ** T
        if ep > 1:
            # the busiest rank holds ceil(E/ep) experts (review 1, finding 9)
            per_gpu_experts = _expected_max_binomial(math.ceil(E / ep), q, ep) / (tp / ep)
        else:
            per_gpu_experts = E * q / tp
        ex_bytes = p.n_moe_layers * per_gpu_experts * p.expert_params * pr.expert_b
        ex_flops = 2 * T * k * p.expert_params * p.n_moe_layers / n
        tm, tc = ex_bytes / bw, ex_flops / (rate[pr.expert_rate] * P.eta_gemm)
        t_ex = max(tm, tc)
        bound["expert"] = "mem" if tm >= tc else "compute"

    # Attention over the KV cache.
    kv_tok = kv_bytes_per_token(m, pr.kv_b, int(ctx))
    seqs_per_group = B * a / n
    if m["attention"] == "mla":
        kv_bytes = seqs_per_group * ctx * kv_tok                  # latent KV replicated within the group
        if m.get("index_topk"):   # DSA: read the selected tokens' latent KV plus every token's index key (Plan 2.6)
            idx = index_bytes_per_token(m)
            kv_bytes = seqs_per_group * (min(ctx, m["index_topk"]) * (kv_tok - idx) + ctx * idx)
            if hw.get("kv_tier"):  # EXP09: the latent rows come from the NAND tier, in parallel with DRAM
                from model import nand_tier as NT
                kv_bytes = seqs_per_group * ctx * idx
                senses = seqs_per_group * m["layers"] * min(ctx, m["index_topk"]) / hw["kv_tier"].get("cluster", 1.0)
                t_nand = senses / NT.sense_rate(hw["kv_tier"], (kv_tok - idx) / m["layers"])
                t_nand_lat = NT.exposed_latency(hw["kv_tier"], m["layers"])
    else:
        kv_bytes = seqs_per_group * ctx * kv_tok / min(a, m["kv_heads"])
        # recurrent state read and written each step (per verified token with P.state_per_token, EXP59)
        kv_bytes += seqs_per_group * 2 * state_bytes_per_seq(m) / a * (_tok if P.state_per_token else 1)
    a_flops = T * attn_decode_flops(m, ctx) / n
    # FP8 KV on Blackwell runs FP8 attention math (TRT-LLM / FlashInfer MLA generation kernels); else BF16.
    a_rate = hw["fp8"] if (pr.kv_b == 1.0 and not hw["hopper"]) else hw["bf16"]
    eta_a = P.eta_attn_hopper if hw["hopper"] else P.eta_attn
    if hw.get("ultra") and P.eta_attn_ultra > 0:       # Blackwell Ultra: doubled softmax (SFU) throughput (Plan 3.8)
        eta_a = P.eta_attn_ultra
    tm, tc = kv_bytes / bw_kv, a_flops / (a_rate * eta_a)
    if p2 and m["attention"] == "mla" and m.get("index_topk") and p2.get("placement") == "latent":
        # Index keys stream from the first memory (indexer kernel), then the selected latent rows from the second.
        idx_b = seqs_per_group * ctx * idx
        tm = idx_b / bw + (kv_bytes - idx_b) / bw_kv
        t_attn_m1 = idx_b / bw
    t_at = max(tm, tc)
    bound["attn"] = "mem" if tm >= tc else "compute"
    if m["attention"] == "mla" and m.get("index_topk") and hw.get("kv_tier"):
        if t_nand > t_at:
            bound["attn"] = "nand"
        t_at = max(t_at, t_nand) + t_nand_lat

    # Collectives.
    # Workers larger than the NVLink domain (HGX: 8 GPUs) cross the scale-out network instead.
    link_peak = hw["link"] if tp <= hw.get("nvl_domain", 8) else hw["scaleout"]
    link = link_peak * P.eta_link
    direct = hw.get("fabric")
    collective = direct.collective(tp, a) if direct else None
    extra_startup = 0.0
    h = m["hidden"]
    t_comm, n_coll, n_a2a = 0.0, 0, 0
    if a > 1:                                                     # all-reduces inside each attention group
        n_coll = 2 * m["layers"]
        msg = T * a / n * h * 2.0
        reduce_link = collective.reduce_bytes_s * P.eta_link if collective else link
        t_comm = n_coll * (2 * (a - 1) / a * msg / reduce_link)
        if collective:
            extra_startup += n_coll * collective.reduce_steps * direct.hop_s
    if dpattn and tp > 1 and m["type"] == "moe":
        n_a2a = 2 * p.n_moe_layers
        k = m["active_experts"]
        ranks = n * (1 - (1 - 1 / n) ** k) * (n - 1) / n    # distinct remote GPUs per token (dispatch is deduplicated)
        disp_b = 0.5625 if pr.expert_rate == "fp4" else 1.0  # activations sent in the expert GEMM precision
        per_layer = T / n * ranks * h * (disp_b + 2.0)       # dispatch + BF16 combine
        shuffle_link = collective.shuffle_bytes_s * P.eta_link if collective else link
        t_comm += p.n_moe_layers * per_layer / shuffle_link
        if collective:
            extra_startup += n_a2a * collective.diameter * direct.hop_s
    t_comm += extra_startup
    t_fixed = (m["layers"] * P.tau_layer + n_coll * P.tau_coll + n_a2a * P.tau_a2a) * (h / 7168) ** P.tau_hidden_exp

    # Prefill interference in aggregated serving.
    t_pf = 0.0
    if agg and isl:
        pf_flops = 2 * isl * p.active + attn_prefill_flops(m, isl)
        t_req = pf_flops / (n * rate[pr.expert_rate] * P.eta_prefill)
        t_pf = B * t_req / osl

    p2 = hw.get("pool2")
    if p2 and p2.get("overlap") and not _half:
        # Two-microbatch overlap on a chip with two memories (search S1 widening, 2026-12-05 session 8): microbatch A's
        # attention (KV memory) runs while microbatch B's weight GEMMs (weight memory) run, and then the reverse. Each
        # half batch reads all the weights it needs again, the two phases share the chip's compute, every per-layer and
        # per-collective fixed cost is paid twice, and collectives do not overlap anything (conservative).
        h = step_time(hw, model_key, prec, tp, ep, dpattn, B / 2, ctx, P, agg, isl, osl, attn_tp, 0, _tok, _half=True)
        inf = {**hw, "bw": 1e30, "pool2": {**p2, "bw": 1e30}}
        c = step_time(inf, model_key, prec, tp, ep, dpattn, B / 2, ctx, P, agg, isl, osl, attn_tp, 0, _tok, _half=True)
        # The weight memory serves one half's weights and, with placement "latent", the other half's index keys.
        tw = h.t_nonexpert + h.t_expert
        m1 = tw + h.t_attn_m1
        period = max(m1, h.t_attn, c.t_nonexpert + c.t_expert + c.t_attn)
        bound["overlap"] = "weight memory" if period == m1 else ("kv" if period == h.t_attn else "compute")
        return StepBreakdown(2 * h.t_nonexpert, 2 * h.t_expert, 2 * (period - tw), t_comm, 2 * t_fixed, t_pf, B, bound,
                             overlap=P.overlap)
    return StepBreakdown(t_ne, t_ex, t_at, t_comm, t_fixed, t_pf, B, bound, overlap=P.overlap, t_attn_m1=t_attn_m1)

"""Split decode (Plan G1, EXP21): one HGX B300 keeps every weight; N attention-only chassis hold the KV cache.

Per decode step and layer, the GPU computes the projections and sends each token's query and new KV row to the chassis
(crossing 1); the chassis reads the KV and runs attention; the output comes back (crossing 2); the GPU continues with
the output projection, the dense FFN or experts. See experiments/EXP21_attention_chassis_beside_b300.md.

GPU side: `model/gpu_step.step_time` minus its main attention term. With MTP, the draft passes (one extra layer with its
own small KV) stay on the GPU, and that layer's KV stays in HBM. The best GPU layout is chosen per batch.
Chassis side: the same KV-byte and FLOP formulas as model/gpu_step.py (absorbed MLA; DSA = top-k latent rows plus every
token's index key). Each chip holds whole sequences; sequences per chip are fractional (no imbalance, favourable).

Timing: no overlap  t = gpu(B) + net(B) + chassis(B)
        ping-pong   t = 2 * max(gpu(B/2), net(B/2) + chassis(B/2))     (two micro-batches; every fixed cost twice)
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from model.arch import index_bytes_per_token, kv_bytes_per_token, params, state_bytes_per_seq
from model.gpu_baseline import drafts_for, layouts
from model.gpu_step import HW, W, Params, _attn_width, attn_decode_flops, precision_plan, step_time

PER_KW_4YR = 3364 + 2933          # as search/evaluator.py [estimate]
GPU_PRICE = {"low": 400e3, "mid": 425e3, "high": 500e3}
GPU_KW = 14.0
CAP_PER_GPU = 4096                # sequences per GPU, activation cap once the KV has left HBM [estimate]


@dataclass
class Setting:
    name: str
    eta_attn_ch: float = 0.3185   # chassis decode-attention efficiency (EXP01 fitted GPU value)
    tau_layer_ch: float = 15e-6   # chassis fixed time per layer for the attention kernels [estimate]
    lat: float = 10e-6            # one network crossing (RDMA through one switch) [estimate]
    pingpong: bool = True
    eta_mem_ch: float = 0.62      # chassis attained memory efficiency (reference setting of the search)
    nic_bw: float = 8 * 100e9     # B300: 8 x ConnectX-8 800 Gb/s, per direction [vendor spec]
    eta_net: float = 0.8          # [estimate]
    link_usd: float = 4501.0      # chassis NIC + 2 switch ports + 2 cables per 800G link (EXP21 note)
    link_w: float = 60.0
    lane_bps: float = 12.5e9      # EXP72: chassis-internal fabric lane rate per direction (CXL arm 7.56e9); EXP21 = 12.5e9
    gpu_eta_attn: float | None = None   # override B300 attention efficiency (adversarial setting)
    # EXP22 (Plan G1b), reverse split only. Defaults reproduce EXP21.
    gemm_scale_ch: float = 1.0    # chassis expert-GEMM efficiency as a multiple of B300's fitted eta_gemm
    imb_ch: float = 1.0           # busiest chassis chip's token load / mean (routing skew), multiplies its expert FLOPs
    imb_pts: tuple = ()           # ((chips_a, factor_a), (chips_b, factor_b)): busiest/mean load, log-linear in chips
    expert_cv: float = 0.0        # coefficient of variation of per-expert token load within a step (routing skew)
    replicas_ch: float = 0.0      # redundant expert copies on the chassis as a fraction of E (EPLB); costs capacity and reads
    overlap_frac: float = 1.0     # EXP22 post hoc: share of ping-pong's saving over serial timing actually achieved
    draft_experts_hbm: bool = False   # charge the MTP draft layer's routed experts to B300's HBM (they stay on the GPU)


SETTINGS = {
    "central": Setting("central"),
    "favourable": Setting("favourable", tau_layer_ch=5e-6, lat=5e-6, link_usd=3331.0),
    "adversarial": Setting("adversarial", eta_attn_ch=0.162, tau_layer_ch=53e-6, lat=20e-6, pingpong=False,
                           link_usd=8268.0),
    # Post hoc (EXP21 deviations): the network at the GPU's own fitted collective efficiency (EXP01 eta_link 0.176)
    # instead of 0.8, so that crossings to the chassis are not cheaper per byte than B300's own all-to-all.
    "central_neteq": Setting("central_neteq", eta_net=0.17616),
}

ABSORB_PARAMS_PER_LAYER = lambda m: 2 * m["q_heads"] * m["qk_nope_head_dim"] * m["kv_lora_rank"]   # W_UK + W_UV


def attn_per_seq(model_key: str, ctx: float, tok: int, kv_b: float = 1.0) -> tuple[float, float]:
    """(KV bytes read, attention FLOPs) per sequence per step over all layers, as model/gpu_step.py."""
    m = W["models"][model_key]
    kv_tok = kv_bytes_per_token(m, kv_b, int(ctx))
    if m["attention"] == "mla":
        if m.get("index_topk"):
            idx = index_bytes_per_token(m)
            b = min(ctx, m["index_topk"]) * (kv_tok - idx) + ctx * idx
        else:
            b = ctx * kv_tok
    else:
        b = ctx * kv_tok + 2 * state_bytes_per_seq(m)
    return b, tok * attn_decode_flops(m, ctx)


def payload(model_key: str, absorb_on_chassis: bool) -> tuple[float, float]:
    """(bytes out, bytes back) per token per layer over the network."""
    m = W["models"][model_key]
    if m["attention"] == "mla":
        lat = m["kv_lora_rank"] + m["qk_rope_head_dim"]
        if absorb_on_chassis:
            out = m["q_heads"] * (m["qk_nope_head_dim"] + m["qk_rope_head_dim"]) * 2 + lat
            back = m["q_heads"] * m["v_head_dim"] * 2
        else:
            out = m["q_heads"] * lat * 2 + lat
            back = m["q_heads"] * m["kv_lora_rank"] * 2
        if m.get("index_topk"):
            out += m["index_n_heads"] * m["index_head_dim"] + m["index_head_dim"]   # FP8 index query + new key
        return out, back
    hd = m["head_dim"]
    return m["q_heads"] * hd * 2 + 2 * m["kv_heads"] * hd, m["q_heads"] * hd * 2


# ------------------------------------------------------------------ GPU side tables

def gpu_tables(model_key: str, prec: str, ctx: float, ctx_max: int, P: Params, npts: int = 160) -> list[dict]:
    """Per MTP depth: on a common grid of S (sequences on the server), the dense GPU step time at S (`g_full`) and at
    S/2 (`g_half`), each minimised over the GPU layouts that fit (the layout is free once the KV has left HBM), with
    the chosen layout recorded. HBM holds the weights and, with MTP, the draft layer's KV."""
    hw, m = HW["b300"], W["models"][model_key]
    p, pr = params(m), precision_plan(model_key, prec, hw)
    other = p.total - p.experts_routed
    S = np.geomspace(8.0, 8.0 * CAP_PER_GPU, npts)
    out = []
    for d in drafts_for(model_key, True):
        g_full = np.full(npts, np.inf); g_half = np.full(npts, np.inf); acc = np.ones(npts)
        lay_full = [None] * npts; lay_half = [None] * npts
        for tp, ep, dp, a in layouts("b300", model_key):
            aw = _attn_width(tp, dp, a)
            free = hw["cap"] * 0.9 - (p.experts_routed * pr.expert_b / tp + other * pr.other_b / aw)
            if free <= 0:
                continue
            workers = 8 // tp
            scap = 8.0 * CAP_PER_GPU
            if d:
                kv_layer = kv_bytes_per_token(m, pr.kv_b, ctx_max) * ctx_max / m["layers"]
                per_dev = kv_layer if m["attention"] == "mla" else kv_layer / min(aw, m["kv_heads"])
                scap = min(scap, workers * (tp // aw) * free / per_dev)
            for i, s_ in enumerate(S):
                if s_ > scap:
                    break
                for half in (False, True):
                    B = max(s_ / workers / (2 if half else 1), 1.0)
                    st = step_time("b300", model_key, prec, tp, ep, dp, B, ctx, P, attn_tp=a, draft=d)
                    g = st.t_step - st.t_attn
                    lay = f"tp{tp} ep{ep} dp={dp} a{a or (1 if dp else tp)}"
                    if half and g < g_half[i]:
                        g_half[i], lay_half[i] = g, lay
                    if not half and g < g_full[i]:
                        g_full[i], lay_full[i], acc[i] = g, lay, st.accept
        out.append(dict(d=d, S=S, g_full=g_full, g_half=g_half, acc=acc, lay_full=lay_full, lay_half=lay_half))
    return out


# ------------------------------------------------------------------ chassis side

def chassis_attn_time(b: dict, model_key: str, ctx: float, tok: int, S: np.ndarray, N: int, st: Setting,
                      absorb: bool) -> np.ndarray:
    """Attention time of N chassis for S sequences (array), each verifying `tok` tokens per step."""
    dev, chips = b["device"], b["design"].chips
    m = W["models"][model_key]
    s = S / (N * chips)
    by, fl = attn_per_seq(model_key, ctx, tok)
    wb = wf = 0.0
    if absorb and m["attention"] == "mla":
        n_abs = ABSORB_PARAMS_PER_LAYER(m) * m["layers"]
        wb = n_abs * 1.0                      # FP8 absorption weights, read once per step per chip
        wf = 2 * n_abs * tok                  # per sequence
    tm = (s * by + wb) / (dev["bw"] * st.eta_mem_ch)
    tc = s * (fl + wf) / (dev["fp8"] * st.eta_attn_ch)
    return np.maximum(tm, tc) + m["layers"] * st.tau_layer_ch


def chassis_capacity_seqs(b: dict, model_key: str, ctx_max: int, N: int, absorb: bool) -> float:
    m = W["models"][model_key]
    seq = kv_bytes_per_token(m, 1.0, ctx_max) * ctx_max + state_bytes_per_seq(m)
    per_chip = b["device"]["cap"] * 0.9
    if absorb and m["attention"] == "mla":
        per_chip -= ABSORB_PARAMS_PER_LAYER(m) * m["layers"]
    return max(per_chip, 0.0) / seq * b["design"].chips * N


def net_time(model_key: str, S: np.ndarray, tok: int, st: Setting, absorb: bool) -> np.ndarray:
    m = W["models"][model_key]
    o, k = payload(model_key, absorb)
    return S * tok * m["layers"] * (o + k) / (st.nic_bw * st.eta_net) + 2 * m["layers"] * st.lat


def best_split(tables: list[dict], b: dict, model_key: str, ctx: float, ctx_max: int, tpot: float, N: int,
               st: Setting, scen: str = "mid") -> dict | None:
    """Best GPU layout, MTP depth, MLA payload option and timing mode for this chassis design and N."""
    m = W["models"][model_key]
    best = None
    absorbs = (False, True) if m["attention"] == "mla" else (False,)
    links = max(8, N)
    fabric = b["design"].chips * b["design"].lanes * st.lane_bps * N        # chassis-internal ingress per direction
    cost4 = (GPU_PRICE[scen] + GPU_KW * PER_KW_4YR + N * (b["price_usd"] + b["power_w"] / 1e3 * PER_KW_4YR)
             + links * (st.link_usd + st.link_w / 1e3 * PER_KW_4YR))
    kw = GPU_KW + N * b["power_w"] / 1e3 + links * st.link_w / 1e3
    for T in tables:
        tok = T["d"] + 1
        for ab in absorbs:
            S = T["S"]
            cap = chassis_capacity_seqs(b, model_key, ctx_max, N, ab)
            modes = [("serial", T["g_full"] + net_time(model_key, S, tok, st, ab)
                      + chassis_attn_time(b, model_key, ctx, tok, S, N, st, ab))]
            if st.pingpong:
                h = S / 2
                modes.append(("pingpong", 2 * np.maximum(T["g_half"], net_time(model_key, h, tok, st, ab)
                                                         + chassis_attn_time(b, model_key, ctx, tok, h, N, st, ab))))
            o, k = payload(model_key, ab)
            for name, t in modes:
                tp_ = t / T["acc"]
                ok = (tp_ <= tpot) & (S <= cap)
                ok &= S * tok * m["layers"] * max(o, k) / t <= fabric
                if not ok.any():
                    continue
                i = int(np.nonzero(ok)[0].max())
                tok_s = S[i] / tp_[i]
                if best is None or tok_s > best["tok_s"]:
                    best = dict(tok_s=float(tok_s), S=float(S[i]), tpot_ms=float(tp_[i] * 1e3), mode=name,
                                absorb_on_chassis=ab, gpu_layout=(T["lay_full"] if name == "serial" else T["lay_half"])[i],
                                draft=T["d"],
                                cap_limited=bool(i + 1 < len(S) and S[i + 1] > cap),
                                gpu_ms=float(T["g_full"][i] * 1e3),
                                net_ms=float(net_time(model_key, S[i:i + 1], tok, st, ab)[0] * 1e3),
                                chassis_ms=float(chassis_attn_time(b, model_key, ctx, tok, S[i:i + 1], N, st, ab)[0] * 1e3))
    if best:
        best.update(N=N, links=links, cost4_usd=cost4, kw=kw, per_4yr_usd=best["tok_s"] / cost4, per_kw=best["tok_s"] / kw)
    return best


def b300_alone(model_key: str, prec: str, ctx: float, ctx_max: int, tpot: float, P: Params, scen: str = "mid") -> dict:
    from model.gpu_baseline import best_at_target
    r = best_at_target("b300", model_key, prec, ctx, ctx_max, tpot, P, mtp=True)
    tok = 8 * r["tok_s_gpu"]
    cost4 = GPU_PRICE[scen] + GPU_KW * PER_KW_4YR
    return dict(tok_s=tok, per_4yr_usd=tok / cost4, per_kw=tok / GPU_KW, layout=f"tp{r['tp']} ep{r['ep']} dp={r['dpattn']} "
                f"a{r['attn_tp']} d{r['draft']} B={r['batch']:.0f}", kv_limited=r["kv_limited"], ms=r["ms"],
                batch=r["batch"], tp=r["tp"])


# ------------------------------------------------------------------ reverse split: experts on the chassis (EXP21 part 4)

def gpu_tables_reverse(model_key: str, prec: str, ctx: float, ctx_max: int, P: Params, npts: int = 160,
                       draft_experts_hbm: bool = False) -> list[dict]:
    """B300 keeps attention (with its KV in HBM), the projections, dense layers and the shared expert; routed experts
    leave. Layouts: tensor-parallel attention over tp GPUs (no expert parallelism on the GPUs). Per MTP depth, on a
    common grid of S, the step time without the routed-expert term (`g_full`, `g_half`), minimised over layouts whose
    HBM holds the non-expert weights and the KV of S sequences."""
    from model.gpu_baseline import drafts_for
    from model.gpu_step import max_batch
    hw, m = HW["b300"], W["models"][model_key]
    S = np.geomspace(8.0, 8.0 * CAP_PER_GPU, npts)
    out = []
    for d in drafts_for(model_key, True):
        g_full = np.full(npts, np.inf); g_half = np.full(npts, np.inf); acc = np.ones(npts)
        lay_full = [None] * npts; lay_half = [None] * npts; cap = np.zeros(npts)
        for tp in (1, 2, 4, 8):
            p, pr = params(m), precision_plan(model_key, prec, hw)
            free = hw["cap"] * 0.9 - (p.total - p.experts_routed) * pr.other_b / tp
            if d and draft_experts_hbm:   # EXP22: the draft (MTP) layer's routed experts stay on the GPU, split by tp
                free -= draft_expert_bytes(model_key, prec) / tp
            if free <= 0:
                continue
            kv_seq = kv_bytes_per_token(m, pr.kv_b, ctx_max) * ctx_max
            per_dev = kv_seq if m["attention"] == "mla" else kv_seq / min(tp, m["kv_heads"]) + state_bytes_per_seq(m) / tp
            scap = (8 // tp) * free / per_dev          # sequences on the server whose KV fits
            for i, s_ in enumerate(S):
                if s_ > scap:
                    break
                for half in (False, True):
                    B = max(s_ / (8 // tp) / (2 if half else 1), 1.0)
                    st = step_time("b300", model_key, prec, tp, 1, False, B, ctx, P, draft=d)
                    g = st.t_step - st.t_expert
                    if half and g < g_half[i]:
                        g_half[i], lay_half[i] = g, f"tp{tp}"
                    if not half and g < g_full[i]:
                        g_full[i], lay_full[i], acc[i] = g, f"tp{tp}", st.accept
        out.append(dict(d=d, S=S, g_full=g_full, g_half=g_half, acc=acc, lay_full=lay_full, lay_half=lay_half))
    return out


def draft_expert_bytes(model_key: str, prec: str) -> float:
    """Routed-expert bytes of one MTP draft layer (DeepSeek's MTP module is one MoE layer with all E experts)."""
    m = W["models"][model_key]
    p, pr = params(m), precision_plan(model_key, prec, HW["b300"])
    return m["routed_experts"] * p.expert_params * pr.expert_b


def load_imbalance(cv: float, experts_per_chip: float, chips: int) -> float:
    """Busiest chip's token load / mean (EXP22): each chip sums the load of its experts (independent, coefficient of
    variation `cv` each), so a chip's load has cv / sqrt(n); the expected maximum over `chips` chips is taken with the
    same normal approximation as model/gpu_step._expected_max_binomial. An expert split over several chips (n < 1)
    keeps the expert's own cv."""
    if cv <= 0 or chips <= 1:
        return 1.0
    return 1.0 + cv / math.sqrt(max(experts_per_chip, 1.0)) * math.sqrt(2 * math.log(chips))


def imbalance_at(pts: tuple, chips: float) -> float:
    """Busiest chip's load / mean from two published-anchored points, interpolated (and extrapolated) linearly in
    log(chips), floored at 1 (EXP22, docs/lit/J_moe_expert_load_imbalance.md)."""
    if not pts:
        return 1.0
    (c0, f0), (c1, f1) = pts
    return max(1.0, f0 + (f1 - f0) * math.log(chips / c0) / math.log(c1 / c0))


def chassis_expert_time(b: dict, model_key: str, prec: str, S: np.ndarray, tok: int, N: int, st: Setting,
                        eta_gemm: float) -> np.ndarray:
    """Routed-expert time of N chassis for S sequences x tok tokens per step: experts spread evenly over all chips;
    a chip reads each of its experts that at least one token selects (the busiest chip sets the pace, as gpu_step)."""
    dev, chips = b["device"], b["design"].chips * N
    m = W["models"][model_key]
    p, pr = params(m), precision_plan(model_key, prec, dev)
    E, k = m["routed_experts"], m["active_experts"]
    T = S * tok
    q = 1 - (1 - k / E) ** T
    e_c = E * (1 + st.replicas_ch) / chips              # EXP22: redundant copies are read too
    if e_c >= 1:
        n_ = math.ceil(e_c)                               # vectorised model.gpu_step._expected_max_binomial
        mu, sd = n_ * q, np.sqrt(np.maximum(n_ * q * (1 - q), 0.0))
        busiest = np.minimum(n_, mu + sd * math.sqrt(2 * math.log(chips))) if chips > 1 else mu
    else:
        busiest = e_c * q                                  # an expert split over several chips
    by = p.n_moe_layers * busiest * p.expert_params * pr.expert_b
    fl = 2 * T * k * p.expert_params * p.n_moe_layers / chips * st.imb_ch * load_imbalance(st.expert_cv, e_c, chips) * imbalance_at(st.imb_pts, chips)
    rate = dev["fp4"] if pr.expert_rate == "fp4" else dev["fp8"]
    return np.maximum(by / (dev["bw"] * st.eta_mem_ch), fl / (rate * eta_gemm)) + p.n_moe_layers * st.tau_layer_ch


def expert_net_time(model_key: str, prec: str, S: np.ndarray, tok: int, N: int, st: Setting) -> np.ndarray:
    """Dispatch (expert precision) + BF16 combine of each token once per distinct chassis among its k experts."""
    m = W["models"][model_key]
    p, pr = params(m), precision_plan(model_key, prec, HW["b300"])
    k = m["active_experts"]
    r = N * (1 - (1 - 1 / N) ** k)
    disp = 0.5625 if pr.expert_rate == "fp4" else 1.0
    return (S * tok * p.n_moe_layers * m["hidden"] * (disp + 2.0) * r / (st.nic_bw * st.eta_net)
            + 2 * p.n_moe_layers * st.lat)


def best_reverse(tables: list[dict], b: dict, model_key: str, prec: str, tpot: float, N: int, st: Setting,
                 eta_gemm: float, scen: str = "mid") -> dict | None:
    m = W["models"][model_key]
    p, pr = params(m), precision_plan(model_key, prec, b["device"])
    if p.experts_routed * (1 + st.replicas_ch) * pr.expert_b > N * b["design"].chips * b["device"]["cap"] * 0.9:
        return None
    eta_gemm = eta_gemm * st.gemm_scale_ch
    links = max(8, N)
    fabric = b["design"].chips * b["design"].lanes * 12.5e9 * N
    cost4 = (GPU_PRICE[scen] + GPU_KW * PER_KW_4YR + N * (b["price_usd"] + b["power_w"] / 1e3 * PER_KW_4YR)
             + links * (st.link_usd + st.link_w / 1e3 * PER_KW_4YR))
    kw = GPU_KW + N * b["power_w"] / 1e3 + links * st.link_w / 1e3
    best = None
    for T in tables:
        tok = T["d"] + 1
        S = T["S"]
        ce = lambda x: chassis_expert_time(b, model_key, prec, x, tok, N, st, eta_gemm)
        nt = lambda x: expert_net_time(model_key, prec, x, tok, N, st)
        t_ser = T["g_full"] + nt(S) + ce(S)
        modes = [("serial", t_ser)]
        if st.pingpong:
            t_pp = 2 * np.maximum(T["g_half"], nt(S / 2) + ce(S / 2))
            if st.overlap_frac < 1.0:      # EXP22 post hoc: only part of the overlap is realised
                # A batch outside HBM capacity has infinite time in both modes.
                saving = np.subtract(t_ser, t_pp, out=np.zeros_like(t_pp), where=t_ser > t_pp)
                t_pp = t_pp + (1 - st.overlap_frac) * saving
            modes.append(("pingpong", t_pp))
        ingress = S * tok * p.n_moe_layers * m["hidden"] * 3.0 * m["active_experts"]   # fan-out to expert chips
        for name, t in modes:
            tp_ = t / T["acc"]
            ok = np.isfinite(t) & (tp_ <= tpot) & (ingress / t <= fabric)
            if not ok.any():
                continue
            i = int(np.nonzero(ok)[0].max())
            tok_s = S[i] / tp_[i]
            if best is None or tok_s > best["tok_s"]:
                best = dict(tok_s=float(tok_s), S=float(S[i]), tpot_ms=float(tp_[i] * 1e3), mode=name, draft=T["d"],
                            gpu_layout=(T["lay_full"] if name == "serial" else T["lay_half"])[i],
                            gpu_ms=float(T["g_full"][i] * 1e3), net_ms=float(nt(S[i:i + 1])[0] * 1e3),
                            chassis_ms=float(ce(S[i:i + 1])[0] * 1e3))
    if best:
        best.update(N=N, links=links, cost4_usd=cost4, kw=kw, per_4yr_usd=best["tok_s"] / cost4, per_kw=best["tok_s"] / kw)
    return best

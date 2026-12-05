"""A generic Triton kernel for weight-absorbed MLA decode attention over a paged latent KV cache (EXP07).

It stands in for "the kernel a new chip's software team writes first": the textbook flash-decoding pattern (split the KV
range across programs, online softmax, then a reduction), written once in a portable language and autotuned over a small
grid of tile shapes, with no hand scheduling, no warp specialisation and no cross-head sharing of KV loads beyond one tile.
It is deliberately not tuned beyond that; its quality is part of what EXP07 measures, so the code is frozen at
preregistration (sha256 in experiments/EXP07_mla_kernel_maturity.md).

Shapes (DeepSeek-V3/R1, attention data-parallel so each GPU holds all 128 heads):
  q        (B, SQ, H, 576)  bf16  (512 latent "nope" dims + 64 rope dims, already absorbed)
  kv       (num_pages, PAGE, 576) bf16  (latent c_kv, 512, which is also V, then k_pe, 64)
  block_tb (B, max_pages) int32, seqlens (B,) int32
  out      (B, SQ, H, 512)
Causal: query s (0..SQ-1) of sequence b sees keys [0, seqlen - SQ + s].
"""
from __future__ import annotations

import math

import torch
import triton
import triton.language as tl

DC, DR = 512, 64

_CONFIGS = [triton.Config({"BLOCK_M": bm, "BLOCK_N": bn}, num_warps=w, num_stages=s)
            for bm, bn, w, s in [(16, 32, 4, 1), (16, 64, 4, 2), (32, 32, 4, 2), (32, 64, 8, 2),
                                 (64, 32, 8, 1), (64, 64, 8, 1), (16, 32, 8, 3), (32, 32, 8, 1)]]


@triton.autotune(configs=_CONFIGS, key=["ROWS", "SQ", "NSPLIT", "MAXLEN_BUCKET", "BATCH_BUCKET"])
@triton.jit
def _stage1(Q, KV, BT, SEQ, OP, LSE, sm_scale_log2,
            stride_qb, stride_qr, stride_kvp, stride_btb, stride_opb, stride_opr, stride_ops, stride_lb, stride_lr,
            ROWS: tl.constexpr, HEADS: tl.constexpr, SQ: tl.constexpr, PAGE: tl.constexpr, NSPLIT: tl.constexpr,
            MAXLEN_BUCKET: tl.constexpr, BATCH_BUCKET: tl.constexpr, DC: tl.constexpr, DR: tl.constexpr,
            BLOCK_M: tl.constexpr, BLOCK_N: tl.constexpr):
    b = tl.program_id(0)
    mb = tl.program_id(1)
    sp = tl.program_id(2)
    seqlen = tl.load(SEQ + b)
    rows = mb * BLOCK_M + tl.arange(0, BLOCK_M)
    rmask = rows < ROWS
    kv_end = seqlen - SQ + rows // HEADS + 1                 # exclusive causal end per query row
    split_len = tl.cdiv(seqlen, NSPLIT)
    start = sp * split_len
    end = tl.minimum(start + split_len, seqlen)
    dc = tl.arange(0, DC)
    dr = tl.arange(0, DR)
    qbase = Q + b * stride_qb + rows[:, None] * stride_qr
    q_c = tl.load(qbase + dc[None, :], mask=rmask[:, None], other=0.0)
    q_r = tl.load(qbase + DC + dr[None, :], mask=rmask[:, None], other=0.0)
    m_i = tl.full([BLOCK_M], float("-inf"), tl.float32)
    l_i = tl.zeros([BLOCK_M], tl.float32)
    acc = tl.zeros([BLOCK_M, DC], tl.float32)
    for n0 in range(start, end, BLOCK_N):
        offs = n0 + tl.arange(0, BLOCK_N)
        nmask = offs < end
        page = tl.load(BT + b * stride_btb + offs // PAGE, mask=nmask, other=0).to(tl.int64)
        base = page * stride_kvp + (offs % PAGE) * (DC + DR)
        kc = tl.load(KV + base[:, None] + dc[None, :], mask=nmask[:, None], other=0.0)
        kr = tl.load(KV + base[:, None] + DC + dr[None, :], mask=nmask[:, None], other=0.0)
        qk = tl.dot(q_c, tl.trans(kc)) + tl.dot(q_r, tl.trans(kr))
        qk = qk * sm_scale_log2
        valid = nmask[None, :] & (offs[None, :] < kv_end[:, None])
        qk = tl.where(valid, qk, float("-inf"))
        m_new = tl.maximum(m_i, tl.max(qk, 1))
        m_safe = tl.where(m_new == float("-inf"), 0.0, m_new)
        alpha = tl.math.exp2(m_i - m_safe)
        p = tl.math.exp2(qk - m_safe[:, None])
        l_i = l_i * alpha + tl.sum(p, 1)
        acc = acc * alpha[:, None] + tl.dot(p.to(kc.dtype), kc)
        m_i = m_new
    out = acc / tl.where(l_i == 0.0, 1.0, l_i)[:, None]
    lse = tl.where(l_i == 0.0, float("-inf"), m_i + tl.math.log2(tl.where(l_i == 0.0, 1.0, l_i)))
    tl.store(OP + b * stride_opb + rows[:, None] * stride_opr + sp * stride_ops + dc[None, :], out, mask=rmask[:, None])
    tl.store(LSE + b * stride_lb + rows * stride_lr + sp, lse, mask=rmask)


@triton.jit
def _stage2(OP, LSE, O, stride_opb, stride_opr, stride_ops, stride_lb, stride_lr, stride_ob, stride_or,
            NSPLIT: tl.constexpr, NSPLIT_P2: tl.constexpr, DC: tl.constexpr):
    b = tl.program_id(0)
    r = tl.program_id(1)
    s = tl.arange(0, NSPLIT_P2)
    smask = s < NSPLIT
    lse = tl.load(LSE + b * stride_lb + r * stride_lr + s, mask=smask, other=float("-inf"))
    m = tl.max(lse, 0)
    w = tl.where(smask & (lse > float("-inf")), tl.math.exp2(lse - m), 0.0)
    dc = tl.arange(0, DC)
    part = tl.load(OP + b * stride_opb + r * stride_opr + s[:, None] * stride_ops + dc[None, :], mask=smask[:, None],
                   other=0.0)
    o = tl.sum(part * w[:, None], 0) / tl.sum(w, 0)
    tl.store(O + b * stride_ob + r * stride_or + dc, o.to(O.dtype.element_ty))


def num_splits(batch: int, rows: int, maxlen: int, sms: int) -> int:
    """Enough programs to fill the GPU about twice, with at least 256 keys per split (BLOCK_M = 32 assumed)."""
    progs = batch * math.ceil(rows / 32)
    return max(1, min(math.ceil(2 * sms / progs), max(1, maxlen // 256), 32))


class TritonMLA:
    """Holds the partial-result buffers for one shape so that timing excludes allocation."""

    def __init__(self, B: int, SQ: int, H: int, maxlen: int, device="cuda"):
        self.B, self.SQ, self.H = B, SQ, H
        self.rows = SQ * H
        sms = torch.cuda.get_device_properties(device).multi_processor_count
        self.ns = num_splits(B, self.rows, maxlen, sms)
        self.bucket = 1 << max(0, (maxlen - 1).bit_length())
        self.bbucket = 1 << max(0, (B - 1).bit_length())
        self.op = torch.empty(B, self.rows, self.ns, DC, dtype=torch.float32, device=device)
        self.lse = torch.empty(B, self.rows, self.ns, dtype=torch.float32, device=device)

    def __call__(self, q, kv, block_tb, seqlens, sm_scale, out=None):
        B, SQ, H, D = q.shape
        q2 = q.reshape(B, SQ * H, D)
        page = kv.shape[1]
        kv2 = kv.reshape(kv.shape[0], page, D)
        if out is None:
            out = torch.empty(B, SQ, H, DC, dtype=q.dtype, device=q.device)
        o2 = out.view(B, SQ * H, DC)
        grid = lambda META: (B, triton.cdiv(self.rows, META["BLOCK_M"]), self.ns)  # noqa: E731
        _stage1[grid](q2, kv2, block_tb, seqlens, self.op, self.lse, sm_scale * 1.4426950408889634,
                      q2.stride(0), q2.stride(1), kv2.stride(0), block_tb.stride(0),
                      self.op.stride(0), self.op.stride(1), self.op.stride(2), self.lse.stride(0), self.lse.stride(1),
                      ROWS=self.rows, HEADS=H, SQ=SQ, PAGE=page, NSPLIT=self.ns, MAXLEN_BUCKET=self.bucket, BATCH_BUCKET=self.bbucket, DC=DC,
                      DR=D - DC)
        _stage2[(B, self.rows)](self.op, self.lse, o2, self.op.stride(0), self.op.stride(1), self.op.stride(2),
                                self.lse.stride(0), self.lse.stride(1), o2.stride(0), o2.stride(1),
                                NSPLIT=self.ns, NSPLIT_P2=triton.next_power_of_2(self.ns), DC=DC, num_warps=8)
        return out

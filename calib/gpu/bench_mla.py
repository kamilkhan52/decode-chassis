"""EXP07 part B: time weight-absorbed MLA decode attention (DeepSeek-V3/R1 shapes) under several kernels on one GPU.

Kernels (each skipped, with the reason recorded, if it is unavailable on this GPU):
  flashmla        DeepSeek FlashMLA (Hopper only), paged KV, page 64
  flashinfer_fa3  FlashInfer BatchMLAPagedAttentionWrapper, backend "fa3" (Hopper only)
  flashinfer_fa2  the same wrapper, backend "fa2" (Ampere and later)
  triton_generic  calib/gpu/triton_mla.py (textbook flash-decoding in Triton, autotuned over 8 tile shapes)
  torch_unfused   two cuBLAS batched GEMMs plus a softmax (no fused attention kernel), contiguous KV
Also measured: attained BF16 GEMM throughput and device-to-device copy bandwidth, as achievable peaks.

Every case appends one JSON line to <out>/cases.jsonl; a rerun skips cases already there.
Usage: python bench_mla.py --out DIR [--quick]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import subprocess
import sys
import time
import traceback

import torch
import triton
from triton.testing import do_bench

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from triton_mla import TritonMLA  # noqa: E402

H, D, DV, PAGE = 128, 576, 512, 64
SCALE = 1.0 / math.sqrt(192)          # DeepSeek-V3 softmax scale base (qk_nope 128 + rope 64); value does not affect time
BATCHES = (1, 8, 32, 64, 128, 256, 512)
CTXS = (2048, 8192, 16384)
SQS = (1, 2, 3, 4)
KERNELS = ("flashmla", "flashinfer_fa3", "flashinfer_fa2", "triton_generic", "torch_unfused")

# Vendor-spec dense peaks (BF16 tensor, no sparsity) and memory bandwidth; sources in the EXP07 note.
SPEC = {"H100 NVL": (835.5e12, 3.9e12), "L40S": (362.05e12, 864e9), "RTX 6000 Ada": (364.2e12, 960e9),
        "H100 80GB HBM3": (989.4e12, 3.35e12), "A100": (312e12, 2.0e12)}


def spec_for(name: str):
    for k, v in SPEC.items():
        if k in name:
            return v
    return (float("nan"), float("nan"))


def make_inputs(B, ctx, sq, gen):
    """Paged latent cache with a shuffled page table (as after many allocations), all sequences at length ctx."""
    pages_per = math.ceil(ctx / PAGE)
    n_pages = B * pages_per
    kv = torch.randn(n_pages, PAGE, 1, D, dtype=torch.bfloat16, device="cuda", generator=gen) * 0.5
    perm = torch.randperm(n_pages, device="cuda", generator=gen).to(torch.int32)
    bt = perm.view(B, pages_per).contiguous()
    seq = torch.full((B,), ctx, dtype=torch.int32, device="cuda")
    q = torch.randn(B, sq, H, D, dtype=torch.bfloat16, device="cuda", generator=gen) * 0.5
    return q, kv, bt, seq


def ref_attention(q, kv, bt, seq):
    """fp32 reference for correctness checks (small shapes only)."""
    B, sq = q.shape[:2]
    outs = []
    for b in range(B):
        L = int(seq[b])
        pages = bt[b, :math.ceil(L / PAGE)].long()
        k = kv[pages].reshape(-1, D)[:L].float()
        s = torch.einsum("shd,nd->shn", q[b].float(), k) * SCALE
        pos = torch.arange(L, device=q.device)
        lim = L - sq + torch.arange(sq, device=q.device)
        s = s.masked_fill(pos[None, None, :] > lim[:, None, None], float("-inf"))
        outs.append(torch.einsum("shn,nd->shd", s.softmax(-1), k[:, :DV]))
    return torch.stack(outs)


# ---------------------------------------------------------------- kernels: each returns a zero-argument callable
def k_flashmla(q, kv, bt, seq):
    import flash_mla
    B, sq = q.shape[:2]
    try:
        md, ns = flash_mla.get_mla_metadata(seq, sq * H // 1, 1)
    except TypeError:
        md, ns = flash_mla.get_mla_metadata(seq, sq * H, 1, H)
    def f():
        return flash_mla.flash_mla_with_kvcache(q, kv, bt, seq, DV, md, ns, causal=True)[0]
    return f


_WS = {}


def k_flashinfer(backend):
    def make(q, kv, bt, seq):
        import flashinfer
        B, sq = q.shape[:2]
        if "ws" not in _WS:
            _WS["ws"] = torch.empty(256 * 1024 * 1024, dtype=torch.int8, device="cuda")
        w = flashinfer.mla.BatchMLAPagedAttentionWrapper(_WS["ws"], backend=backend)
        pages_per = bt.shape[1]
        qo_indptr = torch.arange(B + 1, dtype=torch.int32, device="cuda") * sq
        kv_indptr = torch.arange(B + 1, dtype=torch.int32, device="cuda") * pages_per
        ckv = kv[:, :, 0, :DV].contiguous()
        kpe = kv[:, :, 0, DV:].contiguous()
        w.plan(qo_indptr, kv_indptr, bt.reshape(-1).contiguous(), seq, H, DV, D - DV, PAGE, True, SCALE,
               torch.bfloat16, torch.bfloat16)
        qn = q.reshape(B * sq, H, D)[:, :, :DV].contiguous()
        qp = q.reshape(B * sq, H, D)[:, :, DV:].contiguous()
        def f():
            return w.run(qn, qp, ckv, kpe).view(B, sq, H, DV)
        return f
    return make


def k_triton(q, kv, bt, seq):
    B, sq = q.shape[:2]
    t = TritonMLA(B, sq, H, int(seq.max()))
    out = torch.empty(B, sq, H, DV, dtype=q.dtype, device="cuda")
    return lambda: t(q, kv, bt, seq, SCALE, out)


def k_torch(q, kv, bt, seq):
    B, sq = q.shape[:2]
    L = int(seq.max())
    if B * sq * H * L * 6 > 12e9:                     # fp32 scores + bf16 probabilities
        raise MemoryError("scores too large for the unfused path")
    k = kv[bt.long()].reshape(B, -1, D)[:, :L].contiguous()      # contiguous cache (gather not timed)
    qq = q.reshape(B, sq * H, D)
    pos = torch.arange(L, device="cuda")
    lim = (L - sq + torch.arange(sq, device="cuda")).repeat_interleave(H)
    mask = pos[None, :] > lim[:, None]
    def f():
        s = torch.bmm(qq, k.transpose(1, 2)).float().mul_(SCALE).masked_fill_(mask, float("-inf"))
        p = s.softmax(-1).to(torch.bfloat16)
        return torch.bmm(p, k[:, :, :DV]).view(B, sq, H, DV)
    return f


MAKERS = {"flashmla": k_flashmla, "flashinfer_fa3": k_flashinfer("fa3"), "flashinfer_fa2": k_flashinfer("fa2"),
          "triton_generic": k_triton, "torch_unfused": k_torch}


def available(name, cc):
    if name in ("flashmla", "flashinfer_fa3") and cc[0] != 9:
        return "needs Hopper (sm90)"
    try:
        if name == "flashmla":
            import flash_mla  # noqa: F401
        if name.startswith("flashinfer"):
            import flashinfer  # noqa: F401
    except Exception as e:  # noqa: BLE001
        return f"import failed: {e!r}"[:300]
    return None


def flops_bytes(B, ctx, sq):
    flops = B * sq * H * ctx * (2 * D + 2 * DV)     # as model/gpu_step.attn_decode_flops (causal triangle ignored)
    byts = B * ctx * D * 2 + B * sq * H * (D + DV) * 2
    return flops, byts


def achievable_peaks():
    a = torch.randn(8192, 8192, dtype=torch.bfloat16, device="cuda")
    b = torch.randn(8192, 8192, dtype=torch.bfloat16, device="cuda")
    t = do_bench(lambda: a @ b, warmup=50, rep=500, return_mode="median") * 1e-3
    gemm = 2 * 8192 ** 3 / t
    x = torch.empty(2 * 1024 ** 3, dtype=torch.uint8, device="cuda")
    y = torch.empty_like(x)
    t = do_bench(lambda: y.copy_(x), warmup=10, rep=300, return_mode="median") * 1e-3
    copy = 2 * x.numel() / t
    del a, b, x, y
    torch.cuda.empty_cache()
    return gemm, copy


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--quick", action="store_true", help="tiny grid, for a smoke test")
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = torch.cuda.get_device_name()
    cc = torch.cuda.get_device_capability()
    peak, bw = spec_for(dev)
    meta_f = out / "meta.json"
    if not meta_f.exists():
        gemm, copy = achievable_peaks()
        smi = subprocess.run(["nvidia-smi", "-q", "-d", "CLOCK,POWER"], capture_output=True, text=True).stdout
        meta = dict(device=dev, cc=list(cc), torch=torch.__version__, triton=triton.__version__,
                    cuda=torch.version.cuda, spec_bf16_flops=peak, spec_bw=bw, gemm_bf16_flops=gemm, copy_bw=copy,
                    host=os.uname().nodename, time=time.strftime("%Y-%m-%d %H:%M:%S %Z"), nvidia_smi=smi)
        for mod in ("flashinfer", "flash_mla"):
            try:
                meta[mod] = getattr(__import__(mod), "__version__", "unknown")
            except Exception as e:  # noqa: BLE001
                meta[mod] = f"unavailable: {e!r}"[:200]
        meta["flash_mla_commit"] = os.environ.get("FLASH_MLA_COMMIT", "")
        meta_f.write_text(json.dumps(meta, indent=1))
        print(json.dumps({k: v for k, v in meta.items() if k != "nvidia_smi"}), flush=True)
    meta = json.loads(meta_f.read_text())

    skip = {k: available(k, cc) for k in KERNELS}
    print("skipped:", {k: v for k, v in skip.items() if v}, flush=True)
    gen = torch.Generator(device="cuda").manual_seed(7)

    # Correctness: every available kernel against the fp32 reference, small shapes, odd lengths.
    corr_f = out / "correctness.json"
    if not corr_f.exists():
        corr = {}
        for sq in SQS:
            q, kv, bt, seq = make_inputs(3, 1000, sq, gen)
            seq = torch.tensor([1000, 777, 130], dtype=torch.int32, device="cuda")
            ref = ref_attention(q, kv, bt, seq)
            for k in KERNELS:
                if skip[k]:
                    continue
                try:
                    if k == "torch_unfused":      # contiguous path assumes equal lengths
                        s2 = torch.full_like(seq, 1000)
                        o = MAKERS[k](q, kv, bt, s2)()
                        r2 = ref_attention(q, kv, bt, s2)
                        err = (o.float() - r2).abs().max().item()
                    else:
                        o = MAKERS[k](q, kv, bt, seq)()
                        err = (o.float() - ref).abs().max().item()
                    corr[f"{k}_sq{sq}"] = err
                except Exception as e:  # noqa: BLE001
                    corr[f"{k}_sq{sq}"] = f"error: {e!r}"[:300]
        corr_f.write_text(json.dumps(corr, indent=1))
        print("correctness:", corr, flush=True)

    done = set()
    cf = out / "cases.jsonl"
    if cf.exists():
        for line in cf.read_text().splitlines():
            r = json.loads(line)
            done.add((r["kernel"], r["B"], r["ctx"], r["sq"]))
    batches, ctxs, sqs = ((1, 64, 256), (2048, 8192), (1, 4)) if a.quick else (BATCHES, CTXS, SQS)
    # Headline shapes first (ctx 8k, large batch), so a pre-emption still leaves the cases that matter.
    order = sorted(((B, c, s) for c in ctxs for B in batches for s in sqs),
                   key=lambda x: (x[1] != 8192, -x[0] if x[0] >= 64 else 1e9, x[2]))
    free = torch.cuda.mem_get_info()[0]
    for B, ctx, sq in order:
        kv_gb = B * math.ceil(ctx / PAGE) * PAGE * D * 2 / 1e9
        if 2.6 * kv_gb * 1e9 > free:                  # fused cache + flashinfer's split copy + headroom
            continue
        q = kv = bt = seq = None
        for k in KERNELS:
            if skip[k] or (k, B, ctx, sq) in done:
                continue
            if q is None:
                q, kv, bt, seq = make_inputs(B, ctx, sq, gen)
            rec = dict(kernel=k, B=B, ctx=ctx, sq=sq, device=meta["device"])
            try:
                f = MAKERS[k](q, kv, bt, seq)
                f()
                torch.cuda.synchronize()
                t = do_bench(f, warmup=20, rep=150, return_mode="median") * 1e-3
                fl, by = flops_bytes(B, ctx, sq)
                rec.update(t_us=t * 1e6, tflops=fl / t / 1e12, gbs=by / t / 1e9,
                           eta_c_spec=fl / t / meta["spec_bf16_flops"], eta_m_spec=by / t / meta["spec_bw"],
                           eta_c_gemm=fl / t / meta["gemm_bf16_flops"], eta_m_copy=by / t / meta["copy_bw"])
            except Exception as e:  # noqa: BLE001
                rec["error"] = f"{type(e).__name__}: {e}"[:400]
                if not isinstance(e, MemoryError):
                    traceback.print_exc()
            with cf.open("a") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(json.dumps(rec), flush=True)
            torch.cuda.empty_cache()
        del q, kv, bt, seq
        torch.cuda.empty_cache()


if __name__ == "__main__":
    main()

"""EXP07 follow-up (independent review, finding 1): time SGLang's public Triton MLA decode kernel (vendored at commit 9f635ea,
the version vLLM adapts) on the 16 headline cells, with SGLang's default 8 KV splits. q_len 1 is the kernel's native case;
for q_len 2-4 each draft token is run as its own decode query over its causal prefix ("flattened": the KV is re-read per
draft, as a decode-only kernel must). Appends to <out>/cases_sglang.jsonl; reruns skip finished cells.
Usage: python bench_sglang.py --out DIR
"""
import argparse, json, math, pathlib, sys, traceback
import torch
from triton.testing import do_bench
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bench_mla as BM
from sglang_decode_attention import decode_attention_fwd

SPLITS = 8          # SGLang's default --triton-attention-num-kv-splits


def make(q, kv, bt, seq):
    B, sq = q.shape[:2]
    P = BM.PAGE
    kbuf = kv.reshape(-1, 1, BM.D)
    vbuf = kbuf[..., :BM.DV]
    L = int(seq.max())
    t = torch.arange(L, device="cuda")
    req_to_token = (bt.long()[:, t // P] * P + (t % P)).to(torch.int32)          # (B, L) token indices
    b_req_idx = torch.arange(B, device="cuda", dtype=torch.int32).repeat_interleave(sq)
    s_idx = torch.arange(sq, device="cuda", dtype=torch.int32).repeat(B)
    b_seq_len = (seq.repeat_interleave(sq) - sq + s_idx + 1).to(torch.int32)    # causal prefix per draft row
    qq = q.reshape(B * sq, BM.H, BM.D)
    o = torch.empty(B * sq, BM.H, BM.DV, dtype=q.dtype, device="cuda")
    logits = torch.empty(B * sq, BM.H, SPLITS, BM.DV + 1, dtype=torch.float32, device="cuda")
    def f():
        decode_attention_fwd(qq, kbuf, vbuf, o, req_to_token, b_req_idx, b_seq_len, logits, SPLITS, BM.SCALE)
        return o.view(B, sq, BM.H, BM.DV)
    return f


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    gen = torch.Generator(device="cuda").manual_seed(7)
    cf = out / "correctness_sglang.json"
    if not cf.exists():
        corr = {}
        for sq in BM.SQS:
            q, kv, bt, seq = BM.make_inputs(3, 1000, sq, gen)
            seq = torch.tensor([1000, 777, 130], dtype=torch.int32, device="cuda")
            ref = BM.ref_attention(q, kv, bt, seq)
            o = make(q, kv, bt, seq)().float()
            corr[f"triton_sglang_sq{sq}"] = dict(abs=(o - ref).abs().max().item(),
                                                 rel=((o - ref).abs().max() / ref.abs().max()).item())
        cf.write_text(json.dumps(corr, indent=1)); print(corr, flush=True)
    meta = json.loads((out / "meta.json").read_text())
    done = set()
    cpath = out / "cases_sglang.jsonl"
    if cpath.exists():
        done = {(r["B"], r["ctx"], r["sq"]) for r in map(json.loads, cpath.read_text().splitlines())}
    for B in (256, 128, 64, 32):
        for sq in BM.SQS:
            if (B, 8192, sq) in done:
                continue
            q, kv, bt, seq = BM.make_inputs(B, 8192, sq, gen)
            rec = dict(kernel="triton_sglang", B=B, ctx=8192, sq=sq, device=meta["device"], splits=SPLITS)
            try:
                f = make(q, kv, bt, seq); f(); torch.cuda.synchronize()
                t = do_bench(f, warmup=20, rep=300, return_mode="median") * 1e-3
                fl, by = BM.flops_bytes(B, 8192, sq)
                rec.update(t_us=t * 1e6, tflops=fl / t / 1e12, eta_c_spec=fl / t / meta["spec_bf16_flops"])
            except Exception as e:  # noqa: BLE001
                rec["error"] = f"{type(e).__name__}: {e}"[:400]; traceback.print_exc()
            with cpath.open("a") as fh:
                fh.write(json.dumps(rec) + "\n")
            print(json.dumps(rec), flush=True)
            del q, kv, bt, seq; torch.cuda.empty_cache()


if __name__ == "__main__":
    main()

"""EXP07 deviation check: bench_mla.py called FlashMLA without softmax_scale, so FlashMLA used its default 1/sqrt(576) while
the fp32 reference used 1/sqrt(192). This reruns the same correctness cases with softmax_scale passed, and times one headline
case both ways to show the scale does not change the time."""
import json, math, sys, pathlib
import torch
from triton.testing import do_bench
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bench_mla as BM
import flash_mla

def call(q, kv, bt, seq, scale):
    md, ns = flash_mla.get_mla_metadata(seq, q.shape[1] * BM.H, 1)
    return lambda: flash_mla.flash_mla_with_kvcache(q, kv, bt, seq, BM.DV, md, ns, softmax_scale=scale, causal=True)[0]

gen = torch.Generator(device="cuda").manual_seed(7)
out = {}
for sq in BM.SQS:
    q, kv, bt, seq = BM.make_inputs(3, 1000, sq, gen)
    seq = torch.tensor([1000, 777, 130], dtype=torch.int32, device="cuda")
    ref = BM.ref_attention(q, kv, bt, seq)
    out[f"flashmla_sq{sq}_scale_passed"] = (call(q, kv, bt, seq, BM.SCALE)().float() - ref).abs().max().item()
    out[f"flashmla_sq{sq}_default_scale"] = (call(q, kv, bt, seq, None)().float() - ref).abs().max().item()
q, kv, bt, seq = BM.make_inputs(256, 8192, 3, gen)
for name, sc in (("t_us_scale_passed", BM.SCALE), ("t_us_default_scale", None)):
    out[name] = do_bench(call(q, kv, bt, seq, sc), warmup=20, rep=150, return_mode="median") * 1e3
print(json.dumps(out, indent=1))
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1))

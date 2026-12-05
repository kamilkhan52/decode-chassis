"""CPU check of triton_mla.py indexing with TRITON_INTERPRET=1 (small shapes, fp32). Not part of the measurement."""
import math, os, sys
os.environ["TRITON_INTERPRET"] = "1"
import torch
import triton


class FakeAutotune:                     # Triton 3.2's autotuner needs a GPU driver; use the first config instead
    def __init__(self, fn, cfg):
        self.fn, self.cfg = fn, cfg

    def __getitem__(self, grid):
        def run(*a, **k):
            k2 = dict(k, **self.cfg.kwargs)
            return self.fn[grid(k2) if callable(grid) else grid](*a, **k2)
        return run


triton.autotune = lambda configs, key, **kw: (lambda fn: FakeAutotune(fn, configs[0]))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import triton_mla as T

torch.manual_seed(0)
H, D, DV, PAGE = 128, 576, 512, 64
class P: multi_processor_count = 500   # forces several KV splits
torch.cuda.get_device_properties = lambda d: P()
for B, sq, lens in [(2, 1, [200, 77]), (3, 3, [130, 64, 300]), (2, 4, [1100, 700])]:
    maxlen = max(lens)
    pages = math.ceil(maxlen / PAGE)
    kv = torch.randn(B * pages, PAGE, 1, D) * 0.5
    bt = torch.randperm(B * pages).to(torch.int32).view(B, pages)
    seq = torch.tensor(lens, dtype=torch.int32)
    q = torch.randn(B, sq, H, D) * 0.5
    t = T.TritonMLA(B, sq, H, maxlen, device="cpu")
    out = torch.empty(B, sq, H, DV)
    t(q, kv, bt, seq, 0.07, out)
    err = 0
    for b in range(B):
        L = lens[b]
        k = kv[bt[b, :math.ceil(L / PAGE)].long()].reshape(-1, D)[:L]
        s = torch.einsum("shd,nd->shn", q[b], k) * 0.07
        pos = torch.arange(L); lim = L - sq + torch.arange(sq)
        s = s.masked_fill(pos[None, None, :] > lim[:, None, None], float("-inf"))
        ref = torch.einsum("shn,nd->shd", s.softmax(-1), k[:, :DV])
        err = max(err, (out[b] - ref).abs().max().item())
    print(f"B={B} sq={sq} splits={t.ns} max abs err {err:.2e}")

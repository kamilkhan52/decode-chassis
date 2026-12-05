"""EXP16: whole-model decode step time with vLLM on one GPU (experiments/EXP16_whole_model_decode_h100.md).

Decode step = (t(T2) - t(T1)) / (T2 - T1) for B random-token prompts of length ctx, ignore_eos, two repeats (median).
Writes one JSON line per cell to OUT as it finishes; cells already in OUT are skipped.
Usage: python bench_vllm_decode.py MODEL OUT.jsonl [--no-min-tokens] [--eager]
"""
import argparse
import json
import os
import random
import time

import torch

T1, T2 = 96, 352
GRID = {1024: [1, 4, 16, 64, 256], 8192: [1, 4, 16, 48]}


def copy_bw(gib=2, reps=20):
    n = gib * (1 << 30)
    a = torch.empty(n, dtype=torch.uint8, device="cuda")
    b = torch.empty_like(a)
    for _ in range(3):
        b.copy_(a)
    torch.cuda.synchronize()
    ts = []
    for _ in range(reps):
        s, e = torch.cuda.Event(True), torch.cuda.Event(True)
        s.record(); b.copy_(a); e.record(); torch.cuda.synchronize()
        ts.append(s.elapsed_time(e) / 1e3)
    ts.sort()
    del a, b
    torch.cuda.empty_cache()
    return 2 * n / ts[len(ts) // 2]          # read + write bytes per second


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("out")
    parser.add_argument("--no-min-tokens", action="store_true")
    parser.add_argument("--eager", action="store_true")
    parser.add_argument("--cell", nargs=2, type=int, metavar=("CONTEXT", "BATCH"))
    args = parser.parse_args()
    model, out = args.model, args.out
    selected = tuple(args.cell) if args.cell else None
    if selected and selected[1] not in GRID.get(selected[0], ()):
        parser.error("--cell must name a context and batch from the experiment grid")
    protocol = dict(min_tokens=not args.no_min_tokens, enforce_eager=args.eager)
    done = set()
    if os.path.exists(out):
        for line in open(out):
            r = json.loads(line)
            if r["kind"] == "decode" and r.get("protocol", dict(min_tokens=True, enforce_eager=False)) != protocol:
                raise ValueError(f"Timing protocol differs from existing rows in {out}")
            done.add((r.get("model"), r.get("ctx"), r.get("batch"), r.get("kind")))
    f = open(out, "a")
    if (model, None, None, "copy") not in done:
        f.write(json.dumps(dict(model=model, ctx=None, batch=None, kind="copy", copy_bytes_per_s=copy_bw(),
                                gpu=torch.cuda.get_device_name(0))) + "\n"); f.flush()
    from vllm import LLM, SamplingParams
    from vllm.inputs import TokensPrompt
    from transformers import AutoTokenizer

    vocab = AutoTokenizer.from_pretrained(model).vocab_size
    rng = random.Random(0)
    for ctx, batches in GRID.items():
        todo = [b for b in batches if (model, ctx, b, "decode") not in done and selected in (None, (ctx, b))]
        if todo:
            t0 = time.time()
            llm = LLM(model=model, kv_cache_dtype="fp8", max_num_seqs=max(batches), max_model_len=ctx + T2 + 64,
                      enable_prefix_caching=False, gpu_memory_utilization=0.90, seed=0, enforce_eager=args.eager)
            load_s = time.time() - t0
        for B in batches:
            prompts = [TokensPrompt(prompt_token_ids=[rng.randrange(1000, vocab - 1000) for _ in range(ctx)])
                       for _ in range(B)]
            if B not in todo:
                continue
            print(f"Timing {model} at context {ctx}, batch {B}", flush=True)
            reps = []
            wall_s = []
            for _ in range(2):
                ts = {}
                for T in (T1, T2):
                    sp = SamplingParams(max_tokens=T, min_tokens=T if protocol["min_tokens"] else 0,
                                        ignore_eos=True, temperature=0.0)
                    torch.cuda.synchronize(); s = time.perf_counter()
                    outs = llm.generate(prompts, sp, use_tqdm=False)
                    torch.cuda.synchronize(); ts[T] = time.perf_counter() - s
                    assert len(outs) == B and all(len(o.outputs[0].token_ids) == T for o in outs)
                reps.append((ts[T2] - ts[T1]) / (T2 - T1))
                wall_s.append([ts[T1], ts[T2]])
            reps.sort()
            r = dict(model=model, ctx=ctx, batch=B, kind="decode", step_s=sum(reps) / 2, reps=reps,
                     spread=(reps[1] - reps[0]) / reps[0], mean_ctx=ctx + (T1 + T2) / 2, load_s=round(load_s, 1),
                     vllm=__import__("vllm").__version__, protocol=protocol, wall_s=wall_s)
            f.write(json.dumps(r) + "\n"); f.flush()
            print(json.dumps(r), flush=True)
        if todo:
            del llm
            import gc; gc.collect(); torch.cuda.empty_cache()


if __name__ == "__main__":
    main()

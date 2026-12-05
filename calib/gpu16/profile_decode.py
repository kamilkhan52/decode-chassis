"""Capture a diagnostic V1 CUDA-graph trace for EXP16 after a warm-up request."""
import argparse
import os
import random
from pathlib import Path

from torch.profiler import record_function
from vllm.v1.worker.gpu_worker import Worker

from bench_vllm_decode import GRID, T2


class ProfiledWorker(Worker):
    def execute_model(self, scheduler_output):
        with record_function("exp16_execute_model"):
            return super().execute_model(scheduler_output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model")
    parser.add_argument("trace_dir", type=Path)
    args = parser.parse_args()
    args.trace_dir.mkdir(parents=True, exist_ok=True)
    os.environ["VLLM_TORCH_PROFILER_DIR"] = str(args.trace_dir.resolve())

    from vllm import LLM, SamplingParams
    from vllm.inputs import TokensPrompt

    ctx, tokens = 1024, 32
    engine = LLM(model=args.model, kv_cache_dtype="fp8", max_num_seqs=max(GRID[ctx]),
                 max_model_len=ctx + T2 + 64, enable_prefix_caching=False, gpu_memory_utilization=0.90,
                 seed=0, worker_cls="profile_decode.ProfiledWorker")
    vocab = engine.get_tokenizer().vocab_size
    rng = random.Random(0)
    prompt = TokensPrompt(prompt_token_ids=[rng.randrange(1000, vocab - 1000) for _ in range(ctx)])
    sampling = SamplingParams(max_tokens=tokens, min_tokens=0, ignore_eos=True, temperature=0.0)
    engine.generate([prompt], sampling, use_tqdm=False)

    engine.start_profile()
    try:
        result = engine.generate([prompt], sampling, use_tqdm=False)
        assert len(result) == 1 and len(result[0].outputs[0].token_ids) == tokens
    finally:
        engine.stop_profile()


if __name__ == "__main__":
    main()

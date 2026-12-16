# EXP77: how much of the CPU decode gap is llama.cpp? A tuned CPU serving engine on the same node (Plan 6.2 follow-up)

Status: **preregistered 2026-12-16 04:46 PT (Claude Opus 5.5, research lane), before any build or measurement.**

## Why
EXP75 measured dense Qwen3-8B batch-1 decode on one socket of a 2× EPYC 9334 (DDR5-4800 assumed) at 0.46 of spec, which is
0.74 of the streaming ceiling (0.63 of spec) measured in the same run [measured, `results/EXP75/summary.json`]. The 0.74 is the
share that decode software keeps of what the memory delivers. Plan 6.2's follow-up asks to separate device streaming efficiency
from software overhead before any transferable factor is fitted. A second, independently written engine on the same node and the
same model tells whether 0.74 is a llama.cpp property or close to what CPU decode software reaches.

## Method
1. **Engine (in order of preference, check prebuilt first):** (a) vLLM CPU backend from a prebuilt x86 CPU wheel or the public
   CPU container image converted with Apptainer if available on Cashew; (b) SGLang CPU backend, prebuilt only; (c) PyTorch eager
   `transformers` generate with `torch.compile` off, BF16, as a floor (not "tuned"; reported separately). Compute nodes lack g++/git
   (memory `cashew_gpu_build_env`): any build happens on the login node into `~/decode-chassis/exp77_venv`. Two tries per engine;
   if (a) and (b) both fail, record the blocker and run (c) only.
2. **Node and conditions:** the idle chiu-gpu1 node exclusive (`--exclusive`, GPU unused), same as EXP75; one socket pinned
   (`numactl --cpunodebind=0 --membind=0`), threads = cores of that socket; machine otherwise idle.
3. **Model and precision:** Qwen3-8B. Precision is not identical across engines (llama.cpp Q8_0 ≈ 8.5 bits per weight; vLLM CPU
   BF16 or its INT8/W8A8 path if prebuilt). Bytes per step are computed per engine from its own weight format, so the comparison
   is attained bandwidth, not tokens per second.
4. **Measurement:** offline benchmark (vLLM `benchmark_latency` or equivalent) at batch 1, 2, 4, 8, prompt 512, output 128,
   three repeats; step time = (total − prefill) ÷ output tokens. Attained bandwidth = bytes per step ÷ step time, as EXP75.
5. **Streaming ceiling:** reuse EXP75's same-node read benchmark, re-run once in the same allocation to check it holds (±5 %).

## What would support or refute
- **Software share is a llama.cpp property** if the tuned engine's batch-1 attained bandwidth is ≥ 0.85 of the ceiling (≥ 0.54 of
  spec): then CPU decode can sit near the model's 0.62 with mature software, and the gap is software maturity.
- **0.74 is typical of CPU decode software** if the engine lands within ±0.08 of llama.cpp's 0.74 of ceiling.
- **llama.cpp is the better CPU engine** if the engine is below 0.66 of ceiling (reported; then EXP75's 0.46 stands as the best
  measured CPU point).
- Batch 8 retention (share of batch-1 bandwidth) is reported against EXP75's 54 %; ≥ 80 % would say llama.cpp's batch scaling,
  not the 32-core compute, limited EXP75.
- Either way this calibrates nothing by itself; any change to η_mem needs its own decision and the held-out protocol of Plan 6.2.

## Outputs and budget
`tools/exp77_*.{sh,py}`, `results/EXP77/` (raw logs, `summary.json`). ≤ 4 CPU-h on one exclusive node, ≤ 1 CPU-h login-node
installs; logged in the Compute Ledger. Disk on Cashew: one BF16 model copy (~16 GB) in `~/decode-chassis`, deleted after.
No GPU-hours.

## Deviations
- **16 Dec 04:50 PT:** the first job (870004) failed at model warm-up: vLLM's default torch.compile (Inductor) needs a C++ compiler
  and the compute nodes have no g++. Rerun as job 870005 with `--enforce-eager` (output `exp77/out_eager/`). Eager mode is less
  tuned than vLLM's default, so a result in the "typical" or "llama.cpp better" band is a lower bound for vLLM; a compiled arm
  (`EXP77_MODE=compiled EXP77_FLAGS=" "`, with a C++ compiler provided to Inductor, e.g. a portable g++ in the venv, set via `CXX`)
  is the follow-up before reading those bands.
- **16 Dec 04:52 PT, blocked (two fixes tried):** `--enforce-eager` still reaches Inductor in vLLM 0.29 CPU (job 870005 failed the
  same way; cancelled). A zig C++ wrapper (`pip install ziglang`, `exp77/cxx/g++`, dropping `-fno-tree-loop-vectorize`) gets past
  the flag but has no `omp.h` (no OpenMP). No measurement exists yet. Next fixes, in order: (1) a conda-forge `gxx_linux-64` +
  `libgomp` toolchain unpacked with a static micromamba into `~/decode-chassis/exp77/tc` (no root, prebuilt), `CXX` pointed at it;
  (2) find which vLLM path calls Inductor in eager mode (traceback in `exp77/out_eager/lat_bs1_r1.log`) and disable it by config;
  (3) otherwise arm (c), transformers eager BF16, as the preregistered floor.

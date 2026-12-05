# EXP16: whole-model decode step times on a real serving stack (H100 NVL, vLLM) — Plan 6.2

Preregistered 2026-12-05 ~05:15 PT (Claude Opus 5.5, session 10), before any EXP16 job ran. GPU budget: this job
≤ 1 GPU-hour (week to date 0.50 of 24).

## Why
Two inputs carry the chassis's small-batch decode: the attained share of peak memory bandwidth in decode (the chassis
reference uses eta_mem = 0.62) and the fixed time per layer per step (reference 53 µs per layer at DeepSeek's width,
GPU-equal setting ~8–20 µs). Both come from EXP01's fit to public vendor-stack measurements; we have never timed a whole
model ourselves. EXP07 timed attention kernels only. Measuring a mature open stack on a GPU we can reach tells us
(1) whether our step model, with EXP01's fitted Hopper parameters, predicts whole-model decode steps it was not fitted to,
and (2) what bandwidth share and per-layer overhead a mature stack actually reaches at small batch, where the chassis runs.

## Method
- **Hardware:** Cashew engineering-gpu1, 1 × H100 NVL (94 GB HBM3, 3.9 TB/s spec; EXP07 measured 2.88 TB/s device copy
  and 486 TFLOPS BF16 GEMM, power cap 400 W). The same job re-measures the copy bandwidth.
- **Software:** vLLM 0.8.5.post1 (V1 engine, CUDA graphs on, default kernels), torch 2.6.0 + CUDA 12.4, own venv
  `~/decode-chassis/exp16/venv` on Cashew. Prefix caching off; FP8 KV cache.
- **Models (public, ungated, FP8 block-quantised as their makers ship them):** Qwen/Qwen3-8B-FP8 (dense, GQA 32/8 heads,
  36 layers, hidden 4,096) and Qwen/Qwen3-30B-A3B-FP8 (MoE 128 experts / 8 active, GQA 32/4, 48 layers, hidden 2,048).
- **Grid:** context 1,024: batch 1, 4, 16, 64, 256; context 8,192: batch 1, 4, 16, 48 (the KV limit at 8k).
- **Timing:** for each cell, B random-token prompts of length ctx are submitted at once with `ignore_eos`, once with 96
  and once with 352 output tokens; decode step time = (t352 − t96) / 256. The first 96 steps absorb chunked prefill;
  mean context over the differenced window = ctx + 224. Each cell is run twice and the median is kept; a cell whose two
  repeats differ by > 5 % is flagged.
- **Model prediction:** `model/gpu_step.py step_time` with EXP01's fitted parameters for Hopper, hardware "h100nvl"
  (added: spec bandwidth 3.9 TB/s, 94 GB, FP8 1,671 TFLOPS dense, BF16 835.5), precision "fp8" (FP8 weights and KV),
  TP = EP = 1. Workload entries for both models are added to `data/workloads.yaml` from their public config.json.
- **Derived:** attained bandwidth = bytes read per step (weights touched: all for the dense model; for the MoE the
  non-expert weights plus the expected number of distinct experts touched per layer at that batch, as in our model; plus
  KV bytes) ÷ step time, as a share of the measured copy bandwidth and of spec; per-layer overhead at batch 1 =
  (step − bytes ÷ measured copy bandwidth) ÷ layers.

## What would count
- **Model check:** the step model predicts the measured step times with median absolute error ≤ 15 % over the grid
  (EXP01's held-out errors were 7–18 %). Larger error, or a trend with batch, means the model mis-prices this regime;
  then the error is broken down into bandwidth share vs fixed overhead before any refit (no refit in this experiment).
- **Chassis inputs:** if the mature stack's attained bandwidth share at batch 1–16 (of spec) is ≥ 0.62, the chassis's
  reference eta_mem is not optimistic relative to a mature GPU stack; if it is < 0.55, the chassis reference is
  optimistic and the hand-design ratios must be re-stated with the measured share. Per-layer overhead at batch 1 above
  53 µs (scaled to DeepSeek's width by (7,168 / hidden)^0.8) would mean the chassis reference overhead is optimistic.

## Prior
Model within 15 % median (it was fitted on Hopper FP8 runs); attained bandwidth 0.55–0.70 of spec at batch 1–16 for the
dense model, lower for the MoE at batch 1 (small expert matrices: 768 × 2,048 per expert); per-layer overhead at batch 1
10–25 µs on vLLM with CUDA graphs, i.e. well below the chassis's 53 µs reference.

## Result

**Partial data archived.** Cashew job 840190 exited without usable timing rows after the tokenizer failed.
The retry after the tokenizer dependency fix was job 840197 [measured]. It produced all nine dense-model cells
and one MoE cell before a CUDA illegal-memory-access error in the MoE run. Slurm reports the batch job as
completed because the wrapper continued after the model process failed.
The measurements and job output are in `results/EXP16/decode.jsonl`, `checkpoint_bytes.json`, and `bench_840197.out`.
Analyse the dense grid against the preregistered model before refitting, and recover the missing MoE cells separately.

### MoE recovery protocol, recorded before submission (2026-12-05)

The first failed cell started after the MoE batch-one result at 1,024 input tokens. The asynchronous CUDA error surfaced
at vLLM's minimum-token penalty index assignment. That identifies a path to remove for the first retry, with the actual
faulting kernel still undetermined. Keep the checkpoint, FP8 KV, V1 engine, graphs, prompt seed, shape grid and two
timing repeats. Set `min_tokens=0` while keeping `ignore_eos=True` and the same `max_tokens` values. Verify that every
request emits the requested length. Retime the original MoE batch-one cell to quantify the protocol change. Keep the
original rows and report the graph retry as its own cohort since the sampler work and token paths may change.

Use one H100 NVL at `coe_gpu`, with an 18-minute wall limit for this retry [estimate, 0.30 GPU-hours maximum]. If it
fails again, allow one separately labelled V1 eager-mode probe on the missing cells, capped at 20 GPU-minutes.
The original jobs consumed 0.203 GPU-hours [measured, Slurm jobs 840190 and 840197]. Both retry caps fit within the
original experiment's one-GPU-hour budget. Eager results diagnose the stack and cannot complete the graph cohort.

### Dense sampler control and chassis sensitivity, recorded before running (2026-12-05)

Repeat the dense grid with the same graph retry settings on one H100 NVL within nine GPU-minutes. The original dense
grid has 53.4% median absolute prediction error [model and measured, `results/EXP16/analysis.json`, initial dense
analysis]. Compare each repeated shape with its original timing to see how much of that gap the sampler can explain.
The two retries and the optional eager probe fit within the remaining original GPU budget even at their wall limits.

The original dense grid triggers the preregistered low-bandwidth sensitivity. Apply the low and high observed
end-to-end effective bandwidth fractions for batches 1–16 to the archived DeepSeek-R1 reference chassis at
35 output tokens/s per user. Hold chassis hardware, other timing inputs, and the measured B300 comparison fixed.
Permit the existing serving-layout selection for that hardware. Report this as a stress test since end-to-end
effective bandwidth includes overhead and comes from a different workload and memory system. Keep the frozen GPU
fit and the central chassis estimate.

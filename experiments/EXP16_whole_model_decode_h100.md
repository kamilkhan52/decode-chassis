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

### Batch-one GPU profiling diagnostic, recorded before submission (2026-12-05)

Profile one short-context request for each checkpoint in the recovered V1 graph protocol after a warm-up on the
same input. Use the engine's CPU/CUDA trace profiler and mark each worker model call with `record_function`, since
piecewise graph capture can replay several graphs per step. Estimate GPU busy time and gaps between model calls.
Identify the largest kernel-time contributors by kernel name. Compare timing attribution with the
original copy-based residual. Graph capture can affect profiler visibility and profiler overhead can stretch host
gaps, so treat this as a diagnostic and use the unprofiled rows for model acceptance. Cap the diagnostic at eight
GPU-minutes [estimate] and check the original one-GPU-hour cumulative budget before any further retry.

Job 840233 exited during initialization because vLLM calls Python source inspection on the cloudpickled worker
override [measured, `results/EXP16/bench_840233.out`]. Preregistered retry uses the same profiler and method with a
module-qualified worker class that inspection can load. The retry is capped at six GPU-minutes, within the original
budget even when accounting for the repeatability check below.

### Repeatability check, recorded before submission (2026-12-05)

The recovered mixture-of-experts cell at 8,192 input tokens and batch four crossed the 5% repeat-spread flag
[measured, Cashew 840225]. Retime that shape in the same graph protocol and prompt sequence in a clean process,
cap the retest at six GPU-minutes and preserve both results. Report the original grid verdict and whether substituting
this reproducibility check changes it. Archive the individual short and long run totals to expose the source of jitter.

## Analysis of the frozen model

The analysis uses the published [H100 NVL specifications](https://www.nvidia.com/en-eu/data-center/h100/)
and the pinned [dense FP8 config](https://huggingface.co/Qwen/Qwen3-8B-FP8/blob/220b46e3b2180893580a4454f21f22d3ebb187d3/config.json)
and [MoE FP8 config](https://huggingface.co/Qwen/Qwen3-30B-A3B-FP8/blob/d206ba732169f29bb77fbf80fc2c4b81d4d30782/config.json).
The frozen model is `model/gpu_step.py` at `b0ce6ea`, with the EXP01 fit and the existing width exponent from EXP03.
The reported per-layer residual uses the original preregistered width exponent of 0.8 [model]. Prediction error is
predicted divided by measured step time minus one.

**Dense model.** The original Qwen3-8B grid missed the preregistered 15% limit. Median absolute error was **53.4%**.
Each prediction was faster than measured, by 48.8–55.1%. Measured steps were 9.16–32.11 ms and two-repeat spread
stayed below 2% [measured and model, `results/EXP16/{decode.jsonl,analysis.json}`].

- End-to-end effective bandwidth is calculated payload bytes divided by measured step time. It reached **23–32%**
  of the 3.9 TB/s specification at batches 1–16, and up to 34% over the dense grid [model and measured, same files].
  The device copy reached **2.876 TB/s**, or about 74% of spec [measured, `decode.jsonl`; vendor spec, NVIDIA].
- At batch one, the residual after subtracting the payload at the measured copy rate is **174–181 µs per layer**,
  or **273–283 µs** at DeepSeek-R1 width under the preregistered scaling [model and measured, `analysis.json`].
  This residual includes time spent beyond an ideal payload copy, including compute, layout and kernel work, and
  serving overhead. It cannot identify a chassis per-layer constant by itself.
- The dense long-minus-short context costs correspond to **1.28–1.88 TB/s** for the additional KV payload at
  batches 1, 4 and 16, versus 2.97 TB/s in the fitted bandwidth term [model and measured, `analysis.json`,
  EXP01 fit]. Comparing contexts at the same batch cancels a shared fixed term. The model misses both the
  batch-one step and the extra time for longer context.

**Matched dense sampler control.** Job 840232 completed all nine cells. Disabling minimum-token masking changed
step times by −1.30% to +0.12% (median −0.69%). The median absolute model error stayed at **52.7%**, and the
dense effective bandwidth range stayed at **23–32%** for batches 1–16 [measured and model,
`results/EXP16/{dense_graph_no_min_tokens.jsonl,analysis.json}`]. Both dense grids had zero cells with more
than 5% repeat spread. The timing miss persisted with the sampler operation disabled.

**MoE recovery.** Cashew 840225 completed the full Qwen3-30B-A3B grid with CUDA graphs and minimum-token masking
disabled. The original short batch-one cell was 8.55 ms and the matching retry 8.44 ms. Median absolute error was
**46.1%** in the new grid, with all predictions faster than measured [measured and model, `results/EXP16/analysis.json`].
The long-context batch-four cell was flagged for 53.3% repeat spread and kept in that result. The default fused MoE
configuration was used. The change removed the crashing code path from the run. CUDA's asynchronous report leaves
the original faulting kernel unresolved.

**Flagged MoE shape.** The repeatability check measured **10.17 ms with 2.38% spread** at 8,192 input tokens and
batch four, versus 8.43 ms with 53.3% spread in the recovered grid. The new repeats are close to the slower earlier
repeat (10.21 ms). Substituting the check changes the grid's median absolute error by less than 0.01 percentage points
[measured] [model] `results/EXP16/{moe_repeatability.jsonl,analysis.json}`. The original flagged row remains archived.

For the MoE checkpoint, the input embeddings and LM head are distinct. The [model card](https://huggingface.co/Qwen/Qwen3-30B-A3B-FP8)
reports 3.3B active parameters [vendor spec]. The config gives 3.042B for the parameters streamed for one decode
token and 3.353B if the input table is included [model, `model/arch.py`]. The latter is consistent with the
card within about 2%. The validation test follows that inferred counting convention while the traffic model
counts a lookup of an input row. The checkpoint stores unquantized tensors in FP32 for MoE. The engine loads them
as BF16 and keeps routed FP8 block scales in FP32. This follows the installed loader and is consistent with the
reported 29.0445 GiB model load [measured, `bench_840225.out`; checkpoint headers, `checkpoint_breakdown.json`].
The estimated MoE payload assumes uniformly selected experts. Real routing on the generated tokens can vary with
prompt length. The MoE context deltas therefore give a weaker bandwidth diagnostic than paired dense timings.

**Chassis stress test.** At 35 output tokens/s per user, applying the dense run's low and high effective shares to
the fixed EXP06 GDDR7 reference chassis reduces it from **0.71× to 0.23–0.40×** HGX B300 in decode tokens per
four-year dollar, or **0.89× to 0.29–0.51×** per purchase dollar [model, `results/EXP16/bandwidth_sensitivity.json`,
v3 chassis inputs and EXP06 reference case]. The stress treats end-to-end effective bandwidth as a kernel
efficiency input, so some elapsed work charged by the measurement can also be charged by the model. This is a
downside case for transfer across workloads and devices. The small single-GPU Qwen stack has no measured correction
for the GDDR7 chassis or the tuned B300 DeepSeek-R1 frontier.

**Batch-one trace.** The corrected profiling job 840245 recorded both checkpoints at a 1,024-token prompt.
Over 27 steady intervals per model, GPU activity occupied **8.33 of 9.78 ms** on average for Qwen3-8B and
**7.56 of 10.35 ms** for Qwen3-30B-A3B, or **85% and 73%**, respectively [measured, Torch profiler,
`results/EXP16/profile_summary.json`]. For the dense model, block-FP8 CUTLASS matrix multiplies took
**6.09 ms/step** on average. In the MoE trace, fused experts plus expert-block alignment took **2.25 ms/step**,
and block-FP8 CUTLASS matrix multiplies took **1.83 ms/step**. These GPU durations show that host-side gaps alone
cannot account for the miss. A trace mixes memory, compute and device-side software costs and adds some overhead.
The unprofiled timings remain the calibration result. Raw compressed traces are on Cashew under
`~/decode-chassis/exp16/results/profile_840245_{dense,moe}/`. The summary records their hashes, and
`tools/exp16_profile_summary.py` reproduces it.

**Closeout.** All two-repeat timing data and Slurm logs are archived. Both model checks reject the frozen fit
under these Qwen/vLLM conditions. The completed experiment used **0.495 H100 GPU-hours** across all original
and follow-up jobs [measured, Slurm jobs 840190, 840197, 840225, 840232–840234 and 840245]. Keep the H100
finding as a held-out miss and chassis downside case. A new measurement with phase-level streaming and device
overhead can support a transferable fit.

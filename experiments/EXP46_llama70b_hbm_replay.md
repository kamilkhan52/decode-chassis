# EXP46: do the HBM designs keep their steady-model lead over the B300 on a dense model's real traffic (Llama-3.1-70B)?

Preregistered 2026-12-11 23:20 PT (Claude Opus 5.5, research session), before any EXP46 run.

## Question and prior
EXP45 found the answer model-dependent: on Qwen3-235B (grouped-query MoE) traffic HBM4 per chip reaches 1.74× an HGX B300
per four-year $ and HBM3E 1.11× (24k-request windows, under review), against 0.59× and 0.66× on DeepSeek-R1. The steady
model also puts the HBM designs ahead on dense Llama-3.1-70B FP8 (HBM4 1.577, HBM3E 1.069, chiplets 0.887; serving term
on and off equal, since no layout uses attention data parallelism). Is the Qwen3 result a property of grouped-query models
in general, or of one MoE model? Prior: the lead holds within ±15 % (dense layouts have no busiest-group charge), but HBM4's
layout (nine one-chip replicas, capacity-bound at 53 sequences each) may lose more to long requests than the B300.

## Method
- Designs: the EXP44 seeds of HBM4, HBM3E and GDDR7 via chiplets (as in EXP45), frozen.
- Chassis: `search.fidelity.serving_slowest` with the workload set to `llama31_70b`, FP8, 8k / 1k, 35 tok/s per user;
  slowest mode only (single-group layouts: both modes replay the same table). AISim model `nvidia/Llama-3.1-70B-Instruct-FP8`,
  163,840 KV bytes per token (80 layers × 8 KV heads × 128 × 2, FP8; matches `model/arch.py`).
- Traffic: EXP45 arm C's 24,000-request Bailian chat and coding windows (`results/EXP45/armC_traces/`), real and mean-length.
- B300 side (AISim, trtllm 1.4.0rc2, 8 GPUs, disaggregated as EXP13/17): dense layouts TP1 × 8, TP2 × 4, TP4 × 2 replicas.
  Per trace the layout with the best absolute real-trace goodput is used, and its own trace ÷ mean-length ratio is the GPU
  traffic factor (EXP17's rule). Both B300 cells must spend ≥ 0.5 of the run in the steady window.
- Score: the design's steady Llama ratio (evaluator v5.7, serving term off; equal to on here) × the geometric-mean
  adjustment (chassis factor ÷ B300 factor) over qualifying windows, as EXP45. Crash-as-failure rule as EXP45 arm C.
- Budget: ≤ 4 CPU-h on the Mac, one AISim process, not under nice; no GPU, no proposer calls.
  Runner `tools/exp46_llama_replay.py` → `results/EXP46/`.

## Decision rule
- **Supports "the HBM lead holds on dense grouped-query models"**: HBM4 ≥ 1.0× on both windows, both qualifying.
- **Refutes**: HBM4 < 0.9× on both windows.
- Otherwise not settled. HBM3E and chiplets are reported alongside. The seller's-margin condition of EXP45 applies unchanged.

## Deviation (2026-12-11 23:36 PT, after HBM4's first attempt failed, before any HBM4 number)
HBM4's layout on Llama (nine one-chip replicas, KV-capacity-bound) queues requests beyond its capacity instead of slowing,
so the goodput bracket climbed to concurrency 5,485 on the chat mean-length control and AISim refused the 54,850-request run
("resource_limited: candidate exceeds the host memory budget"). The runner now counts that refusal as a failure, like EXP45's
crash-as-failure rule, so the bracket stops below it; throughput there is already on the capacity plateau. HBM4 is rerun with
this rule; HBM3E and chiplets are unaffected unless they hit the same refusal (reported if so).

## Result (2026-12-11 23:40 PT)
B300 (AISim, 8 GPUs, FP8): best real-trace goodput at TP2 × 4 on both windows (chat 44,670 tok/s, coding 26,310); its
traffic factors 0.852 (chat) and 0.910 (coding), both qualified (TP1 0.774 / 0.912, TP4 0.828 / 0.957 for reference)
[sim, `results/EXP46/gpu.json`]. Chassis, slowest mode (single-group layouts) [model × sim, `results/EXP46/<family>.json`,
length-matched `results/EXP46/length_rescore.json`, `tools/exp46_length.py`]:

| Design | steady 8k | chat adj. (chassis factor) | coding adj. | 8k basis | **length-matched chat (2.2k in) / coding (5.8k in)** |
|---|---|---|---|---|---|
| HBM3E per chip (3 replicas × 3 chips) | 1.069 | 1.086 (0.924) | 1.044 (0.950) | 1.138 | **1.18 / 1.11** (both qualified) |
| GDDR7 via chiplets (3 × 3) | 0.887 | 1.083 (0.922) | 1.049 (0.954) | 0.945 | **0.86 / 0.83** (both qualified) |
| HBM4 per chip (9 × 1 chip, KV-capacity-bound) | 1.577 | 0.780 (0.664) | 0.952 (0.866) | — | 0.71 / 1.40 (**neither qualified**) |

**Decision rule (HBM4 on both windows): not applicable, not settled.** HBM4's one-chip replicas hold only ~53 sequences
each at 8k; on traffic they queue instead of slowing, so the goodput bracket ran to the 8,192 cap (after the 23:36
refusal-as-failure deviation) and the trace runs spent only 0.40–0.43 of the run in steady state. The method (largest
concurrency meeting the TPOT target) does not suit a capacity-bound layout; a TTFT or queueing limit would be needed.
**Supported for HBM3E: on dense Llama-3.1-70B traffic HBM3E per chip beats the B300 per four-year $ by 1.11–1.18 at a 0.5
seller's margin**, and unlike on Qwen3 the lead does not shrink at short contexts (no expert-parallel collectives in a
dense 3-chip tensor-parallel replica). Caveat as EXP45 review finding 2: the adjustments above 1 come from AISim's B300
losing more to traffic (0.85–0.91) than our table-timed chassis (0.92–0.95). Seller's-margin condition as EXP45.

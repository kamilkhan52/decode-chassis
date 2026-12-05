# EXP02: first answer — best decode chassis against HGX B300 at matched per-user speed

Preregistered 2026-12-04 (Claude Opus 5.5, session 3), before the chassis generator produced any number.

## Question
Within the space and power of one HGX B300 server (10 rack units, 14 kW), can a chassis built from contemporary
parts (many compute dies, each with LPDDR5X, GDDR7, SOCAMM2 or DDR5 memory, joined by a commodity scale-up fabric)
deliver at least the B300's decode tokens/s at the same per-user speed, for less money?

## Workloads and operating points
* Models: DeepSeek-R1 FP4 (main; MLA mixture of experts), Llama-3.3-70B FP8 (dense), gpt-oss-120b MXFP4 and
  Qwen3-235B FP8 (grouped-query mixture of experts), Kimi K2 (1T mixture of experts, FP8 or INT4).
* Context: 8,192 input + 1,024 output tokens (matches InferenceX); 32k-token sensitivity.
* Per-user speeds: 20, 35 and 50 output tok/s per user (the "relaxed" to "interactive" classes in data/workloads.yaml).
* Decode only; prefill on GPUs elsewhere (decision 2026-12-04). KV ingest from prefill is costed as network ports.

## Method
* GPU side: the better of the measured InferenceX decode frontier and the calibrated model (EXP01) at each speed;
  cost = HGX B300 server price (assets/prices.csv, low/mid/high).
* Chassis side: `model/chassis.py` enumerates designs (memory type, channels per chip, capacity per channel, chips,
  compute per chip, fabric) under the 10U / 14 kW / board-area limits, prices them bottom-up (die area → wafer cost
  and yield, package, memory, board, fabric, chassis, power, cooling) and times them with the *same* step model as
  the GPU (model/gpu_step.py), using the EXP01 efficiencies and overheads.
* Overheads are the crux, so they are a stated sensitivity: per-layer overhead 5 / 20 / 53 µs (53 = the fitted GPU
  value) and collective latencies 0.5× / 1× / 2× the fitted NVLink values for the chassis fabric.
* Figure of merit: decode tokens/s per dollar of capital at each speed (ratio chassis ÷ GPU), plus tokens/s per
  chassis and per kW. Four-year cost per token with energy as a secondary metric.

## What would support or refute the hypothesis
* **Supports:** for DeepSeek-R1 at 35 tok/s per user, with GPU-equal overheads (53 µs per layer, 1× collectives),
  the best chassis reaches ≥ 1.5× the GPU's tokens/s per dollar and ≥ 0.5× its tokens/s per chassis.
* **Refutes:** the best chassis is below 1.0× the GPU's tokens/s per dollar for DeepSeek-R1 at 35 tok/s per user
  even with the optimistic overheads (5 µs per layer, 0.5× collectives).
* **Conditional:** anything in between; then the result is the condition (e.g. "only if a decode ASIC cuts
  per-layer overhead below X µs", or "only for grouped-query models").
* Also report, regardless of the verdict: which memory type wins; the per-user speed above which the chassis
  cannot follow the GPU at all; and the three largest cost items of the winning design.

## Cost
CPU only, minutes on the Mac. No GPU time.

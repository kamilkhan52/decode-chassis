# EXP45: do the HBM designs keep their steady-model lead over the B300 on real traffic for Qwen3-235B?

Preregistered 2026-12-11 04:27 PT (Claude Opus 5.5, research session), before any EXP45 run; method checked against the
code the same session.

## Question and prior

The Phase 7 sensitivity grid (`results/PHASE7/sensitivity.json`, evaluator v5.7, steady model) puts the HBM designs above
the HGX B300 per four-year dollar on models other than DeepSeek-R1: HBM4 per chip 1.41× on Qwen3-235B-A22B FP8 at 35 tok/s
per user, HBM3E 0.93×; on Llama-3.1-70B 1.58× and 1.07×. Every real-traffic replay so far is DeepSeek-R1 (EXP33–EXP44),
where all designs lose (best 0.66×). If a "yes" exists for some models, it is here, so it must be tested on traffic before
it is claimed.

Prior: the lead shrinks on traffic. EXP20 found that charging the slowest attention group removed the earlier Qwen3 traffic
advantage of the GDDR7 chassis (1.26–1.37 → 0.92–1.01). The HBM designs have 9 chips, each its own attention group, so the
busiest-group charge should be smaller than for 32-chip designs. Expected: HBM4 0.95–1.25× on Qwen3 traffic, HBM3E
0.70–0.95×.

## Method (checked against the code 04:27)

- Designs: the EXP44 seeds of HBM4 (9 chips × 7 stacks × 24 GB, two logic dies, 64-lane torus) and HBM3E (9 × 8 stacks),
  as stored in `results/PHASE7/rack_carryover.json`; the GDDR7 via chiplets seed as a third arm. Frozen.
- Replay: `search/fidelity.serving_slowest` (the check the R1 hook uses) with its workload set to Qwen3-235B-A22B FP8,
  8k in / 1k out, 35 tok/s per user (`SERVING` patched; `make_table` takes the model), AISim model
  `Qwen/Qwen3-235B-A22B-FP8` with 96,256 KV bytes per token (EXP17/EXP20 settings, read by `tools/exp13_replay.py` at import),
  Mooncake chat and tool traces with mean-length synthetic controls, balanced and slowest-group modes.
- GPU side: B300 rows archived by EXP17 (`results/EXP17/goodput.jsonl`, target `gpu`, traces `conv` and `tool`, real and
  mean-length: GPU traffic factor = real ÷ synthetic goodput), as in EXP20's primary denominator.
- Score: the design's steady Qwen3 ratio (`ratio_qwen3_235b_35`, evaluator v5.7) × the slowest-mode adjustment (chassis
  traffic factor ÷ GPU traffic factor, geometric mean over qualifying traces), the same construction as the R1 hook's
  `corrected_r1`. The steady layout is used as is (no layout re-pick); if it pipelines over several stages the run stops
  and says so (AISim tables are single-stage).
- Budget: ≤ 20 CPU-hours on the Mac, one process (the EXP44 hook runs beside it), not under nice; 0 GPU, no proposer calls.
  Output `results/EXP45/<family>.json`, written per design; a rerun skips finished designs.

## Decision rule

- **Supports a model-dependent "yes"**: HBM4 ≥ 1.0× on both Mooncake traces with both pairs qualifying the steady-window rule.
- **Refutes**: HBM4 < 0.9× on both traces.
- Between: "not settled"; report both numbers and the qualification status.
- Either way, the R1 answer (no design reaches the B300) stands; this test decides only whether the project's answer is
  "no" or "no for DeepSeek-R1, yes for Qwen3-class models with HBM per chip".

## Result

Not run.

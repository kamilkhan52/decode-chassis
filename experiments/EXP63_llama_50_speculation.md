# EXP63: Llama-3.1-70B at 50 tok/s per user with speculative decoding on both sides

Preregistered 2026-12-12 04:24 PT (Claude Opus 5.5, research session), before any number below is assembled. Plan item
"Run-by-run acceptance check … Llama at 50 tok/s with speculation".

## Question
At 50 tok/s per user, with an EAGLE-style draft head on both the HGX B300 and the chassis, where do the three per-chip
families (HBM4, HBM3E, GDDR7 via chiplets) stand on Llama-70B real traffic, between the Llama-calibrated B300 reference
(EXP52 central, "lower uplift") and the GPU-favourable bound (R1's measured ÷ model factor borrowed)? At 35 tok/s the
answer is "open, 1.0–1.65".

## Method (fixed now; arithmetic on existing files, no new simulation)
- Inputs: `results/EXP52/central.json` (α 0.708) and `central_a0.6.json`, `central_a0.8.json`; per family and window
  (Bailian chat `bltraceA`, coding `blcoder`) at u = 50: `applied_central` (no speculation, Llama-calibrated reference,
  traffic factors from the EXP50 amendment B / EXP51 replays at 50), `applied_central_spec` (speculation on both sides),
  `applied_gpu_favourable` (no speculation, R1 factor borrowed).
- GPU-favourable bound with speculation = `applied_central_spec × applied_gpu_favourable ÷ applied_central`. Both references
  use the same B300 draft path; R1's factor multiplies the reference and cancels in the speculation gain (EXP53 review m1),
  so the bound's speculation gain equals the central one.
- Central α 0.708 for Llama (EXP53 rule), band 0.6–0.8. Traffic factors held at the no-speculation replays (AISim cannot
  replay speculative steps on chassis tables; limit stated).
- No search for a measured Llama / Qwen3 EAGLE-3 frontier in this session (time); that remains the plan's next step.

## Reading
- Supported at 50 tok/s for a family: bound with speculation ≥ 1.0 for both windows at all α in the band.
- Refuted for a family: central with speculation < 1.0 for both windows.
- Otherwise open; report the range bound–central. Exploratory (assembled after EXP52 / EXP53 results were known); no
  headline change without a review.

Budget ≈ 0 CPU-h, 0 GPU. Runner `tools/exp63_llama50_spec.py` → `results/EXP63/llama50_spec.json`.

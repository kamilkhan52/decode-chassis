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

## Result (2026-12-12 04:27 PT; exploratory, not reviewed)
[model × sim, `results/EXP63/llama50_spec.json`], chassis ÷ HGX B300 per four-year $, margin 0.5, speculation on both sides,
α 0.708 (band 0.6–0.8 in brackets), chat / coding:

| family | 35 tok/s, Llama-calibrated B300 | 35, bound (R1 uplift) | 50, Llama-calibrated | 50, bound |
|---|---|---|---|---|
| HBM4 per chip | 1.24 / 1.00 (0.95–1.33) | 0.75 / 0.60 (0.57–0.81) | 1.27 / 1.09 (1.02–1.33) | 0.72 / 0.62 (0.58–0.75) |
| HBM3E per chip | 1.65 / 1.65 (1.61–1.73) | 1.01 / 0.93 (0.91–1.01) | 1.64 / 1.63 (1.59–1.69) | 0.81 / 0.75 (0.73–0.81) |
| GDDR7 via chiplets | 1.28 / 1.31 (1.26–1.37) | 0.73 / 0.75 (0.71–0.78) | 1.23 / 1.24 (1.20–1.30) | 0.59 / 0.55 (0.54–0.59) |

**Reading (as preregistered): open for every family at both speeds.** No family's bound reaches 1.0 in both windows at all
α (HBM3E chat at 35 is the only bound cell at or above 1.0); no family is below 1.0 against the calibrated reference. The
speed does not decide Llama; the B300's uplift over our model does (×1.6–2.0 between the two references at 50 tok/s, ×1.6–1.8
at 35). At 50 tok/s the bound tightens against the chassis (0.55–0.81 vs 0.60–1.01 at 35) because the R1 factor is larger
at 50 (1.62 vs 1.55) and the B300 gains more from drafts at 50 (×1.6–2.2). HBM4's no-speculation lead at 50 (2.0×) shrinks
to 1.1–1.3× with drafts: it is short of KV capacity and compute, so a draft head helps it least (EXP53 mechanism).
Limits: traffic factors held at the plain replays; Llama α is an estimate; the bound composition assumes R1's factor is
the same with and without drafts. Compute ≈ 0. Deck slide 73 (v73).
Next: a measured Blackwell spec-vs-plain pair for Llama-70B or Qwen3 (search running in this session, see
`docs/lit/measured_eagle3_blackwell_2026-12-12.md` if written) to pin α and, more important, the Llama B300 uplift.

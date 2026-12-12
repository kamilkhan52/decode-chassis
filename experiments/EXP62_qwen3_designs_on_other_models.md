# EXP62: are the two Qwen3-matching HBM4 designs Qwen3 specialists? (DeepSeek-R1 and Llama-70B)

Preregistered 2026-12-12 04:08 PT (Claude Opus 5.5, research session), before any R1 or Llama number for these designs is
computed.

## Question
EXP54 part B found two HBM4 designs that match the HGX B300 on Qwen3-235B at one end of the reference range (9 chips × 6
stacks, 175 FLOP/byte, torus, $180k; 6 chips × 6 stacks, 200 FLOP/byte, 8 lanes, $132k). The HBM4 seed (9 chips × 7 stacks,
150 FLOP/byte) gets 0.59 on DeepSeek-R1 real traffic and 1.00–1.24 on Llama-70B (speculation on both sides). Do the two
redesigns keep, lose or gain on those models, i.e. is "matching on Qwen3" bought by giving up the other models?

## Method (fixed now)
Stage 1 (this session, model only): steady-state ratio ÷ HGX B300 from `search/evaluator.py` `score()` for the seed and both
designs, per model, under one setting per model, then **design estimate = seed's applied real-traffic number × (design
steady ÷ seed steady)**. The ratio of steadies cancels the reference, which is the same for all three designs.
- R1: `("deepseek_v3", "fp4", 35)` at the evaluator's default lengths (R1 drafts on both sides as in every R1 number); seed
  applied value 0.59 (slide 65, HBM4 per chip, R1 real traffic).
- Llama-70B: `("llama31_70b", "fp8", 35)` with drafts on both sides at α 0.6 (`GB.MTP_MODELS` + llama, as in
  `tools/exp53_llama_spec.py`); seed applied values 1.24 chat / 1.00 coding (slide 65).
- `E.SERVING_TERM = False` as in EXP54. A design that does not fit a model (capacity) scores 0 and is reported as such.
Stage 2 (a later session): AISim replay on R1 and Llama traffic of any design whose stage-1 estimate is within 10 % of the
seed's value or above it.

## Reading
- Specialist: both designs ≥ 10 % below the seed on R1 or on Llama.
- General: both within 10 % of the seed (or above) on both models.
- Exploratory; no deck headline changes from stage 1 alone.

Budget < 0.1 CPU-h, 0 GPU. Runner `tools/exp62_other_models.py` → `results/EXP62/stage1.json`.

## Result, stage 1 (2026-12-12 04:08 PT; model only, exploratory)
[model, `search/evaluator.py` steady ratios; `results/EXP62/stage1_r1.json`, `stage1_llama.json`; runner
`tools/exp62_other_models.py`; estimates scale the seed's real-traffic values on slide 65 by design ÷ seed steady.]

| Design | Memory | R1 steady ÷ seed | R1 estimate (seed 0.59) | Llama steady ÷ seed | Llama estimate chat / coding (seed 1.24 / 1.00) |
|---|---|---|---|---|---|
| HBM4, 9 chips × 6 stacks, 175 FLOP/byte, torus ($180k) | 1.30 TB | 1.10 | **0.65** | 1.01 | **1.25 / 1.01** |
| HBM4, 6 chips × 6 stacks, 200 FLOP/byte, 8 lanes ($132k) | 0.86 TB | 0.62 | **0.37** | 1.02 | **1.26 / 1.02** |

- **Reading, per design (the rule was written for both together; the two split):** the 9-chip design is general: it keeps
  the seed's Llama numbers and gains about 10 % on R1 (still far below 1). The 6-chip design is an R1 loser (−38 %); on
  Llama it matches the seed. The likely cause is capacity: 0.86 TB against the seed's 1.51 TB leaves little room for R1's
  KV cache next to its weights [estimate, not checked against the evaluator's batch].
- No design reaches the B300 on R1; on Llama both stay at the seed's 1.0–1.25 against the Llama-calibrated B300.
- **Stage 2 (next):** the 9-chip design qualifies for AISim replays on R1 and Llama traffic (within 10 % of the seed or above
  on both); the 6-chip design qualifies on Llama only.

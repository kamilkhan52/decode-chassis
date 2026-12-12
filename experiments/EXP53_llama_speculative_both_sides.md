# EXP53: speculative decoding for Llama-3.1-70B on both sides

Preregistered 2026-12-12 02:25 PT (Claude Opus 5.5, research session), before any EXP53 computation. Motivated by review
major M3 of EXP50 amendment B (`results/EXP50/review_llama50_2026-12-12.md`): EAGLE-style speculative decoding is standard
practice for Llama-70B in TensorRT-LLM and SGLang, it helps most at high per-user speed on a compute-rich GPU, and our
Llama numbers model it on neither side.

## Question
With a draft head on both the B300 and the chassis, do the Llama-70B ratios (EXP52 reference rule) move by more than 5 %,
and in which direction?

## Method
- Cost model: the existing MTP draft path of `model/gpu_step.py` (verify d+1 tokens per sequence in one step; d sequential
  draft passes of one decoder layer + LM head + a 2h→h projection, i.e. an EAGLE-1/3-style head), depths d = 0–3, best per
  layout, on both sides (`gpu_baseline.MTP_MODELS` patched to include `llama31_70b` in this run only).
- Acceptance per draft position α: no public Llama-70B speculative run is in our InferenceX snapshot. Central α = 0.708
  (our fit of DeepSeek-R1's MTP on B300 runs, `results/EXP03/mtp_fit.json`) [estimate]; sweep α = 0.6 and 0.8. The same α on
  both sides (the draft head is the same network).
- B300 reference: max(A, B, B_trt) of EXP52 recomputed with drafts allowed (R1's measured ÷ model factor kept as in EXP52).
- Steady ratios via `E.score` at each Bailian window's mean lengths, 35 and 50 tok/s per user; applied = EXP52 applied ×
  (steady with drafts ÷ steady without), i.e. traffic factors held (AISim cannot replay speculative steps on the chassis
  tables; stated as a limit).

## Decision rule
- If the central-α applied numbers move by more than 5 % from EXP52's, the Llama numbers are reported as a range "without
  / with speculative decoding" on the deck; the primary (no speculation on either side) stays the headline only if the
  direction favours the GPU by less than 5 %.
- Otherwise speculative decoding is recorded as not changing the Llama comparison.

Budget: < 0.2 CPU-h (evaluator calls). Runner `tools/exp53_llama_spec.py` → `results/EXP53/`.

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

## Result (preliminary, 2026-12-12 02:32 PT; Fable review running)
**Llama, as preregistered** (EXP52's 02:25 reference rule, chassis 53 µs) [model × sim, `results/EXP53/spec.json`]: the B300
reference rises ×1.16 (chat) / ×1.74 (coding) at 35 tok/s and ×1.60 / ×2.15 at 50 (α 0.708; the B300 moves to TP1 with
d = 1–2). Applied at α 0.6 / 0.708 / 0.8: HBM4 −8 to −13 % (chat) and −29 to −36 % (coding) at 35, −33 to −47 % at 50; HBM3E
−4 to −6 % chat, +10 to +17 % coding, +35 to +60 % at 50; chiplets +0 to +2 % chat, +18 to +24 % coding, +33 to +52 % at 50.
By the decision rule (> 5 %, and against HBM4 by more than 5 %), Llama numbers are reported without / with speculation.
**Mechanism** [model, chassis `evaluate` at 5.8k/796]: speculation lets one weight and KV read serve 1.7–2.2 tokens, so
bandwidth matters less and capacity and compute more. HBM4 per chip (168 GB, ~14 TB/s) is KV-capacity-limited on coding
(batch 74 per chip in both cases) and gains ×1.16; HBM3E (192 GB, 8.2 TB/s per chip, bandwidth-bound) gains ×1.96; the B300
(288 GB per GPU) ×1.74.

**Deviations (post hoc, stated):** (1) Amendment A, Qwen3-235B at 35 tok/s (current Qwen3 rule, R1 factor kept), added after
seeing the Llama mechanism because it bears on the headline [`results/EXP53/qwen3_spec.json`]: B300 ×2.35 / ×2.53; HBM4 1.11 /
1.52 → 0.73 / 0.87, HBM3E 0.94 / 1.07 → 0.77 / 1.02, chiplets 0.74 / 0.81 → 0.61 / 0.83. (2) A calibration check after seeing
the size of the gains: the model gives Qwen3.5-397B on B300 at 35 tok/s, 8k/1k, ×2.5–3.0 from MTP, while the InferenceX
measured MTP ÷ no-speculation frontiers on Blackwell at 35 tok/s are ×1.07–1.7 (B300 aggregated Qwen3.5 FP4 1.69, FP8 1.61;
B200 1.32–1.60; GB300 disaggregated 1.07–1.21; R1 rows sparse and noisy) [measured, `data/external/inferencex_2026-12-04/`].
So the model overstates speculation gains here. Bracket: each side's gain capped at 1.69 (35 tok/s) / 2.1 (50)
[`tools/exp53_capped.py`, `results/EXP53/capped.json`]: **Qwen3 HBM4 1.01 chat / 1.31 coding**, HBM3E 0.94 / 1.07, chiplets
0.74 / 0.81; Llama on the post-review central basis (`results/EXP52/central.json`) HBM4 1.24 / 1.02, HBM3E 1.65 / 1.64,
chiplets 1.28 / 1.20. **Not settled:** the cap is crude (same on both sides; measured on a native MTP head, mostly aggregated
serving). Next: calibrate the speculation cost (acceptance or a verification-efficiency term) on the InferenceX MTP rows and
rerun; until then the Qwen3 headline carries "without speculative decoding on either side; with it, 1.0–1.3× (capped) or
0.7–0.9× (model)". Compute < 0.1 CPU-h.

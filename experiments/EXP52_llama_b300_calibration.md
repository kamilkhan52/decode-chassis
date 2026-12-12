# EXP52: calibrate the HGX B300 reference for Llama-3.1-70B on public Llama data

Preregistered 2026-12-12 02:17 PT (Claude Opus 5.5, research session), before any EXP52 computation. Motivated by the fresh
review of EXP50 amendment B (`results/EXP50/review_llama50_2026-12-12.md`, blocker B1).

## Question
Our B300 reference for Llama-3.1-70B FP8 is the step model with overheads fitted mostly on DeepSeek-R1 (57 µs per layer at
Llama's hidden size, 14.3 µs per collective), multiplied by R1's measured ÷ model factor at the same per-user speed (1.546 at
35 tok/s, 1.616 at 50). No Llama run on B300 is public in our snapshot; InferenceX has B200 and H200 Llama-3.3-70B FP8 runs
(TRT-LLM and vLLM, TP1–8, 1k/1k, 1k/8k, 8k/1k, aggregated serving). Does a Llama-calibrated reference change the Llama chassis
ratios at 35 and 50 tok/s per user?

## Method
1. **Residuals.** Predict every InferenceX B200 and H200 Llama FP8 point (measured-lengths mode, as the reference uses) with the
   current fitted parameters; report median log error by GPU, framework and TP.
2. **Llama refit.** Fit `tau_layer` and `tau_coll` (all other parameters fixed) to the B200 Llama FP8 points (TRT-LLM and vLLM,
   all lengths) by least squares on log TPOT. Held-out check: the H200 Llama FP8 points with the refit values.
3. **Candidate B300 Llama references** at each (speed, input length, output length) the Llama numbers use (35 and 50 tok/s;
   8k/1k, the two Bailian windows' mean lengths 2,151/416 and 5,836/796):
   - A, current: R1-fitted model × R1's factor at that speed;
   - B, Llama overheads + R1's uplift: Llama-refit model × R1's factor (the review's construction; very GPU-favourable);
   - C, Llama-calibrated only: Llama-refit model × 1 (no borrowed uplift).
   Plausibility check: each candidate ÷ the measured B200 aggregated 8k/1k frontier at that speed (B300 has the same 8 TB/s
   HBM and FP8 rate as B200, so a decode-only B300 above ~1.5× the aggregated B200 frontier needs an explanation).
4. **Reference rule (GPU-favourable, the project's "strongest B300" rule):** the reference is max(A, B). C is reported to show
   how much of the GPU's level rests on R1's borrowed uplift.
5. **Chassis side.** Primary: chassis unchanged (its per-layer time stays 53 µs; GPU-favourable). Sensitivity (symmetric, as the
   review did): the chassis per-layer time set to the Llama refit too.
6. **Applied numbers.** Steady ratios recomputed with the evaluator (`E.score`) under each reference; real-traffic numbers
   by the existing arithmetic with the traffic factors held (EXP51 at 35 tok/s; EXP50 amendment B's strongest-B300 rule at 50,
   with the reference-scaled B300 variants rescaled to the new reference). The review found the traffic factors barely move
   with the reference (M1). If time allows, one check: rebuild the B300 reference-layout table at 50 tok/s with the Llama
   overheads and replay it; if its factor differs by > 5 % from the held one, it replaces it.

## Decision rule
- If max(A, B) moves any published Llama applied number (35 tok/s: HBM4 0.93 / 1.06, HBM3E 1.14 / 1.06, chiplets 0.84 / 0.79)
  by more than 5 %, the Llama numbers on the deck and in the synthesis are replaced by the EXP52 values.
- The 50 tok/s Llama numbers go on the deck only as the EXP52 range (primary to symmetric), with the speculative-decoding
  caveat (review M3).
- If C is below A by more than 20 % at 8k/1k, record that the R1 uplift over-credits the B300 on Llama (a GPU-favourable bias
  we keep, stated on the slide).

Budget: < 0.5 CPU-h on the Mac (fits and evaluator calls); the optional table replay ≤ 0.5 CPU-h. No GPU.
Runner: `tools/exp52_llama_b300.py` → `results/EXP52/`.

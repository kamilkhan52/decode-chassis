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

## Result (2026-12-12 02:23 PT)
**Fit** [model against measured, `results/EXP52/fit.json`]. 132 B200 Llama FP8 points (InferenceX, TRT-LLM 72 and vLLM 60,
TP1–8, three length pairs, measured-lengths mode). With the current parameters the model's TPOT is 1.18× measured (median;
TRT TP2–8 1.29–1.38×, TP1 1.08×); H200 1.19×. Refit on all B200 points: 43.3 µs per layer (R1-basis; current 52.9) and
6.0 µs per collective (current 14.3); median error 5.9 %, bias +0.7 %; **held-out H200 1.06×** (median error 12 %).
TRT-only refit (the stronger framework): 35.6 µs and 7.0 µs, H200 held out 1.04×. Even refit, TRT TP2/TP4 stay 1.10× slow in
the model, so the refit is still slightly GPU-unfavourable on TRT.

**Candidate references** [model, `results/EXP52/refs.json`], tokens/s per HGX B300 (B200 and B300 model identically for
FP8 Llama: same 8 TB/s and FP8 rate):

| speed, lengths | A current | B | B_trt (used) | C (no R1 factor) | change A → used |
|---|---|---|---|---|---|
| 35, 8k/1k | 25,529 | 29,198 | 29,985 | 18,889 | +17 % |
| 35, chat 2,151/416 | 79,113 | 81,844 | 84,040 | 52,947 | +6 % |
| 35, coding 5,836/796 | 33,977 | 38,359 | 39,142 | 24,815 | +15 % |
| 50, chat | 48,095 | 59,872 | 61,781 | 37,059 | +28 % |
| 50, coding | 24,404 | 30,418 | 31,981 | 18,827 | +31 % |

Reference = max(A, B, B_trt) = B_trt everywhere. **Deviation (GPU-favourable):** the prereg named max(A, B); B_trt (the TRT-only
refit) was added because it is the stronger B300 and TRT-LLM is the best public stack for Llama on Blackwell. C is 26 % below A
at 8k/1k (> 20 %): **the borrowed R1 factor probably over-credits the B300 on Llama; we keep it as a GPU-favourable bias.**
Plausibility check: the measured B200 aggregated 8k/1k frontier (678 tok/s per GPU at 22.7 ms, TP2, 32 requests) is not
informative, because InferenceX caps concurrency at 64–128 requests with 8k-token prefills on the same GPUs; the reference
(3,748 per GPU) extrapolates the calibrated model to batch ~140 per TP2 replica, decode only.

**Rebuilt B300 table check** (prereg step 6) [sim, AISim, `results/EXP52/ref_table_u50.json`]: the reference-layout table at
50 tok/s rebuilt with the Llama overheads and scaled to the new reference (TP2 × 4 on both windows) loses 0.876 (chat) and
0.943 (coding) to traffic against the held 0.867 / 0.951: within 1 %, so the held factors stand; the rebuilt table is
added as one more B300 variant (max rule).

**Applied numbers** (÷ HGX B300 per four-year $, margin 0.5, steady ratio at each window's lengths × traffic factors; EXP51
rule at 35, EXP50-B strongest-variant rule at 50) [model × sim, `results/EXP52/applied.json`]. Steady ratios reproduce the
published ones exactly with the old reference.

| Llama-3.1-70B | 35 tok/s chat / coding: published | EXP52 primary | symmetric | 50 tok/s: EXP50-B (not published) | EXP52 primary | symmetric |
|---|---|---|---|---|---|---|
| HBM4 per chip | 0.93 / 1.06 | **0.88 / 0.92** | 0.93 / 0.98 | 1.44 / 1.42 | **1.12 / 1.14** | 1.23 / 1.26 |
| HBM3E per chip | 1.14 / 1.06 | **1.08 / 0.92** | 1.14 / 1.06 | 0.78 / 0.88 | **0.60 / 0.71** | 0.75 / 0.96 |
| GDDR7 via chiplets | 0.84 / 0.79 | **0.79 / 0.69** | 0.90 / 0.78 | 0.61 / 0.68 | **0.48 / 0.55** | 0.62 / 0.76 |

Primary = chassis unchanged (GPU-favourable); symmetric = the chassis's per-layer and per-collective times set to the TRT
refit too (35.6 µs, 7.0 µs). At 35 tok/s chat both sides are single-chip replicas with no collectives, so the symmetric
case moves both by the same 6.2 % and returns the published numbers exactly.

**Ruling (decision rule):** every published Llama number moves by more than 5 % (−6 % chat, −13 % coding at 35 tok/s), so
the Llama numbers on the deck and in the synthesis are replaced by the EXP52 primary values, with the symmetric value as
the upper end. **On dense Llama-70B no chassis design is clearly ahead of a Llama-calibrated B300 at 35 tok/s per user:**
HBM3E on chat 1.08 (1.14 symmetric) is the only value above 1. At 50 tok/s HBM4 per chip is 1.12–1.26× (EXP50-B's 1.42–1.44
withdrawn); still without speculative decoding on either side (review M3), which favours the GPU. Compute: < 0.1 CPU-h
(fits, evaluator), ~0.1 CPU-h AISim; no GPU.

**Timestamp note (review m1).** The preregistration was committed at 02:17:42 with the text "02:27" (an estimate), corrected
to 02:17 from `date` in the next commit; fit.json was written at 02:18:02; the runner code was committed with the results.
Per-layer times above are on the R1 basis (hidden 7,168); at Llama's size they are 38.4 (TRT refit) / 46.7 / 57.0 µs.

## After the fresh review (2026-12-12 02:36 PT; `results/EXP52/review_2026-12-12.md`, verdict "stands with changes")
- **B1 / M1 accepted.** The reference above (B_trt = Llama-calibrated model × R1's 1.55/1.62) is 13–38 % above the model's own
  zero-overhead ceiling (Llama chat at 35 tok/s: 84,040 vs 60,906 tok/s per server), and the old reference A already was
  1.07–1.30× above it. By contrast the Qwen3 reference is 0.83–0.86 of its zero-overhead ceiling and R1's measured B300
  reference 1.19 (measured). The Llama data show no uplift: the refit model is already 0.945× measured TPOT at concurrency
  64–128, and the near-decode-only 1k/8k B200 TRT points (best 2,977 tok/s per GPU at ≤ 28.6 ms) match C_trt (3,165 per GPU
  at coding lengths, 1.06×), not B_trt (1.64×). **The central Llama reference is now C_trt** (Llama-calibrated model, no
  borrowed factor); B_trt stays as the labelled GPU-favourable bound.
- **M2 accepted.** The published numbers kept overhead parity (chassis per-layer time = the GPU's fit); the central case keeps
  parity with the Llama refit (chassis 35.6 µs R1-basis, collectives 7.0 µs × the chassis fabric factor).
- **M3 accepted:** the 1k/8k check above replaces the uninformative 8k/1k aggregated one. **m3:** with two parameters the refit
  is 1.06× slow at small concurrency and 0.95× fast at large, and the reference extrapolates past 128 requests, so C_trt is
  probably still 5–10 % GPU-favourable. **m4:** at 50 tok/s the B300 traffic factor is now the max over the variants'
  factors only. **m5:** 50 tok/s numbers stay off the headline.

**Central Llama numbers** [model × sim, `results/EXP52/central.json`, `tools/exp52_central.py`], ÷ HGX B300 per four-year $,
margin 0.5, chat / coding:

| Llama-3.1-70B | 35 tok/s central | with speculative decoding on both sides (EXP53, capped) | GPU-favourable bound (B_trt, chassis 53 µs) |
|---|---|---|---|
| HBM4 per chip | **1.44 / 1.52** | 1.24 / 1.02 | 0.88 / 0.92 |
| HBM3E per chip | **1.77 / 1.64** | 1.65 / 1.64 | 1.08 / 0.92 |
| GDDR7 via chiplets | **1.39 / 1.20** | 1.28 / 1.20 | 0.79 / 0.69 |

The no-speculation central values match the reviewer's independent recomputation. At 50 tok/s: HBM4 1.98 / 2.03 central,
1.27 / 1.12 with speculation, 1.12 / 1.14 bound (off the headline). **Ruling:** on Llama-70B the answer depends on the B300's
assumed uplift over a model calibrated on public Llama runs: with none (what the Llama data support) every HBM design is
ahead (1.4–1.8×); with R1's uplift borrowed, none is clearly ahead (0.69–1.08×). Speculative decoding (EXP53, under review)
lowers HBM4 most.

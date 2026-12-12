# EXP58: the Qwen-family B300 uplift measured on HGX B300 itself (aggregated Qwen3.5 runs, TP ≤ 8, with and without MTP)

Preregistered 2026-12-12 03:30 PT (Claude Opus 5.5, research session) before any factor or fit on these runs is computed.
Only the coverage was looked at: InferenceX has 58 plain and 58 MTP aggregated (prefill and decode on the same GPUs) Qwen3.5-397B
runs on B300 at TP 2–8 (FP4, FP8, BF16; 1k/1k and 8k/1k), reaching 18–37 tok/s per user at their slowest (plain FP8 8k/1k TP4
from 18, MTP FP8 8k/1k TP4 from 21, MTP FP4 8k/1k TP2 from 37), plus B200 runs of the same kind.

## Why
EXP57's primary Qwen3 reference (factor 1.33) rests on one speculative GB300 run at TP16 / EP16, a layout an HGX B300 cannot run
(review blocker 1). EXP55 and EXP57 used disaggregated runs only, so these HGX B300 runs were never read. They test the factor on
the right hardware, in HGX layouts and in range at 35 tok/s per user.

## Method
1. Model check on the plain runs (no speculation), aggregated mode as in EXP01's fit, each run predicted in its own TP (EP = TP,
   data-parallel attention as the model chooses within that TP): median absolute TPOT error per group. **Gate:** if the median
   error over the 8k/1k groups is above 25 % (EXP01's pass mark), the aggregated basis is rejected and the reference is unchanged.
2. Run-by-run acceptance as `tools/exp53_alpha_check.py` does, on the B300 8k/1k MTP groups: the α at which MTP runs are predicted
   as well as the plain ones.
3. Factor per group: measured ÷ model throughput per GPU at u = 35 tok/s per user (and 50), read strictly in range; frontier
   pooled plain + MTP. **The model side must be aggregated too** (added 03:30, before computing): `best_at_target` is decode-only
   and would allow a larger batch than an aggregated run at the same TPOT, biasing the factor low (towards the chassis). So the
   model throughput at u is found by bisecting the decode batch with `step_time(..., agg=True, isl, osl)` at TPOT = 1/u in the
   layout (TP, EP, data-parallel attention) of the measured frontier point(s) that bracket u, drafts at the step-2 α (and at 0.6),
   best depth 0–3; tokens per GPU = batch / TPOT / TP, as the measured side. Report also the run-by-run ratio predicted ÷ measured
   TPOT at each frontier run's own batch and layout as a check.
4. **Rule (fixed now):** if the gate passes, f_B300 = max over the 8k/1k FP8 / FP4 groups in range at 35 (GPU-favourable)
   replaces 1.33 as the primary Qwen3 factor (it is measured on the right hardware, in HGX layouts, in range), and the bound
   becomes max(1.546, f_B300). If no group is in range at 35, use 50 and say so. Qwen3 ratios with speculation are recomputed
   (× 1.546 / f, traffic factors held; EXP54 part B replays scaled the same way) and a fresh adversarial review reads the result
   before the deck. Report f_B300 against the GB300 same-layout 1.33 and R1's 1.546 whatever it is.
5. Caveat stated up front: aggregated runs include prefill interference; the model carries it through its fitted prefill term,
   which EXP01 calibrated on aggregated runs. A factor from aggregated runs applied to a decode-only reference assumes the
   model's prefill term is unbiased; the review is asked to judge this.

Budget < 0.2 CPU-h, 0 GPU. Runner `tools/exp58_b300_factor.py` → `results/EXP58/`. Next session.

## Result (2026-12-12 03:32 PT; reviewed 03:37, `results/EXP58/review_2026-12-12.md`: "not applying stands, with changes")
[model against measured; `results/EXP58/factor.json`, `tools/exp58_b300_factor.py`] 29 plain and 29 MTP aggregated 8k/1k runs
on B300 (measured lengths).
- **Gate passes as written:** median |TPOT error| 23 % (signed −23 %: the model is too fast) ≤ 25 %.
- Run-by-run acceptance (SGLang groups): BF16 0.66, FP4 0.74, FP8 0.66.
- **Factor at 35 tok/s per user (FP8 only in range; bracketing runs TP4, MTP): 0.29 at the fitted α, 0.33 at α 0.6; at 50:
  FP4 0.31 / 0.37, FP8 0.32 / 0.38.** Read literally, the HGX B300 runs at a third of our model's aggregated throughput, against
  1.2–1.6 in every disaggregated check (R1 B300 1.55, Qwen3.5 GB300 1.33 in layout).
- **Diagnostic (after the result):** predicted ÷ measured TPOT at each frontier run's own batch and layout falls with concurrency:
  FP8 TP4 0.45 (conc 256) → 0.57 (128) → 0.75 (64) → 0.99 (32) → 1.11–1.16 (8–16); FP4 TP2 0.59 (128) → 0.81 (64) → 1.05 (32) →
  1.19–1.25 (4–16). The runs that bracket 35 tok/s sit at concurrency 128–256, where the model misses about half the time per
  token; at low concurrency it is slower than measured, as in the disaggregated checks. The likely cause is prefill interference
  (8k-token prompts) that the aggregated model's fitted prefill term underestimates at high concurrency. The 25 % median gate did
  not catch an error that changes sign across the sweep.
- **Proposed (deviation, pending review): not applied.** The factor measures the model's aggregated prefill error, not the B300's
  decode uplift; applying it would put Qwen3 HBM4 near 4× the B300, which no other evidence supports. Qwen3 reference unchanged
  (1.33 primary, R1's 1.546 bound).

## After the review (2026-12-12 03:37 PT)
- **Bug fixed (review B1):** in `model/gpu_step.py`'s draft path the aggregated prefill share was charged once per step although
  each step emits `accept` tokens per sequence (≈ 2.2×), so prefill was undercharged in every aggregated run with drafts. Now
  scaled by acceptance; unit test `tests/test_mtp_scaling.py::test_aggregated_prefill_scales_with_acceptance`; 249 tests pass.
  Nothing else combines aggregated mode with drafts (EXP01's fit has no drafts; `fit_mtp.py` uses disaggregated runs), so no
  reference moves. Rerun: **f_B300 0.39 (fitted α 0.71) / 0.45 (α 0.6) at 35 tok/s; 0.37–0.52 at 50** (was 0.29–0.38; the
  first numbers stay above for the record).
- **The reason, corrected (review B2):** not prefill alone. Four parts, roughly multiplicative: the bug (~1.4×, now fixed); the
  speculation shortfall at large batch (measured MTP speed-up falls from 1.7–1.9× to 1.2–1.45× as concurrency rises while the
  model's rises to 1.7–2.0×, ~1.3–1.4×; EXP57's one-run finding, now in 29 HGX B300 pairs); a high-load error growing with prompt
  length (~1.2×; prefill or long-context attention, not separable here; 1k/1k runs collapse too, 0.88 → 0.58); and the FP8
  bracket's sliced-expert layout (TP4 / EP1; plain 1k/1k factor 0.79 there against 1.41 for expert-parallel FP4 TP2 / EP2).
- **Decision: not applied (stated deviation from the preregistered rule).** The gate tested plain runs (−23 %) while the factor
  came from speculative runs at concurrency 128–256 (−52 to −62 %), and the measurement had a defect (B1). Holding the result back
  does not favour the chassis (applying it would have tripled the chassis ratios). The Qwen3 reference stays 1.33 primary,
  R1's 1.546 bound.
- **What the data still say (review M2):** no usable factor at 35 tok/s, but the speculation shortfall is confirmed on HGX B300
  in HGX layouts, which supports 1.33 over 1.546 as primary; the cleanest subset (plain, 1k/1k, expert-parallel FP4 TP2 / EP2, at
  50 tok/s) gives 1.41, inside 1.33–1.55. The run-by-run α of 0.66–0.76 here is biased by these errors and is not cited.
- Minor (M3): EXP01's parameters were fitted on nominal lengths; with measured lengths the error on these runs is 23 % (10 %
  nominal), so the gate was met narrowly.

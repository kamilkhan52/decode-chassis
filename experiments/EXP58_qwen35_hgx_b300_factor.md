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

# EXP06: recalibrate the shared step model where the headline lives, then retime both sides with it

Preregistered 2026-12-05 00:25 PT (Claude Opus 5.5, session 5), before any refit or case. Responds to the independent
review of EXP03 (results/EXP03/review_independent.md, blocker 1 and findings 2, 4–7). Plan item 3.7 (new).

## Why
The review found that the step model, calibrated in EXP01 on 1,220 runs, is 40–44 % too slow at exactly the measured
HGX B300 DeepSeek-R1 8k/1k points that bracket 35 tok/s per user, and its B300 frontier there is 1.65× below the
measurement (29.3k vs 48.2k tok/s per server). The GPU side is rescued by its measurement (better of measured and
model); the chassis, timed by the same model, is not. Refitting only the decode-attention efficiency on the 13 B300
8k/1k runs (0.32 → 0.72) closes the gap and halves the held-out GB300 error (13 % → 6.6 %), and moves the headline from
0.97× to 1.24–1.51×. The review also found two data-handling errors that bias the fit in the same direction:
nominal lengths (InferenceX draws about 0.90 × nominal) and a decode batch from the median TTFT with 1,024 output
tokens. A refit on one regime chosen after seeing its residuals is the kind of post-hoc move this project must not
make silently. So the refit rules are fixed here, before any refit is run.

## Question
After the data corrections and a refit of the whole step model, does the model reproduce the measured B300
frontier near 35 tok/s per user? Timing both sides with that model, what is the DeepSeek-R1 chassis ÷ B300 ratio?

## Method
**Data corrections (both apply to every run in the calibration and to the measured GPU frontier):**
1. *Lengths:* mean output length n_out = (mean_e2el − mean_ttft) / mean_tpot + 1. Mean input length = isl × n_out / osl;
   this assumes the same sampling ratio for input and output, which InferenceX's random-range sampling implies.
   Context in the step model = mean input + mean output / 2.
2. *Batch:* decode sequences in flight per decode worker = conc / workers × (n_out − 1) × mean_tpot / mean_e2el
   (Little's law over the whole request), capped by HBM capacity as before.

**Refit (primary):** EXP01's procedure unchanged in every other way: the same nine parameters, bounds, group
weights, soft-L1 loss, training set and hold-outs (GB300, gpt-oss, Qwen3.5). The hidden-size overhead exponent stays at
EXP03's 0.56. Then α (MTP acceptance) is refitted on the B300 MTP runs as in EXP03, and per hardware for the spread.
Outputs go to results/EXP06/ (EXP01's and EXP03's files stay unchanged).

**Acceptance test (fixed now):** the refitted model is used for both sides only if all of these hold:
(a) median |error| ≤ 15 % on the B300 DeepSeek-R1 FP4 8k/1k decode-only runs (MTP and non-MTP);
(b) the model's B300 frontier at 35 tok/s per user lies within ±20 % of the measured one;
(c) the GB300 held-out median error is no worse than EXP01's (10.5 % non-MTP);
(d) the training-set median error is no worse than EXP01's + 2 points.
**Fallback 1 (if a–d fail):** the same refit on decode-only (disaggregated) runs only, because the comparison is
decode-only (the same reason was used for the hidden-size overhead scaling). Same test.
**Fallback 2 (if that fails too):** keep EXP04's model, and report as a co-headline the "symmetric" ratio: the chassis
throughput multiplied by the GPU's measured ÷ model factor at the same speed. That bound treats the model error as shared.
Whatever passes, the **symmetric ratio is also reported** for every case, as a sensitivity.

**Code fixes from the review (applied before any case):**
* MTP with pipeline parallelism: drafting runs on the last stage, so the cycle gains (pp − 1) × t_draft.
* GPU at speeds below its slowest measured point: the measured throughput at that point × the model's ratio between
  the two speeds (no flat extrapolation).
* pytest collects only `tests/`.
* Chassis inputs v3 with the verified GDDR7 PHY area (6.4/7.7/9 mm² per device; envelope verification 2026-12-04).

**Cases:** DeepSeek-R1 FP4 with MTP on both sides at 20, 35, 50, 75 and 100 tok/s per user, under base,
gpu_equal_overheads, optimistic_overheads (8 µs), reference, sober, as_measured_rtx_pro and the two α-spread settings;
the other five models at 35 tok/s per user under base, gpu_equal_overheads and reference. Chassis inputs v3, the same
design grid as EXP04. The GPU side stays the better of the measured frontier (with the corrected batch) and the model.

## What would support or refute the hypothesis
Unchanged (DeepSeek-R1 FP4, 35 tok/s per user): **supports** if ≥ 1.5× tokens/s per dollar at GPU-equal overheads
and ≥ 0.5× throughput; **refutes** if < 1.0× even with optimistic overheads; otherwise **conditional**.
The verdict is stated for the model that passes the acceptance test. The symmetric ratio and the compute-energy
range are reported next to it, both directions shown.

My prior: the global refit raises the attention efficiency less than the one-regime fit (other regimes resist), to
about 0.45–0.6. The B300 8k/1k error falls to about 15–25 %, so the primary may fail (a) and fallback 1 applies. The
headline at GPU-equal overheads lands at 1.1–1.3×, still conditional, with throughput 0.35–0.5×.

## Cost
CPU only on the Mac: the refit takes minutes; the cases take about 1.5 h on 4 niced workers. No GPU time. The
measurement that would settle the mechanism (MLA decode attention at 1–4k query tokens and 8k context on a
Blackwell GPU) needs GPU time and a separate preregistration (Plan 6.2).

---

## Refit results (2026-12-05 00:05–00:15, before any case) `[model]` tools/calibrate_gpu.py --measured-lengths, tools/fit_mtp.py --exp06, tools/exp06_accept.py

| Fit | Attention eff. | α | (a) B300 8k/1k median | (b) model ÷ measured at 35 | (c) GB300 hold-out | (d) training | Pass |
|---|---|---|---|---|---|---|---|
| EXP01 (reference) | 0.318 | 0.708 | 11.5 % | 0.61 | 7.1 % | 11.7 % | – |
| Primary (all runs, corrected lengths and batch) | 0.267 | 0.703 | 10.2 % ✓ | 0.57 ✗ | 8.0 % ✗ | 12.3 % ✓ | **no** |
| Fallback 1 (decode-only runs) | 0.316 | 0.759 | 18.2 % ✗ | 0.63 ✗ | 9.0 % ✗ | 10.1 % ✓ | **no** |

(The GB300 reference for (c) is EXP01's own value recomputed by the same script on the same points, 7.1 %; the 10.5 % in the
preregistration was EXP03's non-MTP figure on a different subset. Both refits fail (b) by a wide margin either way.)
In every fit the two large-batch B300 8k/1k points that bracket 35 tok/s per user stay at +40–42 % (+33 % at best), while the
median is fine. The corrected measured frontier is 45,281 tok/s per server at 35 tok/s per user (−6 % from 48,193).
**So fallback 2 applies** (EXP01's model; the symmetric ratio as co-headline). Cases launched 00:15.

## Exploratory diagnosis of the gap (Plan 3.8; post hoc, not adopted, no case uses it)
Three candidate mechanisms were each given one extra parameter and refitted on all runs:
1. *Blackwell Ultra's doubled softmax-exponential (SFU, MUFU.EX2) throughput* (arXiv 2610.00049; arXiv 2603.00040): an own
   attention efficiency for B300/GB300, trained on B300 only. Fit: 0.30 against 0.25 for other Blackwell parts (+20 %,
   not 2×). The large-batch B300 points stay +33 %, and (b) and (c) still fail (results/EXP06/explore_ultra/).
2. *Two-microbatch overlap of collectives with compute* (DeepSeek dual-batch overlap, SGLang TBO): an overlap fraction.
   It fits to zero (results/EXP06/explore_overlap/).
3. *The MLA attention FLOP count:* checked by hand. Weight-absorbed MLA, 2·128·(512+64) + 2·128·512 = 278,528 FLOPs per
   cached token per layer, is correct.
None explains the gap. A high attention efficiency fits those runs and contradicts the rest of the 1,220. What remains
is a kernel effect specific to large batch × long context in TensorRT-LLM on B300, or the batch estimate for those runs.
Only a measurement can separate them: MLA decode attention at 1–4k query tokens and 8k context on a Blackwell GPU
(Plan 6.2, needs its own preregistration and GPU time).

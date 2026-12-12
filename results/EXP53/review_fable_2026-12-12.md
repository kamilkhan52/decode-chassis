# EXP53 fresh adversarial review (Claude Fable 5.2, 2026-12-12 02:34 PT)

Scope: prereg, `tools/exp53_*.py`, `tools/exp52_central.py`, `model/gpu_step.py`, `model/gpu_baseline.py`, the result files,
and the InferenceX snapshot. All numbers below marked [review] are short checks I ran (scripts not committed; each under
10 s). No repo file other than this one was changed.

## Verdict: stands with changes

The raw result (speculative decoding helps the B300 more than the frozen chassis designs) stands and the cost model is
sound. The **cap does not stand** as a calibration: it is post-hoc, it is taken from the wrong kind of measurement, and
it favours the chassis by about 15–30 % on Qwen3 coding. A better calibration exists in the same data and gives Qwen3
HBM4 per chip **0.83–1.00 (chat) / 0.92–1.03 (coding)**, not 1.01 / 1.31.

## Blockers

**B1. The symmetric cap is biased toward the chassis and is not a "largest measured gain".**
The cap cuts only the side whose modelled gain exceeds it. For Qwen3 that is the B300 (2.35–2.53 → 1.69) while HBM4
(1.45–1.55) is left whole. If the model overstates speculation because acceptance is lower or verification costs more,
the chassis gain falls too. Any single mechanism that brings the B300 gain down to the measured range, applied to both
sides, gives [review, `E.score`, traffic factors held]:

| Both sides | B300 gain chat / coding | HBM4 chat / coding | HBM3E | Chiplets |
|---|---|---|---|---|
| α 0.708, depth ≤ 3 (raw) | 2.35 / 2.53 | 0.73 / 0.87 | 0.77 / 1.02 | 0.61 / 0.83 |
| α 0.6, depth ≤ 3 | 1.90 / 2.12 | 0.83 / 0.92 | 0.77 / 0.95 | 0.60 / 0.74 |
| α 0.5, depth ≤ 3 | 1.44 / 1.76 | 1.00 / 1.03 | 0.81 / 0.98 | 0.68 / 0.80 |
| α 0.708, depth ≤ 1 | 1.82 / 2.03 | 0.94 / 1.02 | 0.83 / 1.02 | 0.64 / 0.84 |
| α 0.6, depth ≤ 1 | 1.62 / 1.81 | 0.97 / 1.07 | 0.80 / 1.05 | 0.65 / 0.86 |
| α 0.4, depth ≤ 3 | 1.26 / 1.47 | 1.04 / 1.15 | 0.84 / 1.05 | 0.70 / 0.85 |
| cap 1.69 (as filed) | 1.69 / 1.69 | 1.01 / 1.31 | 0.94 / 1.07 | 0.74 / 0.81 |

No consistent row reaches 1.31 on coding. Also, larger measured gains exist than 1.69: R1 disaggregated on B300
TensorRT-LLM gives 1.62 (FP4) and 2.49 (FP8) per GPU at 35 tok/s, and 2.3 / 3.9 per *decode* GPU [review]; calling
them "noisy" and dropping them is selective. I also could not reproduce 1.69 at 35 tok/s: log-linear interpolation of
the B300 SGLang Qwen3.5 8k/1k frontiers gives FP4 1.48 at 35 and 1.69 at 50, FP8 1.40 and 1.54 [review]. No script
produces the cap; it is hard-coded.
*Fix:* drop the cap. Replace it with the α calibration in B2 and report the α band on both sides.

**B2. The cap is calibrated on the wrong quantity; a like-for-like calibration is available.**
Frontier ratios of `output_tput_per_gpu` are not decode-only gains. In aggregated runs prefill takes GPU time that
speculation does not shrink (8k in / 1k out). In disaggregated runs the per-GPU figure divides by prefill + decode GPUs
(32 prefill : 16 decode in the GB300 Qwen3.5 rows), and the GB300 "1.07" at 35 tok/s is a flat extrapolation: neither
frontier reaches below about 48–55 tok/s. The sweeps also never ran the layouts the model picks (two-GPU workers at
batch ≈ 800). The model is decode-only, so the right test is the one EXP03 used: predicted ÷ measured time per token,
run by run at the measured batch, speculative rows against non-speculative rows of the same group. I ran it on the
disaggregated 8k rows (`calibrate_gpu.load_points`, measured lengths, α 0.708, best depth 1–3) [review]:

| Group | Model's speculative speed-up ÷ measured | α that removes the gap |
|---|---|---|
| R1, B300 TRT FP4 / FP8 | 1.02 / 1.04 | 0.69 / 0.68 |
| R1, GB300 TRT FP4 / FP8 | 0.98 / 1.01 | 0.72 / 0.70 |
| R1, B200 and GB200 (6 groups) | 0.95–1.16 | 0.61–0.74 |
| Qwen3.5, GB300 TRT FP4 (9 + 10 rows) | 1.13 | 0.63 |
| Qwen3.5, GB200 SGLang FP8 | 1.16 | 0.61 |
| Qwen3.5, GB300 SGLang FP8 | 1.32 | 0.52 |

So the draft path is well calibrated for R1, and 13–32 % optimistic for Qwen3.5's native head; the "2.5–3.0 vs 1.07–1.7"
gap is mostly an artefact of comparing a decode-only model with whole-system frontiers.
*Fix:* central α for Qwen-family = 0.6 (band 0.5–0.7), same on both sides, both depth ≤ 3. Commit the per-run check as
a tool. Result: **Qwen3 HBM4 0.83 / 0.92 central (0.73–1.00 chat, 0.87–1.03 coding)**.

## Majors

**M1. Forking paths.** The Qwen3 extension was added after the Llama result. That direction is against our hypothesis,
so it is acceptable if labelled exploratory. The cap was added after the Qwen3 raw result sank the headline and moves
it back above 1; that is the direction that needs preregistration. *Fix:* file the Qwen3 arm and the α calibration as a
dated amendment with a decision rule before the next run; the prereg's own rule (move > 5 % toward the GPU) already
says the no-speculation number cannot stay the headline alone.

**M2. The chassis designs are frozen at their no-speculation optimum.** The EXP45 designs sized compute and capacity for
one token per step. Speculation moves the knee; the B300 has spare compute and capacity for free. This biases the raw
result against the chassis by an unknown amount. *Fix:* rerun the design search (OpenEvolve, preregistered) with
drafts enabled in the evaluator and Qwen-family α 0.6; until then say "designs not re-optimised".

**M3. Mechanism is half right.** With drafts, HBM4 is KV-capacity-limited only on coding (Qwen3: depth 2, batch 317 per
three-chip group, 20.1 ms per token, `kv_limited` true; Llama coding likewise). On chat it is not: Qwen3 picks depth 1
at 28.6 ms with collectives 13.5 ms and experts 12.3 ms; Llama chat is compute-bound (dense layers 37.8 ms), gain 1.03
[review, `include_layouts`]. HBM3E coding also hits capacity (depth 3). *Fix:* say "speculation makes decode compute-
and capacity-bound; HBM4 per chip has the least of both per unit of bandwidth".

**M4. Llama has no measurement at all.** α 0.708 is borrowed from R1's trained head; the cap barely binds for Llama
(1.74 → 1.69), so the "capped" Llama numbers are raw-model numbers. *Fix:* label Llama with-speculation as [estimate],
give the α 0.6–0.8 band (HBM4 central coding falls further at α 0.8), and do not present it as measured-calibrated.

## Minors

- m1. Not double counting (question 3): R1's factor is measured ÷ model with speculation on both, and the per-run check
  shows R1 speculation is unbiased (0.98–1.04), so the factor carries no hidden speculation surplus; it cancels in every
  gain. It would compound only with an optimistic Qwen α, which B2 fixes.
- m2. Cost model (question 1): expert touch at batch × (d+1), FLOPs and collective bytes × (d+1), weights and KV read
  once, sequential draft passes with per-layer overhead are all present. The B300 batch respects KV capacity
  (`max_batch` at full context). Not charged: KV for draft tokens, the head's weights, CPU-side accept/reject. Small.
- m3. `step_time(agg=True, draft>0)` leaves the prefill share per step un-scaled by accepted tokens, so aggregated
  speculative steps are under-charged. Unused here (decode-only) but fix before any aggregated use.
- m4. `exp53_capped.py` and `exp52_central.py` duplicate the hard-coded cap; remove both when the cap goes.

## Deck wording I would accept

"Qwen3-235B traffic, HBM4 per chip ÷ B300, per four-year dollar at 35 tok/s per user: **1.52× coding / 1.11× chat
without speculative decoding on either side; about 0.9× / 0.8× with it on both sides** (range 0.87–1.03 coding,
0.73–1.00 chat for draft acceptance 0.5–0.7). Speculative decoding is shipping practice on the B300 for this model
family, so the with-speculation number is the fairer one: the chassis designs as they stand do not beat the B300 on
Qwen3. They were not re-optimised for speculative decoding; that search is the next step. [model: `search/evaluator.py`
with the draft path of `model/gpu_step.py`; acceptance checked run by run on InferenceX Qwen3.5 and R1 rows; traffic
factors from the no-speculation replays]"

Llama line: "with speculative decoding on both sides [estimate, no public Llama run]: HBM4 about 1.2× chat / 1.0×
coding, HBM3E about 1.65× on both, against the Llama-calibrated B300."

# EXP64: GPU step model vs SPEED-Bench, Llama-3.3-70B with and without EAGLE-3 on one B200

Date 2026-12-12 04:32–04:40 PT, Claude Opus 5.5. **Exploratory.** Not preregistered before the run: the comparison was
run first and written up straight after, inside a 24-minute session. Read it as an observation, not a test. No review.

## Question
Our model credits the B300 with R1's measured ÷ model uplift (1.55–1.62) or with Llama's own calibration (≈ 1.0), and that
choice decides whether Llama-70B is a chassis win (1.0–1.65) or a loss (0.55–1.01) (EXP63). Is there public Blackwell data
on Llama-70B, with and without speculation, that says which of the two applies?

## Source (verified on the paper page, arxiv.org/html/2604.09557, v2, 28 May 2026)
SPEED-Bench (NVIDIA), Appendix H.3, Table 10: Llama 3.3 70B, one B200 (TP 1, Table 11), batch 16, draft length 3. It gives
the measured plain step t_ar (19.6 / 20.4 / 25.2 ms at 1k / 2k / 8k input), the speculative step t_sd (25.9 / 27.5 / 34.1 ms),
the accepted length AL per split (1.17–2.93), and the measured speed-ups (1.63 / 2.23 at 1k, 1.39 / 1.91 at 2k, 0.85 / 0.87 at 8k)
[paper]. Engine not named for Table 10 (Section 8.1 implies TensorRT-LLM for the paper's Llama runs). Precision and output
length are not stated. A 19.6 ms plain step fits BF16 weights (140 GB); FP8 would take about 10 ms. So BF16 is assumed [estimate].
The EAGLE-3 drafter is `yuhuili/EAGLE-LLaMA3-Instruct-70B` (Table 12). Its acceptance collapses at 8k, which the paper attributes to the draft's training context.
No public same-speed (iso-interactivity) pair exists for Llama-70B or Qwen3-235B on Blackwell
(`docs/lit/measured_eagle3_blackwell_2026-12-12.md`).

## Method
`tools/exp64_speedbench_check.py`: `step_time('b200', 'llama31_70b', 'bf16', tp 1, batch 16, ctx = ISL + 300)`. Plain and
draft 3 runs, with α solved from AL = (1 − α⁴) ÷ (1 − α). It uses three parameter sets: the current R1-calibrated fit and
EXP52's two Llama refits (all fits, and TensorRT-LLM only).

## Result [model against paper, `results/EXP64/speedbench_check.json`]
| parameter set | plain step, model ÷ measured | speculative speed-up, model ÷ measured |
|---|---|---|
| R1-calibrated (current) | 0.85 / 0.84 / 0.79 (1k / 2k / 8k) | 1.18–1.26 |
| Llama refit (EXP52) | 0.81 / 0.80 / 0.75 | 1.18–1.26 |
| Llama refit, TensorRT-LLM | 0.78 / 0.77 / 0.73 | 1.17–1.26 |

1. At this point, the model has the measured B200 running **slower** than modelled: the plain step is 15–27 % faster in the model.
   Nothing here shows the GPU beating our model on Llama, as R1's measured runs do (×1.55).
2. The model over-credits EAGLE-3 by 1.17–1.26× at batch 16. Measured, the speculative step costs 1.32–1.35× the plain
   step. The model's draft path, written for MTP (one extra layer plus the LM head per draft token), costs less. The gap holds
   at 8k, where α is only about 0.15, so it is a per-step cost gap and not an acceptance effect.

## What it means, and what it does not settle
- It points the same way as EXP52: on Llama the measured GPU is at or below our model, not 1.55× above it. That supports
  the Llama-calibrated reference (chassis 1.0–1.65) over the R1-uplift bound (0.55–1.01), but only weakly. It is one GPU at
  batch 16, far below the throughput-optimal batch at 35–50 tok/s per user, in BF16 rather than the FP8/FP4 a tuned B300 runs,
  and with unknown engine settings. The uplift that matters sits at large batch and low precision, where R1's showed up.
- The speculative over-credit applies to both sides if the chassis uses the same EAGLE-3 drafts, so it is not a direct
  correction to the ratio. EXP59's review withdrew an earlier "chassis shares the shortfall" reading. The same caution
  applies here, and no correction is applied.
- The plan item "measured spec-vs-plain pair on Blackwell" closes as **no public iso-speed pair**. The one iso-batch pair
  is used here as a calibration check only. Llama stays **open** (EXP63 unchanged).

## Next
If a Llama-70B FP8 or FP4 B200/B300 frontier with EAGLE-3 appears (InferenceX has plain Llama-70B B200 curves only), repeat the
run-by-run check at large batch. Meanwhile, a plain-only check is possible now: InferenceX's Llama-3.3-70B B200 curves against
the Llama-calibrated model (EXP52 used 132 B200 points, so this may already be covered; check before rerunning).
Compute ≈ 0 CPU-hours, 0 GPU. Two literature subagents (search 04:24 session, verification this session).

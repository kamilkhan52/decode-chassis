# EXP03: speculative decoding (multi-token prediction) on both sides, one fixed chassis design, speeds up to 100 tok/s per user

Preregistered 2026-12-04 21:55 PT (Claude Opus 5.5, session 4), before the multi-token-prediction (MTP) extension of the
step model was fitted and before any EXP03 case ran. Plan items 3.1 and 3.3.

## Why
EXP02 compared the chassis with HGX B300 without speculative decoding. The strongest public B300 DeepSeek-R1
deployments use DeepSeek's MTP head (InferenceX, TensorRT-LLM via Dynamo), and those runs reach roughly 1.6× the non-MTP
throughput at 35 tok/s per user. Review 1 asked for MTP on both sides. A chassis built for bandwidth with spare compute
may gain as much as the GPU from MTP, or more, or less; which way it goes is not obvious, because MTP turns spare
compute into tokens and the chassis designs that won EXP02 had 120–500 FLOP per byte of memory bandwidth.
Review 1 also found that optimising the chassis separately for every case flatters it (up to 29 %), and EXP02 never
found the per-user speed above which the chassis cannot follow the GPU at all.

## Question
1. With MTP on both sides, what is the best chassis's tokens/s per dollar ÷ HGX B300 for DeepSeek-R1 FP4 at 20, 35,
   50, 75 and 100 tok/s per user?
2. When one fixed chassis design (chosen once, see Method) serves all six models at all five speeds, how much of the
   per-case advantage survives?
3. Above which per-user speed is the chassis infeasible (no layout meets the speed)?

## Method
**MTP step model** (`model/gpu_step.py`, new argument `draft`):
* A step with draft depth d verifies d+1 tokens per sequence: GEMM and attention FLOPs, expert touch (with B·(d+1)
  tokens) and collective message sizes scale with B·(d+1); the KV cache is read once per sequence; the weight bytes
  are unchanged.
* Drafting runs the MTP module d times in sequence on B tokens. Each pass costs one MoE layer's share of the step
  (non-expert, expert, attention, collectives, fixed overheads) plus the LM head.
* Accepted tokens per step a(d) = (1 − α^(d+1)) / (1 − α), one free parameter α (chain acceptance per draft position;
  α is a property of the model, its MTP head and the data, not of the hardware). TPOT = step time ÷ a(d).
* The serving layout picks the best d ∈ {0, 1, 2, 3} for every layout and batch, as an operator would.
* **Fit:** α only, with the EXP01 efficiencies and overheads frozen, by least squares on log TPOT over the measured
  HGX B300 DeepSeek-R1 FP4 disaggregated MTP runs (1k/1k and 8k/1k). **Held out:** GB300, GB200 and B200
  disaggregated FP4 MTP runs. Acceptable if the held-out median error is within 1.5× of the EXP01 non-MTP held-out
  error on the same hardware. If not, α is refitted per hardware and the spread is reported as an uncertainty.
* α applies to the chassis unchanged (same model, same MTP head).

**GPU side:** the better, at each speed, of (a) the measured B300 decode-only frontier including MTP runs,
interpolated as in EXP02, and (b) the calibrated model with MTP. For models without a measured B300 decode-only run,
EXP02's GPU-favourable rule (model × DeepSeek's measured ÷ model factor) is kept, with the factor recomputed against
the MTP frontier.

**Chassis side:** EXP02's generator and settings, with MTP (d ∈ {0..3}) for DeepSeek-R1 and Kimi K2 (same
architecture; Kimi K2 ships no MTP head, so for Kimi K2 the chassis and GPU both run d = 0). Other models run d = 0 on both
sides in this experiment (their speculative decoding uses separate draft models; out of scope).
Settings: base (design case, 20 µs per layer), gpu_equal_overheads (53 µs), optimistic_overheads (5 µs, 0.5×
collectives), reference (53 µs, memory efficiency 0.62), sober (reference with 1.5× collectives), as_measured_rtx_pro.
Speeds: 20, 35, 50, 75, 100 tok/s per user. Context 8k in / 1k out.

**Fixed design (Plan 3.3):** the best DeepSeek-R1 design at 35 tok/s per user in the *reference* setting, with MTP,
chosen before evaluating it elsewhere. It is then evaluated (layout still free) on all six models, five speeds and
all settings, and compared with the per-case best.

## What would support or refute the hypothesis
Same thresholds as EXP02, now with MTP on both sides, for DeepSeek-R1 FP4 at 35 tok/s per user:
* **Supports:** ≥ 1.5× the GPU's tokens/s per dollar at GPU-equal overheads and ≥ 0.5× its throughput per box.
* **Refutes:** < 1.0× even with optimistic overheads.
* **Conditional:** otherwise.
* For the fixed design: if the fixed design keeps ≥ 0.8× of the per-case-best ratio on the median case, per-case
  optimisation was not what carried EXP02.

My prior before running: MTP helps both sides by a similar factor at 20–35 tok/s per user, so the DeepSeek ratio moves
by less than ±20 % from EXP02 (0.72× at GPU-equal overheads); at 75–100 tok/s per user the chassis becomes infeasible
or far worse, because fixed per-layer and collective overheads alone take most of a 10–13 ms step.

## Cost
CPU only, on the Mac (4 niced workers, about 1 h). No GPU time.

---

## Calibration results and deviations (2026-12-04, before any EXP03 case finished)

### MTP acceptance fit `[model]` tools/fit_mtp.py → results/EXP03/mtp_fit.json, mtp_points.csv
* α = **0.71** on 18 HGX B300 DeepSeek-R1 FP4 disaggregated MTP runs. Accepted tokens per step: 1.71 (d = 1),
  2.21 (d = 2), 2.57 (d = 3). Training median |error| 6.7 %, bias −1 %.
* Held out: GB300 13.0 % (n = 24), GB200 11.7 % (n = 25), B200 12.2 % (n = 44). The same hardware without MTP:
  10.5 %, 7.1 %, 6.8 %. **The hold-out criterion (within 1.5×) passes on GB300 and fails on GB200 (1.66×) and B200
  (1.8×).** As preregistered, α was refitted per hardware: B200 0.62, B300 0.71, GB200 0.77, GB300 0.79. The spread is
  carried as two settings, `reference_alpha_low` (0.62) and `reference_alpha_high` (0.79), for DeepSeek-R1 on both sides.
* MTP in the model raises B300's modelled throughput at 35 tok/s per user by 1.53×. The measured frontier rises by
  1.52× (31.6k → 48.2k tok/s per server). The measured MTP frontier is the GPU baseline wherever it exists.

### Plan 3.2: why the GPU model missed Qwen3.5 and gpt-oss `[model]` tools/diag_model_error.py, tools/fit_tau_scaling.py, tools/frontier_factors.py
1. **Fixed overheads grow with layer width.** Refitting only the three fixed overheads per model on its decode-only
   runs gives a per-layer overhead of 58 µs (DeepSeek-R1, hidden 7,168), 37 µs (Qwen3.5, hidden 4,096) and 28 µs (gpt-oss,
   hidden 2,880), which is about hidden^0.8. Per-point error then falls from 37 % to 4 % (gpt-oss) and from 23 % to 10 % (Qwen3.5).
   **Deviation (post hoc, before EXP03's cases ran):** the step model now scales all fixed overheads by
   (hidden / 7,168)^γ. γ is fitted on all decode-only runs except GB300: **γ = 0.56**. Decode-only median error:
   gpt-oss on GB200 37 % → 5 %; Qwen3.5 on GB300 27 % → 11 %; Qwen3.5 on GB200 15 % → 10 %; DeepSeek unchanged (γ has no
   effect at hidden 7,168). A fit that also uses aggregated runs gives γ ≈ 0. Those runs carry a prefill-interference term
   that is biased the other way for these models (H200 gpt-oss −19 %), and our comparison is decode-only, so that fit was not
   adopted. Qwen3.5 and gpt-oss decode-only runs are now training data for γ, so they no longer count as a hold-out for it.
   The same scaling applies to the chassis (same step model), so its "53 µs" settings mean 53 µs *for DeepSeek's width*.
2. **The gpt-oss "model is optimistic" factor (0.55–0.66) is a coverage artefact.** The measured GB200 frontier is flat at
   13.0k tok/s per GPU from 20 to 50 tok/s per user. InferenceX ran no concurrency high enough to reach the knee. With γ, the
   per-point error is 5 %, so the model is not optimistic. The factor stays below 1 only because the measurements stop early.
3. **Qwen3.5's 2–3× factor is not the float32 recurrent state.** With BF16 state, large-batch points move from +8 % to −7 %
   bias, but the frontier factor on GB300 FP4 is still 2.0× at 35 tok/s per user (2.6× with float32). The residual sits in TensorRT-LLM's
   FP4 runs on GB300. The model's step time there is about 1.3–1.5× too slow at batch 250–7,500. Near the throughput knee,
   that error becomes 2.5–3× in throughput. SGLang runs and FP8 fit better. Conclusion: for Qwen3.5 the measured frontier
   is the only trustworthy GPU number. EXP03's analysis therefore raises Qwen3.5's model-only B300 throughput by Qwen3.5's own
   GB300 factor (1.93 / 2.59 / 3.25 / 3.24 at 20 / 35 / 50 / 75 tok/s per user), not by DeepSeek's. A "GPU-strongest" column
   applies the larger of the two factors to every model-only case.
   The state stays float32, as the checkpoint config says (`mamba_ssm_dtype`).

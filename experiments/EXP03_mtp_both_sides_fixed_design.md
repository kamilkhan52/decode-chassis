# EXP03: speculative decoding (multi-token prediction) on both sides, one fixed chassis design, speeds up to 100 tok/s per user

Preregistered 2026-12-04 22:20 PT (Claude Opus 5.5, session 4), before the multi-token-prediction (MTP) extension of the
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

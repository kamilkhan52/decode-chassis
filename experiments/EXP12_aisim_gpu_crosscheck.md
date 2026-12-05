# EXP12: AI Simulate as an independent check of the GPU baseline (Plan 4.1)

Preregistered 2026-12-05 04:00 PT (Claude Opus 5.5, session 8), before any AISim prediction was compared with anything.
(Probes run before this note only tested that the tool starts: one failed on a missing parallelism setting, one on a
config key name; no output was read.)

## Question
Does NVIDIA's AI Simulate (AISim; an op-latency-database simulator independent of our step model) reproduce the measured
B300 decode speed of DeepSeek-R1 well enough to act as a second opinion where nothing is measured, and if so, is our GPU
reference for DeepSeek-V3.2 at 128k context (model-only, raised by R1's measured ÷ model factor; 24.8k tok/s per server at
35 tok/s per user) too weak?

## Method (fixed now)
* AISim 0.15.0.dev202612010000000115 (PyPI nightly, Linux wheel) in `~/decode-chassis/aisim_env` on Cashew, dataset pinned by
  the release (ai-dynamo/aisim-data c231f32b). CPU only; run as Slurm jobs on partition `all` (or on the login node for single
  predictions of under a minute). Budget ≤ 5 CPU-hours.
* **Part A (agreement):** the 13 measured InferenceX B300 points for DeepSeek-R1-0528 FP4, SGLang v0.5.21, aggregated, 8k in /
  1k out, no MTP: TP4/EP4 at concurrency 1–128 and TP8/EP8 at 1–16. AISim `predict --stack engine`, backend sglang, the same
  parallelism, synthetic traffic at the same concurrency and lengths, enough requests to reach steady state. Compare AISim's
  median TPOT with the measured median TPOT, and our calibrated step model (EXP01 parameters, aggregated) with both.
* **Part B (second opinion, only if Part A passes):** AISim for DeepSeek-V3.2 (or, if unsupported, R1 as a dense-attention
  stand-in, reported as such) on B300 at 128k in / 1k out, decode-only (disaggregated decode worker if the stack supports it,
  else aggregated with the prefill share reported), over concurrency, to find its throughput per 8-GPU server at 35 tok/s
  per user (TPOT 28.6 ms).

## What would count
* Part A passes if AISim's median absolute TPOT error over the 13 points is ≤ 20 %. Our model is reported on the same points.
* Part B: if AISim's B300 throughput at 35 tok/s per user for V3.2 at 128k exceeds our GPU reference by more than 20 %, the
  GPU reference is raised to AISim's value for every later comparison (the GPU must be the strongest defensible version), and
  EXP08 / the search evaluator are re-scored. If it is lower, nothing changes (we never weaken the GPU on a simulator's word).
* If AISim lacks B300 or SGLang data for this model, the nearest supported pairing (B200 or GB300, TRT-LLM) is used and the
  substitution recorded; if nothing close is supported, the result is "AISim cannot serve here" with the reason.

## Prior
Part A: AISim within 15–30 % (its published mean TPOT error is about 19 % on large MoE models); our model within about 10 %
on these SGLang points (EXP01). Part B: AISim within ±20 % of our reference, so no change.

## Result (2026-12-05 04:00 PT, session 8)

**Part A passes.** On the 13 measured SGLang points AISim's median absolute TPOT error is **5.6 %** (signed −0.3 %, worst
18.8 % at TP8 concurrency 1); our step model's is 12.1 % (signed +6.8 %, worst −35 % at TP4 concurrency 128, where it
predicts the aggregated step too fast). `tools/exp12_analyze.py` → `results/EXP12/part_a.json`. AISim runs: 5 s per
point on the Cashew login node.

**Part B: no change to the GPU reference.** Deviation from the method: the disaggregated `predict` runs at 128k were limited
by prefill (the decode batch never filled even with 64 prefill GPUs), so Part B used AISim's per-pass model directly
(`static_phase_latency`, decode worker DEP8, batch per attention-DP rank, 131,584 tokens of context; `fpm_sweep.py`).
SGLang has no sparse-attention (DSA) data for V3.2 NVFP4, so TensorRT-LLM 1.4.0rc2 and vLLM 0.32.0 were used. At TPOT 28.6 ms
(35 tok/s per user, no MTP) B300 serves **7.2k tok/s per server (TensorRT-LLM) and 10.9k (vLLM)**; our model gives 9.6k
(KV-limited at batch 250). Our GPU reference, 24.8k (with MTP and DeepSeek-R1's measured ÷ model factor), is 2.3× AISim's
best, so the preregistered rule (raise if AISim exceeds the reference by > 20 %) does not fire. `results/EXP12/part_b_c.json`.

**Post hoc (Part C, added after Part B; not preregistered):** AISim's per-pass model against the three measured B300
disaggregated FP4 decode points with attention data-parallelism (Dynamo + TensorRT-LLM, batch 247 / 965 / 1,809): AISim is
+8 % / **+30 %** / +27 % slower than measured with TensorRT-LLM 1.4.0rc2 (+20 to +38 % with 1.3.0rc29, −3 to +33 % with
SGLang). Our step model is about +40 % on the same large-batch points (EXP06). So a simulator built from measured per-op
latencies misses the same large-batch TensorRT-LLM speed-up that our model misses: the residual is not an artefact of our
model's form, and the "better of measured and model" rule for the GPU side remains necessary. It also supports EXP07's
reading that the gap is whole-system TensorRT-LLM attention scheduling that per-op tables do not capture.

**What follows.** AISim agrees with measured B300 runs at small and medium batch, and with our model on V3.2 at 128k within
−25 % / +14 %. It is usable as a second simulator for Plan 4.2–4.3 (serving-level replay), with the caveat that it is
pessimistic for the GPU at batch ≥ 1k. Compute: < 0.2 CPU-hours (Cashew login node, short single predictions).

# EXP13: serving-level replay of decode on the chassis (Plan 4.2, first case of 4.3)

Preregistered 2026-12-05 04:10 PT (Claude Opus 5.5, session 9), before any replay ran. The AISim build with our provider was
still compiling; no table has been replayed.

## Question
Every chassis ÷ GPU ratio so far is a steady-state number: a fixed batch of identical requests (8k in / 1k out) at the
per-user speed target. Real decode serves a stream of requests with very different context and output lengths, arriving at
random. (1) Does AISim, driven by our step model through a lookup-table timing provider, reproduce the step model's
steady state (a check of the integration)? (2) On real traces, does the chassis lose or gain decode goodput relative to its
steady-state number by more than the GPU does?

## Method (fixed now)
* **Tool.** AISim at commit b7bd9b98 (the last main commit before the 0.15.0.dev20261201 nightly used in EXP12) plus our
  branch `decode-chassis-table` in `ext/aisim-chassis` (not upstream): a native timing provider `chassis_table`
  (`crates/core/src/chassis_table.rs`: decode step time bilinear in running batch and mean context, clamped to the table)
  and a core-YAML switch `timing.type: chassis_table` with `chassis_table_path`; capacity must be explicit. The table comes
  from `tools/chassis_timing_table.py` (model/gpu_step.py `step_time` at the evaluator's reference setting: 53 µs per layer,
  NVLink-equal collectives, memory efficiency 0.62, **no MTP**), for the layout our model picks at 35 tok/s per user.
* **Model and designs.** DeepSeek-R1 FP4 (our `deepseek_v3`), KV 35,136 bytes per token. Two chassis designs: (a) EXP10's best
  design at the time of launch (custom DRAM die), (b) the best GDDR7 design (from EXP10 or, if none scored, the v2 GDDR7
  seed). The GPU is one HGX B300 server as a decode worker in AISim with its own operation data (TensorRT-LLM 1.4.0rc2,
  attention data-parallel 8 and expert-parallel 8, as EXP12 part C; if unsupported, SGLang 0.5.21 TP8/EP8, recorded).
* **Part A (integration check).** Disaggregated replay, prefill on B300 TensorRT-LLM (TP8, enough replicas that the decode
  batch fills; if prefill still binds, prefill timing `fixed` at 1 ms and the substitution recorded), decode on the chassis
  table; synthetic 8,192 in / 1,024 out at closed-loop concurrency equal to 0.5×, 1× and 1.5× the model's operating batch
  per replica; at least 3× concurrency requests. Compare AISim's median TPOT with the table's step time at that batch and
  the mean context (isl + osl/2).
* **Part B (trace effect).** The two Mooncake-format trace windows already converted for Vidur-RL
  (`~/vidur-rl-aisim/data/Conv_0_2000_s4.8.jsonl`: 2,000 requests, mean 14.0k in / 352 out, up to 122k in;
  `Tool_4000_2000_s4.0.jsonl`: mean 9.4k in / 183 out), replayed with closed-loop concurrency swept upward on one decode
  server (one chassis, all its replicas; or one B300 server), prefill on B300 sized not to bind. **Goodput** = output
  tokens/s at the largest concurrency whose median per-request TPOT ≤ 28.6 ms (35 tok/s per user); p90 TPOT reported.
  The **serving factor** of a side = trace goodput ÷ its own steady-state goodput, where steady state is a synthetic replay at
  the trace's mean input and output lengths in the same simulator at the same TPOT rule. Then
  **serving-adjusted ratio = factor(chassis) ÷ factor(B300)**, which multiplies any existing steady-state ratio. Using each
  side's own steady state keeps AISim's known large-batch pessimism for the GPU (EXP12 part C) out of the ratio.
* KV transfer: the same bandwidth and bytes per token for both sides (400 GB/s, 35,136 B/token). Budget ≤ 5 Mac core-hours,
  plus the build.

## What would count
* Part A passes if AISim's median TPOT is within 5 % of the table's step time at all three concurrencies. If it fails, the
  integration is wrong and Part B does not run until it is fixed (recorded).
* Part B: a serving-adjusted ratio in [0.9, 1.1] means serving dynamics do not change the steady-state verdict; below 0.9
  they hurt the chassis (its step time is more sensitive to the long-context tail, or prefill hand-over hurts it more);
  above 1.1 they help it (it is not KV-limited at 122k contexts, where the B300 is).

## Prior
Part A passes (the provider is a table lookup; the only error is interpolation and AISim's batch / context bookkeeping).
Part B: 0.9–1.1 on both traces. Neither side should be KV-limited at 35 tok/s per user (EXP10's best chassis holds about
27M tokens of KV per replica after weights, the B300 server more), so the trace mostly changes the mean context, which
both step models price; the chassis's step is somewhat more attention-heavy, which leans slightly below 1 on Conv.

## Result
(not yet run)

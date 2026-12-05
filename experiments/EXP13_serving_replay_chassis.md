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

## Amendments and deviations (recorded before the Part B numbers were read, except where stated)
1. **Designs (04:20, before Part B).** EXP10's best custom-die design became inadmissible under evaluator v4 (per-die column
   path; see docs/S1_evaluator_design.md), so design (a) is the best v4 custom-die design from the S3 grid
   (`results/S3/reopt_v4`), and (b) is EXP10's best GDDR7 design (0.559, `results/EXP13/tables/exp10_best_gddr7.py`).
   Part A used the GDDR7 seed's table (any valid design tests the plumbing).
2. **Estimator label (Part A).** AISim's report needs an estimator name for every role; the provider config carries
   `estimation_mode: chassis_table` (ignored by the provider).
3. **Prefill servers 8 → 32 (Part B, after the first GPU runs were read).** With 8 B300 prefill servers the GPU decode side
   was prefill-bound on the Conv lengths (TPOT flat at 23.8 ms, ~9.5k tok/s, from concurrency 655 to 2,213), which the
   method forbids. All Part B runs were redone with 32; the first runs are kept in `results/EXP13/runs_prefill8/`.
4. **Trace stop.** AISim accepts only a virtual-time stop for trace traffic; all 2,000 requests complete (checked).
5. **Steady-window metric (Part B, after the first trace numbers were read).** Whole-run output throughput includes the
   ramp and the drain; with concurrency ~400 and 2,000 requests the B300's drain is ~5 waves deep, and its whole-run
   throughput was 8.95k tok/s against 13.7k in the window where the closed loop is full. That would have flattered the
   chassis (concurrency ~60) by about 1.5×. Goodput and TPOT now come from the window [10 % of requests finished, last
   arrival] (`tools/exp13_window.py`), and synthetic steady-state runs use 10× concurrency requests. Whole-run numbers are
   kept in each run's JSON and the first runs in `results/EXP13/runs_wholerun/`.

## Result

**Part A passes** (2026-12-05 04:15). GDDR7 seed table (3 replicas × 8 chips), synthetic 8,192 / 1,024, concurrency 0.5×, 1×,
1.5× and 3× the model's operating batch: AISim's median TPOT is −0.47 %, −0.45 %, −0.40 % and −0.34 % from the table's step
time at that batch and the mean context. The small negative bias is AISim's mean context in a running batch being slightly
below isl + osl/2. The provider and its plumbing are correct.

**Part B: serving dynamics do not change the steady-state verdict** (`results/EXP13/part_b.json`, `goodput.jsonl`).
Goodput = steady-window output tokens/s at the largest closed-loop concurrency with median TPOT ≤ 28.6 ms; one decode
server; no MTP on either side; prefill on 32 B300 servers.

| | Conv trace (14.0k in / 352 out mean, up to 122k) | Tool trace (9.4k / 183) |
|---|---|---|
| B300 (TensorRT-LLM, DEP8): steady → trace tok/s | 15,746 → 13,711, factor **0.871** | 17,867 → 13,834, factor **0.774** |
| GDDR7 chassis (EXP10 best GDDR7, 32 chips) | 2,104 → 2,003, factor 0.952 | 2,702 → 2,227, factor 0.824 |
| → serving-adjusted ratio | **1.093** | **1.064** |
| Custom-die chassis (S3 v4 best buildable, 20 chips) | 5,412 → 5,167, factor 0.955 | 7,227 → 5,697, factor 0.788 |
| → serving-adjusted ratio | **1.096** | **1.018** |

All four ratios lie inside the preregistered 0.9–1.1 band, as the prior expected; three lean slightly towards the chassis.
The likely reason (not tested): the B300 runs at 6–7× the chassis's batch, so a heavy-tailed mix of context lengths moves its
per-step attention time, and therefore the batch it can hold at 28.6 ms, more than it moves a small batch's. p90 TPOT at the
goodput point: 28.8–29.3 ms on every side. Absolute AISim throughputs are not used for a ratio (AISim is 27–30 % pessimistic
for the B300 at large batch, EXP12), only each side's own trace ÷ steady-state factor. Compute: < 0.5 Mac core-hours.

**What follows.** Steady-state ratios can be carried to serving level with a factor of about 1.0–1.1 for DeepSeek-R1 on
these traces. Still open (Plan 4.3): Bailian and AgentX traces, other models, MTP on both sides.

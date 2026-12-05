# EXP15: serving-level replay on Alibaba Bailian traces (Plan 4.3, EXP13 continued)

Preregistered 2026-12-05 ~05:00 PT (Claude Opus 5.5, session 10), before any EXP15 replay ran. Method identical to EXP13
Part B (experiments/EXP13_serving_replay_chassis.md), only the traces change.

## Question
EXP13 found that on two Mooncake traces (long prompts: 14.0k and 9.4k tokens mean) serving dynamics leave the
chassis ÷ B300 ratio inside the "no change" band (serving-adjusted 1.02–1.10). Do the **Alibaba Bailian** traces, whose
prompts are much shorter, change that? Short prompts favour the B300's large batch (attention is a smaller share of its
step), and the shorter, more variable outputs change how often each side's batch turns over.

## Traces (fixed now)
First 2,000 requests of each Bailian trace as converted for Vidur-RL
(`~/vidur-rl-explain/vidur-rl/data/cleantrace/bailian_{traceA,coder}.csv`), converted to Mooncake JSONL with Vidur-RL's
`tools/window_to_mooncake.py` at time scale 1.0 (arrival times do not matter under closed-loop concurrency):
- **Trace A (chat):** `results/EXP15/traces/bl_traceA_0_2000.jsonl`: prompts mean 1,889 tokens (median 839, p99 13.1k,
  max 18.2k), outputs mean 371 (max 4,216).
- **Coder:** `results/EXP15/traces/bl_coder_0_2000.jsonl`: prompts mean 5,501 (median 4,353, p99 13.9k, max 18.0k),
  outputs mean 847 (max 10,768).

## Method (as EXP13 Part B)
- AISim, our branch with the `chassis_table` provider (ext/aisim-chassis), `tools/exp13_replay.py goodput`, DeepSeek-R1
  (`nvidia/DeepSeek-R1-NVFP4`), no MTP on either side, prefill on 32 B300 servers, KV hand-over 400 GB/s at
  35,136 B/token for both sides.
- Decode sides: (a) EXP10's best GDDR7 chassis (`results/EXP13/tables/gddr7_exp10_r1.json`), (b) the S3 v4 best
  buildable custom-die chassis (`custom_v4_r1.json`), (c) one B300 server, TensorRT-LLM 1.4.0rc2, DEP8.
- **Goodput** = steady-window output tokens/s (from 10 % of requests finished to the last arrival) at the largest
  closed-loop concurrency whose median TPOT ≤ 28.6 ms (35 tok/s per user). **Serving factor** = trace goodput ÷ the
  same side's goodput on a synthetic trace at the window's mean input and output lengths. **Serving-adjusted ratio** =
  factor(chassis) ÷ factor(B300).
- Validity check: the goodput concurrency per chassis replica must lie inside the timing table's batch range (the table
  clamps outside it). If it does not, the table is regenerated with a wider batch range before the result is read.
- Budget: ≤ 3 Mac core-hours, serial, niced (EXP14 is running on the Mac).

## What would count
- Serving-adjusted ratio in [0.9, 1.1] on both traces: serving dynamics do not change the steady-state verdict (as on
  Mooncake). Below 0.9: short-prompt traffic hurts the chassis relative to its steady state more than the B300's. Above
  1.1: it helps the chassis.

## Prior
0.9–1.1 on Coder. On Trace A slightly lower (0.85–1.0): its long-tailed outputs (median prompt 839, outputs up to 4k) are
less damaging to a large batch with short contexts, so the B300's factor should be closer to 1 than on Mooncake, and the
chassis's lead from EXP13 (factor 0.95 vs 0.87 on Conv) should shrink.

## Not covered (decided now)
- **AgentX** is a closed-loop agentic trace whose next request is released by the simulated completion of the previous
  one (Vidur-RL EXP106 needed a Python placement host reading AISim's live dispatch) and runs at up to 256k context.
  Our replay drives one decode server with plain closed-loop concurrency; reproducing AgentX's dependency release needs
  that host ported to our AISim branch. Deferred to a later item (Decisions).
- **MTP** on both sides: the chassis table has no draft passes yet. **Other models**: the B300 side needs AISim operator
  data for each model; deferred.

## Result
(to be filled)

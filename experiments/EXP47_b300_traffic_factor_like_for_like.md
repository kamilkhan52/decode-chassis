# EXP47: the B300's traffic loss timed like the chassis's (EXP45 review finding 2)

Preregistered 2026-12-11 23:45 PT (Claude Opus 5.5, research session), before any EXP47 run.

## Question
Every real-traffic adjustment divides the chassis's traffic factor (AISim replay timed by our own step-model table, with
the busiest attention group charged) by the B300's (AISim's native trtllm B300 model). The EXP45 review (finding 2) showed
AISim's B300 runs 2–4× fewer sequences than the reference B300 the steady ratio uses (larger per-step floor), and attention
imbalance shrinks as ~1/√(sequences per group), so the B300's loss may be overstated and the adjustments above 1 flatter
the chassis. What is the B300's traffic factor when it is timed exactly like the chassis: a table from our GPU step model at
its reference layout, replayed through the same grouped-attention, slowest-group path?

## Method
- B300 table (`tools/exp47_b300_table.py`): `model.gpu_step.step_time("b300", "qwen3_235b", "fp8", tp=8, ep=8, dp=True,
  attn_tp=1)` on the chassis tables' batch × context grid, GPU fitted parameters, KV capacity from `max_batch`; two speed
  variants: (A) raw model; (B) every step time divided by a constant s chosen so the table's throughput at 35 tok/s per user,
  8k / 1k, equals the reference (30,653 tok/s per server, model × 1.546), which raises the batch to the reference's.
- Replay: `search.fidelity` grouped tables (8 attention groups, slowest mode) and `exp13_replay.goodput`, on EXP45 arm C's
  24,000-request Bailian chat and coding windows, real and mean-length; window rule ≥ 0.5 as always.
- Adjustment (like for like) = arm C chassis factor (slowest) ÷ this B300 factor; HBM designs re-scored length-matched.
- Budget ≤ 2 CPU-h, one AISim process; no GPU.

## Reading rule (fixed before the run)
Variant B is primary (it matches the reference B300's batch). If its factor is within ±3 % of AISim's native B300 factor on
both windows, finding 2 is closed and the length-matched numbers stand. If it is higher (the B300 loses less to traffic),
the like-for-like adjustments replace the published ones and the HBM numbers go down accordingly. If it is lower, report it
and do not raise the published numbers (asymmetric rule, vault Decisions 11 Dec 23:10).

## Deviation (2026-12-12 00:20 PT, before any factor was computed)
The B300 table's mean-length control on the chat window climbed past the table's batch grid (concurrency 2,956 > 1.3 × the
model's capacity-bound batch) and AISim's grouped table pass failed, as in EXP45 arm B. The runner now uses EXP45 arm C's
crash-as-failure rule (and EXP46's refusal rule); finished runs are reused.

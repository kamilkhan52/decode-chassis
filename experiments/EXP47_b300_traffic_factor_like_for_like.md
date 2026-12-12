# EXP47: the B300's traffic loss timed like the chassis's (EXP45 review finding 2)

Preregistered 2026-12-11 23:42 PT (Claude Opus 5.5, research session), before any EXP47 run.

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

## Deviation (2026-12-11 23:45 PT, before any factor was computed)
The B300 table's mean-length control on the chat window climbed past the table's batch grid (concurrency 2,956 > 1.3 × the
model's capacity-bound batch) and AISim's grouped table pass failed, as in EXP45 arm B. The runner now uses EXP45 arm C's
crash-as-failure rule (and EXP46's refusal rule); finished runs are reused.

## Result (2026-12-11 23:48 PT)
B300 timed by our step-model table (Qwen3-235B FP8, tp8 ep8, 8 attention groups, slowest group charged), 24k Bailian
windows, all cells qualified (shares 0.55–0.73) [sim, AISim × model, `results/EXP47/b300_table.json`]:

| B300 traffic factor (trace ÷ mean) | chat | coding |
|---|---|---|
| AISim's native B300 (EXP45 arm C; ~470 / 310 sequences) | 0.836 | 0.794 |
| Variant A, raw step model (1,036 / 583 sequences on trace) | 0.766 | 0.807 |
| **Variant B, model sped up ×1.231 to the reference's throughput (primary)** | **0.788** | **0.846** |

Reading (rule fixed before the run): on coding the like-for-like B300 loses less (0.846 against 0.794), so its adjustment
replaces the published one and the chassis numbers go down; on chat it loses more (0.788 against 0.836), which would raise
the chassis numbers, so it is reported and not applied (asymmetric rule). Finding 2's direction (a larger batch loses less:
A → B) is confirmed on both windows, but the timing model matters as much as the batch: AISim's B300 loses less than ours on
chat at a smaller batch. **Applied Qwen3 numbers (`tools/exp47_apply.py` → `results/EXP47/applied.json`), length-matched, margin
0.5, chat / coding: HBM4 1.11 / 1.52, HBM3E 0.94 / 1.07, chiplets 0.74 / 0.81** (like-for-like chat values, not applied: 1.17,
1.00, 0.79). Llama (EXP46) adjustments still use AISim's B300; not re-timed here.

## Amendment A (registered 2026-12-11 23:57 PT, before any Llama run): Llama-3.1-70B
Same method for EXP46's dense model: B300 table from `step_time("b300", "llama31_70b", "fp8", tp=2, ep=1, dp=False)` (EXP46's
best AISim layout, TP2 × 4 replicas; also our model's best layout at 35 tok/s per user), variant B scaled so throughput at the
TPOT target equals the evaluator's Llama reference (25,529 tok/s per server); plain (non-grouped) table, 4 replicas; EXP46's
24k windows. Same asymmetric rule applied to EXP46's length-matched HBM3E and chiplet numbers. Runner
`tools/exp47_llama.py` → `results/EXP47/llama_table.json`.

## Result, amendment A (2026-12-12 00:00 PT)
Llama B300 table (TP2 × 4, step model ×1.315 to the reference): coding trace 30,241 ÷ mean 31,795 = **0.951** (AISim's B300
0.910); chat trace 45,828 ÷ mean 142,915 = 0.321 — **an artefact, not a traffic loss**: the mean-length control climbed to
6,065 concurrent sequences on the table's capacity plateau (TPOT never reaches the target at 2.2k-token contexts), while the
trace run stopped at 1,299 (AISim's B300: 52,454 at 1,506). It would raise the chassis numbers, so the asymmetric rule does not
apply it anyway; it shows the TPOT-only goodput rule fails for capacity-bound controls (as HBM4 on Llama, EXP46).
**Applied Llama numbers: HBM3E 1.18 (chat) / 1.06 (coding), chiplets 0.86 / 0.79** (coding cut from 1.11 / 0.83)
[sim × model, `results/EXP47/llama_table.json`, `tools/exp47_llama.py`].

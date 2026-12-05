# EXP17: serving-level replay for a second model, Qwen3-235B-A22B (Plan 4.3, "other models")

Preregistered 2026-12-05 ~05:35 PT (Claude Opus 5.5, session 10), before any EXP17 run. Method identical to EXP13 Part B /
EXP15; only the model changes.

## Question
EXP13 and EXP15 showed that for DeepSeek-R1 (MLA attention, 35 KB of KV per token) serving dynamics leave the chassis ÷
B300 ratio within ±10 % on four traces. Does that hold for a grouped-query model whose KV cache is 2.7× larger per token
(Qwen3-235B-A22B: 94 layers × 4 KV heads × 128 × 2, FP8: 96,256 B per token), where long-context requests weigh more on
both sides' batch?

## Method
- Model: Qwen3-235B-A22B, FP8 on both sides (AISim B300 side `Qwen/Qwen3-235B-A22B-FP8`, TensorRT-LLM 1.4.0rc2, decode
  with 8-way attention data parallelism and 8-way expert parallelism, prefill 32 × B300 TP8 EP8; our step model
  `qwen3_235b` / `fp8` for the chassis tables, which `tools/chassis_timing_table.py` builds for the same two designs as
  EXP15: EXP10's best GDDR7 chassis (`results/EXP13/tables/exp10_best_gddr7.py`) and the S3 v4 best buildable custom-die
  chassis (`search/seeds/custom_dram_d2d.py`, score 0.644), layout chosen by our model at 35 tok/s per user, 8k / 1k).
- KV hand-over 400 GB/s at 96,256 B per token for both sides.
- Traces: the same four 2,000-request windows (Mooncake Conv and Tool, Bailian Trace A and Coder).
- Goodput, serving factor and serving-adjusted ratio exactly as EXP13 / EXP15 (steady window, median TPOT ≤ 28.6 ms).
  Same validity check (goodput concurrency per replica inside the table's batch range).
- Budget ≤ 2 Mac core-hours, serial, niced.

## What would count
Serving-adjusted ratio in [0.9, 1.1] on every trace: the "steady state carries over" conclusion extends to a GQA model.
Below 0.9 on the long-prompt Mooncake traces: a large per-token KV cache makes real traffic cost the chassis more (its
capacity per unit of bandwidth is lower than the B300's, so long requests may cap its batch).

## Prior
Bailian (short prompts): 0.9–1.1. Mooncake (long prompts): 0.85–1.05, lower than DeepSeek-R1's 1.02–1.10, because KV
capacity, not step time, may bind the chassis's batch on the 100k+ requests.

## Result (2026-12-05 ~05:35, session 10)

**As preregistered, Qwen3-235B falls outside the band on the long-prompt traces, but the excess is a modelling asymmetry,
not a chassis advantage** (`results/EXP17/part_b.json`; 166 AISim runs plus 60 diagnostic runs, < 0.3 Mac core-hours).

| Qwen3-235B-A22B FP8, one decode server | Mooncake Conv | Mooncake Tool | Bailian Trace A | Bailian Coder |
|---|---|---|---|---|
| B300 DEP8 (attention data-parallel): trace ÷ steady | 0.757 | 0.607 | 0.904 | 0.940 |
| GDDR7 chassis: trace ÷ steady | 0.952 | 0.832 | 0.931 | 1.009 |
| Custom-die chassis: trace ÷ steady | 0.953 | 0.766 | 0.971 | 1.086 |
| **Serving-adjusted ratio as preregistered** (GDDR7 / custom) | **1.26 / 1.26** | **1.37 / 1.26** | 1.03 / 1.07 | 1.07 / 1.15 |
| Diagnostic: B300 TP8 (tensor-parallel attention): trace ÷ steady | 0.966 | 0.869 | 0.912 | 1.028 |
| Like-for-like ratio, no attention-DP imbalance on either side | 0.99 / 0.99 | 0.96 / 0.88 | 1.02 / 1.06 | 0.98 / 1.06 |

The prior (Mooncake 0.85–1.05) was wrong in direction under the preregistered method: the B300 lost 24–39 % of its
steady-state goodput on the Mooncake traces, the chassis 5–23 %. The B300 was not prefill-bound (median TTFT 0.2 s), and
the goodput search behaves (TPOT rises smoothly with concurrency).

**Post-hoc diagnostic (not preregistered; run after the first numbers were read).** The B300 decodes with attention
data-parallel over 8 GPUs, so AISim gives each GPU its own batch and every step waits for the GPU with the most KV to read.
Qwen3's KV is 2.7× DeepSeek's per token, so a heavy-tailed mix of contexts (Mooncake: up to 122k) makes that wait long.
Our chassis table is indexed only by the replica's running batch and *mean* context, so the chassis pays no such
imbalance, although the chassis layouts are also attention-data-parallel (8 and 10 groups). Rerunning the B300 with
tensor-parallel attention (TP8, no data-parallel imbalance) raises its Mooncake factors to 0.87–0.97. Comparing like with
like (neither side pays imbalance) gives 0.88–1.06, mostly inside the band; the one value below it (custom die on Tool,
0.88) is the chassis's own sensitivity to the trace. The B300's best absolute goodput on every trace is still DEP8's, so the
preregistered factor is the right one for the GPU; what is missing is the chassis's imbalance.

**Conclusion.** The ±10 % "serving carries over" statement from EXP13/EXP15 holds for Qwen3 only in the like-for-like
reading; the preregistered reading (1.03–1.37) overstates the chassis because our replay cannot charge it attention-DP
imbalance. The same asymmetry may explain part of DeepSeek-R1's slight lean towards the chassis in EXP13 (1.02–1.10).
**Next:** give the chassis replay per-group batches (one AISim replica per attention-DP group with weights read in step, or
a table indexed by the largest group's KV), then rerun EXP13/EXP15/EXP17's cells.

**Deviations:** the TP8 diagnostic (`results/EXP17/tp8/`, `GPU_LAYOUT=tp8` in tools/exp13_replay.py) was added after the
first numbers were read; it is reported as a diagnostic, and the preregistered numbers are kept above.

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

## Result
(to be filled)

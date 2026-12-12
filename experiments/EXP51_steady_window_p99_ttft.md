# EXP51: a steady-window p99 first-token limit (the MLPerf form) for the replay goodput

Preregistered 2026-12-12 01:27 PT (Claude Opus 5.5, research session), before any EXP51 run.

## Question
EXP49 added "whole-run p90 TTFT ≤ 2 s" to the goodput rule. The fresh review (results/EXP50/review_fable_2026-12-12.md)
noted that MLCommons states its LLM latency limits at the 99th percentile, and that a whole-run percentile mixes in the
start-up burst (all requests of a closed loop arrive at t = 0). Does a p99 TTFT limit taken over the steady window change any
cell or any applied number, in particular the queue-limited Llama HBM4 coding value (1.25, range 0.97–1.32)?

## Method
- `tools/exp13_window.py`: also report p50 / p90 / p99 TTFT (first token − arrival) of requests that **arrive inside the
  steady window**; keys `win_p90_ttft_ms`, `win_p99_ttft_ms` (additive; old results unchanged).
- `tools/exp13_replay.py`: `GOODPUT_TTFT_PCT=win_p99` selects that key (no other change).
- Rule tested: median TPOT ≤ 1000/u **and** steady-window p99 TTFT ≤ 2 s; u = 35 tok/s.
- Cells, rerun in fresh work folders (cached runs lack per-request records): (a) Llama-3.1-70B (EXP46 / EXP49 amendment A):
  B300 AISim TP2 × 4, the three seeds (HBM4 on its extended table), the Llama B300 table (extended); (b) Qwen3-235B at 35 tok/s
  (EXP45 arm C / EXP47): B300 AISim, the three seeds, EXP47's variant-B table. Both 24k Bailian windows, trace and mean-length.
- Comparison: each cell's concurrency under the new rule against EXP49's rule (p90 whole run); applied numbers recomputed with
  `tools/exp49_apply.py`-style arithmetic (Llama) and EXP47's (Qwen3), asymmetric rule as before.
- Budget ≤ 2 CPU-h on the Mac, one AISim process, not under nice; AISim per-run `prediction.json` deleted after each run
  (disk). Runner `tools/exp51_p99.py` → `results/EXP51/`.

## Decision rule
- If every TPOT-bound cell keeps its concurrency within the bisection tolerance (3 %) and no applied number moves by more than
  5 %, the EXP49 rule stands and the new one is recorded as a check.
- Otherwise the steady-window p99 rule replaces it (closer to MLPerf), and the changed numbers go to the deck.

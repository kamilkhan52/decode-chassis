# EXP50: does the real-traffic adjustment hold at other per-user speeds? (Qwen3-235B, HBM designs and B300)

Preregistered 2026-12-12 00:26 PT (Claude Opus 5.5, research session), before any EXP50 run.

## Question
Slide 70 / `results/PHASE7/speed_context.json` show the HBM4-per-chip chassis's lead over the HGX B300 growing with per-user
speed on Qwen3-235B coding traffic (1.32× at 20 tok/s, 1.52× at 35, 1.77× at 50, 1.55× at 75 per four-year $), but the traffic
adjustment (chassis loss to real traffic ÷ B300 loss) was measured at 35 tok/s only and held. At other speeds both systems run
other batches and the B300's loss to traffic changes. Does the measured adjustment at 20, 50 and 75 tok/s keep the claim?

## Method
- Same as EXP45 arm C + EXP47 + EXP49: the EXP44 seeds (HBM4, HBM3E per chip, GDDR7 via chiplets), Qwen3-235B FP8, the
  24k-request Bailian chat and coding windows, slowest-group replay, goodput = largest concurrency with median TPOT ≤ 1/u
  **and** p90 TTFT ≤ 2 s (EXP49 rule), replay tables with batch rows up to the KV capacity at 1k context (EXP49 amendment A).
- Per u ∈ {20, 50, 75}: chassis table built at u (layout re-picked by the evaluator at that speed); B300 in AISim (8 GPUs,
  attention data parallel 8, expert parallel 8, as EXP45 arm C); B300 timed like the chassis (EXP47 variant B table, its
  35 tok/s scale kept, operating point at u). Applied number = steady ratio at the window's lengths and u
  (`results/PHASE7/speed_context.json`) × chassis factor ÷ B300 factor, with EXP47's asymmetric rule (the table factor is
  used only when it lowers the number). Qualification: window share ≥ 0.5 for every cell used.
- New option in `tools/exp13_replay.py`: `GOODPUT_TPOT_MS` (default 1000/35 = unchanged). Runner `tools/exp50_speed_replay.py`,
  output `results/EXP50/`, work folders per speed. Budget ≤ 3 CPU-h on the Mac, one AISim process, not under nice; no GPU.

## Decision rule (HBM4, coding window, the slide-70 claim)
- **Claim kept** ("the lead grows with per-user speed"): measured value at 50 tok/s ≥ the measured 35 tok/s value (1.52)
  and both qualify.
- **Claim cut** to "roughly flat with speed": 50 tok/s value within 0.9–1.0× of 1.52.
- **Claim reversed**: below 0.9 × 1.52 = 1.37. Chat window, HBM3E and chiplets reported alongside; the slide shows the
  measured values in place of the held ones whatever the outcome.

## Prior
At higher per-user speed both systems run smaller batches, so both lose less to traffic variation; the adjustment should
stay within ±10 % and the claim be kept or cut to flat.

## Amendment A (registered 2026-12-12 00:47 PT, after the 20 tok/s B300-table cells, before any rerun)
At 20 tok/s the B300 table (EXP47's builder, batch rows to 1.3× the max batch at 8k + 1k) stopped both its trace and its
mean-length control at 2,309 sequences with TPOT 30–45 ms under the 50 ms target: the grouped table fails past its last
batch row, which the runner counts as a failure, so the cell is grid-bound, not latency-bound (the EXP49 amendment-A artefact
on the B300 side). Change: the B300 table's batch rows are extended to its KV capacity at 1k context, as the chassis tables
already are; rows inside the old grid are unchanged (checked). Every B300-table cell at each speed whose selected
concurrency reached the old grid top (2,310 sequences per replica) is rerun in a new work folder (`work_b300_table_ext`), and so
is every cell of that speed whose bracket met a grid crash (at 20 tok/s all four: the coding trace stopped at 1,962 after a
crash at 2,771, window share 0.40); cells that stopped below the top without a crash are kept (50 tok/s: all four). The chassis cells are not affected (their tables were extended from the start).

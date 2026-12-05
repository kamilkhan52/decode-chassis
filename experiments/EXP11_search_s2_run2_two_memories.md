# EXP11: OpenEvolve search with two memory types per chip (S2 run 2) on evaluator v3

Preregistered 2026-12-05 03:40 PT (Claude Opus 5.5, session 8), before any run. Plan: search track S1 (system-level widening)
and S2. Not yet launched: it starts after EXP10 has finished and been analysed, because both runs share the Mac's worker cap
and its seeds come from EXP10.

## Question
When each chip may carry a second, different commodity memory for the KV cache (or, for DeepSeek-V3.2, only its sparsely read
latent rows), does an OpenEvolve search find a design that beats the best single-memory design of EXP10, and does that
survive held-out re-scoring?

## Method (fixed now)
* Evaluator v3 = v2 plus `second_memory` / `placement` and the optional two-microbatch overlap
  (docs/S1_evaluator_design.md, "Evaluator v3"; tests/test_two_memory.py). Single-memory designs score exactly as in v2,
  so EXP10's designs are directly comparable.
* OpenEvolve v0.4.1 (pinned, unedited), proposer claude-opus-5-5 via `claude -p` with all tools disabled, at most 4 calls at
  once, Codex not allowed. Prompt = EXP10's plus the paragraph on the second memory (search/run_search.py at this commit).
* **Four islands**, seeded by rule:
  1. EXP10's best program (whatever family it is);
  2. EXP10's best program of a *different* memory family from island 1 (if none scored > 0, the v2 GDDR7 seed);
  3. `search/seeds/two_memory/gddr7_lpddr5x.py` (0.251);
  4. `search/seeds/two_memory/custom_gddr7.py` (0.289).
  MAP-Elites features and bins as EXP10; migration every 25 generations (or EXP10's analysis's recommendation if it changes
  this before launch, recorded here as an amendment).
* **Budget:** 360 iterations or 2 hours of wall time, whichever first (`OE_HOURS=2`), two evaluation workers. Smaller than
  EXP10 because the prior is low (below).
* Analysis: `tools/exp10_analyze.py` (or its successor) on the run; the best two-memory design overall, the best per
  placement ("kv", "latent") and the best single-memory design of the run are re-scored with `heldout()`.

## What would count
* **A second memory pays:** the best design *with* a second memory scores ≥ 1.05 × EXP10's best score, and its held-out
  workload retention (its held-out geometric mean ÷ EXP10 best's, divided by the same ratio on the search set) is ≥ 0.9. It
  then goes to S3 like any candidate.
* **A second memory does not pay:** the best two-memory design scores below EXP10's best, or above it only through the
  V3.2 128k workload while the held-out workloads fall below 0.9 retention. Then the result is stated as a finding about the
  2026 parts (GDDR7 is cheapest per GB and per GB/s; a second memory only adds capacity per mm of die edge) and the search
  language keeps the option without further runs.
* In between (better by < 5 %): reported as "no material gain".
* Also reported: which placement the two-memory designs choose, whether any layout picks the overlap schedule, lost
  proposals, usage limits, designs at envelope bounds.

## Prior
A second memory does not pay: the best two-memory design ends 0.8–0.95 × EXP10's best, mostly as the EXP10 winner plus a small
LPDDR5X or GDDR7 pool used for V3.2's latent rows. No layout picks the overlap schedule at the reference overheads.

## Withdrawn (2026-12-05 04:30 PT, session 9), not run
Its seeds were to come from EXP10 by rule, and EXP10's winners became inadmissible under evaluator v4 (per-die column-path
limit; docs/S1_evaluator_design.md). The question (does a second memory for the KV cache pay?) remains; it will be asked
again in a new, separately preregistered search on v4 once the package floorplan and reach check is in the evaluator.

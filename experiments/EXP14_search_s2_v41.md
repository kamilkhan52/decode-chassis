# EXP14: OpenEvolve search on evaluator v4.1 (S2 run 3; replaces the withdrawn EXP11)

Preregistered 2026-12-05 04:55 PT (Claude Opus 5.5, session 9), before launch. Evaluator at the commit of this note
(v4.1: per-die column-path limit and package floorplan / link reach; docs/S1_evaluator_design.md).

## Question
With the two gaps closed that carried EXP10's winner, (1) can the search find a design that reaches parity with the HGX
B300 per four-year dollar (score ≥ 1.0) and survives held-out re-scoring, and (2) does a second memory type per chip (EXP11's
question) beat the best single-memory design?

## Method (fixed now)
* Evaluator v4.1 (unchanged during the run; any edit goes to a worktree, as the standing rule says). Design language as
  EXP10 plus `second_memory` / `placement` (v3) and the column-path and reach rules (v4, v4.1).
* OpenEvolve v0.4.1 (pinned, unedited), proposer claude-opus-5-5 via `claude -p`, all tools disabled, at most 4 calls at
  once, Codex not allowed. Prompt = search/run_search.py at this commit (which states the column-path rule).
* **Four islands**, seeded (scores under v4.1):
  1. `search/seeds/custom_dram_d2d.py`: custom DRAM die, GDDR7-class datapath, 20 chips × 32 dies (0.644, the S3 v4.1 grid's
     best design buildable under unfavourable inputs at typical edge density);
  2. `search/seeds/exp14/gddr7_exp10_best.py`: EXP10's best GDDR7 design (0.559);
  3. `search/seeds/two_memory/gddr7_lpddr5x.py` (0.251);
  4. `search/seeds/two_memory/custom_gddr7.py` (0.175, custom die updated to v4).
  LPDDR5X alone (0.129) and the interposer custom die (0.059; only one ring of dies fits within UCIe-A's 2 mm reach) are
  left out: both lost every earlier run, and four islands keep the budget per island equal to EXP10's.
  MAP-Elites features as EXP10; migration every 25 generations.
* **Budget:** 600 iterations or 3 hours, whichever first (`OE_HOURS=3`); two evaluation workers.
* Analysis: `tools/exp10_analyze.py results/EXP14 <four seeds>`; the best design overall, the best per family and the
  best two-memory design are re-scored with `heldout()`, and S3 (fresh-agent feasibility review, sensitivity, NRE) runs on
  any design with score ≥ 0.9.

## What would count
* **Search adds value:** best ≥ 1.10 × the best seed (≥ 0.708) with held-out retention ≥ 0.9.
* **Parity candidate (to S3, not yet a finding):** score ≥ 1.0 and held-out ≥ 0.9.
* **A second memory pays:** best two-memory design ≥ 1.05 × the best single-memory design of the run, with held-out
  retention ≥ 0.9 relative to it.
* **Diversity:** at least two memory families among the top ten distinct designs.
* Report exploits (designs at an envelope bound that score by a modelling gap), lost proposals and usage limits.

## Prior
Best 0.68–0.75 from the custom-die family (the S3 grid found 0.68 as searched with a coarse grid; the search can tune finer),
GDDR7 to about 0.6; no parity; a second memory does not pay (chip-level cost per GB/s, Plan 2.5). If the search finds
something far above 0.75, suspect another evaluator gap first.

## Follow-up feasibility audit (registered after the search, before the new re-scoring)
The as-run leader crossed 0.9, which triggers the S3 checks in the method. Preserve the as-run scores and original seeds at
`e08e069`. Re-score every distinct positive-score program from the last saved population on the candidate v4.2 evaluator
and re-rank using the new score. Keep geometry failures, and report the best surviving single- and two-memory candidates
on both search and held-out workloads. Check the final winner with each review correction enabled in isolation, under
typical standard-package link density, and with the existing S3 package cost and non-recurring engineering sensitivities.
Use only evaluated points from the existing search and already-running fixed sensitivity grid.

## Result
(analysis in progress)

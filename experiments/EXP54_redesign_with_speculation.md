# EXP54: do chassis designs re-optimised for speculative decoding reach the B300 on Qwen3?

Preregistered 2026-12-12 02:41 PT (Claude Opus 5.5, research session), before any EXP54 computation. Follows EXP53's Fable
review, major M2 (`results/EXP53/review_fable_2026-12-12.md`): the designs replayed so far were sized without speculative
decoding, which biases the with-speculation result against the chassis by an unknown amount.

## Question
With speculative decoding on both sides (EAGLE-style draft head, up to 3 drafts; Qwen-family acceptance α 0.6, band 0.5–0.7,
from `tools/exp53_alpha_check.py`), is there a design in the evaluator's design space whose Qwen3-235B ratio reaches the HGX
B300 (per four-year $, margin 0.5, 35 tok/s per user) on both Bailian windows?

## Part A (this session): re-score the known population
- Population: every v5.7-feasible design in `results/PHASE7/pareto_v57.jsonl` with a no-speculation Qwen3 ratio ≥ 0.5 at 8k/1k
  (1,954 designs: HBM4 1,112, HBM3E 631, GDDR7 via chiplets 211). A plain re-score of a known grid, not a search.
- Score: evaluator v5.7 steady ratio (serving term off) for Qwen3-235B FP8 at each window's mean lengths (chat 2,151 / 416,
  coding 5,836 / 796), drafts allowed on both sides (`gpu_baseline.MTP_MODELS` + `qwen3_235b`), α 0.6 on both sides, B300
  reference from EXP53 (`results/EXP53/qwen3_cache_a0.6.json`: R1-fitted model with drafts × R1's measured ÷ model factor).
  Held-out check for the top designs: α 0.5 and 0.7.
- Real-traffic proxy (no replay in part A): steady × the family seed's measured traffic adjustment (EXP47 applied ÷ steady:
  HBM4 1.076 chat / 1.051 coding; HBM3E and chiplets from the same file). Labelled [model × sim proxy].
- Runner `tools/exp54_rescore.py` → `results/EXP54/rescore.jsonl` (rerun skips scored designs), 4 workers, ≤ 2 CPU-h.

## Decision rule (part A)
- A design **qualifies for replay (part B)** if its proxy ratio is ≥ 1.0 on both windows at α 0.6 and ≥ 0.9 on both at α 0.7.
- If none qualifies, record "no known design reaches the B300 on Qwen3 with speculation" and name the best per family and what
  limits it (capacity, compute, collectives); part B then becomes an OpenEvolve run with drafts in the evaluator, preregistered
  separately, only if the limiting resource lies inside the envelope's unexplored range.
- If some qualify, part B replays the best per family in AISim (extended tables, EXP51 rule) with the speculative gain
  applied on both sides, and the deck reports the replayed number, not the proxy.

**Deviation (02:47 PT, before seeing any widened result):** part A's population filter (no-speculation Qwen3 ratio ≥ 0.5) could
exclude compute-rich designs that gain most from speculation (the grid spans 150–560 FLOP/byte and 4–32 chips). The re-score is
widened to every design with a no-speculation ratio ≥ 0.3 (10,529 designs; `EXP54_MIN=0.3`), same decision rule. This widening
can only help the chassis.

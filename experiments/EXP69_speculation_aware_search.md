# EXP69: design search with speculative decoding in the objective (evaluator v5.8), OpenEvolve

Preregistered 2026-12-13 01:21 PT (Claude Fable 5.2, research session), before the grid analysis below and before any proposer
call. Seen when this was written: the five EXP44 seeds and the older custom-memory seeds scored under the new objective (HBM3E
0.909 → 0.915, HBM4 0.984 → 0.749, GDDR7 via chiplets 0.72 → 0.74, custom memory 0.45), and the top four HBM3E rows of the first
2,933 grid rows. Nothing else.

## Why

Every earlier search (EXP05–EXP44) scored designs without speculative decoding for Qwen3 and Llama. The final report's numbers have
drafts on both sides (EXP53), and EXP68 found that the final HBM designs then lack compute per byte, a chip count that forms expert
groups of 2, 4 or 8 (or a switch), and, for HBM4, capacity. EXP54 part A re-scored the old grid on Qwen3 alone. No search has had
drafts in its objective.

## Objective: evaluator v5.8 (opt-in; default scoring stays v5.7, `tests/test_v58_spec_objective.py`)

`search/evaluator.py` with `DC_OBJECTIVE=spec69` (`enable_spec()`): the v5.7 score (geometric mean over DeepSeek-R1, Qwen3-235B,
Llama-3.1-70B at 8k in / 1k out and DeepSeek-V3.2 at 128k, chassis ÷ HGX B300 tokens per four-year dollar, 35 tok/s per user,
reference setting, busiest-group term, every v5.7 rule) with one change: **Qwen3 and Llama may use draft depths 0–3 on both sides**
(EAGLE-style head on the multi-token-prediction path), acceptance per position α = 0.6 for Qwen3 and 0.708 for Llama (EXP53's
central values), the best depth per layout. DeepSeek keeps its fitted multi-token prediction (α 0.708). The B300 references with
drafts are precomputed by `tools/exp69_refs.py` → `results/EXP69/gpu_ref_spec.json` with EXP53's GPU-favourable rules (Qwen3: model
with drafts × R1's measured ÷ model factor 1.546; Llama: best of three fits with drafts × the same factor); a missing reference
scores 0, never a recomputation inside a worker.

**The ranking does not depend on the B300 references.** The score is a product of per-workload ratios, so any change to a
reference (Qwen factor 1.33 instead of 1.546, the Llama calibration) multiplies every design's score by the same constant
(`test_ranking_does_not_depend_on_the_gpu_reference`). The search therefore uses the GPU-favourable bound; the report restates the
winners at the other references afterwards. The memory-efficiency assumption stays 0.62 for the chassis (0.76 as a reporting
sensitivity only, EXP68).

## Stage 0 (this session, plain grids, not a search): `tools/exp69_grid.py`

- `known`: every v5.7-feasible design of `results/PHASE7/pareto_v57.jsonl` with a v5.7 score ≥ 0.3 (17,342 designs).
- `ext`: HBM designs the EXP43 grid left out: full-mesh groups and 2-D mesh, every chip count 2–16, 5 and 7 stacks, 64 lanes.

Predictions (fixed now):
- **P1, matched memory.** With drafts a step emits 1.6–2.6 tokens per sequence, so at 35 tok/s per user it may last 46–73 ms instead
  of 28.6 ms; every resident byte (weights and KV) is still read once per step. The memory that is neither short of capacity nor of
  bandwidth holds about (read time × attained bandwidth) bytes, so the best capacity per unit of bandwidth should rise by about the
  same factor as the step. Predicted: the HBM order reverses (HBM3E above HBM4; already seen on the seeds); the best HBM4 design
  uses 36 GB stacks (17.6 GB per TB/s, not 11.7); the best HBM3E design stays at 23–35 GB per TB/s; the best GDDR7-via-chiplets
  design moves to 4 or 6 GB devices (36–54 GB per TB/s). Refuted if the best HBM4 design keeps 24 GB stacks and the HBM order does
  not reverse on the full grid.
- **P2, EXP68's levers per dollar.** EXP68 measured tokens per TB/s, not per dollar. Predicted: 8 chips on a switch does not beat
  the best torus design by 5 % (the switch costs more than it returns); a full mesh of 8 chips may (uncertain, 50 %); the best HBM4
  compute per byte rises from 150 to 200–300.
- **P3.** The best grid design stays below 1.0 at these references (0.92–0.97).

## Stage 1: OpenEvolve on the v5.7 design language with the v5.8 objective

No new hardware rule: the language, envelope and every coupled rule are v5.7's, so nothing unreviewed can be exploited. What is
new for the search is the objective and the regions no grid covered: the custom memory die's own parameters (capacity, density,
bandwidth per die, link) under an objective that now rewards capacity per unit of bandwidth, two-memory chips, and mixed fabrics.

- OpenEvolve v0.4.1 at `73448d7`, pinned and unedited (`.venv-oe`), `search/run_search.py` with a run-specific prompt paragraph
  (`search/prompts/exp69_extra.txt`: the objective, what EXP68 and stage 0 found). Proposer: Claude Opus 5.5 through `claude -p`,
  all tools disabled, at most 4 calls at once. No Codex, no Fable routing.
- Islands, one per seed (`search/seeds/exp69/`, fixed after stage 0 and recorded in an amendment before launch): the stage-0 best
  HBM3E, HBM4 and GDDR7-via-chiplets designs; the best `ext` design if it beats its family's `known` best; the best legal
  custom-memory design (`g5/b_custom_1x2_40x16`); a custom-memory seed with a dense DDR5-class die (51.2 GB/s per die, more GB per
  TB/s), the matched-memory idea inside the custom family.
- MAP-Elites niches: memory family (8) × capacity per unit bandwidth (4, 3–300 GB per TB/s, log) × compute per byte (4, 50–800,
  log): EXP68's two levers, and a family dimension so that no family is evicted as HBM3E was in EXP44. Migration every 25.
- **Budget:** one run, at most 200 iterations or 1.5 wall hours, deadline no later than 04:30 PT, 2 evaluator workers. Stops on the
  first Claude usage limit, the deadline, a `STOP` file, or the budget. No top-up under this ID. Fewer than 60 completed proposer
  responses: descriptive only. Under 3 CPU-hours [estimate], zero GPU.

Tests:
1. **Search value:** a family's best ≥ 1.03× its stage-0 grid best (custom memory: ≥ 1.03× its seed), with held-out retention ≥ 0.9
   (`tools/exp69_heldout.py`: α 0.5 / 0.7 / 0.8 for Qwen3 and 0.6 / 0.8 for Llama on both sides, the two Bailian window lengths,
   50 tok/s per user, the v5.7 held-out workloads and price vectors).
2. **Parity:** any design ≥ 1.0 goes to held-out re-scoring, an AISim replay by EXP54 part B's method (traffic factor × steady with
   drafts), a fresh-agent adversarial review and a novelty check before any claim (S3).
3. **Matched memory in the custom family:** the custom-memory best has more capacity per unit of bandwidth than its seed (18.8 GB per
   TB/s) and beats it by ≥ 5 %; otherwise the idea does not carry over to the custom die (its cost or its package limits it).
4. **Exploit screen:** every top-10 design is checked against the review lists (EXP29–33 R1–R7, EXP43 findings 1–8); a design that
   sits at an unvalidated bound is reported, not ranked.

Prior [estimate]: stage 1 finds ≤ +3 % in the HBM and GDDR7 families (the grids are dense), +5–15 % in custom memory (its seeds
were tuned for the old objective) but custom memory stays below 0.6 and HBM3E leads; no parity.

## Stage 2 (design only; not run under this note without an amendment)

If the stage-1 leaders are limited by KV capacity on at least two of the four workloads, the next language change is **HBM for the
weights plus a second, capacity-matched memory for the KV cache on the same chip** (today `second_memory` is refused with in-package
memory). Rules it needs before any search: the joint perimeter rule must count the second memory's interfaces, die growth and board
area as for commodity chips, the KV read rate limited by the second memory's own bandwidth, one test per rule, and a fresh-agent
review of the rule set before launch.

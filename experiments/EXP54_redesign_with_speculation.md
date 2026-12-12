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

## Result, part A (2026-12-12 02:52 PT)
10,529 designs re-scored (10,516 in the three families with a traffic adjustment; 0 errors) [model × sim proxy,
`results/EXP54/rescore_a0.6.jsonl`, `results/EXP54/partA_summary.json`, `tools/exp54_analyze.py`]. Against the EXP53 reference
(model with drafts × R1's factor) **no design qualifies** (none ≥ 1.0 on both windows at α 0.6). Best per family (proxy chat /
coding): HBM4 0.905 / 0.937 (9 chips × 6 stacks, 175 FLOP/byte, torus; the seed was 0.83 / 0.92), HBM3E 0.77 / 0.97 (the seed),
GDDR7 via chiplets 0.60 / 0.74. More compute per byte does not help: the best HBM4 by compute per byte peaks at 175–200 and
falls to 0.57–0.63 at 560. Top-30 held-out α: at 0.5 the best HBM4 reaches 1.10 / 1.04, at 0.7 0.79 / 0.86; the 6-chip HBM4
designs rise with α (1.00 / 0.93 at 0.7). What limits the best design: memory capacity on chat (KV-limited at width 3) and
compute (one draft only) on coding. **Ruling:** no known design reaches the B300 on Qwen3 with speculation against this
reference; part B (a search) is not triggered by this result. EXP55 (preregistered 02:45) changes the reference itself; part A
under EXP55's reference is in that note.

## Part B start (2026-12-12 03:19 PT, before any part B computation)
Triggered by EXP57 (vault Decisions 12 Dec 03:13): against the primary Qwen3 reference (same-layout Qwen factor 1.33) four
designs qualify, all HBM4 (≥ 1.0 on both windows at α 0.6; ≥ 0.9 at α 0.7 holds for every top-30 design). As preregistered
above, part B replays the best qualifier in AISim, not a search. Method (EXP53's construction): AISim has no speculative
decoding, so the replay measures the design's own traffic factor (trace ÷ synthetic goodput, EXP51 rule: steady-window p99
TTFT ≤ 2 s, 24k Bailian windows) from a table built exactly as the HBM4 seed's (EXP45 arm C, `F.serving_slowest`, slowest
mode), and the applied ratio = proxy × (design's factor ÷ seed's factor) (the proxy used the seed's adjustment). Designs: the
best qualifier (HBM4, 9 chips × 6 stacks, 175 FLOP/byte, 64-lane torus) and, as a second shape, the best 6-chip qualifier
(6 × 6 stacks, 200 FLOP/byte, 8 lanes). Rule: the deck reports the replayed number; a design "matches the B300 on Qwen3" only
if ≥ 1.0 on both windows at the primary reference, and it is called a win only if also ≥ 1.0 at the R1-factor bound (frozen
rule 2). If the selected synthetic concurrency sits at the table's last batch row, the table is flagged (EXP49 edge effect).
Runner `tools/exp54_partB.py` → `results/EXP54/partB.json`. Budget < 1 CPU-h, 0 GPU.

## Result, part B (2026-12-12 03:28 PT)
[sim, AISim × model; `results/EXP54/partB.json`, `tools/exp54_partB.py`; tables built as the seed's, EXP51 cells.] Both
replays qualify (every cell ≥ 0.5 of its time in the steady window). Traffic factor (trace ÷ synthetic goodput) and applied
ratio with speculation on both sides, tokens per four-year $ ÷ HGX B300, margin 0.5, chat / coding:

| Design | Price, power | Own traffic factor (seed 0.900 / 0.889) | Primary (Qwen factor 1.33) | R1-factor bound |
|---|---|---|---|---|
| HBM4, 9 chips × 6 stacks, 175 FLOP/byte, 64-lane torus (1.30 TB, 111 TB/s) | $180k, 9.2 kW | 0.869 / 0.873 | **1.02 / 1.07** | 0.88 / 0.92 |
| HBM4, 6 chips × 6 stacks, 200 FLOP/byte, 8 lanes (0.86 TB, 74 TB/s) | $132k, 6.7 kW | 0.933 / 0.923 | **1.08 / 1.08** | 0.93 / 0.92 |

- **Reading: two known HBM4 designs match the B300 on Qwen3-235B against the primary reference (1.02–1.08×), none against the
  R1-factor bound (0.88–0.93×) → "matches, not a win"** (frozen rule 2). The 9-chip design loses a little to traffic relative
  to the seed (factor ratio 0.97 / 0.98); the 6-chip design a little less (1.04).
- Table edge: the 9-chip chat synthetic cell runs at concurrency 1,196 against a last batch row of 1,223, but it stopped on the
  time-per-token limit (28.52 ms vs 28.57 ms) and KV use is about a third of capacity, so the edge did not bind.
- Context: the 6-chip design is small (about 6,300 tokens/s steady, one twelfth of a B300 with speculation) and scores only
  0.62 on the evaluator's search workloads (DeepSeek-R1, Llama, Qwen3 blend) against 0.94 for the 9-chip design: a Qwen3-only
  box. Per rack unit both lose to the B300, as every design does (slide 72's rack-space note).

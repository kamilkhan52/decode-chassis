# EXP33 — evaluator v5.3: the EXP30 review's corrections R1–R7 as tested rules (Plan G4)

Preregistered 2026-12-06 14:50 PT, Claude research worker, before any v5.3 score was computed. Source of the rules:
the fresh-agent review `results/EXP30/independent_review.md` (same day), which computed their effect with scratch
patches that were not kept.

## Question

With the review's corrections implemented in the repository's evaluator and tested, (1) do commodity-memory scores stay
exactly as in v5.1, (2) does our implementation reproduce the review's corrected scores, and (3) what are the best
custom-memory designs per logic split, which become the G5 custom seeds?

## Rules (custom DRAM on the standard organic package only)

- **R1 Ports on one chiplet.** Each outline face is split into its chiplet segments (1×2: faces along W have 2
  segments, the others 1; 2×2: 2 on every face; 1×4: 4, 4, 1, 1). Each segment has its own usable strip, 0.85 × its
  length, centred on the segment; a face's ports are divided as evenly as possible among its segments (extra ports to
  the later segments) and spaced evenly within each strip. The face's SerDes and second-memory reserve sits at the
  outer (corner) end of the face's last segment strip; ring-0 slots in front of it are removed. The square (1×1) case
  is unchanged. Test: no port window crosses a seam.
- **R2 Package size at the 2026 public frontier.** Standard package ≤ 8,100 mm² (Ibiden 90 × 90 mm) and longest side
  ≤ 105 mm (Granite Rapids-AP, 104.5 mm). 10,000 mm² stays only as a named stretch, not scored.
- **R4 Die-to-die traffic and energy.** Crossing traffic 2/10/50% of memory bandwidth (low/mid/high), energy per crossing
  bit `LINK_PJ_RAW[16][s] × (1/0.9375 + 0.15)` (0.63/0.73/1.22 pJ), replacing the flat 2 × 0.5 pJ.
- **R5 Chiplet attach yield and test.** The k logic chiplets join the attach-yield exponent; $10 of known-good-die test
  per chiplet [estimate]. Split design cost (EXP27: +$14.7M for 1×2, +$17.5M for 2×2 and 1×4) is added in the
  design-cost sensitivity (`nre_adjusted`), not in the search score.
- **R6 Lane-length margin.** Reach for the worst lane is 21.42 mm of centreline (21.92 − 0.5) for every custom design,
  split or not.
- **R7 Diagnostics.** The floorplan reports spare ring slots and the smallest ring-0-to-reserve clearance;
  `_why_infeasible` applies the paid area growth before naming a cause. A winner with no spare slot and < 0.5 mm
  clearance is reported as marginal.
- **R3** is a reporting rule: every lead design is also scored with the substrate premium × 0.5 and × 2.

## Method

Implement in `search/device.py` and `search/evaluator.py`; tests `test_v53_*`. Re-run the EXP29 archive (commodity rows
must keep their v5.1 scores to four decimals; custom rows are reported) and the EXP30 grid (2,640 points) under v5.3,
niced, ≤ 3 workers. Then the review's comparison rows: our v5.3 best should be within ±0.01 of the review's 0.613
(R1+R2+R4+R5+R6), and with R2 lifted (stretch) within ±0.01 of 0.632. Run the G4 hook (`serving_slowest` plus the
EXP31 layout re-pick) on the v5.3 custom best as the hook's first out-of-sample use.

## Predictions and ruling

- Commodity scores unchanged; the one-die custom design loses a little to R6; the best custom design is a 1×2 split near
  0.61, held out about 0.56; R1 makes several 2×2 points infeasible.
- Ruling: the v5.3 best per split becomes the G5 custom-memory seed. The family is "not separated" from GDDR7 unless it
  reaches ≥ 1.10 × GDDR7 (0.615) both in steady state and after the best-layout serving factor relative to GDDR7's.

## Budget

Local, ≤ 3 niced workers, under 1 CPU-hour plus about 10 minutes of AISim. Zero GPU. Outputs `results/EXP33/`.

## Result (written 2026-12-06 17:21 PT from the outputs of the 14:43 and 15:01 runs; that session ended at its limit
before writing it up)

Runs: `tools/exp33_rescore.py` (94 s) → `results/EXP33/analysis.json`; `tools/exp33_hook.py` (AISim, about 15 min) →
`results/EXP33/hook.json`, `hook.log`. Rules and tests in commit `5e79e24`.

- **(1) Commodity regression: passed.** All 16 commodity designs of the EXP29 archive keep their v5.1 scores to four
  decimals (GDDR7 leader 0.5591) [model].
- **(2) Review reproduction: passed.** With R1+R2+R4+R5+R6 our best is 0.6115 against the review's 0.613; with R2
  lifted (10,000 mm² stretch) 0.6319 against 0.632. Both within ±0.01 [model, `results/EXP33/analysis.json`].
- **(3) Best custom design per split, steady state** (2,640 grid points; 580 feasible against 947 under v5.1; 2×2
  falls from 276 to 132 feasible points, 1×4 from 214 to 104):

  | Split | Dies × chips | FLOP/byte | Score ÷ HGX B300 per 4-yr $ | Held out | Mid design cost, 5,000 boxes | Package | Unfavourable inputs |
  |---|---|---|---|---|---|---|---|
  | 1×2 | 40 × 16 | 300 | **0.6115** (1.094× GDDR7) | 0.562 | 0.504 | 100.4 × 79.2 mm, 4 spare slots, 0.47 mm clearance | fails |
  | 2×2 | 40 × 16 | 300 | 0.6081 | 0.559 | 0.501 | 89.8 × 89.8 mm, 0 spare | fails |
  | one die | 32 × 20 | 300 | 0.5631 | 0.506 | 0.470 | 81.9 mm square | passes |
  | 1×4 | 32 × 16 | 350 | 0.5182 | 0.464 | 0.415 | 103.2 × 63.9 mm | fails |

  Substrate premium band for the 1×2 lead: 0.570 (× 2) to 0.635 (× 0.5). Stretch package (10,000 mm², not scored):
  2×2 48 × 16 at 0.632 [model].
- **G4 hook, first use outside EXP31** (AISim, DeepSeek-R1 Mooncake chat and tools traces, busiest attention group
  charged; factor = chassis trace goodput ÷ its evaluator-layout synthetic goodput ÷ B300's trace factor):

  | Design | Evaluator layout factor | Best layout | Best factor | Corrected score | ÷ GDDR7 |
  |---|---|---|---|---|---|
  | Custom 1×2 (and 2×2) 40 × 16 | 0.741 (16 chips, 8 groups) | 16 chips, 4 groups | 0.777 | 0.475 | **0.82** |
  | Custom one die 32 × 20 | 0.669 (20 chips, 10 groups) | 20 chips, 5 groups | 0.820 | 0.462 | 0.79 |
  | GDDR7 leader | 0.645 (32 chips, 8 groups) | 4 replicas of 8 chips, tensor-parallel attention | 1.041 | **0.582** | 1.00 |

  The 1×2 and 2×2 designs share the same chip-level step table, so their serving factors are identical [sim, AISim].

**Ruling (preregistered): the custom family is not separated from GDDR7.** It misses 1.10× GDDR7 in steady state
(0.6115 against 0.615) and falls to 0.82× GDDR7 after the best-layout serving factor. The v5.3 best per split become
the G5 custom seeds: 1×2 40 × 16 and one-die 32 × 20 (2×2 and 1×4 are kept in the design language, not seeded).

Predictions: commodity unchanged (right); best custom a 1×2 split near 0.61 (right, 0.6115); held out about 0.56
(right, 0.562); R1 makes several 2×2 points infeasible (right, 276 → 132). Not predicted: on real traffic the 40-die
custom designs recover less (best factor 0.78) than EXP31's 48-die 2×2 design (0.89). Their four-group layout runs at
0.84 of the best steady rate (EXP31: 0.87) with 56 sequences per group (EXP31: 60), and its trace part is also lower
(0.93 against 1.02); the smaller cache (1.44 against 1.73 TB) is the likely cause, not isolated.

Reading: with both reviews' corrections and real traffic, custom DRAM on an organic package is about 0.8× the GDDR7
leader per four-year dollar. The gap is now set by serving behaviour (tensor-parallel attention on eight GDDR7 chips
avoids group imbalance entirely), not by the package. Zero GPU; about 0.3 CPU-hours.

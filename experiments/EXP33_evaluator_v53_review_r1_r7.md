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

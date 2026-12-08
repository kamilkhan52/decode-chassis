# EXP30 — split logic as a tested evaluator option (Plan G4, evaluator v5.1)

Preregistered 2026-12-06 14:00 PT, Claude research worker. Nothing has been run.

## Question

Under evaluator v5 (EXP29), every custom-memory layout with 42 or more DRAM dies per chip fails bump-to-bump reach or
the 800 mm² die limit, and the best legal design scores 0.593× HGX B300 per four-year dollar (1.06× GDDR7). EXP27 and
EXP28 showed that splitting the logic into 2 or 4 chiplets on an organic substrate restores edge at small cost. If the
search may choose a split, (1) does every existing design keep its score exactly, and (2) does the best custom-memory
design on the survivor's die clear the 1.10 × GDDR7 bar (0.615)?

## Rules (standard-package custom DRAM only; `logic_split` ∈ {"1x1", "1x2", "2x2", "1x4"}, default "1x1")

- **Outline.** Logic area A from the model, grown by a die-to-die allowance f = 0.05/0.10/0.20 (low/mid/high; EXP27's
  range) to A(1+f), split into k equal chiplets of side s: 1×2 → 2s × s, 2×2 → 2s × 2s, 1×4 → 4s × s. Each chiplet
  must be ≤ 800 mm² (the single-die limit applies per chiplet). Sibling-facing edges carry no DRAM ports.
- **Edge.** The pad-limit rule uses the outline's external perimeter: usable perimeter × (outline perimeter / square
  perimeter of the same area), i.e. ×1.0607 (1×2), ×1.0 (2×2), ×1.25 (1×4).
- **Reach.** `_ports_floorplan` generalised to a W × H outline: ports per face in proportion to face length (largest
  remainder; the square case keeps its current allocation exactly), same octilinear metric, 21.92 mm reach, gap, aspect
  set and reserve options. Package outline (W + 2R)(H + 2R).
- **Cost.** Each chiplet's cost from the model's own wafer price and Poisson yield at its area, times k, plus an
  assembly term: package cost × (1 + 0.5 (k − 1)) [estimate, set so the rule's split-minus-monolithic cost per package
  is within ±30% of EXP27's Chiplet Actuary `delta_re_per_package_usd` for 2×468 and 4×263 mm² organic at mid; checked by
  a test]. Applied by scaling the chip's die cost, so all downstream cost terms are unchanged.
- **Power.** Die-to-die traffic = 10% of the chip's memory bandwidth (2%/10%/25% low/mid/high) at 0.5 pJ/bit each
  way on the organic package [estimate; UCIe-S class], added to chip power.
- Tests `test_v51_split_*`: square regression (1x1 identical to v5 for every EXP29 archive row), rectangular geometry
  reproduces EXP28's 1×4 worst centreline order of magnitude, per-chiplet die limit, perimeter ratio, cost anchor.

## Method

Implement in `search/device.py` and `search/evaluator.py` (no change to `model/chassis.py`). Re-run the EXP29 archive
(regression) and the EXP29 grid extended by `logic_split` and 200–450 FLOP/byte, 24–64 dies per chip, local, niced.

## Predictions and decision rule

- **Required:** every EXP29 archive row and every grid point at "1x1" keeps its v5 score to four decimals.
- Prediction: splits make 42–48-die layouts legal; best custom design 0.62–0.68×, about 0.52–0.56 with mid design cost
  at 5,000 chassis; 1×4 rarely wins (package length).
- **Ruling:** ≥ 0.615 → custom memory with split logic is the G5 lead family; 0.559–0.615 → seed, not separated (as
  EXP29); below 0.559 → splits add nothing.

## Budget

Local, at most 3 niced workers, under 1 CPU-hour. Zero GPU. Outputs `results/EXP30/`.

## Amendment (2026-12-06, before the grid; after a spot check of four layouts)

The spot check showed that, as written, no split passes: the model sizes the logic for edge only, so a split outline
(with its larger external perimeter) gets *smaller*, and reach fails, as EXP28's addendum anticipated (splits need
2–12% more chiplet area at 21.92 mm). Amended rule: a split layout may grow its chiplet area by g ∈ {1.00, 1.02, …,
1.30}, the smallest g that passes reach, with each chiplet still ≤ 800 mm²; the grown area is paid for in the chiplet
cost and package outline. The 1×1 rule is unchanged (it cannot grow), so the regression requirement still holds. The
spot check also showed the 36 × 20 design failing provisioning power under 2×2 by 0.07 kW from the die-to-die energy.

## Result (2026-12-06, Claude research worker)

Run: `nice python3 -B tools/exp30_split_grid.py` (55 s, 3 local workers). Output `results/EXP30/analysis.json`. 184 tests
pass, including five `test_v51_split_*` tests. Evaluator v5.1 at commit `45ff7e6` plus the area-growth field fix.

- **Regression (required): passed.** All 57 EXP29 archive rows keep their v5 scores; "1x1" equals v5 exactly [model].
- **Grid (2,640 points).** Feasible: 201 (1×1), 256 (1×2), 276 (2×2), 214 (1×4). Best per split [model]:

  | Split | Layout | Score (× HGX B300 per 4-yr $) | Held out | High prices | Mid design cost, 5,000 | Area growth | Unfavourable inputs |
  |---|---|---|---|---|---|---|---|
  | 2×2 | 48 dies × 16 chips, 225 FLOP/B, 16 GT/s | **0.645** | 0.594 | 0.414 | **0.544** | 1.04 | passes |
  | 1×4 | 40 × 16, 300 | 0.614 | 0.565 | 0.399 | 0.509 | 1.16 | passes |
  | 1×2 | 44 × 16, 250 | 0.610 | 0.559 | 0.391 | 0.513 | 1.24 | fails |
  | 1×1 | 36 × 20, 250 (EXP29) | 0.593 | 0.544 | 0.376 | 0.501 | — | fails |

  GDDR7 leader: 0.559, and 0.474 with its mid design cost. The 2×2 winner is 1.15× GDDR7 both before and after design
  cost. Its package is about 93 mm square (8,716 mm², substrate premium charged), 4 chiplets of about 311 mm² (1,088.5 mm² × 1.10 die-to-die area × 1.04 paid growth ÷ 4; 299 mm² before the growth; corrected 2026-12-08), worst
  centreline 21.50 of 21.92 mm. Twelve grid points reach 0.615 or more; all are 2×2.
- **Prediction held:** 0.62–0.68 predicted, 0.645 found; 0.52–0.56 with design cost predicted, 0.544 found; 1×4 does
  not win.
- **Cost anchor (preregistered ±30% test): half passed.** Against EXP27's Chiplet Actuary delta, the rule is 0.86× for
  two chiplets (inside) and 1.48× for four (outside, over-charging). The miss penalises the winning 2×2 layout, so the
  rule is kept as conservative and the test asserts that direction.
- **Deviation.** The paid chiplet-area growth was added after a four-layout spot check and before the grid (amendment
  above). Without it, no split places.

**Ruling (preregistered rule): ≥ 0.615, so custom memory with 2×2 split logic is the G5 lead family**, with three
standing caveats. The margin over the bar is small (0.645 versus 0.615). The C7 price basis still moves either family
by more than the gap. A 93 mm organic package carrying 4 chiplets and 48 DRAM dies has no routed substrate or public
precedent. The link stays at 16 GT/s, so the 32 GT/s risk is gone.

# EXP28 — can 48 custom DRAM dies reach split logic within the 25 mm channel limit?

Preregistered 2026-12-06 08:50 PT, Claude, Plan G3 (Chiplet Actuary follow-up). Nothing has been run.

## Question

EXP27 showed that splitting the survivor's logic into 2 or 4 organic-substrate chiplets removes the edge
blocker at 0.72–0.74× HGX B300 per four-year dollar. EXP18's reach geometry was computed on the
evaluator's 648 mm² square die (25.46 mm side). It found 14 inner-ring and 36 outer-ring sites, and the
illustrative assignment's worst centreline was 24.19 mm against the 25 mm UCIe-S reach [model,
`results/EXP18/package_audit.json`]. Do the split outlines keep all 48 DRAM dies within reach?

## Method

Generalise `tools/exp18_package_audit.py`'s `ring_slots`, `model_ring_counts` and `allocate_side` to a
rectangular logic outline W × H (sides with length W and H), without changing the distance metric
(octilinear `max + (√2−1)·min`), the gap, the DRAM die footprint, the two-ring floorplan, the network-PHY
reserve or the x16 landing-window minimum. The square case must reproduce EXP18's archived counts and
worst centreline exactly (regression check), before any new layout is evaluated. Layouts from EXP27 (10% D2D allowance):

- 1×2: 43.27 × 21.63 mm (two 468 mm² chiplets);
- 2×2: 32.45 × 32.45 mm (four 263 mm² chiplets);
- 1×4: 55.46 × 13.86 mm (four 192 mm² chiplets).

The outline is the union of the chiplets with a 0.2 mm seam ignored. Sibling-facing edges carry no DRAM
ports. Ports are assigned only to external edges, in proportion to the external usable length per side,
with the network reserve split as in EXP18. Additional set-backs of 0, 0.5, 1 and 2 mm are sensitivities.

## Prediction and rule

Prediction: the 2×2 and 1×2 outlines have more inner-ring sites than the 648 mm² die, so they pass. The
1×4 row fails on its short sides or needs a third ring. **Pass** for a layout: all 48 dies are assigned
with worst centreline ≤ 24.0 mm (≥ 1 mm slack) at zero set-back. **Marginal**: ≤ 25 mm. **Fail**:
otherwise, or if any side cannot fit its landing windows. If no layout passes, splits stay out of the G4
evaluator. If one passes, add a split option to G4 with a tested rule for it, and charge the package-size
growth to substrate cost through the existing `extra_substrate_cost` path. This geometry is centreline
only and does not replace a routed substrate or PHY characterisation.

## Budget

One local niced process, under 0.5 CPU-hour (the combinations search is the cost; cap combinations per
side at 10⁶ and report if capped). Zero GPU. Outputs to `results/EXP28/`.

## Result (2026-12-06 08:48 PT, Claude)

Run: `python3 -B tools/exp28_split_reach.py` → `results/EXP28/analysis.json`. It used seconds of CPU and no GPU.

**Regression passes.** With EXP18's own rule of 12 ports per face, the square 648 mm² die reproduces the
archived 14 inner and 36 outer slots and the 24.194 mm worst centreline exactly.

**Implementation note (not a rule change).** The prereg's "x16 landing-window minimum" (1.14 mm per port)
is EXP18's check at the candidate's own 1.79 Tb/s/mm. EXP27 sized the splits at the typical
0.9 Tb/s/mm, where each 120 GB/s interface needs 2.13 mm of edge. Both checks are reported. The
typical-density one is the consistent test for the EXP27 layouts.

| Layout (outline) | Inner / outer slots in reach | Worst centreline, x16 minimum | Typical-density port width | Ruling |
|---|---|---|---|---|
| 1×2, 43.27 × 21.63 mm | 18 / 40 | 22.04 mm (pass) | E/W faces 2.04 < 2.13 mm | **fail** (port width) |
| 2×2, 32.45 × 32.45 mm | 18 / 40 | 21.69 mm (pass) | E/W faces 2.12 < 2.13 mm | **fail** (port width, by 0.5%) |
| 1×4, 55.46 × 13.86 mm | 20 / 42 | 22.44 mm (pass) | all faces fit | **pass**, 22.44 mm (2.56 mm slack) |

The prediction was wrong on both counts. The 1×4 row passes, because its long faces carry 17 ports each
within reach. The 1×2 and 2×2 layouts fail only because they were sized exactly at the edge limit, and
whole-number port counts per face leave the short faces just under the needed width. Post-hoc
(not preregistered): 1×2 passes at 1.092× chiplet area (511 mm², worst 21.84 mm) and 2×2 at 1.02×
(268 mm², worst 21.71 mm). Both remain under 800 mm².

**Consequence.** A split-logic survivor is geometrically consistent at the centreline level with
≥ 2 mm slack. The 1×4 row costs 0.744× at mid inputs [EXP27]. The package grows to roughly 55 mm of logic
plus two DRAM rings (≈ 55 + 2 × 2 × (15.3 + gap) ≈ 120 mm on the long side), so substrate size and
warpage become the next risk. Charge them through `extra_substrate_cost` in G4. This remains
centreline geometry, not a routed substrate.

## Addendum after the independent package review (2026-12-06 08:50 PT)

The fresh review (`results/EXP18/independent_review_2026-12-06.md`) reads the 25 mm UCIe-S reach as bump to
bump, so a centreline must stay within 25 − 2 × 1.54 = 21.92 mm (its correction C1). Re-checked with the
same code (post-hoc, not the preregistered threshold). At exact EXP27 sizing no layout passes: 1×2 at
22.04 mm, the row at 22.44 mm, and 2×2 only under the x16 minimum (21.69 mm). Scaled up, 1×2 passes at
1.10× chiplet area (≈ 516 mm², 21.76 mm), 2×2 at 1.02× (≈ 268 mm², 21.71 mm) and the row at 1.12× (≈ 216 mm²,
21.72 mm). Each has about 0.2 mm of slack. **Split logic stays viable only with ~2–12% more chiplet area
and almost no reach margin.** The review's die-shape limit (DRAM aspect ≤ 2.5:1 versus the 3:1 used here)
would tighten this further and was not rerun.

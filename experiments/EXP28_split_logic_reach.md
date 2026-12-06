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

# EXP27 — does splitting the survivor's 1,053 mm² logic die into chiplets rescue it, and at what cost?

Preregistered 2026-12-06 08:45 PT, Claude, Plan G3 (Chiplet Actuary). Nothing has been run except a
checkout and reading the source. Upstream: `Yinxiao-Feng/chiplet-actuary` at
`42dd5deeec2b2f2daf13b1f3ac6042df2d4e3b62` (2025-04-11), cloned to `ext/chiplet_actuary`, unedited.
The tool reads `parameter.ini` from its working directory, so our inputs live in a separate run
directory (`ext/exp27-run/parameter.ini`). The package code is not changed.

## Question

The fixed EXP14 custom-memory survivor (0.739× HGX B300 per four-year dollar [model, `c3b1c4e`]) needs
699 mm² of logic circuitry, but its 48 memory interfaces and chip-to-chip links need 110.32 mm of
usable edge at typical link density. A square die then has to be 1,053 mm², above the 800 mm² limit
and the ~858 mm² single-exposure field [model, `results/EXP18/package_audit.json`]. Does a 2- or 4-way
split recover enough edge, and what does it cost in recurring silicon, packaging and design cost?

## Anchor (admission gate), before any survivor case

Run upstream `exploration.AMD_cost()` with upstream `parameter.ini` unchanged. Compare the
monolithic-to-chiplet die cost ratio at 32 and 64 cores with AMD's published normalized die cost
(Naffziger et al., ISCA 2021, "Pioneering chiplet technology and design for the AMD EPYC and Ryzen
processor families", the monolithic versus chiplet cost figure). Extract the AMD values by two
independent paths (text or caption numbers, and a pixel reading of the bars) before comparing. Gate:
both ratios within ±20%. If the AMD figure cannot be read from a public copy, the comparison against
the Chiplet Actuary paper's own reproduction is diagnostic only and the tool is not admitted.
No parameter fit to the anchor.

## Survivor cases (run only after the anchor is recorded, pass or fail)

- Process: upstream `5` row as the N4-class proxy, with our inputs as a sensitivity: wafer
  $16,500/18,500/21,000 and D0 0.07/0.10/0.15 per cm² [estimate, `data/chassis_inputs_v3.yaml`].
  NRE from upstream for 5 nm, plus our $123M/$330M/$775M custom-DRAM program range kept separate
  [estimate, `docs/lit/H`]. Volume 5,000 chassis × 13 logic packages.
- Splits: monolithic 1,053 mm² (reported, flagged over the field); 2 and 4 equal chiplets holding 699 mm²
  of circuitry plus the upstream D2D interface area; packages OS (organic), FO (fan-out RDL) and SI
  (silicon interposer).
- Edge rule (our model, not the tool's): each chiplet keeps 85% usable perimeter, minus the edge
  facing its siblings (the D2D side). Total external usable edge must be ≥ 110.32 mm. Interposer
  size above ~2,500 mm² (about 3.0× the field, the public CoWoS-S class) is flagged as a separate risk.

## Decision rule

The split "rescues" the survivor if some split has every chiplet ≤ 800 mm², meets the edge rule, and
its added recurring + amortized design cost per logic package keeps the survivor's four-year ratio
≥ 0.70× B300 at mid inputs (the ratio is rescored by scaling the evaluator's silicon line, not by a new
search). It is "rescued at a cost" between 0.60 and 0.70 and "not rescued" below 0.60 or if no split
meets the edge rule. Report the low/mid/high band. Whatever the result, the search ranking stays
frozen until G4. A "rescued" result does not admit the custom-DRAM interface; the independent package
review covers that.

## Budget

One local niced process, under 0.5 CPU-hour, zero GPU. Archive inputs, outputs and a rerun command in
`results/EXP27/`.

# EXP29 — evaluator v5: the independent package review's corrections C1–C7 as tested rules (Plan G4)

Preregistered 2026-12-06 09:20 PT, Claude research worker, Plan G4. Nothing has been run under v5.

## Question

The fresh-agent review of the EXP14 custom-memory survivor (`results/EXP18/independent_review_2026-12-06.md`)
proposed seven evaluator corrections. Each removes candidates or lowers scores for the custom-DRAM family and should
leave every commodity-memory design unchanged. When they are implemented as rules with tests, (1) do the commodity
designs keep their exact scores, (2) where does the archived survivor land, and (3) what is the best custom-memory
design that is legal under v5, against the GDDR7 leader's 0.5591?

## Rules implemented (evaluator v5; the standard package only unless stated)

- **C3 whole link modules.** A custom die on an organic (standard) package declares `link_rate_gts` and no longer a
  continuous `d2d_tbps_per_mm` (which becomes derived and is rejected if declared). The evaluator uses the smallest
  number of UCIe-S x16 modules m ∈ {1, 2, 4} whose payload, ≤ 93.75 % of raw, carries the die's bandwidth. Each module
  is 0.5715 mm of edge and 1.54 mm deep on both dies (x32 reference footprint at 110 µm, UCIe 1.1 Table 5-1;
  Das Sharma et al., arXiv 2510.06513 §IV.E) [vendor spec, paper]. Logic-side PHY area = edge × 1.54 mm; DRAM side ×5.5
  as in v4.2. The advanced package keeps the v4.2 continuous density and its 3.2 Tb/s/mm cap.
- **C4 DRAM-process rate cap.** Base envelope: NRZ ≤ 24 GT/s (fastest public DRAM-process NRZ I/O, Samsung 24 Gbps
  GDDR6, 2022 [vendor spec]); 32 GT/s is a stretch sensitivity only, never scored in the search.
- **C1 bump-to-bump reach with assigned ports.** Reach = 25 − 2 × 1.54 = 21.92 mm of centreline. Each face of the logic
  die gets evenly spaced port windows over its usable strip (the `usable_perimeter` fraction, less the face's share of
  the SerDes and second-memory edge); each window must be at least one die's link edge wide. Every die is assigned to a
  distinct window on its own face by an exact bottleneck matching, and the path to its window (octilinear, as EXP18)
  must be within reach. This replaces the nearest-edge-point test.
- **C2 DRAM die aspect ≤ 2.5:1** (the code's own stated basis for commodity dies).
- **C5 link energy per raw bit, both directions.** Per die at full load:
  E × [payload / 0.9375 + 0.15 × (unused forward raw) + 0.15 × (return-direction raw)] + 0.1 W standby, where 0.15 is the
  idle lane-group fraction of peak power (Das Sharma et al. [paper]) and 0.1 W the EXP18 standby [estimate].
  E per raw bit at the logic end by rate (low/mid/high): 16 GT/s 0.52/0.6/1.0 (envelope `d2d_energy_standard_package`);
  24 GT/s 0.6/0.8/1.25 and 32 GT/s 0.75/1.0/1.25 [estimate, toward the 1.25 pJ/bit UCIe 1.1 Table 1-3 target that EXP18
  cites]. A DRAM-process endpoint multiplies E by 1.0/1.25/1.5 (half the link energy at the DRAM end at 1–2×)
  [estimate, review B4].
- **C6 large-substrate cost.** Packages above 2,500 mm² (50 × 50 mm) pay $0.051/0.110/0.169 per extra mm² (low/mid/high),
  scaled so a ≈ 8,400 mm² (≈ 91 mm square) package pays the review's +$300/+$650/+$1,000 [estimate; no public
  large-ABF line-item price]. Paid through the attach-yield factor like the rest of the package. Commodity-memory chips
  have small packages and pay nothing.
- **C7 price-basis consistency.** Not a rule: a reported sensitivity. (a) The custom die priced from GDDR7's $/GB
  (`chassis_inputs_v3.yaml`) × die/array area × premium; (b) GDDR7 priced on the DDR5 area basis
  (2.9 $/Gb × 8 × 1.72). The base keeps the review's conservative pricing of the custom die.

Each rule gets a test in `tests/test_envelope_rules.py` (one per rule, named `test_v5_c*`). Archived custom designs carry a
legacy density; to re-score them, `tools/exp29_rescore.py` maps each to the v5 link at 16 and at 24 GT/s on the same die
and keeps the better.

## Method

1. Implement v5 in `search/device.py` and `search/evaluator.py`; all existing tests must still pass, after
   updating only those that pin the replaced behaviour (named in the result).
2. Re-score the 21 distinct EXP14 designs (`results/EXP14/analysis_v42.json` rows) under v5, plus the held-out set for
   the top three of each family.
3. Sensitivity grid on the survivor's die (a plain grid, not a search): units per chip 24–48, chips 12–24, FLOP per byte
   250–450, link rate 16/24 GT/s. Report the best v5-legal design and the stretch case at 32 GT/s.
4. Report mid design cost at 5,000 chassis with `tools/s3_sensitivity.py`'s method, and C7 both ways.

## Predictions and decision rule

- **Required (regression):** every commodity-memory design keeps its v4.2 score to four decimals. Otherwise a rule leaks
  and is fixed before any result is used.
- The archived 48 × 13 survivor is infeasible under v5 (reach, and provisioning under C5).
- The best custom design on the survivor's die scores 0.62–0.68× HGX B300 per four-year dollar (review: ≈ 0.674 under C4
  alone; C5 and C6 lower it), and about 0.50–0.55 with mid design cost at 5,000 chassis.
- **Ruling:** if the best v5 custom design is ≥ 1.10 × the GDDR7 leader (≥ 0.615, the EXP14 threshold), the custom family
  stays the lead for G5. If it is between 0.5591 and 0.615, it is kept as a seed but called "not separated from GDDR7".
  Below 0.5591, GDDR7 becomes the leading family and the custom family is reported as eliminated under public evidence.

## Budget

Local, one niced process, under 1 CPU-hour. Zero GPU. Outputs to `results/EXP29/`.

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

## Result (2026-12-06 13:55 PT, Claude research worker)

Run: `nice python3 -B tools/exp29_rescore.py` (90 s, 3 local workers; an earlier attempt at 09:30 was killed by the
scheduled stop). Outputs `results/EXP29/analysis.json`, `results/EXP29/run.log`; post-hoc extension
`results/EXP29/posthoc_fpb.json`. 179 tests pass, including the six `test_v5_c*` rules. Evaluator v5 is the code
at the commit that adds this section (device.py and evaluator.py were committed by the 09:34 auto-checkpoint).

- **Regression (required): passed.** All 16 commodity-memory designs keep their v4.2 scores to four decimals, and no
  custom design rose [model].
- **Archived survivor: infeasible, as predicted.** The 48 × 13 design fails bump-to-bump reach to its own 2.29 mm port
  window (16 GT/s needs 4 modules), and its 1,197 mm² logic die exceeds 800 mm². The review's named rescues fail too:
  46 × 13 and 42 × 14 on reach and die size, and the 38 × 16 fallback on provisioning power (14.4 kW at unfavourable
  energy inputs, 10.7 kW at mid). All 41 archived custom designs score 0 except one split-memory design (0.150) [model].
- **Preregistered grid (3,640 points, 1,660 feasible).** Best: 36 dies × 20 chips, 16 GT/s (4 x16 modules, 2.29 mm
  of edge per die), 250 FLOP/byte, 704 mm² logic, **0.593× HGX B300 per four-year dollar**; held-out workloads 0.544,
  high prices 0.376, low prices 0.959. Mid design cost at 5,000 chassis: **0.501** (GDDR7 leader: 0.474) [model and
  estimate]. Best at 24 GT/s: 0.582 (38 × 16). Best with 90 GB/s dies: 0.484. Every grid point with 42 or more
  dies fails reach; the rest fail mostly on provisioning power.
- **Prediction missed on the high side of the cut.** I predicted 0.62–0.68 before design cost; the result is 0.593
  (0.597 post-hoc). Prediction for design cost (0.50–0.55) held at its low end.
- **The 32 GT/s link is not what binds any more.** Allowing 32 GT/s (stretch) leaves the best design's score unchanged
  (0.5933), and the stretch grid's best is 0.588. Under C1 and C5, reach and provisioning power bind before link rate.
  This revises the review's claim that 32 GT/s is the single assumption most likely to erase the advantage.
- **Not robust under unfavourable inputs.** The best custom design fails power or area at the high technology inputs
  (reported, not scored); the GDDR7 leader passes.
- **C7 price basis (sensitivity, not scored).** Pricing the custom die from GDDR7's $/GB basis ($23.8/GB mid instead
  of $63.4/GB) raises it to 0.758; pricing GDDR7 on the DDR5 area basis lowers GDDR7 to 0.443. The price basis moves
  either family by more than the gap between them.
- **Post-hoc (not preregistered).** 250 FLOP/byte was the grid's floor. Extending down: 225 gives 0.597 (38 × 20,
  777 mm²; held out 0.545; 0.507 with mid design cost at 5,000), 200 gives 0.582, 150 gives 0.560. The optimum is
  interior at about 225; the ruling does not change.

**Ruling (preregistered rule): "kept as a seed, not separated from GDDR7."** The best v5 custom design is 1.06× the
GDDR7 leader (0.593 versus 0.559), below the 1.10× threshold (0.615). G5 seeds a custom-memory island from the
36 × 20 / 16 GT/s design but does not treat the family as the lead. The deciding unknowns are the custom die's
price basis (C7) and the provisioning energy of the link, not the 32 GT/s rate.

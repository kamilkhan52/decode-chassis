# EXP18 — Can the final custom-DRAM package close its links?

Preregistered 2026-12-05 in `d93881f` (Codex fallback), after the EXP14 search and before this fixed-candidate audit.
Frozen comparison: EXP14's as-run evaluator at `e08e069`, corrected v4.2 at `c3b1c4e`, and the exact
stored v4.2 survivor from `results/EXP14/best_survivor.json` and its archived program.

## Question and prior

Can the archived survivor meet its claimed per-die bandwidth on a standard organic package, and
which constraint fails first when link density drops from the standard's ceiling to a measured
logic-process reference? Expect the v4.2 score to reproduce, the original top candidate to fail,
and the fixed survivor to exceed the modeled logic-die limit at typical density. Expect the
maximum-density point to remain conditional on substrate routing and a DRAM-process PHY.

## Method and interpretation

- Reproduce the stored corrected candidate, four-year value score, held-out result and rejection
  at typical density using v4.2. Decompose the die area into the area from the circuitry and the
  area needed to fit the interfaces along its perimeter. Solve the fixed-design minimum density
  for the perimeter cap analytically and check the remaining placement and power limits separately.
- Reconstruct the evaluator's ring placement for the corrected candidate. Count reachable slots by
  ring, track the shortest possible endpoint and the available reach margin, and check how much
  a fixed bump-to-edge or routing set-back of 0, 0.5, 1 or 2 mm would change the count. Find one
  illustrative allocation of actual standard x32 link footprints if the layout permits it. Count
  high-speed routes with their directions, clock/valid/sideband/repair separately from payload,
  and account for the outward traffic crossing each ring. Use both the UCIe 1.1/2.0 electrical
  layer and the published Ayar Labs 16 GT/s PHY for context.
- For the same 120 GB/s per die, compare continuously sized interfaces with integer x16 modules
  and published x32 geometry at 16, 24 and 32 GT/s. Check the cited 32 GT/s PHY depth and energy
  targets against the original area and provisioned power. Report the declared 48-die survivor
  and its archived lower-density alternative. This is a fixed-design sensitivity and a placement
  calculation, with no architecture search and no change to the v4.2 ranking.
- A reproduced score validates the archive and arithmetic. A necessary constraint failure
  rejects the fixed design for that case. Passing an allocation and geometric bound warrants
  further review. A routed stack-up, package power delivery, thermal analysis and silicon on a
  DRAM process would be needed to establish buildability.
- Update the novelty screen against public prior art and leave the final program, reproducer
  and questions in a brief for the later independent feasibility review. No GPU or remote jobs.
  Local audit budget is one CPU-hour.

## Results

**The archived survivor reproduces at 0.7391× HGX B300 per four-year dollar and 0.7128× on held-out
workloads [model].** The raw search leader still fails corrected placement. The exact champion,
the original leader’s rejection and the lower-density sister proposal are in
`results/EXP18/package_audit.json`, with each archived program's ID and source hash. The original
search and post-hoc re-score remain at `results/EXP14/analysis.json` and `analysis_v42.json`.

### Typical link density exceeds the edge limit

The fixed champion needs 48 interfaces at 120 GB/s each, one traffic direction [model, candidate and
v4.2]. Two directions imply 1.92 Tb/s per interface. At the typical 0.9 Tb/s/mm, 48 interfaces use
102.4 mm and the links between chips use another 7.92 mm. An 800 mm² square logic die with 85% usable
perimeter has 96.17 mm available. The circuitry would fit at 699 mm². The perimeter pushes it to
1,053 mm². The edge alone requires at least 1.044 Tb/s/mm on this square die, independent of
whether a package can route those links [model, `tools/exp18_package_audit.py`, evaluator `c3b1c4e`].
As a follow-up to the square assumption, the largest-perimeter 800 mm² rectangle within a
26 × 33 mm single-exposure field is 24.24 × 33 mm. The same 85% fraction gives 97.31 mm
of usable edge, below the 110.32 mm required. The rectangle would need 96.36% usable edge.
[Model, EXP18 reticle sensitivity] [Vendor spec, ASML NXE:3400B exposure field](https://www.asml.com/en/en/products/euv-lithography-systems/twinscan-nxe3400b)
The Ayar Labs 16 GT/s logic-chip reference reports 0.896 Tb/s/mm. At that density the model needs
1,062 mm². [Vendor spec, Ayar Labs Hot Chips 2025, slide 8](https://hc2025.hotchips.org/assets/program/conference/day2/83_Ayar_Labs_Stojanovic_final.pdf#page=8)

| Fixed candidate link density (Tb/s/mm, both directions) | Circuitry area (mm²) | Perimeter-implied area (mm²) | Value, chassis ÷ HGX B300 |
|---:|---:|---:|---:|
| 0.896, Ayar Labs logic-chip reference | 699.5 | 1,061.6 | Exceeds die area limit |
| 0.900, technology envelope typical | 699.0 | 1,052.8 | Exceeds die area limit |
| 1.200, archived sister proposal | 673.4 | 620.9 | 0.7288× (0.7029× held out) |
| 1.344, continuously sized 24 GT/s reference density | 665.2 | 506.1 | 0.7323× |
| 1.790, envelope ceiling | 648.1 | 305.3 | 0.7391× (0.7128× held out) |

All outputs [model], same data file. Continuous density rows retain v4.2's idealized PHY width.
The 1.2 Tb/s/mm sister proposal shows how little its economic result changes within that
model. A manufacturable 1.2 Tb/s/mm symmetric DRAM endpoint is still unverified.

### Whole link modules and routes

UCIe 1.1 Table 5-1 gives an informative width of 1.143 mm for two stacked x16 modules and depth
of 1.54 mm at 24–32 GT/s. A pair at 32 GT/s can send 128 GB/s in each direction, so 120 GB/s needs
93.75% of the raw rate. The 16 GT/s case needs four x16 modules and at least 117.65 mm of logic
edge including the network reservation, over the 96.17 mm cap. Three x16 modules at 24 GT/s give
a normalized 90.22 mm lower bound. The reference supports aggregating one, two or four modules
per link. A single aggregated link at 24 GT/s therefore needs four modules and 117.65 mm. A substrate design using
separately scheduled links with custom packing would need its own proof.
[Vendor spec and model, UCIe 1.1 Table 5-1 and §5.7.3, EXP18](https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0011.pdf#page=146)

The 32 GT/s pair takes 62.78 mm of edge including the network links. Substituting the reference XY
dimensions while retaining the evaluator's DRAM-side area multiplier gives 681.1 mm² of logic
and 81.68 mm² per memory die [model and estimate]. The simple ring calculation still offers 50
slots at the resulting 92.7 mm package side. It offers 50 even when 2 mm is added to each
nearest-edge length. A separate assignment of whole landing windows to 48 die-edge centres gives
a longest centreline of 24.60 mm, leaving only 0.40 mm within the 25 mm channel reach. The same
assignment approach on the v4.2 footprint gives 24.19 mm. The checks use 45° paths, 12 windows
per side, and spread the network reservation across two sides. A path can pass under an inner
die or cross another projected path. The points are centres on die edges. The standard's
channel budget extends from bump to bump, including the escape and meanders needed to match
timing. [Model, EXP18 geometry and footprint] [Vendor spec, UCIe 1.1 §1.5, §5.7.3.1](https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0011.pdf#page=179)

Even assigning the maximum 14 dies to the inner ring leaves 34 outside it. Per package, 3,072
data wires and 1,152 other signal conductors leave the logic die under the x32 reference. At
least 2,176 data wires and 816 other signal conductors cross the inner ring's boundary. Those
include separate clock, valid, track and sideband signals. The accounting excludes power,
ground and network links. The specification shows four signal-routing layers for one stacked
x32 port. Total layers, channel quality and substrate yield for the whole package require
a genuine stack-up. Cadence's public 32 GT/s and 25 mm IP claim is on a logic process.
[Model, EXP18] [Vendor spec, UCIe 1.1 Figures 5-35 and 5-36](https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0011.pdf#page=181)
[Vendor spec, Cadence N3P](https://community.cadence.com/cadence_blogs_8/b/ip/posts/cadence-32g-ucie-ip-in-tsmc-3nm-process)

### Power and novelty

The archived chassis provisions 13.781 kW of 14 kW at 1.00 pJ per modeled payload bit. Standby
at 0.1 W per DRAM die adds 62.4 W [estimate and model]. Charging 1.25 pJ per payload bit leaves
7 W of chassis headroom. If the same 1.25 pJ is charged per raw bit and 93.75% is useful payload,
the sensitivity reaches 14.043 kW. The max energy with standby is 1.262 pJ per payload bit.
The 1.25 pJ/bit value is a UCIe PHY target in a stated electrical configuration,
and the conversion is a sensitivity. Real energy depends on traffic, termination and both
endpoints. [Vendor spec, UCIe 1.1 Table 1-3](https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0011.pdf#page=29)

Direct UCIe-to-memory integration, read-heavy asymmetric interfaces, and using logic to front
stacked DRAM are established in public proposals. The November 2026 UCIe 4.0 announcement also
standardizes a memory protocol between compute and memory logic dies and reports up to 93.75%
data efficiency. Its white paper's reach and process caveats on power-optimized links prevent
transferring their gains to the survivor. The reported 2.5 TB/s/mm applies to a different
interface case and cannot be used as a DRAM-process organic-package bound. What remains distinctive
here is the use of dozens of flat, direct-attached dies per decode ASIC as a chassis design.
The economic comparison and ability to route it remain the tests.
[Paper, Das Sharma et al., pp. 2–5](https://arxiv.org/pdf/2510.06513)
[Patent, Intel XBM embodiment](https://patents.google.com/patent/US20260191095A1/en)
[Vendor spec, UCIe Consortium white paper, pp. 2–4](https://www.uciexpress.org/_files/ugd/0c1418_55e50874214047c3b5474016aa5a4784.pdf)

This audit is reproducible with `.venv-oe/bin/python -B tools/exp18_package_audit.py`.
The [independent-review brief](../results/EXP18/final_survivor_review_brief.md) records the
remaining hardware work. No evaluator rule or historical result changed.

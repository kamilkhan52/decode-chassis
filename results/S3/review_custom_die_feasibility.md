# Adversarial hardware review: the custom-DRAM-die decode chassis (score 1.37)

Reviewer: independent agent, 2026-12-05. Design under review: `results/S3/prelim/s3_ckpt195.json` (12 chips × 35 custom
32 Gb DRAM dies at 281.1 GB/s per die, 0.565 Gb/mm², UCIe-S at 1.79 Tb/s/mm, 197 FLOP/B, 24 SerDes lanes). All scores
below come from `search/evaluator.py` `score()` at the reference setting [model]. Scripts were short one-offs in the
session scratchpad. Re-optimisations are coarse grids (units, chips, FLOP/B), so they are approximate.

## 1. Can it be built?

**Logic-die shoreline.** Each DRAM die needs 2 × 281.1 GB/s × 8 / 1.79 = 2.51 mm of link edge (`search/device.py:75`).
For 35 dies that is 87.9 mm, plus 24 × 0.33 mm of SerDes, giving 95.9 mm. The model requires that total to fit within
0.85 × 4√A (`model/chassis.py:91,103-105`), and the arithmetic is correct. The constraint binds. Compute, base, PHY and
SerDes need only about 644 mm², so the die is padded to 795 mm² purely to get edge. The model does not check three things:
- a 59 mm² DRAM die is about 7.7 mm wide but presents only 2.5 mm of link edge, so at most about 12–14 square dies can sit
  directly against a 28.2 mm die;
- the remaining dies need long, narrow (about 3 × 20 mm) dies or a second ring;
- no edge is reserved for host PCIe, test or power.

**Package and reach.** The model takes package area as 1.2 × the sum of die areas, 3,438 mm² (about 59 mm square), against a
10,000 mm² limit (`search/evaluator.py:257-260`, `device.py:34`). Nothing checks geometry or the ≤25 mm UCIe-S reach. A real
floorplan needs a ring of elongated dies plus a partial second ring. I estimate a 75–90 mm substrate [estimate], which
matches Ibiden's 2026 limit of 90 × 90 mm and is past the point where Intel measured 50 µm warpage at 78 × 77 mm
(`docs/lit/G`, item 1). Second-ring traces of about 15–25 mm fall inside the 25 mm reach but must route under the first ring.

**Signal count.** The package carries about 6,000 single-ended 32 GT/s signals: 35 dies × about 175 lanes with
clock and track. That is about 64 per mm of logic-die edge. It needs several extra fine-line signal layers [estimate;
I have not verified UCIe-S routing-layer counts].

**UCIe-S at 1.79 Tb/s/mm.** This is the UCIe 1.0 standard-package *specification maximum* (224 GB/s/mm, both directions,
32 GT/s, double-stacked module), not a demonstrated value. Measured silicon on organic substrate reaches 0.448 Tb/s/mm
(3 nm, JSSC 2026) and 0.896 Tb/s/mm (Ayar Labs, 16 Gb/s) (`data/tech_envelope.yaml:821-835`). Both demonstrations have
3 nm logic at each end. Here one end is a DRAM-process PHY, and the envelope's own rule charges logic on a DRAM die
3× slower transistors and 10× lower density (`tech_envelope.yaml:36,1084-1102`). `device.py` instead uses the logic-node PHY
depth (0.6/1.0/1.5 mm) and energy (1.0 pJ/bit at this density). GDDR7 shows that 32 Gb/s per pin on a DRAM process is
possible, but only with large, power-hungry PHYs. At the typical 0.9 Tb/s/mm the die would need 2,891 mm². Re-optimised at
the demonstrated 0.896 Tb/s/mm, the best grid point scores **0.86**, with 20 chips × 16 dies.

**281 GB/s from one DDR5-class die: the main defect.** The envelope's coupled rule bounds internal bandwidth per die by
min(ratio × pins, 4 × page / tFAW, bank groups × column bits / tCCD_L) (`tech_envelope.yaml:33`). It names the column path
as *the binding limit* (`:275`, `:287`): 8 bank groups × 32 B / 5 ns = **51 GB/s** for a DDR5-architecture die. The
validator checks only the tFAW term, which allows up to 410 GB/s (`device.py:57-65`). The design is therefore 5.5× over the
envelope's own binding bound. It is also about 1.7× above any shipping DRAM die: an HBM3E or HBM4 core die delivers about
100–170 GB/s (stack bandwidth ÷ dies [estimate from public stack specs]). It gets there with a wide per-bank datapath that
halves density to 0.17–0.20 Gb/mm² (`tech_envelope.yaml:161-172`). Pairing 281 GB/s with the *densest* DDR5 value, which is
derived rather than measured, double-counts in the chassis's favour.

**Power and cooling.** A package draws 774 W: compute 446 W, memory path 284 W, links and miscellaneous the rest. The logic
die runs at about 0.67 W/mm², similar to B200 and coolable with a cold plate. The DRAM dies dissipate about 7 W each
(0.12 W/mm²), but they share a lid with a 500 W die, so expect 85–95 °C. Above 85 °C refresh doubles: tRFC 410 ns /
tREFI 1.95 µs = 21 % all-bank, mostly hidden by same-bank refresh (`tech_envelope.yaml:366`). The memory efficiency of 0.62
(GPU 0.76) plausibly absorbs this.

**Provisioned power.** Provisioned power is 13.97 kW against the 14 kW cap. One extra 0.5 pJ/bit for a DRAM-process PHY adds
0.47 kW and breaks the cap, so the design as stated has no margin.

**Known-good-die yield.** The model has no package-level yield loss, only $4 attach per die. At 99.5–99.9 % combined
known-good-die and attach yield per die, a 35-die package yields 84–97 %. Every failure scraps about $3.9k of silicon and
DRAM at cost, a 3–16 % cost adder [estimate].

**DRAM die area with the PHY.** 56.6 + 2.5 = 59.1 mm², which is plausible with a logic-node PHY. A DRAM-process PHY of 2–3×
depth adds about 5 mm² (+8 %).

## 2. Which assumptions carry the score

| Rank | Assumption (value used) | Score when changed [model] | Defensible? |
|---|---|---|---|
| 1 | 281 GB/s per die at 0.565 Gb/mm² | HBM-class die (160 GB/s, 0.213 Gb/mm²), re-optimised: **0.81** | No. Violates envelope rule `:33` |
| 2 | UCIe-S at 1.79 Tb/s/mm on organic, DRAM-process end | 0.896 (demonstrated), re-optimised: **0.86**; typical 0.9 as is: infeasible | Spec maximum, undemonstrated |
| 3 | Collective latency equal to NVLink (factor 1.0) over 24 × 112G lanes (300 GB/s per chip vs 900 GB/s NVLink) | ×2: about **1.13** (per-workload 0.82 / 0.68 / 0.99 / 0.86) | Optimistic for a new fabric and software stack |
| 4 | Custom-die premium 1.25 and $/Gb scaled by 0.431/0.565 (`device.py:40,90`) | 2.0×: **1.22**; 3.0×: **1.06**; density 0.431: 1.29 | Literature 1.5–3× (unsourced); custom HBM base dies 3–4× unit cost |
| 5 | NRE excluded | mid $330M: **1.05** at 5,000 boxes, 0.54 at 1,000 | Must be reported alongside |

Combining ranks 1, 2 and 4 (160 GB/s at 0.213, 0.896 Tb/s/mm, premium 2.0) and re-optimising gives **0.51**. That figure
still excludes package cost, yield, collectives and NRE.

## 3. What the model gives the chassis that a real build would not get

- **Package cost:** $55 plus $4 per die, $195 in total (`chassis_inputs_v3.yaml:72`, `evaluator.py:230-231`). That price
  belongs to the FCBGA of a 150 mm² part. A 75–90 mm, 36-die fine-line substrate with lid, underfill and full-rate link test
  is more like $500–1,500 [estimate]. The 50 % silicon margin also multiplies it (`chassis.py:113`). An extra $300 gives
  **1.32**; an extra $1,000 gives **1.21**.
- **Package yield** (above): −3 % to −14 % [estimate, not run].
- **DRAM price:** priced at wafer-area cost of the densest node (`device.py:90`). Market $/Gb does not fall 24 % for a
  1-gamma die.
- **Collectives:** NVLink-equal latency, and the fabric cost of $40k (27 % of BOM) carries no extra latency.
- **NRE:** not included in the score.
- **Neutral or unfavourable to the chassis, and fair:** memory efficiency 0.62 vs 0.76, per-layer overhead 53 µs equal to the
  GPU's, link energy charged at the top of its range. Attention takes 21 of the 28.6 ms DeepSeek step, so the held-out
  launch-day-kernel scores (`docs/lit/I`) matter and should be read with this.

## 4. Verdict

**Not buildable as modelled.** The 281 GB/s-per-die DDR5-density die breaks the envelope's own column-path rule. The
1.79 Tb/s/mm DRAM-to-logic link on organic substrate is undemonstrated. Neither the 35-die floorplan, its reach nor its
signal escape is checked. A buildable neighbour exists: HBM-architecture flat dies at about 150–170 GB/s and 0.2 Gb/mm²,
UCIe-S at about 0.9 Tb/s/mm, a premium of about 2×, and a realistic package. On a coarse re-optimisation it scores about
**0.5–0.8** before NRE and collective-latency penalties, below B300.

**Most important follow-up:** implement the envelope's coupled per-die bandwidth rule (`tech_envelope.yaml:33`) in
`search/device.py`. Above the column-path bound, bandwidth per die should require an HBM-style datapath with its density
and area penalty. Then re-run the search, which will show whether any custom-die design still clears 1.0. Add a geometric
placement and reach check at the same time.

Minor: the `device.py:6` docstring still says UCIe-S goes up to 2.2 Tb/s/mm. The envelope corrected it to 1.79.

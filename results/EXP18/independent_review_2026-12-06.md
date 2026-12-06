# EXP18 independent feasibility review of the final custom-DRAM survivor (2026-12-06)

Reviewer: a fresh, independent agent (Claude Opus 5.5) with no earlier project context. Inputs are the ones named in
`results/EXP18/final_survivor_review_brief.md`. I wrote only this file and changed no code, data, evaluator or notes.
Every exploratory score below came from in-memory patches of `search/device.py` constants or design dicts, run
serially in single processes. `results/S1/gpu_ref_v2.json` stayed byte-identical (md5 checked before and after).

Candidates (evaluator `c3b1c4e`, checkpoint_600):

| | Final survivor `2083b01b…` (iter 159) | Sister `2a5a3a6d…` (iter 141) |
|---|---|---|
| Device | 18 Gb, 0.25 Gb/mm², 120 GB/s per die, **1.79 Tb/s/mm** | identical except **1.2 Tb/s/mm** |
| System | 48 dies/chip × 13 chips, 24 SerDes lanes, 365 FLOP/B | same |
| Score (search / held-out) | 0.7391 / 0.7128 | 0.7288 / 0.7029 |

**Reproduction.** I ran `tools/exp18_package_audit.py` from a scratchpad copy with only the output path changed. Its
output is identical to the committed `results/EXP18/package_audit.json` [model, reproduced]. The archive, scores and
geometry arithmetic are therefore sound. The review below is about the assumptions behind them.

---

## 1. Buildability classification

| Candidate | Classification | Reason in one line |
|---|---|---|
| Final survivor (48 × 120 GB/s at 1.79 Tb/s/mm) | **Not buildable as modelled. Buildable with named changes, and only conditionally.** | The 48-die allocation fails once reach is counted bump to bump with the reference x32 footprint or with DRAM dies of aspect ≤ 2.5:1. The 32 GT/s NRZ endpoint on a DRAM process has no public precedent. The 14 kW provisioning margin disappears under reasonable link-energy accounting. |
| Sister (1.2 Tb/s/mm) | **Not buildable as modelled** (no spec-conforming realization). Buildable only as a custom, non-UCIe-reference PHY. | 1.2 Tb/s/mm at 120 GB/s per die is either 32 GT/s on a bump field about 40 % wider than the UCIe-S reference, or about 21 GT/s on x32 with zero framing allowance. It keeps the hard part, a DRAM-process endpoint at ≥ 21–32 GT/s. It relaxes only routing density, and with aspect ≤ 2.5 it also fails placement (max 43 dies at 25 mm). |

The "named changes" that make a design of this family plausibly buildable, with my model estimate of the cost of each:

1. **46 dies × 13 chips** instead of 48 × 13 (bump-to-bump reach with the reference footprint). Value 0.721 (−2.5 %) [model, evaluator `c3b1c4e` with `units_per_chip=46`].
2. If DRAM dies must be ≤ 2.5:1, then **42 dies × 14 chips**. Value 0.682 (−7.7 %) [model].
3. If the 32 GT/s DRAM-process endpoint is not demonstrated (my main concern), **fall back to 16 GT/s with four x16 modules
   per die (0.896 Tb/s/mm, demonstrated-class rate): 38 dies × 16 chips**. Value **0.674** (−8.9 %). This design survives
   every geometry correction below: max 46 dies at 21.92 mm reach with aspect 3, and 42 with aspect ≤ 2.5 [model,
   evaluator with `d2d_tbps_per_mm=0.896, units_per_chip=38, chips=16`].

All three stay above the GDDR7 survivor's 0.559 before design cost. Section 5 covers what happens after design cost.

---

## 2. Blockers (mechanism and quantitative effect)

### B1. Reach counted centreline-to-nearest-edge, not bump to bump with assigned ports (placement; the survivor fails)

- The evaluator's `floorplan()` (search/device.py ~L171–215) tests the distance from a DRAM die's facing edge to the
  *nearest point* on the logic edge. It does not assign each die to a distinct port window on the logic die. The UCIe
  standard-package reach of 25 mm is a bump-to-bump channel length [vendor spec, UCIe 1.1 §1.5/§5.7.3.1, locator in
  EXP18 note]. The x32 reference bump field is 1.143 mm wide and **1.54 mm deep at 110 µm pitch** [paper, Das Sharma
  et al., arXiv 2510.06513, §IV.E: "UCIe-S has an area of 1.143mm (die-edge) x 1.54mm (depth) at 110 um bump-pitch for a
  x32 link"]. The same authors write that stacking more UCIe-S modules is possible "since it can handle a channel reach of
  25 mm, still leaving an ample 22mm for routing" [paper, ibid., Discussion]. So the co-author of the standard
  budgets about 3 mm of the 25 mm for the bump-field depth at the two ends.
- EXP18's own port assignment (45° paths, 12 windows per side) gives a worst centreline of 24.19 mm (v4.2 footprint)
  and 24.60 mm (x32 reference footprint). From `package_audit.json` route lists, the number of the 48 assigned routes
  longer than 25 mm − set-back is [model, my count]:

  | Set-back (mm) | 0 | 1.0 | 1.54 (one bump-field depth) | 2.0 | 3.08 (both depths) |
  |---|---:|---:|---:|---:|---:|
  | v4.2 footprint | 0 | 2 | 4 | 4 | **10** |
  | x32 reference footprint | 0 | 4 | 4 | 6 | **10** |

  The ring geometry has only 2 spare slots (50 for 48 dies). At the 3.08 mm set-back that Das Sharma et al.'s "22 mm"
  implies, the evaluator's own `floorplan()` with reach 21.92 mm places at most **46 dies** with the x32 reference
  areas (681.1 mm² logic, 81.7 mm² DRAM). The 48-die survivor therefore fails. These figures still ignore
  length-matching meanders and via transitions, which only make it worse.
- Effect: the survivor becomes 46 × 13 at 0.721 [model].

### B2. DRAM die aspect ratio 3:1 lies outside the evaluator's own stated basis (placement)

- `floorplan()` picks aspect 3.0 for the survivor: the DRAM die is 5.10 × 15.29 mm (`package_audit.json`
  geometry). The code comment that justifies the aspect search says "commodity DRAM dies are 1.3–2.5:1 [estimate]",
  yet `ASPECTS` runs to 3.0.
- With `ASPECTS ≤ 2.5`, the maximum placeable dies at 25 mm reach are **43** (x32 reference footprint) and 43 for the
  sister. At 21.92 mm the maximum is **42**. The v4.2-footprint survivor still places 51 at 25 mm (aspect 1.5,
  96.3 mm package side) but only **42** at 21.92 mm [model, `floorplan()` with patched `ASPECTS`/`REACH_MM`].
- A 3:1 DRAM die is manufacturable in principle. No public commodity DRAM die I know of is that elongated, though, and
  a 15.3 mm die length lengthens on-die global datapaths from the far banks to the PHY. The 120 GB/s column-path anchor
  (GDDR7 class) assumes a conventional floorplan [estimate].
- Effect: 42 × 14 at 0.682 [model].

### B3. 32 GT/s NRZ on a DRAM-process endpoint is undemonstrated (the critical technology assumption)

- In `device.py`, `DRAM_PROCESS_D2D_MAX["standard"] = None` on the reasoning that "GDDR7 dies drive 30–32 Gb/s per pin
  from a DRAM process". GDDR7 reaches 32 Gb/s with **PAM3**, about 21 GBaud (3 bits per 2 symbols) [vendor spec, JEDEC
  JESD239 GDDR7, public summaries]. UCIe-S is **NRZ**, so 32 GT/s means 32 GBaud with a 16 GHz Nyquist frequency, about
  1.5× GDDR7's symbol rate. The fastest NRZ DRAM-process I/O in public is Samsung's 24 Gbps GDDR6, on 1z EUV and
  needing HKMG on the DRAM process [vendor spec, Samsung press release, July 2022,
  https://news.samsung.com/global/samsung-electronics-launches-industrys-first-24gbps-gddr6-dram-to-power-next-generation-high-end-graphics-cards].
  Every public 32 GT/s UCIe-S PHY (Cadence N3P, TSMC/AMD ISSCC 2025, Ayar Labs at 16 GT/s) is on a **logic** process
  [vendor spec / paper, envelope rows `d2d_shoreline_*`]. HBM4 moved its base die to logic for this reason, as
  `device.py` itself notes.
- A DRAM-process UCIe-S endpoint also needs the receiver (forwarded-clock deskew, per-lane training, termination at
  > 16 GT/s) and the D2D adapter/flit logic built from DRAM-process transistors. The envelope's own coupled rule puts
  these at about 3× slower and about 10× less dense.
- Spec-conforming fallbacks at 120 GB/s per die: 24 GT/s needs 3 x16 modules, and the reference supports only 1, 2 or
  4 per link, so 4 modules. 16 GT/s needs 4 modules. Both need 2.286 mm of edge per die, an effective
  0.84–0.896 Tb/s/mm (EXP18 module table, confirmed). A 24 GT/s x32 port at 90 GB/s per die does worse (best 0.640,
  46 × 16) [model, my sweep].
- Effect: the best spec-conforming, demonstrated-rate design is about **0.674** (38 × 16 at 0.896 Tb/s/mm) [model].

### B4. The 14 kW provisioning margin is consumed by link-energy accounting (feasibility edge, small value effect)

The provisioned power is 13.781 kW at the unfavourable energy inputs. `link_pj` is interpolated by density only, so at
1.79 Tb/s/mm it is 1.0 pJ/bit **in every scenario**. The unfavourable case adds nothing to it. Peak payload is
74.88 TB/s = 599 Tb/s, so each 0.1 pJ/bit is 60 W. Items that the model does not charge:

| Item | Basis | Added W |
|---|---|---:|
| DRAM standby 0.1 W/die | EXP18 estimate | +62 |
| Raw vs payload (1/0.9375) | UCIe 4.0 "up to 93.75 %" data efficiency | +40 |
| Idle return direction at p = 0.15 of peak power | [paper] Das Sharma et al. §IV.E: unused lane groups consume "p fraction ((p = 0.15) of peak power" | +90 |
| **Subtotal at 1.0 pJ/bit** | | **13.97 kW**, i.e. 30 W margin |
| 1.25 pJ/bit per raw bit (EXP18's UCIe Table 1-3 reading) instead of 1.0 | [vendor spec per EXP18; I could not open the table publicly in time] | +200 to +260 → **≈14.2 kW, over the cap** |
| DRAM-process endpoint penalty (half the link energy at the DRAM end, 1.5–2× there) | [estimate] | +150 to +300 more |

The fixed 48 × 13 design is therefore provisioning-infeasible under any accounting that charges the raw rate, the idle
return direction and a 32 GT/s energy target. The value effect is small: 46 × 13 (13.33 kW provisioned) at 0.721 holds.
An extra 0.4 kW costs about $2.5k over four years on a $268k four-year cost (≈1 %).

### B5. Large-substrate cost and physical risk are not priced (cost; moderate)

- `silicon.package_usd` is $30/55/95 for an "organic FCBGA ... packaged 150 mm² N4 part" (`data/chassis_inputs_v3.yaml`
  L72). The survivor's substrate is ≈ 90.6–92.7 mm square (8,200–8,600 mm²) and carries ≈ 4,224 high-speed signal
  conductors (EXP18 count, confirmed below). It needs at least 4 signal layers for the UCIe ports (UCIe 1.1 Figs 5-35/5-36,
  EXP18) plus reference planes and power for an ≈ 885 W package (provisioned, `package_audit.json`). That implies a
  build-up count of the large-GPU class. The `$4/die × 48` attach adder ($192) is the only scale term.
- The existing S3 sensitivity (+$300/+$1,000 per package, [estimate]) gives 0.713/0.659, and 0.576/0.541 with mid NRE
  at 5,000 boxes. I cannot bound substrate price better from public data. Large-ABF price quotes are not public at
  line-item level, so this needs a vendor quote or a public teardown.
- Warpage and coplanarity of a ≈ 91 mm organic package carrying 1 large die and 48 thin dies, plus BGA/LGA attach of
  that package to the board, are unquantified risks. Industry interest in glass-core substrates for packages ≳ 100 mm
  is a public signal that this is near the edge [estimate, from public trade press; no number used].

### B6. The 120 GB/s per-die peak leaves zero framing margin (performance; absorbed by η = 0.62)

- x32 at 32 GT/s carries 128 GB/s raw per direction. 120 GB/s of payload needs 93.75 %, which equals the UCIe 4.0
  "up to 93.75 %" figure exactly [vendor spec, UCIe 4.0 white paper pp. 2–4]. In the Das Sharma optimized CXL.mem flit
  (15 of 16 slots carrying G-data), read-response headers still occupy slots under mixed traffic. A realistic
  read-stream payload is ≈ 88–93.75 % → **112–120 GB/s** [estimate].
- DRAM refresh: DDR5-class 16 Gb all-bank refresh is tRFC ≈ 295 ns per tREFI 3.9 µs ≈ 7.6 % [vendor spec, JEDEC
  JESD79-5 public timing tables]. That doubles at > 85 °C, which matters because the DRAM sits next to an ≈ 0.8 kW logic
  die. Same-bank/per-bank refresh hides much of it. A sustained column-path delivery of ≈ 0.9 × 120 ≈ 108 GB/s is a fair
  [estimate].
- Command/address and write traffic travel on the otherwise idle logic→DRAM direction and cost no read bandwidth.
  Skew is trained out (forwarded clock per module). It costs routing length (B1), not bandwidth.
- The performance model applies the attained-memory efficiency η = 0.62 (`evaluator.SETTING`) to 120 GB/s, i.e.
  74.4 GB/s attained. That sits well below both the ≈ 108 GB/s DRAM and the ≈ 112–120 GB/s link limits, and η was
  measured on HBM, which already pays refresh and protocol costs. **I judge 120 GB/s per die plausible as a peak label at
  32 GT/s x32, with no margin.** It is not plausible at 24 GT/s on x32 (≤ 90 GB/s payload).

### Checks that passed (the EXP18 arithmetic is correct)

- **Signal counts are wire counts.** UCIe-S per x16 module per direction has 16 data, 1 valid, 1 track and a
  differential forwarded clock (2 wires). Sideband is data plus clock per direction. So an x32 port carries 64 data,
  8 clock wires, 4 valid, 4 track and 8 sideband = 88 conductors, matching `X32_SIGNALS`. The standard package has no
  repair lanes [paper, Das Sharma et al. §II: "N single-ended, unidirectional ... differential forwarded clock per
  direction"]. The totals of 3,072 data plus 1,152 other conductors are correct.
- **The 3-module arithmetic.** Multi-module aggregation of 1, 2 or 4 modules is what the reference supports. EXP18
  correctly rounds 3 up to 4 for a single aggregated link. A "3-module" link would need separately scheduled links and
  a custom proof, as EXP18 says.
- **Square vs rectangular logic die.** I verified the arithmetic: 24.24 × 33 mm gives a perimeter of 114.5 mm, 97.31 mm
  usable at 0.85, against 110.32 mm required at 0.9 Tb/s/mm, so 96.4 % would be needed. A larger edge fraction is not
  realistic with these PHYs. Each corner loses about one PHY depth on both adjoining edges, 4 × 2 × 1.54 ≈ 12.3 mm of a
  ≈ 102 mm perimeter, so ≈ 88 % is a hard ceiling *before* any edge reserved for clock/PLL, test, JTAG or power entry.
  0.85 is reasonable and ≥ 0.9 is not defensible [estimate]. Power rails enter through area bumps, so edge use does
  not block power delivery. 885 W at ≈ 0.75 V is ≈ 1.2 kA over ≈ 540 mm² of non-PHY bump field, ≈ 0.07 A per power
  bump at 130 µm pitch, which is fine [estimate].
- **Logic vs DRAM PHY area, derived separately.** Logic side per die: 1.143 × 1.54 = 1.76 mm² (reference), against
  1.07 mm² in the v4.2 mid model, so +33 mm² per logic die over 48 ports. DRAM side: 5.5 × 1.76 = 9.7 mm² per die
  (reference) against 5.9 mm² modelled, or +3.8 mm² (+5 % die area). EXP18's 681.1/81.7 mm² x32-footprint case
  captures both. For the survivor the logic die is area-limited, not edge-limited (62.8 mm of 101.8 mm perimeter used,
  62 %). For the sister it is nearly edge-limited (84.7 of 103.8 mm, 81.6 %, against the 85 % cap and the ≈ 88 %
  corner ceiling).
- **Energy, logic vs DRAM end.** No public source splits UCIe-S energy by endpoint, and no DRAM-process UCIe PHY
  energy is public. The bound available from public data is the logic-process pair: 0.52 pJ/b at 0.448 Tb/s/mm
  (JSSC 2026, abstract) up to the UCIe target at 32 GT/s. The DRAM-end penalty is an [estimate] until silicon exists.
- **Attach yield.** 0.998^48 = 0.908 (mid) and 0.995^48 = 0.786 (high) are reasonable for mass-reflow C4 attach plus
  KGD escapes. At-speed (32 GT/s) wafer-level KGD test of the UCIe port is the harder part. With 0.995 per die the
  survivor scores 0.692 (0.562 with mid NRE at 5k boxes) [model].

---

## 3. Evaluator corrections I can state quantitatively (proposals only, not applied)

Before any of these is applied, the existing EXP14 rankings must be preserved, as the brief requires. Each one only
removes candidates or lowers scores for the custom-DRAM family. None of them changes a GDDR7 score.

| # | Correction | Specification | Effect on survivor [model] |
|---|---|---|---|
| C1 | Bump-to-bump reach with assigned ports | `REACH_eff = 25 − depth_logic − depth_dram`, with depth = 1.54 mm for x32 stacked at 110 µm (→ 21.92 mm). Path measured to each die's assigned port window (as EXP18's assignment does), not to the nearest edge point. | 48 → max 46 dies; 0.739 → 0.721 |
| C2 | Aspect bound consistent with the stated basis | `ASPECTS = (1.0, 1.5, 2.0, 2.5)` | with C1: max 42; 0.682 (42 × 14) |
| C3 | Discrete UCIe modules | Edge per die = 0.5715 mm × modules, modules ∈ {1, 2, 4} x16 at rates {16, 24, 32} GT/s; payload ≤ 0.9375 × raw; PHY depth 1.54 mm (not 0.6/1.0/1.5) | removes continuous densities such as 1.2 Tb/s/mm (the sister); survivor area 648 → 681 mm² |
| C4 | DRAM-process rate cap on standard package | Base envelope: NRZ ≤ 24 GT/s (Samsung GDDR6 24 Gbps, 2022) with C3 ⇒ 120 GB/s per die needs 4 modules; 32 GT/s allowed only in a stretch scenario | best ≈ 0.674 (38 × 16 at 0.896) |
| C5 | Link energy per raw bit, both directions, scenario-dependent | `P_link = E × raw_rate × (1 + 0.15)` (idle return direction, p = 0.15 [paper]); E high ≥ 1.25 pJ/b at 32 GT/s per the UCIe target that EXP18 cites; add 0.1 W/die standby | 48 × 13 provisioning-infeasible (≈ 14.0–14.2 kW); 46 × 13 fits |
| C6 | Large-substrate cost term | `package_usd += f(substrate side, layers)`; until sourced, +$300/+$1,000 per package as low/high | 0.713 / 0.659 (no NRE) |
| C7 | Price-basis consistency (favours custom) | The custom die is priced at $59.5/GB mid (DDR5 $2.9/Gb × 8 × 1.72 area × PHY × 1.25 premium × attach yield), but GDDR7 at the same 0.25 Gb/mm² density is $15/GB mid (`chassis_inputs_v3.yaml` L36). One of the two is inconsistent. | would *raise* the custom score; recorded for honesty |

Combined C1–C6 (C4 binding), my best estimate for this family is **≈ 0.67 before NRE**, or **≈ 0.53–0.55 with mid NRE
at 5,000 boxes and a +$300 substrate premium**.

---

## 4. What can be bounded from public data and what needs layout or PHY characterization

**Bounded from public data now:**
- Module geometry: 1.143 × 1.54 mm per x32 at 110 µm. Wire counts. Supported aggregation of 1, 2 or 4 modules.
  Payload ceiling 93.75 % (UCIe 4.0). The 25 mm reach and its ≈ 3 mm consumption by bump-field depth (Das Sharma et al.).
- Placement counts under C1–C2 (this report). Logic edge-use ceiling ≈ 88 % from corner keep-outs. Exposure-field
  limit 26 × 33 mm.
- DRAM-process I/O precedent: NRZ 24 Gbps (GDDR6), PAM3 32 Gbps (GDDR7). Nothing public at 32 GBaud NRZ.
- Idle-lane power fraction (p = 0.15, Das Sharma et al.) and the provisioning arithmetic.
- Refresh overhead from JEDEC timing.

**Needs layout, PHY characterization or quotes:**
- A routed stack-up: the layer count actually needed to pass ≈ 2,992 conductors of 34 outer ports under the 14
  ring-0 dies, with reference planes, via keep-outs under DRAM power bumps, length matching within each port, and
  crosstalk at 32 GT/s over 22 mm on ABF. Only this can show whether 4 signal layers suffice or 6–8 are needed, and
  hence substrate cost and yield.
- Insertion loss and crosstalk of a 22–25 mm, 32 GT/s ABF channel passing under another die, against the UCIe-S
  channel mask.
- A DRAM-process UCIe-S transmitter and receiver: achievable rate, energy (pJ/bit) and area (whether the 5.5× factor
  holds). This is the single most valuable measurement.
- Package warpage/coplanarity and board attach for a ≈ 91 mm package. Thermal coupling of 48 DRAM dies to an ≈ 0.8 kW
  logic die, and the resulting refresh rate.
- Large-substrate price and yield (vendor quote or public teardown).
- At-speed KGD test strategy and its escape rate.

---

## 5. The single assumption most likely to erase the modelled value advantage over GDDR7 after design cost

The relevant comparison is with mid NRE at 5,000 boxes ($330M custom vs $200M commodity, `tools/s3_sensitivity.py`):
survivor **0.593** vs GDDR7 **0.474**, a 1.25× margin [model, `results/EXP14/s3_best_*.json`]. No single geometry,
power or yield correction erases it on its own:

| Change (mid NRE, 5,000 boxes) | Custom score | vs GDDR7 0.474 |
|---|---:|---:|
| As modelled | 0.593 | 1.25× |
| 46 × 13 (C1) | 0.575 | 1.21× |
| 42–44 × 14 (C1 + C2) | ≈ 0.57 | 1.20× |
| Attach yield 0.995 | 0.562 | 1.19× |
| **16 GT/s fallback, 38 × 16 (C4)** | **0.547** | 1.15× |
| C4 + $300 / $1,000 substrate premium | 0.530 / 0.493 | 1.12× / **1.04×** |
| C4 + custom-die premium 2.0× (instead of 1.25×) | 0.470 | **0.99×** |

**The assumption I would name is that a DRAM-process die can terminate a UCIe-S x32 link at 32 GT/s NRZ (1.79 Tb/s/mm)
within the energy and area modelled.** It is the one input with no public precedent (B3). It is binary: without it the
spec-conforming design loses ≈ 9 % of value through more chips, which the evaluator's power-of-two parallel layouts
favour at 16 chips. It also removes the cushion that the other unpriced items (large substrate, NRE split, die premium,
attach yield) would otherwise eat. With it gone, a +$1,000 package premium leaves a 4 % margin, which is within model
error, and a 2× custom-die premium erases the margin entirely. If it holds, the advantage survives all the corrections
I could quantify. One caveat: C7 runs in the opposite direction, since the custom die is priced about 4× GDDR7 per GB
at the same density, so the GDDR7 baseline may be underpriced relative to it, or the custom die overpriced.

---

## 6. Novelty remarks on the interface

- **Direct UCIe-to-DRAM and asymmetric read-heavy UCIe are prior art.** Das Sharma, Choudhary, Onufryk and Pelt
  (Intel/AMD, arXiv 2510.06513, Oct 2025) propose UCIe directly to memory dies, LPDDR6 and HBM3/4 protocol mappings,
  and explicitly an **"Asymmetric UCIe", where each direction has different width, for direct connect to memory die**.
  They also propose running the PHY at a multiple of the DRAM rate, and per-lane-group power gating (p = 0.15). A
  "new read-heavy asymmetric mode" would therefore not be novel. At most a specific lane split or flit format could be,
  and that needs a claim-level comparison. Their text also says these interfaces exist partly "to be compatible with
  DRAM processes". So the authors themselves treat the DRAM-process endpoint as the open problem, not as solved.
- **UCIe 4.0 (Nov 2026)** standardizes a memory protocol between compute and memory *logic* dies with up to 93.75 %
  efficiency (EXP18 citation). It does not settle a DRAM-process PHY.
- The Intel XBM patent embodiment (US20260191095A1, cited by EXP18) and HBM4 custom base dies cover logic-fronted
  DRAM.
- **What may remain distinctive** is the system choice: dozens (≈ 40–48) of flat, single-die, direct-attached DRAM
  dies per decode ASIC on one organic substrate at 25 mm reach, sized at the chassis level against a GPU server. That
  is an architecture and economics claim, not an interface invention. Before calling it novel, I would also check
  wafer-scale or many-die memory-on-substrate proposals and the Eliyan NuLink "memory on standard package" material
  (envelope frontier row), which I did not have time to read.

### What would justify each proposed rule (brief question 4)

- **Discrete pack-and-escape rule (C1–C3):** already justified by public data (UCIe module table, Das Sharma's
  22 mm statement). Exact layer counts need one routed reference port pair under an inner die.
- **DRAM-process restriction (C4):** justified now by the absence of any public ≥ 32 GBaud NRZ DRAM-process I/O. It
  would be lifted by a published DRAM-process UCIe-S PHY (paper or product) at the needed rate and energy.
- **Read-heavy asymmetric mode:** justified as a modelling option only if it follows Das Sharma's asymmetric UCIe
  (bump-equal density, so it gains through lane allocation, not density). It must not be counted as a novelty, and it
  still requires the same DRAM-process PHY rate.

_Report complete, 2026-12-06._

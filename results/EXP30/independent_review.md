# EXP30 independent adversarial review: the 2×2 split-logic custom-DRAM design (2026-12-06)

Reviewer: a fresh, independent agent (Claude Opus 5.5) with no earlier project context. I edited no file in the repository
except this one and committed nothing. Every alternative score below comes from in-memory patches of `search/device.py`
and `search/evaluator.py`, loaded from a scratch module and run as one niced process at a time. The scratch scripts were
in the session scratchpad (`patches.py`, `run1.py`–`run5.py`). Each patched rule is specified below precisely enough to
re-implement.

**Terms.** A *chiplet* is one of the k logic dies the chip's logic is split into. The *outline* is the rectangle the
chiplets form together. The *seam* is the boundary between two neighbouring chiplets. A *port window* is the strip of
logic-die edge that holds one DRAM die's UCIe-S link (four x16 modules, 2.286 mm at 16 GT/s). *Reach* is the evaluator's
21.92 mm centreline limit (25 mm bump to bump, less 1.54 mm of bump field at each end). *Score* is chassis tokens/s per
four-year dollar ÷ HGX B300's, the geometric mean over the four search workloads. *Grid* means a plain sweep, not a search.

**Reproduction.** `nice python3 -B` on the EXP30 winner (`2x2`, 16 GT/s, 48 dies × 16 chips, 225 FLOP/byte) gives 0.6451.
Held-out workloads give 0.5939, high prices 0.4135, and mid design cost at 5,000 chassis 0.544. The package is 93.36 mm
square (8,716 mm²) with worst centreline 21.504 mm, area growth 1.04 and DRAM die aspect 2.0. Together these match
`results/EXP30/analysis.json` exactly [model, evaluator v5.1 at `a3c553c`].

---

## Verdict

**Buildable with named changes, and the "lead family" ruling does not survive them.** As modelled, the 93 mm package
cannot be built: the evaluator's floorplan places a DRAM port window across the seam between two chiplets, on all four
faces. The design also passes only because a ring-0 DRAM die clears the SerDes edge by 0.12 mm, and its 48 dies fill
exactly the 48 ring slots. Once ports must lie on one chiplet (R1), the same design needs DRAM dies of aspect 2.5 and a
99.7 mm square package. It scores 0.635, and the best 2×2 design in the grid scores 0.642 on a 98.9 mm package. Both
packages sit at the evaluator's 100 × 100 mm limit. Both are also larger than the biggest organic substrate on a public
2026 roadmap (Ibiden's 90 × 90 mm). With R1 and the smaller fixes R4–R5, the best design scores **0.632**. Capping the
package at the 2026 public frontier (R2) lowers the best to **0.615**, a 1×2 split exactly at the bar. The score's largest
sensitivity is the large-substrate premium, which the code charges at mid and which I judge conservative against public
anchors. Doubling it gives 0.574–0.585; halving it gives 0.638–0.659.

My best estimate of the corrected score is **0.62 (range 0.57–0.66)**, against the 0.615 bar. On held-out workloads it is
0.566–0.582, against 1.10 × GDDR7's held-out 0.523 = 0.576. The separation the ruling claims is therefore 0–3%, smaller
than the substrate-price uncertainty alone. I would re-rule EXP30 as **"seed, not separated from GDDR7" in the base
envelope**, and as "lead" only under a stated 2027–28 substrate-size stretch.

---

## Per-question findings

### Q1. Package buildability and substrate charge

**Size: doubtful.** The modelled package is 93.4 mm square, and 99–100 mm once R1 is applied.

- Ibiden's public roadmap puts its leading-edge substrate at 90 × 90 mm in 2026, 110 × 110 mm in 2028, and 130 × 130 mm
  from 2030. Its build-up count is 10-X-10 in 2026 [vendor spec, as reported by Tom's Hardware, 2026,
  https://www.tomshardware.com/tech-industry/semiconductors/the-state-of-abf-substrates-in-data-center-silicon-in-2026-solving-the-supply-crunch-and-material-wall-beneath-every-ai-accelerator].
- The largest organic package I could confirm in production is Intel Xeon 6900P (Granite Rapids-AP), 104.5 × 70.5 mm,
  about 7,370 mm², carrying 5 dies [vendor spec, Intel community answer,
  https://community.intel.com/t5/Intel-Xeon-Processor-and-Server/Physical-dimensions-of-Intel-Xeon-6979P-processor/m-p/1674658].
- So 8,716 mm² is about 18% more area than the largest shipping organic package, and about 8% more than Ibiden's 2026
  leading edge. The 9,800–9,950 mm² packages that R1 implies are a 2027–28 class part.

**Warpage: doubtful, not quantified.** Intel data shown at NEPCON Japan (January 2026) report about 50 µm of warpage for a
78 × 77 mm ABF package [vendor data, secondary report in the same Tom's Hardware search results; not independently
verified]. If warpage scales with the square of the size, 93–100 mm gives about 70–85 µm [estimate]. That is large
against 110 µm-pitch first-level bumps on 48 thin DRAM dies spread over the whole substrate. Trade press puts the loss of
usable flatness for organic cores at about 100–120 mm per side [secondary, same article]. Stiffeners and low-CTE cores
make this an engineering risk, not a proven blocker. No public package of this size carries a die field this dense.

**Layer count: holds at the reference density.** Four x16 modules per DRAM die is 4 × 44 = 176 conductors, using the
EXP18 count of 88 per x32 port, which the earlier review confirmed [model]. For 48 dies that is 8,448 conductors. Each
face carries 12 ports, so 2,112 conductors leave about 28 mm of strip, roughly 75 per mm of logic edge. That equals the
density of the UCIe-S x32 reference (88 conductors in 1.143 mm, 77 per mm) [vendor spec, UCIe 1.1 Table 5-1 via EXP29].
So the escape at the logic edge is the spec's reference case. EXP18 reads that case as needing at least 4 signal layers.
Past ring 0, the 8 ring-1 links per face (1,408 conductors) thin out to about 40 per mm under the ring-0 dies, which
fits in the same layers. The stack-up implied, about 4–6 signal layers plus reference and power planes, is the 10-X-10
class Ibiden lists for 2026 [estimate]. Only a routed reference port under an inner die can settle this.

**Attach yield and known-good-die test: holds, with one omission.** Fifty-two flip-chip dies on one organic substrate
has no public precedent in pure organic packaging. The nearest high-count precedent is Ponte Vecchio, with 47 active
tiles, but it uses EMIB and Foveros, not plain flip-chip [vendor spec, IEEE Spectrum,
https://spectrum.ieee.org/intel-s-exascale-supercomputer-chip-is-a-master-class-in-3d-integration]. The code scraps the
whole package with probability 1 − 0.998^48 = 9.2% at mid, which is reasonable. It omits two things for the four logic
chiplets: their attach yield, and their at-speed known-good-die test. These are small; R5 covers them.

**Substrate charge: plausible to conservative.** The code charges, per package at mid:

| Item | Charge |
|---|---|
| Base package, $55 × (1 + 0.5 × 3) | $137.5 |
| Die attach, 48 × $4 | $192 |
| Large-substrate premium, (8,716 − 2,500) mm² × $0.110 | $685 |
| **Subtotal** | **$1,015** |

All of it is divided by the attach yield 0.998^48 (× 1.101) and then by the 50% silicon margin. The package therefore
costs $2,233 of the chip's $3,408 price, about 8% of the chassis price [model].

The one public line-item anchor I found is Morgan Stanley's estimate (via a news aggregator) that the Rubin GPU's ABF
substrate rises from about $100 to about $200 [analyst estimate, secondary,
https://www.itiger.com/news/1188068712]. A 2015 CPU substrate in a ~40 mm package cost $40–55
[analyst, https://www.wing.vc/content/the-abf-substrate-bottleneck]. Against these, $820 of substrate for a 93 mm,
10-X-10 part is at or above the plausible top. This is the line the score is most sensitive to: ×2 gives 0.599 and ×0.5
gives 0.671 for the winner [model].

### Q2. Reach and floorplan

**Seam handling: wrong.** `_ports_floorplan_rect` treats the 2×2 outline as one square die. It spreads 12 port windows
at an even 2.335 mm pitch over the face's usable strip (0.85 × 35.29 mm, less 1.98 mm of SerDes reserve), ignoring that
each face is two chiplet edges.

- Port 7 on every face sits at −0.97 … +1.32 mm, across the seam at x = 0 [model]. A UCIe-S bump field cannot be split
  across two dies.
- A chiplet edge also loses its own keep-outs at the seam corner, where the die-to-die PHY occupies the inner edge. The
  0.85 usable fraction was set for a monolithic face with two corners, not for two chiplet edges with four corners.

**Fragility: the 4% growth works by coincidence.**

- With aspect-2.0 DRAM dies (6.76 × 13.52 mm), ring 0 holds floor(35.29 / 7.76) = 4 dies per face and ring 1 holds 8. That
  is 48 slots for 48 dies, with no spare.
- The fourth ring-0 die ends 0.12 mm short of the SerDes reserve. At growth 1.00 it overlaps the reserve, a slot is lost,
  and placement fails. So 1.04 is simply the first step at which that die clears.
- The worst centreline (21.50 mm) leaves 0.42 mm of reach. The centreline metric does not count the extra length of the
  outer lanes of a 2.29 mm-wide bundle on a 45° route. That is about 0.4 × the half-width per bend, roughly 0.5–1 mm over
  two bends [estimate]. The winner fails a 0.5 mm margin (R6).

**With seams respected (R1), the winner becomes a different package.** R1 is applied with the most generous reserve
placement I could justify: SerDes reserve at either end of each segment, split equally or put on one segment, with the
best option kept. Then:

- Aspect 2.0 never places again (up to growth 1.30).
- The winner places only with aspect-2.5 dies at growth 1.04. Its worst centreline is 21.66 mm and its package
  99.7 × 99.7 mm (9,948 mm², 52 mm² under the 10,000 mm² limit). It scores 0.6354 [model].
- A stricter seam rule (usable strip per chiplet edge = s − 2 × 1.54 − 0.029 s, the monolithic 0.85 decomposed into
  corner keep-outs plus 2.9% other) needs growth 1.16 and a 101.7 mm package. That fails the 100 × 100 mm limit.

**Die-to-die region: holds.** Sibling edges carry no DRAM ports by construction, since the outline has no internal faces.
The die-to-die allowance f does not change the score of this pad-limited design. The model sizes the outline from edge
length, √(A(1 + f)) = shore / (4 × 0.85), so a larger f shrinks A, and the outline and silicon cost stay the same.
Physically this is reasonable here: the chip has about 564 mm² of circuitry (60 base + 169 PHY + 11 SerDes + 324
compute) in 1,245 mm² of chiplet silicon, so the inner-edge PHYs fit in whitespace [model]. Setting f = 0.20 at mid gives
0.6451, unchanged.

### Q3. Chiplet cost

**The Poisson-per-chiplet plus assembly rule: holds.** The rule's 48% over-charge against Chiplet Actuary for four
chiplets is about $25 per package on a delta of about $53 [model, EXP27]. That is about 0.3% of score, in the
conservative direction.

**Under-charged items, all small:**

- No attach yield for the 4 logic chiplets (0.998^4, about $15 of package plus die).
- No wafer-level or at-speed known-good-die test for the chiplets. I take $10 per chiplet [estimate].
- No split-specific design cost. EXP27's Chiplet Actuary gives +$17.5M for 2×2, about $3.5k per chassis at 5,000
  chassis, about 1% of four-year cost. It is not in `nre_adjusted`.
- R5 folds the first two into `SPLIT_ASSEMBLY` = 0.83 (instead of 0.5). The winner moves from 0.6451 to 0.6412 [model].

**Not needed:**

- A bridge or interposer. At 10% crossing traffic each chiplet needs about 2.6 mm of die-to-die edge [model]. Even under
  fully interleaved memory (Q4), each sibling edge needs about 0.72 TB/s per direction against about 0.79 TB/s of
  UCIe-S payload at 16 GT/s on 15 mm [model], so organic still suffices. Logic-to-logic links could also run 32 GT/s.
- Extra substrate layers beyond the premium already charged (Q1).

### Q4. Die-to-die energy and traffic

**What each chip computes** [model, `model/chassis.py evaluate` on the winner]:

| Workload | Layout | Batch per chip | Step time |
|---|---|---|---|
| DeepSeek-V3 | Expert parallel over all 16 chips with data-parallel attention | 457 / 16 ≈ 28.6 sequences | 48.8 ms: attention 20.5, non-expert weights 4.8, experts 6.4, communication 7.0, fixed 9.0 ms |
| Qwen3-235B | Same as DeepSeek-V3 | | |
| Llama-3.1-70B | Tensor parallel 2 × 8 groups | | |

**Cross-chiplet traffic with a placement-aware runtime: 10% holds and is conservative.**

- Weights are sliced by output columns so each chiplet reads only its own dies, and experts are split 4 per chiplet.
- The attention core runs split-K. Each chiplet attends over the KV slice in its own dies and exchanges only partial
  results.
- Activation exchanges for DeepSeek-V3 are 57 tokens × 7,168 × 2 B × about 4 per layer × 61 layers ≈ 0.2 GB per step.
- The partial attention outputs (128 heads × 512 latent × 4 B per token) are about 0.9 GB per step, ¾ of which crosses.
- Against about 113 GB of memory reads per chip per step (31.7 ms × 5.76 TB/s × 0.62), that is about 0.8% [estimate].
- So a purpose-built decode runtime crosses about 1%, and the evaluator's 10% mid over-charges.

**Under a uniform-memory runtime: about 75% crosses.** If the chip presents its 48 dies as one interleaved address space,
as multi-die GPUs do, 3 of every 4 bytes cross. NVIDIA provisions a 10 TB/s die-to-die link for 8 TB/s of HBM on B200
for exactly this reason [vendor spec,
https://www.nvidia.com/en-us/data-center/technologies/blackwell-architecture/]. A 2×2 split does not force this; the
software choice does. Standard serving stacks (vLLM, SGLang) would need NUMA-aware kernels to avoid it.

**Energy: about right at mid, flat across scenarios.** The code charges 2 × 0.5 pJ per crossing bit in every scenario.
The envelope's own standard-package energy (0.52/0.6/1.0 pJ per raw bit at 16 GT/s), with raw/payload and idle-lane
overheads, gives 0.63/0.73/1.22 pJ per crossing bit [model, from `LINK_PJ_RAW`]. So the code is high at mid and low at
the unfavourable end.

**Effects on the winner** [model]:

| Case | Score | Provisioned power |
|---|---|---|
| Envelope-consistent energy at 10% traffic | 0.6453 | 13.66 kW |
| 25% mid / 50% high traffic | 0.6443 | 13.89 kW |
| Uniform interleave 75%, 0.5 pJ | 0.6392 | 13.99 kW |
| Uniform interleave 75%, envelope energy | 0 (infeasible) | 14.1 kW > 14 kW |

The traffic fraction matters for feasibility, not value. It moves the score by at most 1% while the design stays
feasible.

### Q5. Other risks, ranked by effect on the 0.615 ruling

1. **Package-size frontier (R2).** Fifty-two dies on a 93–100 mm organic substrate is beyond the public 2026 leading edge.
   With a 2026 cap the best feasible design is 0.615–0.617, at the bar.
2. **Substrate price.** ±2× on the large-substrate premium moves every candidate by about ±0.03–0.04, more than the
   claimed margin. The direction is probably favourable, since the charge is above the public anchors, but unproven.
3. **Seam geometry (R1).** −1 to −1.5% on score, but it changes the package to about 100 mm, which feeds risk 1.
4. **Selection from a grid.** The winner is the maximum of 276 feasible 2×2 points, and the top ten span 0.618–0.645.
   Its feasibility hangs on two sub-0.5 mm coincidences, so the reported maximum is optimistic by about the spread of
   near-ties. After R1 the 2×2 top three are 0.642, 0.635 and 0.635, on different layouts.
5. **The C7 price basis.** As EXP29 and EXP30 note, it moves either family by more than the gap. This is not specific
   to splits.
6. **Held-out workloads.** The winner is 0.594 against 1.10 × 0.523 = 0.576 for GDDR7, a 3% margin. The corrected 2×2 is
   0.578 (at the bar) and the R2 1×2 is 0.566 (below).
7. **Robustness at unfavourable technology inputs.** The v5.1 winner is feasible there. Both corrected bests are not (the evaluator returns infeasible at high
   inputs), so the corrected lead loses a property the claim relied on.
8. **Small items.** Uniform-memory runtime (power), chiplet known-good-die test, split design cost: each ≤ 1%.

---

## Proposed evaluator corrections (ranked by effect)

- **R1. Port windows on one chiplet** (geometry bug). For a split outline, each face is ns chiplet segments of length
  s = face / ns (1×2: 2, 2, 1, 1; 2×2: 2, 2, 2, 2; 1×4: 4, 4, 1, 1). Each segment has its own usable strip of 0.85 s,
  centred on the segment. A face's ports are divided as evenly as possible among its segments and spaced evenly inside
  each strip. The SerDes reserve sits at a segment end (the corner end or the seam end, equal per segment or all on one
  segment, best kept), and ring-0 slots overlapping a reserve window are removed. Add a test that no port window crosses
  a seam.
  - Effect: the winner goes from 0.645 to 0.635, its package from 93.4 to 99.7 mm, and its DRAM die aspect from 2.0 to 2.5.
  - The grid best becomes 0.642 (2×2, 52 × 16, 200 FLOP/byte, 98.9 mm package) [model].
  - Stricter variant (per-segment usable = s − 3.08 − 0.029 s): winner infeasible; grid best 0.638.
- **R2. Organic package size at the 2026 public frontier.** Standard-package area ≤ 8,100 mm² (Ibiden 90 × 90 mm, 2026)
  and longest side ≤ 105 mm (Granite Rapids-AP, 104.5 mm, shipping). Keep 10,000 mm² as a named 2027–28 stretch, never
  scored in the search.
  - Effect with R1: winner infeasible; best 0.6166 (1×2, 40 × 16, 300 FLOP/byte, 99.7 × 78.9 mm). With R1 + R4 + R5:
    0.6154 [model].
- **R3. Substrate premium band.** Keep `SUBSTRATE_USD_PER_MM2` at mid, but report every lead design at 0.5× and 2× the
  premium, and record the Rubin about-$200 anchor in `assets/prices.csv`. Better still, add a layer-count term once one
  routed reference exists.
  - Effect: ×2 gives 0.585 for the corrected best; ×0.5 gives 0.659.
- **R4. Die-to-die traffic and energy tied to the runtime and the envelope.**
  - Traffic: low/mid/high = 2%/10%/50%. The high end covers a partly interleaved runtime; 75% is a named sensitivity for a
    uniform-memory chip.
  - Energy: per crossing bit, `LINK_PJ_RAW[16][s] × (1/0.9375 + 0.15)`, 0.63/0.73/1.22 pJ, replacing the flat 2 × 0.5.
  - Effect: below 0.1% at mid; provisioned power +0.05 to +0.3 kW. At 75% the winner fails provisioning (14.1 kW).
- **R5. Chiplet attach yield and known-good-die test.** Include the k logic chiplets in the attach-yield exponent and
  add $10 of test per chiplet [estimate]. As a single knob: `SPLIT_ASSEMBLY` 0.5 → 0.83 at k = 4. Add EXP27's
  split design cost (+$14.7M for 1×2, +$17.5M for 2×2) to `nre_adjusted`.
  - Effect: −0.6% on score (0.6451 → 0.6412); about −1% more after design cost.
- **R6. Lane-length margin on reach.** The worst lane of a 2.29 mm bundle on an octilinear route is about 0.5–1 mm
  longer than the centreline. Use 21.42 mm in place of 21.92 mm, or add 0.4 × half the port width per bend.
  - Effect: v5.1 winner infeasible; v5.1 grid best 0.6275. With R1 the best (52 × 16) is unaffected (0.642). With
    R1 + R2 + R4 + R5 the best is 0.6128 [model].
- **R7. Placement margins and diagnostics.**
  - Report the spare slot count and the smallest ring-0-to-reserve clearance. Treat a layout with no spare slot and
    < 0.5 mm clearance as marginal in the ruling, not as a clean pass.
  - Fix `_why_infeasible`, which checks the floorplan without the paid area growth and so reports the wrong cause for
    split designs.

## Corrected score

| Rule set | Best design | Score | Held out | Package |
|---|---|---|---|---|
| v5.1 as is | 2×2, 48 × 16, 225 | 0.645 | 0.594 | 93.4 mm sq |
| R1 | 2×2, 52 × 16, 200 | 0.642 | — | 98.9 mm sq |
| R1 + R4 + R5 | 2×2, 52 × 14, 250 | **0.632** | 0.578 | 98.9 mm sq |
| R1 + R4 + R5 + R6 | same | 0.632 | — | 98.9 mm sq |
| R1 + R4 + R5 + R2 | 1×2, 40 × 16, 300 | **0.615** | 0.566 | 99.7 × 78.9 mm |
| R1 + R4 + R5 + R2 + R6 | same | 0.613 | — | 99.7 × 78.9 mm |
| R1 + R4 + R5, premium ×2 / ×0.5 | 2×2, 52 × 14, 250 | 0.585 / 0.659 | — | 98.9 mm sq |
| R1 + R4 + R5 + R2, premium ×2 / ×0.5 | 1×2, 40 × 16, 300 | 0.574 / 0.638 | — | 99.7 × 78.9 mm |

All rows are [model]. Grid used: units 36–56 in steps of 4, chips 12–20, FLOP/byte 200–300, and 16 GT/s (the v5.1
winners are all 16 GT/s).

**Best estimate: 0.62, range 0.57–0.66.** The low end is R2 with a 2× substrate premium; the high end is no R2 with a 0.5×
premium. Mid design cost at 5,000 chassis gives 0.51–0.53, against GDDR7's 0.474. Under the preregistered rule this sits
at the 0.615 boundary. The ruling should read "not separated" in the base envelope, with the split family kept as the
G5 custom-memory seed. The decisive measurements are a public large-substrate price and size roadmap, and one routed
2×2 seam-aware port field.

### Sources

- Tom's Hardware, "The state of ABF substrates in data center silicon in 2026" (Ibiden 90 × 90 mm 2026 and 110 × 110 mm
  2028 roadmap, 10-X-10 layers, warpage remarks):
  https://www.tomshardware.com/tech-industry/semiconductors/the-state-of-abf-substrates-in-data-center-silicon-in-2026-solving-the-supply-crunch-and-material-wall-beneath-every-ai-accelerator
- Intel community answer, Xeon 6979P package 104.5 × 70.5 mm:
  https://community.intel.com/t5/Intel-Xeon-Processor-and-Server/Physical-dimensions-of-Intel-Xeon-6979P-processor/m-p/1674658
- Morgan Stanley Rubin BOM (secondary), ABF substrate about $100 to about $200: https://www.itiger.com/news/1188068712
- Wing VC, "The ABF substrate bottleneck" (2015 CPU substrate $40–55): https://www.wing.vc/content/the-abf-substrate-bottleneck
- IEEE Spectrum, Ponte Vecchio 47 active tiles:
  https://spectrum.ieee.org/intel-s-exascale-supercomputer-chip-is-a-master-class-in-3d-integration
- NVIDIA Blackwell architecture page (10 TB/s die-to-die link, unified GPU):
  https://www.nvidia.com/en-us/data-center/technologies/blackwell-architecture/
- UCIe module footprint, energy and reach: as cited in `search/device.py` and `results/EXP18/independent_review_2026-12-06.md`.

_Report complete, 2026-12-06._

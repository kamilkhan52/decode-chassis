# EXP43 adversarial review (fresh agent, Fable 5.2, 2026-12-11)

**Verdict: survives with corrections.** The HBM result survives only as a conditional statement ("a B200-class
module sold at about 1.75× its manufacturing cost reaches rough parity in the steady model"), at about 0.93–0.98
instead of 0.997–1.015. The real-traffic numbers do not survive as stated: they are four-workload blends, and on
DeepSeek-R1 alone, the only workload replayed, HBM3E is 0.67 and GDDR7 via chiplets 0.60. The 0.926 for the
40-device variant does not survive. The GDDR7 route's 0.797 / 0.701 rests on an unverified edge estimate.

Method: read the note, `analysis.json`, `hook.json`, the v5.6 code and the fidelity cache; ran short evaluator
calls only (scripts in the session scratchpad, no AISim). All scores are tokens per four-year $ ÷ HGX B300.

## Findings

**1. MAJOR. The "real traffic" score multiplies a four-workload steady score by a DeepSeek-R1-only factor.**
`tools/g5_hook_watch.py:92,112` forms corrected = (four-workload score with the serving term off) × (best layout's
factor), and the factor comes from R1 on two traces (`search/fidelity.py:48`). Turning the serving term off moves only
R1 and Qwen3; Llama and the 128k case are unchanged and were never replayed. R1 alone, same method
(R1 ratio with the term off × factor) [model + sim]:

| Design | Reported | R1 only |
|---|---|---|
| HBM3E best | 0.855 | **0.666** (0.8645 × 0.770) |
| HBM3E two logic dies | 0.887 | 0.660 |
| GDDR7 via chiplets best | 0.701 | **0.597** |
| GDDR7 40-device variant | 0.926 | 0.735 |
| GDDR7 at Navi 31's edge | 0.589 | 0.552 |
| HBM4 best / two dies (rows now in `hook.json`) | 0.818 / 0.863 | 0.610 / 0.688 |

Correction: report the R1 number as the replayed result and label the blend as "R1 factor assumed for the other
three workloads". The research question names R1; on it no route passes 0.70.

**2. MAJOR. The factor 1.115 (0.926) is partly an anchoring artefact.** Three separate effects:
- The denominator is the anchor layout's synthetic goodput in "slowest group" mode
  (`tools/exp31_layouts.py:77,120`). For this design the anchor has 16 groups of 7.7 sequences, a layout the
  evaluator itself rejects (`GROUP_FLOOR = 20`, `search/evaluator.py:94`). Its slowest-mode synthetic is 6–7% below
  its balanced synthetic (2,751 against 2,952 tokens/s on the conversation trace, 3,772 against 4,015 on the tool
  trace); for HBM3E the gap is 0.2–2.6%. Normalised by the balanced synthetic the factor is 1.043 and the score 0.866.
- A factor above 1 here means "another layout beats the anchor at the traces' longer inputs (9.4k and 14.0k tokens
  against 8.2k)", a re-pick gain, not evidence that real traffic helps.
- The 1.115 is then applied to Llama (0.89) and the 128k case (0.90), which have no replay. With the factor on R1 only
  and the other three at their v5.6 steady values the geometric mean is 0.75.
Correction: 0.926 → **0.75–0.87**, R1 alone 0.69–0.74. Picking the best layout per design is fair in principle (an
operator can configure it; the GPU has one layout), and the selection bias is small (top layouts within 1.5–2%), but
the anchor should be a layout the evaluator admits.

**3. MAJOR. Energy is charged on different bases.** `search/evaluator.py:531-532` charges the chassis its mid-input
full-load power (10.95 kW for HBM3E) and B300 its 14 kW rating. The chassis is legal only because its provisioned
power is 13.75 kW. Charged on provisioned power: HBM3E **0.931**, HBM4 **0.939**, GDDR7 via chiplets **0.725**
(−6.6%, −7.5%, −9%). This predates v5.6 but decides a parity claim. The fair fix is typical draw on both sides; until
B300's is sourced, quote both numbers.

**4. MAJOR (route G). The 1.6 mm chiplet edge moves the bottleneck to the chiplet without checking it.**
`data/chassis_inputs_v3.yaml:105`: a 25 mm² chiplet at aspect 2.5 is 3.2 × 7.9 mm with the short side inward. At
3.2 mm pitch the neighbours abut, so each chiplet has 3.2 mm of free outward edge for two x32 GDDR7 interfaces:
1.6 mm per interface, against the project's own 4.5 mm for direct attach and Navi 31's as-built 3.05 mm. That needs
1.9× Navi 31's escape density, with no floorplan. The best design also needs 123.5 mm of edge on two dies of 533 mm²
and has a package yield of 0.53. Correction: score route G at the demonstrated 3.05 mm until a floorplan exists:
steady **0.53**, replay 0.59 (R1 0.55). The 0.797 / 0.701 are an optimistic case.

**5. MINOR to MAJOR. HBM stacks and SerDes are never charged on the same perimeter.** The adjacency rule
(`search/evaluator.py:464-465`) tests stacks × 11 mm against the whole perimeter; `model/chassis.py:121,133` tests
7 mm per stack plus 0.33 mm per lane against 85% of it. Together the best HBM3E design needs 8 × 11 + 64 × 0.33 =
109.1 mm on a 105.9 mm perimeter (701 mm² die): it does not fit. The two-logic-die variant fits (113.5 mm) and can be
laid out as B200 is (stacks on the two long sides, SerDes on the short sides): **0.983**. With the 85% usable share
applied to both, the best legal design I found is 0.947 (10 chips, two dies, 56 lanes). Shipping eight-stack parts put
stacks on two sides only. HBM4 (six stacks) passes.

**6. MINOR. 64 lanes is the language bound, not a sourced limit, and carries 11% of the headline.** HBM3E scores
0.8825 at 32 lanes, 0.958 at 48, 0.997 at 64 (`LIMITS`, `search/evaluator.py:132`); the grid stopped at 32 and the
refinement to 64 was post hoc. Area, edge, 1 W per lane and $32 per lane-link are charged consistently. 6.4 Tb/s per
direction per chip is within shipping practice (Maia 200: 1.4 TB/s per direction). Open items: the 3 × 4 torus has
24 links × 16 lanes = 768 twinax pairs, while the 576-pair tray rule applies to switched fabrics only; wrap links of
0.66 m pass the model's loss budget (14.6 of 28 dB) but have no channel-margin run (EXP40 covered a different torus);
a 0.22 m grid of 3 × 4 is 0.66 m wide, more than a 19-inch tray, so the chips must sit on two levels.

**7. MINOR. GDDR7 placement.** 64 devices fit as one ring on both board sides (about 29–32 per side around an
83 mm package). The note's "as clamshell parts ship" is not a precedent: in the shipping 96 GB clamshell card two
devices reportedly share one 32-bit controller, so bandwidth does not double (Tom's Hardware,
https://www.tomshardware.com/pc-components/gpus/nvidias-rtx-blackwell-workstation-gpu-spotted-with-96gb-gddr7-proviz-gpu-with-a-512-bit-bus).
A dedicated x32 channel per device on both sides at 28 Gb/s, about 3,800 memory signals leaving one package, and
about 190 W of memory on the board's back side per chip are unproven. The 40-device variant has the same risk.

**8. MINOR. HBM specifics.** The interposer limit is not binding (best package 2,003 mm², 2.3 reticles). Thermal load
is B300-like (813 W per chip, 32 W per stack). No public 24 GB HBM4 stack was found (36 GB 12-high and 48 GB 16-high
are announced, https://www.trendforce.com/news/2026-01-09/news-nvidia-demand-fuels-hbm4-race-12-layer-ramps-16-layer-push-by-sk-hynix-samsung-and-micron/);
at 36 GB the HBM4 best re-optimises to **1.004**. HBM output for 2026 is pre-sold
(https://www.theregister.com/2026/02/13/samsung_and_micron_start_shipping/), so the price band understates the
risk for a new buyer; the note's own 1.5× shock gives 0.84.

**9. Context, already disclosed but it is the headline.** The $182k chassis is twelve modules at about $9.8k each
(chip $3,004 plus $6,814 of marked-up HBM). Epoch AI's B200 manufacturing cost is about $6.3k, MI355X sells for
$25–30k, and B300 is priced at its $425k street price. The baseline is strong (45,281 tokens/s measured). The claim is
a margin claim, with no development cost or software charged; at a merchant margin of 0.65 it is 0.81.

**Combined.** HBM3E steady with findings 3 and 5: about **0.92** (0.983 × 0.934). R1 on traces: about 0.62–0.67.
GDDR7 via chiplets with findings 3 and 4: about 0.48–0.50 steady.

## Novelty

The HBM route is not new; products of this shape ship:
- AWS Trn2: 16 Trainium2 chips, each 96 GiB HBM and 2.9 TB/s, joined by NeuronLink in a 2D torus
  (https://aws.amazon.com/blogs/aws/amazon-ec2-trn2-instances-and-trn2-ultraservers-for-aiml-training-and-inference-is-now-available).
  This is the EXP43 HBM design at a third of the bandwidth per chip.
- Microsoft Maia 200: inference-only, 216 GB HBM3E, about 7 TB/s, four chips per tray on direct non-switched links
  (https://blogs.microsoft.com/blog/2026/01/26/maia-200/).
- Google Ironwood: 192 GB, 7.37 TB/s per chip, 3D torus, sold as an inference chip
  (https://blog.google/products/google-cloud/ironwood-tpu-age-of-inference/).
- From recall, not re-fetched: AMD MI355X (8 stacks, switched); Etched Sohu (transformer-only, 144 GB HBM per chip);
  MatX (HBM plus SRAM); Tenstorrent Galaxy (many small chips with GDDR6 on a direct Ethernet mesh, the closest
  product to the commodity-memory chassis); Positron, d-Matrix Corsair and Qualcomm AI200 (LPDDR-class capacity
  memory, no HBM); Groq and Cerebras (SRAM). Papers: LLMCompass (ISCA 2024) proposes bandwidth-heavy,
  compute-light inference designs; Splitwise (ISCA 2024) separates prompt and token phases onto different hardware.

What may be new: (a) memory-interface chiplets used to multiply commodity GDDR7 per compute die (40–64 devices)
for decode. Navi 31 used the mechanism for 12 devices, and Eliyan has proposed PHY chiplets for more memory per
chip, so the mechanism is known and only the scale and purpose are new; it is also the least established part
(finding 4). (b) The quantitative result that score rises with memory per compute chip because attention groups stop
spanning chips. As a design, "mid-size HBM chips on a small torus for inference" is prior art.

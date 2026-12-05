# Search track S1: evaluator design (draft, 2026-12-04, session 4)

Status: design note, written before any code. The S2 preregistrations will fix the budgets. The technology
envelope (`data/tech_envelope.yaml`) is being built by a research subagent; this note assumes its schema
(name, unit, low, high, typical, frontier, tag, sources).

## What a candidate is
A Python program whose `design()` returns a dict. OpenEvolve evolves the code (it can compute values, loop over
options or encode rules), but only the returned dict is scored. Two levels:

**Device level (`device`)**: a memory device the search may invent, described only by parameters that appear in the
envelope:
- cell technology (`dram_1t1c`, `gain_cell_2t0c`, `edram`, `slc_nand`, `xl_flash`), bit density (Gb/mm²) and die
  capacity (Gb);
- banks, subarray rows and columns, row size (B), tRC (ns), internal prefetch;
- interface: width (bits), rate (Gb/s per pin), protocol class (`lpddr`, `gddr`, `hbm_tsv`, `ucie_2.5d`,
  `hybrid_bond_3d`, `serdes`); energy per bit for the array and the IO separately;
- refresh interval and retention; for NAND, page size, tR, planes, read-disturb threshold and P/E endurance.

The evaluator derives everything else and does not trust candidate claims:
- die area = capacity / density + periphery + PHY (PHY area per unit and shoreline per unit from the envelope);
- peak bandwidth per die = min(interface width × rate, banks × row size / tRC × prefetch factor), so the core array
  bandwidth must keep up with the pins;
- cost = DRAM- or NAND-process wafer cost / good dies (Poisson yield on the derived area) + package, with low, mid
  and high values;
- power = (array + IO energy per bit) × bandwidth + refresh;
- lifetime for NAND tiers from the read-disturb refresh rate (Kamil's 2026-12-04 ruling: refresh rewrites consume
  P/E cycles).

**System level (`system`)**: chips (count, FLOP per byte, scale-up lanes), memory tiers (device, count per chip,
role), placement (weights, KV, hot and cold experts, attention offload tier), and the parallel layout's search
space. Built on `model/chassis.py::build` and timed with `model/gpu_step.py`, the same step model as the GPU
baseline, including MTP and the hidden-size overhead scaling (EXP03).

## Score
- Primary: the geometric mean over the *search* workloads of (chassis decode tokens/s per dollar of four-year cost)
  ÷ (HGX B300's), at matched per-user speed. Settings: the "reference" overheads (53 µs per layer at DeepSeek's
  width, 62 % memory efficiency), not the design case. The search must win under sober assumptions, or it is
  not a finding.
- OpenEvolve `combined_score` = that ratio. Every failure scores 0.0 (OpenEvolve's own failure value), and an
  admission hook keeps 0-scored programs out of the islands, as in Vidur EXP102.
- MAP-Elites feature axes (bins of 4): log capacity per chassis (TB) and log cost per unit of bandwidth
  ($ per GB/s). These keep cheap-bandwidth and big-capacity designs alive side by side. A third axis, the fraction of
  bytes on a non-DRAM tier, can be added in S2 if the first runs collapse onto DRAM-only designs.

## Guards against gaming
1. **Envelope:** any device parameter outside [low, high] scores 0. A `frontier` value is allowed only in a
   separately labelled stretch run.
2. **Hard physical limits:** die area ≤ reticle; die perimeter ≥ the summed shoreline of interfaces; power ≤ 14 kW;
   board area ≤ 10 rack units × area per unit; power density per rack unit under the air or liquid limit;
   pins and lanes per package under the envelope; core bandwidth ≥ pin bandwidth.
3. **Derived, not declared:** cost, power, area and bandwidth are computed by the evaluator from envelope
   parameters. The candidate cannot state them.
4. **Held-out set the search never sees:**
   - search workloads: DeepSeek-R1 FP4, Qwen3-235B FP8, Llama-3.3-70B FP8, at 35 tok/s per user, 8k/1k;
   - held-out workloads: Kimi K2, Qwen3.5-397B, gpt-oss-120b; speeds 20 and 75 tok/s per user; 32k context;
   - held-out prices: the low and high price vectors, plus a DRAM price shock (+50 % on DRAM $/GB, as in the 2026
     swings).
   Top designs are re-scored on all of these before S3.
5. **Static guard on the program:** no file, network or subprocess access. Size limit as Vidur (20 kB). Run in a
   fresh process with a timeout.

## Island seeds (S2)
1. HBM GPU-like (one B300-class device per chip, for calibration: should score about 1.0);
2. the LPDDR5X chassis (EXP02 best LPDDR5X design);
3. the GDDR7 chassis (EXP03 fixed design);
4. an attention-tier hybrid (weights on GDDR7, KV on LPDDR5X or CXL DRAM);
5. an HBF or SLC NAND cold-expert tier.

## Open questions, decided here so that nobody has to ask
- Where the evaluator runs: on the Mac (the analytical model takes about 0.05–0.5 s per design and layout search).
  The proposer calls `claude -p` directly (decision 2026-12-04).
- Budget per S2 run: to be preregistered; a starting point is 200 proposals and 4 islands, or about 3–4 h of
  proposer time at four parallel calls.

---

## Implemented v1 (2026-12-04, session 5)
Code: `search/evaluator.py` (system level), `search/device.py` (device level), `search/run_search.py` (OpenEvolve
runner), seeds in `search/seeds/`, tests in `tests/test_search_evaluator.py` and `tests/test_inputs_envelope.py`.

**What differs from the draft above, and why**
- *Inputs:* the evaluator prices and powers designs with `data/chassis_inputs_v3.yaml`, whose values a test pins inside
  the envelope (Plan 3.5). The candidate sets only the pin rate (inside the envelope for its memory type), the device
  count and capacity, FLOP per byte, SerDes lanes and chip count; everything else is derived.
- *Score:* the geometric mean of chassis ÷ B300 **tokens/s per dollar of four-year cost** (capital plus 4 years of power
  and facility at $6,297 per kW, as EXP02/EXP03) on DeepSeek-R1 FP4, Qwen3-235B FP8 and Llama-3.3-70B FP8 at 35 tok/s
  per user, in the reference setting. GPU side: the better of the measured B300 frontier and the model raised by
  DeepSeek's measured ÷ model factor (Qwen3.5: its own factor). Cached in `results/S1/gpu_ref.json`.
- *Device level, first version:* one new organisation only, a **custom DRAM die on a die-to-die link** (UCIe-S class on an
  organic substrate, or UCIe-A class on a silicon interposer). The commodity interfaces (LPDDR5X, GDDR7, DDR5, SOCAMM2) are
  fixed parts at system level. The candidate sets die capacity, bit density (DDR5-class process), bandwidth per die
  (≤ 410 GB/s, the activation-limited ceiling 4 × page / tFAW) and link edge density, all inside the envelope. The
  evaluator derives the edge the link needs on both dies (2 × bandwidth ÷ edge density, because the envelope's density
  counts both directions), checks that it fits on one DRAM die edge, adds PHY area (edge × 0.6/1.0/1.5 mm,
  [estimate]), prices the die by area at the 2026 DRAM $/Gb with a custom-die premium of 1.1/1.25/1.5 ([estimate]),
  takes energy as activation + on-die datapath + link (interpolated by edge density), and adds package cost and the
  package-area limit. NAND tiers, gain cells and near-bank compute are deferred to device level v2. They need the
  lifetime and PIM rules from the envelope's evaluator_rules.
- *Not counted:* design cost (NRE) for the chip and for a custom DRAM die. A custom DRAM die needs a memory maker to
  build it. S3 must state that for any custom-die winner, and the four-year-plus-NRE ratio (EXP03) must be reported.

**Seed scores (reference setting, four-year cost, geometric mean of three models):** GDDR7 chassis (EXP03 GPU-equal
winner at 30 Gb/s) 0.50; LPDDR5X chassis 0.10; custom DRAM die on UCIe-S 0.81 (a lead to be verified in S3, not a
finding). EXP03's fixed 48-chip GDDR7 design is infeasible under v3 inputs (14.7 kW).

**Smoke run:** `results/S1/smoke/`: three iterations, two islands, three real proposals in 17–35 s each; one raised the
GDDR7 seed from 0.50 to 0.53 (40 chips at 350 FLOP per byte). The pipeline works end to end.

**Next (S2):** preregister the first search run (EXP05): four islands (GDDR7, LPDDR5X, custom die on UCIe-S, an HBM-like
seed on UCIe-A), the budget (for example 120 proposals and 3 h), and the held-out re-scoring (`heldout()`) of the top
five before anything is reported.

---

## Evaluator v2 (2026-12-05, session 7)
What changed, and why (each item follows from EXP05, EXP07 or EXP08):
1. **Search workloads:** DeepSeek-V3.2 (sparse attention) at 128k input context, 35 tok/s per user, joins DeepSeek-R1,
   Qwen3-235B and Llama-3.3-70B at 8k (`SEARCH`; `SEARCH_V1` keeps the old three). It is the one workload found so far where
   resident bytes are not all read every step (EXP08), so capacity can pay; without it the search could only ever reward
   cost per unit of bandwidth. GPU side: model-only, raised by DeepSeek-R1's measured ÷ model factor at 8k (EXP08's rule;
   24.8k tok/s per B300 server, reproduced). Held out: V3.2 at 64k and dense R1 at 128k.
2. **Power-provisioning rule (hard):** a design must also stay within 14 kW with every energy input (pJ per FLOP, pJ per bit
   of memory and SerDes, switch and host watts) at its unfavourable envelope value; it is scored at mid inputs. EXP05's
   winners drew 13.8 kW at mid inputs and 17.5 kW at unfavourable ones, so their gain was partly bought with zero margin.
   In practice the mid-input power must stay below about 11 kW. `score(..., provisioning=False)` gives the old rule.
3. **Held-out "launch-day attention":** `heldout()` re-scores the search set with the chassis's decode-attention efficiency at
   EXP07's measured portable-kernel values (0.078 and 0.162; the GPU keeps its fitted TensorRT-LLM-grade 0.318). A design
   that wins only with mature kernels is exposed before S3.
4. **Seeds resized** to meet the rule (old ones in `search/seeds/v1/`): custom die on UCIe-S at 200 FLOP per byte; custom die
   on an interposer with 28 chips at 150 FLOP per byte; GDDR7 with 24 chips and 6 GB devices; LPDDR5X unchanged.
5. **Proposer prompt** now describes the `custom_dram` option (EXP05's prompt listed only the four commodity memories; the
   proposers learned the custom die from seed code only), the provisioning rule and the four workloads.

**Re-scored** (`tools/s1_v2_rescore.py` → `results/S1/v2/rescore.json`; v1 rule / v2 without provisioning / v2):

| Design | v1 | v2, no provisioning | v2 | power at mid / unfavourable energy (kW) | V3.2 128k ratio |
|---|---|---|---|---|---|
| EXP05 best (custom die, 44 chips, 145 FLOP/B) | 1.010 | 0.900 | 0 | 13.8 / 17.5 | 0.64 |
| v1 seed: custom die UCIe-S | 0.866 | 0.729 | 0 | 11.6 / 14.8 | 0.44 |
| v1 seed: GDDR7 (32 × 16 × 2 GB) | 0.530 | 0.421 | 0 | 12.7 / 16.8 | 0.21 |
| v2 seed: custom die UCIe-S (200 FLOP/B) | 0.873 | 0.738 | **0.738** | 9.3 / 11.9 | 0.45 |
| v2 seed: custom die, interposer | 0.523 | 0.399 | 0.399 | 7.7 / 9.9 | 0.18 |
| v2 seed: GDDR7 (24 × 16 × 6 GB) | 0.358 | 0.429 | 0.429 | 9.9 / 12.9 | 0.74 |
| LPDDR5X seed | 0.108 | 0.129 | 0.129 | 5.1 / 6.5 | 0.22 |

The 128k workload lowers every seed (the small-capacity seeds hold few long sequences), and the provisioning rule removes
EXP05's winners. The best v2 seed scores 0.74. Held out, it keeps 0.76 on the held-out workloads and falls to 0.49 / 0.64
with launch-day attention.

## Evaluator v3: two memory types per chip (2026-12-05, session 8)

Plan S1's system-level widening. A candidate may add `second_memory` (a commodity memory of another type, with the same
envelope rules) and `placement`:

* **"kv"**: the first memory (which may be the custom DRAM die) holds the weights only, the second the whole KV cache (and
  the recurrent state of hybrid linear-attention models).
* **"latent"** (DeepSeek-V3.2 only; same as "kv" for other models): the index keys, read in full every step, stay with the
  weights; the latent rows, of which each step reads only the top 2,048 tokens, go to the second memory.

Step model (`model/gpu_step.py`): weight GEMMs read the first memory, attention reads the second (for "latent", the index
keys from the first, then the selected rows from the second, as two kernels in sequence). Kernels do not overlap by default.
The serving software may instead run a **two-microbatch overlap** (one half-batch reads weights while the other reads KV):
each half reads its weights again, both share the chip's compute, every per-layer and per-collective fixed cost is paid
twice, and collectives overlap nothing. `model/chassis.py: evaluate` tries both schedules for every layout and keeps the
faster, as it does for the MTP depth. Capacity: weights must fit in the first memory and the KV in the second; spare
capacity in the first is not used for KV (`max_batch`). Build: the second memory adds PHY area, die edge, memory cost, I/O
power and board area per unit; `flop_per_byte` refers to the sum of both bandwidths. A NAND tier cannot be combined with
it. A design without `second_memory` scores exactly as in v2 (tests/test_two_memory.py; the v2 seeds re-score unchanged).

**Why the prior is low.** In the v3 inputs (mid values) GDDR7 is the cheapest commodity DRAM per GB as well as per unit of
bandwidth, so a second memory cannot lower the cost of capacity; it can only add capacity per millimetre of die edge:

| Memory (unit) | $/GB | GB/s per unit | $/(GB/s), smallest to largest unit | GB per mm of die edge (largest unit) | GB/s per mm of die edge |
|---|---|---|---|---|---|
| GDDR7 (x32 device, 30 Gb/s) | 15 | 120 | 0.25–0.75 | 1.3 | 27 |
| LPDDR5X (x16 channel, 10.7 Gb/s) | 17 | 21.4 | 1.6–12.7 | 13 | 18 |
| SOCAMM2 (module, 9.6 Gb/s) | 17 | 154 | 10.6–28 | 32 | 19 |
| DDR5 RDIMM (channel, 6.4 Gb/s) | 24 | 51 | 7.5–60 | 26 | 10 |

([model] data/chassis_inputs_v3.yaml mid values; prices are [press report]/[analyst estimate] as sourced there.) A sanity
grid of 648 GDDR7 + LPDDR5X designs scored at most 0.251 ("latent" placement; the GDDR7-only seed scores 0.429), and a
320-point random probe of all mixes at most 0.289 (custom die for weights, GDDR7 for KV). In both, the non-sparse workloads
lose most, because their KV is read in full every step from the slower memory. The overlap schedule did not win any
layout at the reference overheads (53 µs per layer paid twice costs more than it hides). These probes only seed islands
(`search/seeds/two_memory/`); EXP11 is the search.

**Independent review (fresh agent, 2026-12-05 session 8)** of the change found one blocker and one major point, both fixed
before EXP11's preregistration was final: (1) with placement "latent", the overlap schedule let one half-batch's index-key
reads and the other half's weight reads use the first memory at the same time (the step could fall below the first memory's
byte bound; for V3.2 at 128k about 94 % of attention bytes are index keys); the period is now max(weights + index keys,
attention, shared compute). (2) MTP draft passes took the overlapped breakdown, whose attention time is hidden; they are now
costed on the plain schedule. Tests cover both. Accepted as known gaps: "latent" means "kv" for models without DSA (the
prompt says so); memory **background (refresh and standby) power is not modelled** for any memory, so very large, slow
capacity looks cheaper in power than it is. A DDR5 RDIMM draws a few watts at idle [estimate], about 0.05 W/GB, so 2–6 TB
adds 0.1–0.3 kW (1–2 % of the 14 kW cap); S3 must add it for any winner with more than 4 TB. LPDDR5X paired with SOCAMM2
(the same DRAM in two packagings) is allowed; each carries its own PHY, edge and cost.

## Evaluator v4: column-path limit on a custom DRAM die (2026-12-05, session 9)
**What was wrong.** The envelope's own coupled-quantity rule (`data/tech_envelope.yaml`, evaluator_rules: internal bandwidth
per die ≤ min(internal-to-pin ratio × pin bandwidth, 4 × page / tFAW, bank groups × column access bits / tCCD_L)) was never
implemented. `search/device.py` checked only the activation limit (4 × page / tFAW, 256–410 GB/s). A DDR5-class die's column
path gives about 51 GB/s (8 bank groups × 32 B / 5 ns), so the search (EXP10) and even our seeds (256 and 410 GB/s) used
5–8× more per-die bandwidth than such a die can deliver. Found by the fresh-agent S3 review
(results/S3/review_custom_die_feasibility.md), confirmed against the envelope text.

**Rule now.** A wider datapath costs area, so the datapath class follows the die's bit density, anchored on shipping dies:
| Density (Gb/mm²) | Max GB/s per die | Anchor |
|---|---|---|
| ≤ 0.198 | 150 | HBM core die (0.17–0.198): HBM3E 1.2 TB/s per 8-high stack |
| ≤ 0.25 | 120 | GDDR7 die (~0.25 [estimate]): 32 pins × 30 Gb/s |
| above | 51.2 | DDR5-class datapath: 8 bank groups × 256-bit column access / tCCD_L 5 ns |

The density floor for a custom die drops from 0.213 to 0.17 so that the HBM-class datapath is reachable. A flat die needs no
TSVs, so taking HBM density for it errs against the chassis [estimate]. `COLUMN_PATH_FAVOURABLE` (233 / 128 / 64 GB/s: HBM4
2.8 TB/s on 12-high, GDDR7 at 32 Gb/s, tCCD_L 4 ns) exists for S3 sensitivity only. Prices follow automatically: the
device's $/GB scales with 0.431 / density, so an HBM-class die costs 2.3× per bit before the premium.

**v4.1, package floorplan and reach (same session).** `search/device.py floorplan`: DRAM dies sit in rings around the
square logic die, link edge facing inward; a die in ring k has its PHY edge 1 mm + k × (radial depth + 1 mm) from the logic
edge, which must be within the link's reach (UCIe-S ≤ 25 mm, UCIe-A ≤ 2 mm, envelope notes). Die aspect 1–3 is tried, with
the short side (which must hold the link edge) along the ring; ring corners stay empty. The package area is the larger of
the old 1.2 × summed die area and the outer square of the rings. Effect: an interposer package holds only one ring (≈ 8–16
dies); an organic substrate holds two rings of 2:1 dies (≈ 30–40 dies of ~130 mm²) around a 500 mm² chip, on a ~91 mm
substrate. Routing outer rings under inner dies is assumed possible [estimate]. Edge density at the envelope top (1.79 Tb/s/mm) is the UCIe-S spec
maximum, not a demonstrated value (0.448 and 0.896 measured); S3 reports scores at 0.9.

**v4.2, reviewed package and envelope checks.** The evaluator now checks the lateral component of the route from
outer DRAM dies, reserves first-ring space for SerDes and a second memory, accounts for DRAM-side logic area, and
compounds attach yield across all dies in a package. The validator couples each commodity memory's pin rate to its
package capacity, caps advanced packages at the DRAM-process link density, limits package power, and adds a held-out
pre-2025 DRAM price scenario. A dense custom die receives no price credit below the DDR5 price basis.

Every coupled rule in `data/tech_envelope.yaml` has a mapped test or a tested explanation for why it cannot bind in the
design language. The 54-die EXP14 winner is also a regression case. Sources: `search/device.py`,
`search/evaluator.py`, and `tests/test_envelope_rules.py` at `c3b1c4e`. A route-distance check still leaves detailed
signal escape, PHY placement and package pricing open. Results and sensitivity are in `experiments/EXP14_search_s2_v41.md`.

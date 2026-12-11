# EXP43 · Memory per compute chip as the design variable

Preregistered 2026-12-11 02:05 PT, Claude research (Fable 5.2 session), Plan Phase 7. Written after EXP42 and after
reading the step model's collective and weight-read terms (`model/gpu_step.py`); no EXP43 design had been scored.

## Question

EXP42 found that the GDDR7 leader has HGX B300's memory bandwidth but serves 5.3× fewer tokens per TB/s on DeepSeek-R1,
and that the largest hardware term on every workload (1.53–1.83×) is that the bandwidth sits behind 32 small chips
(1.92 TB/s, 64 GB each) instead of 8 large ones. The mechanism in the step model: a chip in a data-parallel attention
group re-reads all non-expert weights every step for only the few sequences it holds, so the layout must use
tensor-parallel attention over several chips, and each tensor-parallel rank must receive the whole group's activations
through its own small link twice per layer. Memory bandwidth per compute chip therefore sets how well weight reads are
shared across the batch. **Can any memory attach that is public in 2026 put several times GDDR7's 1.92 TB/s and 64 GB
behind one compute chip, and does a chassis built that way reach HGX B300 and GB300 NVL72 per four-year dollar?**

## Routes (each becomes a memory option of evaluator v5.6, with a tested rule per coupled limit)

**H. HBM stacks beside a custom logic die on a silicon-interposer package** (`hbm3e`, `hbm4`): the GPU's own memory
organisation without the GPU's price. One unit is one stack. Sourced rows already in `data/tech_envelope.yaml`:
bus width 1,024 / 2,048 bits, pin rate 6.0–9.8 / 8.0–11.7 Gb/s (bandwidth = width × rate ÷ 8, never set separately),
24 or 36 GB per stack, host PHY 11 / 15 mm² and 5–11 mm of die edge per stack, device 2.2–4.0 pJ/bit plus host PHY
0.375–0.63 pJ/bit, at most 8 stacks per chip (B300, MI355X), interposer ≤ 2,831 mm². Prices (vault `assets/prices.csv`):
HBM3E $12 / 15 / 18 per GB (2026 contract), HBM4 $16 / 32 / 40; interposer package priced by area at
$0.26 / 0.36 / 0.65 per mm² of interposer (H100-class about $750 for about 2,100–2,500 mm²; B200-class $800 / 1,100 /
2,000 for about 3,080 mm²) [estimate from analyst rows]. New rules:
- interposer area = 1.2 × (logic die + stacks × 121 mm² (HBM3E) or 141 mm² (HBM4)) ≤ 2,831 mm²;
- package assembly yield: Epoch AI's B200 cost table has $1,000 of yield loss on $4,900 of HBM, logic and packaging,
  i.e. about 0.83 per package of ten attaches, so 0.9815 per attach (0.99 favourable, 0.972 unfavourable); a failed
  attach scraps the logic die, the package and the stacks;
- **in-package memory carries the chip seller's margin** (mid 0.5, as the logic die): the stacks are bought by the chip
  maker and sold inside the module, unlike GDDR7 soldered by the box builder. Reported with and without.
- Scored at the chassis reference memory efficiency 0.62; reported also at B300's fitted 0.762, since it is the same
  memory. HBM3E scored at 8 Gb/s per pin (B300 runs 7.8), reported at the typical 9.2.

**G. Commodity GDDR7 through memory-interface chiplets** (`gddr7_fanout`; new organisation for this project). The
limit of 16 GDDR7 devices per chip is die edge: each x32 interface takes about 4.5 mm of the logic die's edge. AMD's
Navi 31 (2022) moved the GDDR6 interfaces onto six small 37.5 mm² N6 chiplets (two x32 interfaces and 16 MB of cache
each) joined to the main die by dense fan-out links. Here the same idea is used to multiply memory per chip: small
N6 chiplets around the compute die each carry two GDDR7 interfaces and connect to it by a die-to-die link on an
advanced package (5.27 Tb/s per mm typical, 0.4 pJ/bit; envelope `d2d_*_advanced_package`), so the compute die spends
about 1.6 mm of edge per device instead of 4.5 (chiplet 25 mm² without the cache at aspect 2.5, short side to the
compute die [estimate]; 1.0 favourable; 3.05 unfavourable = Navi 31 as built, 6.1 mm per two devices [die shot]). The
GDDR7 devices stay ordinary packaged parts on the board, at cost. Rules: at most 64 devices per chip; die edge as above
within 800 mm²; 28 Gb/s per pin (two rings of devices, both board sides, as clamshell parts ship); chiplet silicon and
test $2 / 3 / 5 per device; fan-out package by area as route H at 1.2 × (compute die + 12.5 mm² per device); attach
yield as H per chiplet (scraps die and package, not the GDDR7); die-to-die energy 0.29 / 0.4 / 0.6 pJ/bit added to
GDDR7's; per-package power ≤ 1,400 W. **Not established and reported as a risk, not scored:** GDDR7 trace reach to a
second ring of devices (about 45 mm) at 28 Gb/s.

**C. Custom DRAM dies in the package** (EXP29–EXP40 family; 4.8 TB/s and 90 GB per chip): already in the evaluator,
shown on the same axis.

Considered and not modelled: high-bandwidth flash (no samples; envelope rows are null), LPDDR5X/LPDDR6 or SOCAMM2
(1.2 TB/s per chip at most: less bandwidth per mm of die edge than GDDR7), 3D-stacked DRAM without PHYs (d-Matrix,
announced for 2027, no price).

## Method

1. Evaluator v5.6 = v5.5 plus the three memory options; every earlier design scores exactly as before (regression test
   on the two G5 leaders and the test suite).
2. For each route, a plain grid (not a search) over chips, units per chip, capacity per unit, FLOP per byte, lanes and
   switched or torus fabric at the v5.5 reference setting with the provisioning rules; the best legal design per
   (route, units per chip). Figure: search score against memory bandwidth per compute chip, one curve per route.
3. For each route's best design: held-out re-score, price band (low / high), the route-specific sensitivities above,
   and the score against GB300 NVL72 with EXP41's reference. EXP42's decomposition is rerun on the best design to
   check that the small-chip term shrinks as claimed.
4. Cross-check of the HBM chip cost model against Epoch AI's B200 manufacturing cost ($5,700–7,300 for 192 GB, two
   dies): a same-memory build must land within ±30% before margin, else the cost rule is corrected first.

All numbers are the steady evaluator's search score (tokens per four-year dollar ÷ HGX B300, geometric mean of four
workloads). The AISim replay remains the authority for a headline; a route that reaches 0.60 gets a replay next.

## What the result means

- **Supported** (memory per chip is the lever and a route exists): a route's best design reaches ≥ 0.90× B300 per
  four-year dollar at mid inputs and ≥ 0.60 on held-out workloads, with all hard rules passing.
- **Partly supported**: a route clears 0.60 (the level where EXP35 would have declared progress, +31% over the 0.4575
  leader) but not 0.90.
- **Refuted**: no route clears 0.60.
- If only route H clears a bar, the answer to Kamil's question is negative in its own terms: the escape is the GPU's
  memory organisation at a lower margin, not commodity memory spread over the chassis. That is said plainly.
- A route that clears 0.60 gets (a) a preregistered OpenEvolve run over that option (next session), (b) an AISim
  replay, (c) a fresh adversarial review, before any deck headline calls it a result.

Priors (written now): H best 1.2–1.6× (HBM3E, 8 chips × 8 stacks; about 0.9–1.1× with margin on the memory and
0.62 efficiency… the first range is without those two charges); G best 0.55–0.70 at 32–48 devices per chip; the
small-chip Shapley term on the best H design under 1.1×. Most likely to be wrong: G's package and yield cost, and
whether H's 14 kW power cap binds before 8 full chips.

Budget: CPU < 2 hours on the Mac (≤ 4 workers), no GPU.

## Addendum A (preregistered 2026-12-11 02:25 PT, before any replay ran): real-traffic replay of each route's best

After the independent review (below) and the first corrected grid (HBM3E only seen: score rises 0.29 → 1.00 with 1 → 8
stacks per chip), each route's best design gets the AISim serving check with layout re-pick (the method of EXP31/EXP33,
`tools/g5_hook_watch.hook`, traces as EXP13) in this session if time allows: `tools/exp43_hook.py` →
`results/EXP43/hook.json`. The reported number for a route is its hook-corrected score. Rule: a route is **supported on
real traffic** at ≥ 0.90, **partly** at ≥ 0.60 (the G5 GDDR7 leader replays at 0.532 on v5.5). Prior: HBM3E 0.85–1.10,
GDDR7 via chiplets 0.55–0.70. Known limit: the AISim table provider has no data-parallel imbalance, which flatters
every chassis; direct fabrics replayed above their steady score in EXP37 and EXP40.

## Independent review of the v5.6 rules (fresh agent, 2026-12-11 02:12 PT) and what changed

No blocker; a manual recomputation of the 8 × 8-stack chip cost matched the model ($2,914). Applied before the grids
that are reported (the first, partial grids are kept in `results/EXP43/pre_review/` and not used):
1. HBM pin rate was free with fixed PHY, energy and price inputs (same design 0.687 at 8.0 Gb/s, 0.839 at 9.8): now
   pinned at 8.0 Gb/s for HBM3E and HBM4 (`RATE_CAP`); higher rates are a reporting sensitivity only.
2. Stacks must sit against the logic silicon: units × 11 mm ≤ its perimeter (new rule, tested).
3. Known-good-die test for the memory-interface chiplets now uses the project's $10 per chiplet (`SPLIT_TEST_USD`):
   $4.5 / 7 / 10 per device instead of $2 / 3 / 5. The two-logic-die path pays the same test and assembly charges as
   the custom-DRAM split path.
4. HBM4 unfavourable energy corrected (4.4 → 4.63 pJ/bit).
5. Interposer limit raised from 2,831 to 4,719 mm² (the envelope's high, 5.5-reticle CoWoS in production), because the
   1.2× area rule put a B200-class package, which ships, at about 3,080 mm².
6. `_why_infeasible` names the package limits.
Reported, not changed (deviations from nothing; the preregistered rule stays the scored one): route G is also given at
Navi 31's as-built edge (3.05 mm per device) and at the custom-DRAM route's attach yield (0.998 per die instead of
0.9815); any route G design above 32 devices per chip is flagged for unproven board reach; price shocks scale HBM like
commodity DRAM.

## Result (2026-12-11 02:50 PT; steady evaluator v5.6; the replay of addendum A follows below)

Runs: `tools/exp43_grid.py` (54,336 designs: HBM3E 13,320, HBM4 11,160, GDDR7 via chiplets 27,264, GDDR7 on the chip
2,592; 33,048 legal) → `results/EXP43/grid_*.jsonl`; `tools/exp43_analyze.py` (each step's grid best refined locally:
chips ± 2, FLOP per byte ± 50, lanes up to the language's 64, both fabrics) → `results/EXP43/analysis.json`. Figures:
`deck_figs/exp43_memory_per_chip.py`. Regression: the two G5 leaders score 0.4575 and 0.443 (custom torus) as before.
Cost cross-check (method 4): a B200-like module (8 × 24 GB HBM3E, two logic dies) costs $5,593 before margin against
Epoch AI's $6,250 (−10.5%, inside ±30%).

**Score rises with memory per compute chip on every route** (tokens per four-year $ ÷ HGX B300, best legal design per
step) [model]:

| Route | Memory per chip → score |
|---|---|
| GDDR7 on the chip (4 / 8 / 12 / 16 devices; 0.4–1.9 TB/s) | 0.12 / 0.32 / 0.43 / **0.54** |
| GDDR7 via chiplets (16 … 64 devices; 1.8–7.2 TB/s) | 0.46 / 0.60 / 0.66 / 0.67 / 0.70 (32) / 0.74 / 0.73 / 0.78 / 0.80 / **0.80** (64) |
| HBM3E stacks (1 / 2 / 3 / 4 / 6 / 8; 1.0–8.2 TB/s) | 0.29 / 0.58 / 0.71 / 0.82 / 0.95 / **1.00** |
| HBM4 stacks (1 / 2 / 3 / 4 / 6; 2.0–12.3 TB/s) | 0.42 / 0.66 / 0.81 / 0.89 / **1.02** |

(The refinement also lifts plain GDDR7 from the G5 leader's 0.4575 to 0.536 with a 64-lane torus; not replayed, and
EXP37's GDDR7 torus replayed below its switch, so the leader stays the reference for plain GDDR7.)

Best design per route [model, `analysis.json` routes]:

| | HBM3E | HBM4 | GDDR7 via chiplets | G5 GDDR7 leader |
|---|---|---|---|---|
| Design | 12 chips × 8 stacks × 24 GB, 250 FLOP/B, 64-lane torus | 9 × 6 stacks × 24 GB, 175 FLOP/B, 64-lane torus | 9 chips × 64 devices × 3 GB, two logic dies, 300 FLOP/B, 64-lane torus | 32 × 16 × 4 GB, 12-lane switch |
| Search score ÷ B300 | **0.997** | **1.015** | **0.797** | 0.4575 |
| ÷ GB300 NVL72 | 0.991 | 1.009 | 0.792 | 0.529 |
| Held-out workloads | 0.954 | 0.970 | 0.719 | 0.411 |
| Prices low / high | 1.26 / 0.81 | 1.52 / 0.82 | 1.11 / 0.53 | — |
| Per workload (R1 / Qwen3 / Llama / V3.2 128k) | 0.69 / 1.06 / 1.22 / 1.11 | 0.68 / 1.49 / 1.40 / 0.75 | 0.62 / 0.76 / 0.97 / 0.89 | 0.38 / 0.40 / 0.51 / 0.57 |
| Price, power (provisioned) | $182k, 10.9 (13.75) kW | $180k, 9.2 (12.3) kW | $157k, 10.0 (13.5) kW | $176k, 10.6 (13.98) kW |
| Bandwidth, capacity | 98 TB/s, 2.3 TB | 111 TB/s, 1.3 TB | 65 TB/s, 1.7 TB | 61 TB/s, 2.0 TB |
| Builds at unfavourable inputs | no (variant with two logic dies: 0.983) | no (variant: 1.024) | no (variant, 40 devices: 0.667) | yes |
| R1 tokens/s per TB/s | 155 | 130 | 185 | 133 |

**Why it works (layouts in `analysis.json`).** With 7–12 TB/s behind each chip, every chip is its own attention group:
DeepSeek-R1 runs expert-parallel over 9–12 chips with no tensor-parallel attention (the G5 leader needs 4-way), so the
per-layer all-reduces disappear (collective time 14.9 → 6.9 ms per step, fixed 10.8 → 9.0 ms). Fewer chips also make a
64-lane torus cheap ($9–12k of fabric against $71k of switch) and cut package and board count. The best designs do not
turn bandwidth into many more tokens (R1 133 → 155–185 tokens/s per TB/s; B300's model 458): they stay at 175–300 FLOP
per byte, attention remains compute-bound on R1 (16–25 ms of the 28.6 ms), and they win by buying more bandwidth per
dollar and per watt (HBM3E 3.9 pJ/bit against GDDR7's 6.5). R1 is the weakest workload on every route (0.62–0.69).

**HBM is not the expensive memory per unit of bandwidth** [model inputs, `memory_usd_per_tbs`]: at 2026 contract
prices a 24 GB HBM3E stack is $352 per TB/s at cost, GDDR7 (3 GB) $375, HBM4 $375. Sold inside a module (package
yield 0.845, seller's margin 0.5) HBM3E is $832 per TB/s. The HBM routes reach parity only at that margin: seller's
margin 0 → 1.36, 0.5 → 1.00, 0.65 → 0.81 (public MI355X street ÷ cost implies 0.60–0.71), 0.75 → 0.65. Memory at cost
(margin on the logic only): 1.22.

**Route G depends on two estimates.** (a) The compute-die edge per device (1.6 mm): at Navi 31's as-built 3.05 mm the
best design scores **0.527** (36 devices, two logic dies; still builds at unfavourable inputs). (b) Board reach: above
32 devices per chip the GDDR7 devices need a second ring; the best design with ≤ 32 devices scores **0.70** (20 chips
× 32 devices, one die). Package cost and yield at their unfavourable values: 0.62; chiplet attach yield as the
custom-DRAM route (0.998): 0.81; GDDR7 sold with the chip maker's margin: 0.70. Its best design has a package yield of
0.53 (33 attaches at 0.9815), which is the preregistered rule and may be harsh for small dies.

**Evaluation asymmetries (as EXP42).** Scored like B300's own model (no busiest-group charge, memory efficiency 0.762):
HBM3E 1.33, HBM4 1.22, GDDR7 via chiplets 1.06, G5 leader 0.61. With the GPU's measured uplift (×1.546) as well:
2.05 / 1.88 / 1.63 / 0.95. Compute energy at what B300 demonstrates (0.161 W per TFLOP/s): +3–5%.

**Outside check [measured], `tools/exp43_outside_check.py` → `results/EXP43/outside_mi355x.json`.** AMD's MI355X has
B300's memory organisation (288 GB HBM3E, 8 TB/s per chip). In the stored InferenceX snapshot (DeepSeek-R1, 8k in / 1k
out, FP4, MTP, disaggregated) its frontier at 35 tokens/s per user is 2,126 tokens/s per GPU (SGLang + MoRI, May 2026)
against B300's 5,590 (Dynamo + TensorRT-LLM, January 2026; the project's reference is 5,660): **0.38×**. At a street
price of $25–30k per card that is about 0.50–0.56× B300 per four-year $ [estimate: 8 cards plus $60k of system, 14
kW]. Our model gives the HBM3E design 0.69 on the same workload. A real HBM accelerator with a younger software stack
therefore sits at or below the model: the hardware organisation is necessary, and the software decides the rest.

**Ruling (steady evaluator; preregistered rule).**
- Route H (HBM3E, HBM4): **supported**: 1.00 and 1.02 at mid inputs, 0.95–0.97 held out, hard rules pass. Conditions:
  the chip seller's margin is at most 0.5; real traffic (addendum A); the variants that build at unfavourable inputs
  score 0.98 and 1.02.
- Route G (commodity GDDR7 behind memory-interface chiplets): **partly supported**: 0.80 (0.70 at ≤ 32 devices,
  robust variant 0.67), +74% over the G5 leader; **under 0.60 (0.53) if the chiplet is as wide as Navi 31's**.
- For Kamil's question in its own terms the answer is negative: the route that reaches parity is the GPU's own memory
  organisation (HBM beside the logic die) sold at a lower margin, which public products already are (MI355X, hyperscaler
  accelerators), and its measured outside check is 0.38× of B300's tokens per chip. Commodity memory spread over the
  chassis gets to 0.5–0.8.
- Priors: H 0.9–1.1 with both charges (right); G 0.55–0.70 (low: 0.80, or right at ≤ 32 devices); power cap binds
  (yes: 13.5–13.75 kW provisioned).

Deviations: the first, partial grids ran before the independent review and are not used; route G's device steps 20, 28
and 36 were added and the local refinement (off-grid lanes up to 64) was added after the first HBM3E grid showed the
best designs at the grid's lane limit. The pin-rate sensitivities (HBM3E 9.2, HBM4 11 Gb/s) are infeasible for the same
design (power, die size) and were not re-optimised.

## Addendum A result (2026-12-11 03:22 PT): real-traffic replays [sim, AISim; `results/EXP43/hook.json`]

`tools/exp43_hook.py` and `tools/exp43_hook_extra.py`. Corrected = steady score without the serving term × the best
layout's trace factor (method of EXP31/EXP33; the G5 GDDR7 leader replays at 0.532 on v5.5).

| Design | Steady v5.6 | Without serving term | Best layout on traces | Factor | **Real traffic** |
|---|---|---|---|---|---|
| HBM3E, 12 chips × 8 stacks (best) | 0.997 | 1.110 | attention tensor-parallel in groups of 3 | 0.770 | **0.855** |
| HBM3E, two logic dies (builds at unfavourable inputs) | 0.983 | 1.096 | two replicas of 6, tensor-parallel | 0.809 | **0.887** |
| GDDR7 via chiplets, 9 chips × 64 devices (best) | 0.797 | 0.891 | one replica of 9, tensor-parallel | 0.787 | **0.701** |
| GDDR7 via chiplets, 16 chips × 40 devices (builds at unfavourable inputs) | 0.667 | 0.831 | two replicas of 8, tensor-parallel | 1.115 | **0.926** |
| GDDR7 via chiplets at Navi 31's as-built edge, 16 chips × 36 devices | 0.527 | 0.621 | four replicas of 4, tensor-parallel | 0.949 | **0.589** |
| HBM4, 9 chips × 6 stacks (best) | 1.015 | 1.100 | one attention group per chip | 0.744 | **0.818** |
| HBM4, two logic dies (builds at unfavourable inputs) | 1.024 | 1.107 | one attention group per chip | 0.779 | **0.863** |

- By the addendum's rule (route best): HBM3E **partly supported on real traffic** (0.855 < 0.90); HBM4 partly (0.818); GDDR7 via chiplets
  **partly** (0.701). The variants that build at unfavourable inputs score 0.887 and 0.926 (the latter above 0.90; a
  variant, so not the rule's number). The two routes are not separated on real traffic (neither leads by 1.10×), both are
  1.3–1.7× the G5 leader, and none reaches parity. With the as-built chiplet edge route G replays at 0.589, just under
  the 0.60 bar and 1.11× the leader.
- Every best layout on traces uses tensor-parallel attention or small replicas, not one attention group per chip: the
  steady layouts with data-parallel attention lose 34–52% on traces (12 groups of 30 sequences, or 16 of 8). The steady
  evaluator's serving term already charges this (0.997 against 1.110).
- The 40-device variant's factor above 1 comes from an anchor layout the v5.4 group floor excludes (7.7 sequences per
  group); its replayed layout (two replicas of 8 chips) is the number to trust, and it needs the adversarial check.
- **HBM4 (rerun 2026-12-11 03:25 after a fix).** The first two replays failed with `KeyError: 'p90_tpot_ms'`: on two
  tensor-parallel layouts latency never reached the 28.6 ms limit, so the goodput search raised concurrency until the
  closed loop reached the trace's 2,000 requests and the steady window was empty (`tools/exp13_window.py` returned no
  percentiles). Cause: with tensor-parallel attention DeepSeek's compressed (latent) KV cache is replicated on every
  chip, so a 9-chip replica holds one chip's KV (2.47 M tokens) and fills at about 150–260 long-context sequences;
  throughput stays flat at about 5.8k tokens/s and latency at 26 ms however many requests wait. Fix: an empty window
  reports NaN (treated as a failure), and only when the search stops there does the layout take its best run that meets
  latency with a qualifying window (`tools/exp31_layouts.py`, `capacity_bound_fallback`; this path crashed before, so
  every earlier replay is unchanged; tests `tests/test_exp13_window_empty.py`). Those layouts are not the best ones
  anyway: HBM4's best layout keeps one attention group per chip (factor 0.744; robust 0.779), giving **0.818** and
  **0.863** on real traffic, below HBM3E (0.855, 0.887). HBM4's steady lead over HBM3E (1.015 vs 0.997) does not survive
  traffic. The robust variant (two logic dies, 200 FLOP/byte) also scores higher at mid inputs (1.024) than the
  reported best, so the HBM4 refinement did not search two logic dies at that point; the gap is 0.9%.
- Priors: HBM3E 0.85–1.10 (right, low end); chiplets 0.55–0.70 (right for the best design; the 40-device variant is
  above it). Known limit unchanged: the table provider has no data-parallel imbalance, which flatters chassis.

## Addendum B (2026-12-11 03:37 PT): fresh adversarial review and novelty check

A fresh agent (Claude Fable 5.2, no earlier context; brief and full text in
`results/EXP43/adversarial_review_2026-12-11.md`) tried to break the headline. **Verdict: survives with corrections.**
Triage (each finding checked against the code before acceptance):

| # | Finding | Severity | Checked | Effect | Action |
|---|---|---|---|---|---|
| 1 | The "real traffic" number multiplies the **four-workload** steady score (serving term off) by a replay factor measured on **DeepSeek-R1 traces only** (`tools/g5_hook_watch.py`, as in EXP31/33/35/40). For R1 alone (R1 steady ratio × same factor; `tools/exp43_r1_only.py` → `results/EXP43/r1_only.json`): HBM3E **0.666** (robust 0.661), HBM4 **0.610** (0.688), chiplets **0.597** (40 devices 0.735; as-built edge 0.479) | major | reproduced exactly | the blend is not "real traffic for R1"; R1 on traffic is 0.48–0.74 | Accepted. Report both; the blend label becomes "four workloads, R1 traffic factor". Same caveat applies to every earlier hook number (G5 leader 0.532) |
| 2 | The 1.115 factor behind 0.926 is partly an anchoring artefact (anchor layout 16 groups × 7.7 sequences, below the evaluator's own floor of 20; its slowest-mode synthetic denominator is 6–7% below balanced, against 0.2–2.6% for HBM3E) | major | plausible, not rerun | 0.926 → 0.75–0.87 | Accepted: 0.926 is withdrawn as a headline; quote 0.75–0.87 |
| 3 | Energy basis: the chassis pays energy at its mid-input draw (10.95 kW for HBM3E), the B300 at its 14 kW rating (`search/evaluator.py` `_ratio`: chassis `power_w`, GPU `GPU_KW = 14.0`) | major | confirmed in code; project-wide since v1 | on provisioned power for both: HBM3E 0.931, HBM4 0.939, chiplets 0.725 (reviewer) | Next session: decide the basis (both rated or both drawn), as evaluator v5.7, re-score all families |
| 4 | Chiplet edge 1.6 mm per device needs 1.9× Navi 31's escape density on the chiplet's outer edge; no floorplan | major (route G) | agrees with the note's own caveat | at the as-built 3.05 mm: 0.53 steady, 0.59 blend, 0.48 R1 | Route G headline uses the as-built edge until a floorplan exists |
| 5 | HBM stacks and SerDes are never charged on the same die perimeter: best HBM3E needs 109.1 mm on 105.9 mm | minor–major | to verify | HBM3E best legal ≈ 0.947 (two dies at 0.983 fit) | Next session: joint perimeter rule in v5.7 |
| 6 | 64 lanes is the language bound, not a sourced limit; 32 lanes gives HBM3E 0.8825; the torus has 768 twinax pairs (tray rule covers switched fabrics only); wrap links 0.66 m have no COM run; a 3 × 4 grid at 0.22 m pitch is wider than a 19-inch tray | minor | — | — | v5.7: apply the pair-count rule to direct fabrics; COM run on the wrap link; layout check |
| 7 | 64 GDDR7 devices fit as one ring on two board sides, but a dedicated x32 channel per device on both sides at 28 Gb/s is unproven (the shipping 96 GB clamshell card shares controllers) | minor | — | — | Caveat in the route G text |
| 8 | Interposer not binding (2,003 mm²); thermal load B300-like; no public 24 GB HBM4 stack (at 36 GB the HBM4 best is 1.004); 2026 HBM output is pre-sold | minor | — | HBM4 ≈ 1.00 | HBM4 at 36 GB in v5.7 |

**Combined (reviewer's estimate, not yet re-scored):** HBM3E steady about 0.92 with findings 3 and 5; on R1 traffic about
0.62–0.67. GDDR7 via chiplets about 0.48–0.50 steady with findings 3 and 4.

**Novelty.** The HBM route is prior art in shipping products: AWS Trn2 (16 Trainium2 chips, 96 GiB HBM and 2.9 TB/s
each, on a 2D torus) is essentially the HBM design; Microsoft Maia 200 (inference, 216 GB HBM3E, direct links) and Google
Ironwood (192 GB, 7.37 TB/s per chip, 3D torus) are the same shape. What may be new: (a) memory-interface chiplets to put
40–64 commodity GDDR7 devices behind one compute die for decode (mechanism known from Navi 31 and Eliyan; the least
established part), and (b) the quantitative result that the score rises with memory per compute chip because attention
groups stop spanning chips.

**Also found this session (not adopted).** A neighbourhood check around the HBM4 best (logic dies 1–2, chips ± 3, stacks
up to 8, 125–250 FLOP/byte, 48/64 lanes) finds 1.081 at 7 stacks × 9 chips, one die, 150 FLOP/byte (the grid had stack
counts 1/2/3/4/6 only). It sits exactly where finding 5's unenforced joint perimeter rule would bite, so it is recorded,
not reported, until v5.7. HBM3E's neighbourhood has nothing above 0.997.

**Ruling after review.** Steady: HBM reaches about 0.92–0.98 × B300 per four-year $ at a seller's margin of 0.5, a design
that shipping hyperscaler accelerators already embody. DeepSeek-R1 on real traffic: 0.61–0.74 for every route; none near
parity. The chassis hypothesis in Kamil's terms (cheap commodity memory spread over many chips) is not supported; the
best commodity route (GDDR7 via chiplets at the as-built edge) is about 0.48–0.59.

**Finding 3 applied as evaluator v5.7 (2026-12-11 03:40 PT).** `search/evaluator.py` `ENERGY_ON_PROVISIONED = True`: the
chassis pays energy and facility on its provisioned power (unfavourable energy inputs, full load), as the B300 pays on its
14 kW rating; symmetric and GPU-favourable. Tools that reproduce earlier results pin it off (EXP29–43 tools, hook);
tests `tests/test_v57_energy_basis.py`, 247 pass. Re-score (`tools/v57_energy_rescore.py` →
`results/EXP43/v57_energy_rescore.json`) [model]: HBM3E 0.997 → **0.931** (robust 0.983 → 0.912), HBM4 1.015 → **0.939**
(robust 1.024 → 0.934), GDDR7 via chiplets 0.797 → **0.724** (≤ 32 devices 0.701 → 0.638; 40-device 0.667 → 0.598),
GDDR7 on the chip 0.536 → 0.491, G5 GDDR7 leader 0.4575 → **0.420**, custom torus 0.443 → 0.410. Every design falls
6.6–10.4%; the ranking is unchanged. Real-traffic numbers scale by the same factors (HBM3E R1 on traffic about 0.62).
Findings 5, 6 and 8 (joint perimeter, pair rule for direct fabrics, 36 GB HBM4) are still open for v5.7.

**Finding 5 applied (v5.7, 03:42 PT): joint HBM + SerDes perimeter** (`JOINT_PERIMETER`): stacks × 11 mm + lanes ×
0.33 mm ≤ 0.85 × logic perimeter. Both v5.6 HBM bests become illegal. Local re-optimisation under both v5.7 rules
(`tools/v57_refine.py`, 1,696–2,284 feasible designs per route, logic dies 1–2, chips ± 3, all stack counts 1–8 or
24–64 GDDR7 devices, 100–300 FLOP/byte, 16–64 lanes; a neighbourhood re-score, not a search) → `results/EXP43/v57_refine.json`
[model]:

| Route | v5.6 | v5.7 best | Design | R1 steady | Builds at unfavourable inputs |
|---|---|---|---|---|---|
| HBM3E | 0.997 | **0.909** | 9 chips × 8 stacks × 24 GB, two logic dies, 300 FLOP/byte, 64-lane torus, $148k | 0.719 | yes |
| HBM4 | 1.015 | **0.984** | 9 chips × 7 stacks × 24 GB, two logic dies, 150 FLOP/byte, $205k | 0.574 | yes |
| GDDR7 via chiplets | 0.797 | **0.724** (robust 0.556) | 9 chips × 64 devices, two dies, 300 FLOP/byte | 0.560 | no |
| G5 GDDR7 leader | 0.4575 | 0.420 | unchanged | — | — |

Caveats: HBM3E's and the chiplets' bests sit at the neighbourhood's 300 FLOP/byte edge; HBM4 uses a 24 GB stack, which
the reviewer found no public part for (36 GB is open, finding 8). These are now the EXP44 seeds (`search/seeds/v57/`).

**Finding 8 resolved (03:53 PT): 24 GB HBM4 is a public part.** Samsung's commercial HBM4 announcement (2026-02-12)
gives 12-high stacks of 24 GB to 36 GB [vendor spec, https://news.samsung.com/global/samsung-ships-industry-first-commercial-hbm4;
also https://www.techpowerup.com/346274/samsung-ships-industry-first-commercial-hbm4-with-ultimate-performance-for-ai-computing].
The 24 GB HBM4 option stays; no rule change. Remaining from the review: finding 6 (cable pairs for direct fabrics).

**Finding 6, cable pairs (03:55 PT) [estimate]: not binding.** The v5.7 HBM bests have 9 chips in 8 compute trays, so at most
2 chips per tray. Even if every lane left its tray, a tray's rear carries ≤ 2 × 64 lanes × 2 pairs (transmit and receive) =
256 twinax pairs, 0.44× the 576 pairs a 1U GB200 NVL72 switch tray carries (the reference of the v5.5 tray rule) and
below EXP39's per-tray escape proxy scaled to 64 lanes. No rule added. The 0.66 m wrap link is bracketed by EXP40's
synthesised channels at 0.62 m (folded torus, COM 4.22 dB raw at sourced unfavourable inputs) and 0.88–0.93 m (3.92–4.21
dB), all above the 3 dB gate [sim, `results/EXP40/analysis.json`], so no new COM run is needed at 112G per lane. Placement [estimate]: the
3 × 3 "grid" is the fabric model's wiring abstraction for link length, not a floor plan; physically the 9 packages sit
1–2 per 1U compute tray over 8 trays. Two modules of about 100 × 100 mm (interposer ≤ 2,003 mm² plus substrate) fit a
19-inch tray's ~430 mm usable width, at ≤ about 2.7 kW per two-package tray (12.15 kW provisioned ÷ 9 × 2, an upper bound that includes host and fabric shares), below a 1U GB200
NVL72 compute tray (two GB200 superchips, about 5.4 kW, liquid cooled) [estimate, NVIDIA GB200 NVL72 spec]. Finding 6 is
closed with no rule change; a drawn tray layout of the HBM design is deck material, not a blocker.

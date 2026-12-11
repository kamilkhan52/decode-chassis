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

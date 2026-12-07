# EXP37 — Can direct copper links improve the G5 chassis?

Preregistered 2026-12-06, Codex research, Plan K1. This is a fixed-input topology sensitivity on two archived
OpenEvolve designs. No proposal or design-space search is part of this experiment.

## Question and method

Take the EXP35 GDDR7 and custom 1×2 traffic leaders (`results/EXP35/analysis.json`, hook-best design for each).
Hold every memory, compute, chip-count and endpoint lane budget fixed. Evaluate the switched reference and three
alternatives: balanced 2D torus, balanced 2D mesh and isolated full meshes of at most eight chips. Deterministically
factor the chip count with the smallest aspect ratio, split endpoint lanes equally among the maximum physical
degree (whole lanes), count each paid physical link once, apply the longest cable and loss screen, and remove switch
price and power for direct links. Charge endpoint PHY and retain its area/shoreline budget. For primary comparisons
use long-reach energy; vary prices and test short-reach PHY energy on screened links separately.

Allow only disjoint rectangular tilings on grids and layouts that divide each full-mesh group. Data-parallel
attention subgroups must nest disjointly in the same replica shape. Direct fabric pipeline traffic is outside this
model, so direct layouts are single-stage; show a matched single-stage switch control alongside the standard
switch result so the effect can be separated. Use the existing evaluator with and without the v5.4 serving term.
Compare supported throughput/step breakdown, purchased fabric USD, provisioned kW, search and held-out scores.

Timing is the existing step model plus 2Σ(k−1) startup steps for reduce on grids (two on full mesh) and the
layout diameter for expert all-to-all, at 0.50/0.80/1.10 µs per step or hop. Use the least-connected rank's
active injection bandwidth as the reduce bandwidth floor, assuming multiport striping. For uniform expert
all-to-all use the tighter of rank injection and actual directed per-link cut/shortest-path loads, with
parallel dimensions, whole lanes and equal tie splitting. Cropped torus tiles lose wraparound on any shortened
axis. Keep the fitted collective software intercept. Model topology and distance in `model/fabric.py`;
bounds and provenance in `docs/lit/K1_switchless_fabrics.md`.

Replay the stronger GDDR7 switchless variant by the v5.4 within-family objective (central LR, ties broken by
lower purchase price) on the two R1 Mooncake traces; if no switchless variant meets the replay's no-MTP target,
report a failed admission. Compare against the archived EXP35 GDDR7 hook using its same replay and layout rules.
Custom remains model-only in this work unit. AISim replays topology-aware step tables and does not simulate links.

## Gates and budget

- The unchanged switch path must reproduce both archived switched scores to displayed precision. Direct layouts
  must pass the 14 kW unfavourable-energy cap, whole lane limits, valid subgroup placement and reach screening.
- A variant is worth K3 routing if it reduces four-year cost by at least 5%, retains at least 90% of each fixed
  design's v5.4 training and held-out scores, and, where replayed, retains at least 95% of switched hook score.
  Separately report whether the hook improves by at least 5% or reaches B300 parity. If compared at matched
  single stage, report the absolute difference and the switch's ordinary score as well.
- One pass of eight fixed combinations plus price-only and timing/energy sensitivities. One topology's AISim
  replay, zero GPU, under 3 local CPU-hours [estimate], no experiment-budget top-up. Stop before the existing
  19:18:57 PT project pause, preserving all finished result cells.
- Prior [estimate]: full mesh best for GDDR7 if eight chips can hold the workload, torus best for custom if
  expert parallelism needs 16 chips. Cheap links cannot remove the bandwidth cost of crossing a narrow cut.

## Model result

[model, `results/EXP37/analysis.json`, evaluator and fabric implementation `383820f`.] Scores are the
geometric mean of output tokens/s per four-year dollar relative to HGX B300. The search score includes
the v5.4 attention-group term at its qualified lengths. Comparisons are within each memory family.

| Design and fabric | Fabric parts USD | Four-year cost USD | Provisioned kW | Search score | Held-out score |
|---|---:|---:|---:|---:|---:|
| GDDR7, switch | 53,376 | 221,540 | 13.98 | 0.5001 | 0.4496 |
| GDDR7, torus | 6,144 | 164,248 | 13.02 | 0.3495 | 0.3814 |
| GDDR7, mesh | 4,992 | 162,456 | 12.92 | 0.3081 | 0.3419 |
| GDDR7, groups of eight | 3,584 | 160,252 | 12.81 | 0.2473 | 0.0000 |
| Custom 1×2, switch | 53,376 | 323,458 | 13.96 | 0.5243 | 0.4651 |
| Custom 1×2, torus | 6,144 | 266,166 | 13.00 | 0.4430 | 0.4603 |
| Custom 1×2, mesh | 4,608 | 263,777 | 12.88 | 0.3820 | 0.3755 |
| Custom 1×2, groups of eight | 5,376 | 264,967 | 12.94 | 0.3913 | 0.4400 |

Both switches exactly reproduce EXP35's search and steady scores. With the switch also limited to single stage,
training scores stay the same and held-out scores are 0.4391 (GDDR7) and 0.4560 (custom). All six direct builds
pass the provisioned 14 kW cap, and all six clear the 5% four-year cost reduction. All six miss the 90% search
retention gate. The best direct fabric for each is the torus, with 69.9% search and 84.8% held-out retention for
GDDR7, and 84.5% search and 99.0% held-out retention for custom. The held-out custom torus retains 101% against
the matched single-stage switch. The one-workload exception on the training set is custom on DeepSeek-V3.2 at
128k, where cheaper links improve the per-dollar score from 0.4773 to 0.5219 despite throughput falling from
7,452 to 6,705 tok/s. GDDR7 with full-mesh groups returns no feasible held-out Kimi K2 layout at its speed target.

The 4×8 GDDR7 torus keeps 150 GB/s of installed per-chip SerDes bandwidth in each direction. For a uniform
whole-chassis expert shuffle, only 36.3 GB/s per chip is available before the link-efficiency factor, versus
150 GB/s at the switch (4.13× longer bandwidth term). The modeled longest cable is 1.54 m (23.4 dB), an assumption
K3 must replace. GDDR7's eight-chip groups can only use seven of twelve lanes per chip in the fixed design.
The 4×4 custom torus has 140.6 GB/s of effective shuffle bandwidth per chip against 300 GB/s at the switch
(2.13× longer bandwidth term). The mesh's narrower cuts halve the torus bandwidth in these two shapes. This
explains why the result differs from the full-mesh prior, which focused on the switched GDDR7 leader's R1
traffic layout and did not account for the sparse long-context case or the unused lanes.

Varying latency across 0.50–1.10 µs holds the strongest GDDR7 score at 0.341–0.359 and custom at 0.436–0.450.
The $21–43 copper cost band changes either torus's four-year cost by only ±$2,387. Even the lowest direct
copper price raises their central scores only to 0.355 and 0.447. Under the assumed links, only the plain mesh
screens for extra-short-reach energy, saving at most another 210 W (GDDR7) or 194 W (custom) in its central
power estimate. Those savings do not compensate for its lower throughput. The primary model uses the same
payload-rate PHY-power convention as the archival switched chassis.

**Scope.** The screen uses estimated cable routing and uniform expert traffic. It does not include retimers,
packet/schedule losses beyond the existing link efficiency, fabric-specific collective software optimization,
or inter-clique bridges. It tests topology substitutions on fixed chips and lane budgets. These are model
predictions for the tested choices, not hardware measurements or an optimization over switchless designs.

## AISim result and decision

[sim and model, `results/EXP37/hook.json` and `results/EXP35/analysis.json`.] The preregistered GDDR7
torus replay finishes at **0.4516× HGX B300 per four-year dollar**, 77.6% of the switched GDDR7 reference
(0.5818×). Six eligible single-stage layouts were replayed. The best uses four replicas of eight chips with
tensor parallelism and no expert parallelism. Its steady-model score is 0.4062 with a 1.1118 traffic multiplier
relative to B300. Both traces qualify (steady-window shares 83.2% and 79.7%) and carry 1,685 and 1,725 output
tok/s in the replay. The correction uses the R1 trace adjustment on the four-workload steady score, following
EXP35. AISim reads topology-aware analytic timing tables, so it checks the serving effect and leaves routing
performance unvalidated. The GDDR7 torus misses the 95% replay retention gate. No fixed substitution qualifies
for promotion. Keep the switched chassis as the reference; use direct variants as comparison cases in K3.
The custom 128k exception remains a reason to explore bandwidth allocation or hybrid links after routing.

A recompute reproduced all model cells exactly. A rerun from the AISim cache reproduced the same corrected
score and recorded each layout's per-trace results. Full repository tests pass (207). The timed replay
consumed 259.52 CPU seconds plus 4.77 CPU seconds for the final model run [measured, local `time -p`].

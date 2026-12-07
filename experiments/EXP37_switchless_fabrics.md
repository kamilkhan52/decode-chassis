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

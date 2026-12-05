# S3 verification of the custom-DRAM-die family (2026-12-05, session 9)

**Verdict: the EXP10 winner (1.37–1.40) is not buildable as modelled; the best buildable custom-die chassis found scores
about 0.64 (search workloads, chassis ÷ B300 tokens/s per four-year dollar at 35 tok/s per user), 0.54 with mid NRE over
5,000 boxes. No design reaches parity. Not a finding for the deck beyond this negative result.**

## 1. Fresh-agent feasibility review (results/S3/review_custom_die_feasibility.md)
Verdict "not buildable as modelled". Findings, each checked here:
1. **Per-die bandwidth** (confirmed, fixed as evaluator v4): 281–313 GB/s from a DDR5-density die breaks the envelope's
   column-path rule (~51 GB/s for a DDR5-class datapath). The review estimated 0.81 with an HBM-class die at 160 GB/s.
2. **Edge density 1.79 Tb/s/mm** is the UCIe-S specification maximum on organic substrate; measured silicon shows 0.448 and
   0.896 (3 nm logic on both ends). S3 now reports scores at the typical 0.9. Not yet changed in the evaluator: the bound is
   sourced, but a DRAM-process PHY at the spec maximum is unproven.
3. **Inputs that favour the chassis:** package cost (~$195 for a 36-die substrate), custom-die premium 1.25 (literature
   1.5–3×), collectives at NVLink latency, no package-yield loss, no NRE in the score. Quantified below.
4. **Package floorplan and reach** (confirmed, fixed as evaluator v4.1 in the same session): dies now sit in rings within
   the link's reach (UCIe-S 25 mm, UCIe-A 2 mm). Two rings of 2:1 dies fit on organic substrate (~91 mm side for the best
   design); an interposer holds one ring, so that family scores ≤ 0.06.

## 2. Re-optimisation under evaluator v4 (tools/s3_reoptimise.py, results/S3/reopt_v4)
A coarse sensitivity grid (144 device/layout columns × chip counts; densities paired with their class's maximum
bandwidth). Best per constraint set, then with adders [estimate] (package yield at 0.999 / 0.997 / 0.99 known-good-die
assembly yield per die, refresh loss 1 / 2 / 5 %, DRAM background 0.05 / 0.10 / 0.20 W per die) and custom-die premiums:

| Constraint set | Score | Adders low / mid / high | Premium 2× / 3× | Design |
|---|---|---|---|---|
| as searched | 0.728 | 0.702 / 0.659 / 0.520 | 0.568 / 0.440 | 14 chips × 48 dies, 0.25 Gb/mm², 120 GB/s, edge 1.79 |
| typical edge (0.9) | 0.655 | 0.637 / 0.609 / 0.518 | 0.517 / 0.404 | 16 chips × 32 dies, 0.198 Gb/mm², 150 GB/s |
| buildable under unfavourable inputs | 0.681 | 0.655 / 0.612 / 0.476 | 0.516 / 0.390 | 20 chips × 48 dies, edge 1.79 |
| both | **0.644** | 0.627 / 0.601 / 0.515 | 0.513 / 0.403 | 20 chips × 32 dies, 0.25 Gb/mm², 120 GB/s, edge 0.9 |

The last design: held-out workloads 0.54, launch-day attention 0.38–0.52, prices low / high 1.03 / 0.43, all inputs
favourable 1.15, all unfavourable 0.39. Four-year + NRE (docs/lit/H): mid $330M → 0.33 / 0.54 / 0.62 at 1,000 / 5,000 / 20,000
boxes. For comparison, EXP10's best GDDR7 design: 0.559 (held-out 0.52), mid NRE $200M → 0.29 / 0.47 / 0.54.

**Reading.** Once a die's bandwidth is tied to its datapath, a custom die is a GDDR7-class die without the GDDR7 package and
PHY; it keeps a 15 % edge over GDDR7 at mid inputs, which NRE and a realistic premium remove. The family's earlier lead came
from the evaluator gap.

**Under v4.1** (`results/S3/reopt_v41`, same grid plus the reach check): as searched 0.676 (16 chips × 32 HBM-density dies
of 150 GB/s, edge 1.79); typical edge 0.644; robust 0.650; robust + typical edge **0.644** (unchanged, same design: two
rings, 91 mm substrate). The 48-die designs above no longer fit within reach.

## 3. Novelty
Unchanged (docs/lit/G): "partly new". Moot while it does not win.

## 4. Grid v3 (stopped)
`results/S3/reopt` holds 348 of 1,920 columns of the v3 grid, run before the gap was confirmed. At the typical edge density
its best was 0.85; those points also exceed the column-path limit.

## 5. Follow-up on the finished restart

EXP14's final v4.1 leader requested 54 memory dies per logic die and scored 0.903× HGX B300 [model]. The lateral
distance from the outside of a ring to the logic die limits that geometry to 48 dies. Reserving the SerDes edge
reduces it to 47 [model, `results/EXP14/package_ablation.json`, `c3b1c4e`]. It also used the standard-package
maximum link density. The admissible leader in the saved population uses 48 dies around a larger logic die and
scores 0.739×, or 0.593× with mid design cost at 5,000 chassis [model and estimate]. Its base score is conditional
on the link and package assumptions. See `experiments/EXP14_search_s2_v41.md` for the price, power, and held-out results.

# EXP31 — G4 fidelity hook, first use: slowest-attention-group serving check on the G5 seed designs

Preregistered 2026-12-06 14:45 PT, Claude research worker, before any EXP31 replay. Plan G4 ("simulator fidelity
hook"). Inputs: evaluator v5.1 at `a3c553c`; AISim source build `ext/aisim-chassis` (base `b7bd9b98` plus our
`chassis_table` provider with EXP20's `grouped_attention` option).

## Question

The analytic evaluator scores every design at a steady state in which each decode step reads the *mean* context of
the running batch. With attention spread over data-parallel groups, a real step waits for the group holding the most
KV. EXP20 showed that this cut the B300-relative serving adjustment of a Qwen3 custom-memory chassis to 0.66–0.83,
while a GDDR7 chassis stayed within 0.92–1.01. The EXP13/EXP15 DeepSeek-R1 replays (0.985–1.10) used pooled timing and
never charged the slowest group. The G5 seeds differ in how many attention groups they use and how many sequences each
group holds: the EXP30 2×2 split custom design runs 16 groups of about 17 sequences, the EXP29 one-die custom design
10 groups of about 24, the GDDR7 leader 8 groups of about 11, and B300 8 groups of about 51 [model,
`tools/chassis_timing_table.py`]. **Does charging the slowest group on the search workload change the G5 ranking,
in particular the EXP30 ruling that custom memory with 2×2 split logic leads GDDR7 by 1.15×?**

## Hook (the reusable G4 piece)

`search/fidelity.py`: a design hash (canonical JSON of the validated design, evaluator version and check version), a
cache under `results/fidelity/cache/<hash>/<check>.json` so reruns skip finished work, and an admission registry: only
checks whose tool passed its G3 anchor may change a score; others are logged as diagnostics. Status at registration:

| Check | Tool | Status | Basis |
|---|---|---|---|
| `serving_slowest` | AISim + chassis_table, grouped attention | admitted as a *relative* serving adjustment | EXP13/15/17/20 integration checks; the B300 side is AISim's own calibrated path |
| `chiplet_cost` | Chiplet Actuary | admitted, relative split-vs-monolithic cost only | EXP27 (AMD EPYC within 8%) |
| `ddr5_stream` | Ramulator 2.0 | diagnostic (read-only domain passed, mixed failed) | EXP24 |
| `die_area`, `compute_area` | CACTI 7, LLMCompass | not admitted | EXP25, EXP26 |

`tools/fidelity_run.py` runs the hook on named designs or on the top N of a result file, one AISim process at a
time, detached. In G5 it is pointed at each generation's top ~5 by the search watcher.

## Method (`serving_slowest`)

Workload as the evaluator's primary: DeepSeek-R1 NVFP4 (`deepseek_v3`, fp4), table built at 8,192/1,024 and
35 tok/s per user by `tools/chassis_timing_table.py` (unchanged). Grouped provider exactly as EXP20: groups =
replica width ÷ attention tensor width; the per-KV-token coefficient from the table's context slope, checked linear
over the whole grid; `charge_skew` false (balanced arm) and true (slowest arm). Traffic: EXP13's two Mooncake windows,
`conv` and `tool` (primary), 2,000 requests each, and their mean-length synthetic controls. Goodput is EXP13's: the
largest closed-loop concurrency whose steady-window median time per output token is at most 1000/35 ms. Disaggregated
B300 prefill pool and KV transfer as EXP13. GPU denominators: EXP13's archived B300 (eight-way attention data
parallel) goodputs on the same traces and controls (`results/EXP13/goodput.jsonl`).

Adjustment per trace = (chassis trace ÷ chassis synthetic) ÷ (B300 trace ÷ B300 synthetic). A cell qualifies when its
selected run spends at least half of simulated time in the steady window (EXP20's rule). **Correction factor** for a
design = geometric mean of its slowest-arm adjustments over the qualified primary traces; with none qualified the
design is flagged and keeps its score. Corrected score = evaluator score × correction factor.

Hook regression (required before any result is used): the GDDR7 leader's freshly built table equals EXP13's archived
`gddr7_exp10_r1` table to 1e-9 relative, and the pooled (ungrouped) replay reproduces EXP13's GDDR7 goodput on both
traces within 2%. A second invocation returns every result from the cache without starting AISim.

Designs (frozen): EXP30 2×2 winner (48 dies × 16 chips, 225 FLOP/byte, 16 GT/s), EXP29 one-die custom (36 × 20, 250),
EXP29 GDDR7 leader (16 × 4 GB GDDR7, 32 chips, 323). SerDes-attached memory is not yet in the design language and is
not run.

## Predictions and decision rule

- Prediction: every slowest-arm adjustment lies in 0.75–0.97; the ordering between designs is uncertain because the
  GDDR7 leader holds the fewest sequences per group while the custom designs use the most groups.
- **Ruling.** If corrected(2×2) ≥ 1.10 × corrected(GDDR7), the EXP30 ruling stands. If it falls between 1.00 and 1.10×,
  custom memory with split logic is a seed, not separated (EXP29's wording). Below 1.00, GDDR7 leads G5.
- Any adjustment below 0.90 means the evaluator must carry a group-imbalance term before G5 launches (the score of a
  search that ignores it would be off by more than its own decision margins).

## Budget

Local Mac, one niced AISim process at a time, under 2 CPU-hours. Zero GPU. Outputs `results/EXP31/` and
`results/fidelity/`.

## Result (2026-12-06 14:30 PT, Claude research worker)

Run: `nice python3 -B tools/fidelity_run.py all` (detached, one AISim process; about 7 min in all). Output
`results/EXP31/analysis.json`, `regression.json`, cache `results/fidelity/cache/`. Five new tests (`tests/test_fidelity.py`).

- **Hook regression: passed.** The GDDR7 leader's freshly built table equals EXP13's archived table exactly, and the
  pooled replay reproduces EXP13's GDDR7 goodput on both traces exactly (2,002.8 and 2,226.5 tok/s) [sim, AISim].
- **Preregistered result.** Every cell qualifies (steady-window share 0.52–0.86). Adjustments, chassis ÷ B300
  [sim, AISim, `results/EXP31/analysis.json`]:

  | Design (evaluator layout) | Sequences per attention group | Even work, chat / tools | Busiest group charged, chat / tools | Factor | Score → corrected |
  |---|---|---|---|---|---|
  | Custom, 2×2 split, 48 × 16 (16 groups of 1 chip) | 17 | 1.078 / 0.989 | **0.509 / 0.488** | 0.499 | 0.645 → **0.322** |
  | Custom, one die, 36 × 20 (10 groups of 2 chips) | 24 | 1.093 / 1.002 | 0.705 / 0.652 | 0.678 | 0.593 → 0.402 |
  | GDDR7 leader, 32 chips (8 groups of 4 chips) | 11 | 1.094 / 1.062 | 0.662 / 0.629 | 0.645 | 0.559 → 0.361 |

  The even-work arm reproduces the earlier R1 picture (0.99–1.09). Charging the busiest group roughly halves the 2×2
  design's goodput on real traces. **Preregistered ruling: corrected(2×2) ÷ corrected(GDDR7) = 0.89 < 1.00, so GDDR7
  leads G5; and since every adjustment is below 0.90, the evaluator must carry a group-imbalance term before G5.**
  My prediction (0.75–0.97) was wrong: the losses are 0.49–0.71.
- **Mechanism.** On the chassis, MLA attention per cached token is expensive relative to the step (low FLOP per byte),
  and each data-parallel attention group holds only 11–24 sequences, so one long Mooncake request makes its group much
  slower than the mean. The B300's eight groups hold about 50 sequences each and lose only 13–23% to the same traffic.

### Post-hoc sensitivity: may the chassis choose its layout knowing the busiest group is charged?

Registered after seeing the 0.50 factor (`tools/exp31_layouts.py`, `results/EXP31/layouts.json`). The evaluator picks the
layout fastest at mean context; the serving software would pick the one fastest on real traffic. Every single-stage
layout within 60% of the best steady rate was replayed with its busiest group charged (tensor-parallel attention has no
groups and so no skew). factor = (trace goodput ÷ the evaluator layout's synthetic goodput) ÷ B300's trace factor
[sim, AISim]:

| Design | Layout (width, attention) | Steady rate vs best | Sequences per group | Factor |
|---|---|---|---|---|
| 2×2 custom | 16 chips, 16 groups | 1.00 | 17 | 0.499 |
| | 16 chips, 8 groups | 0.95 | 33 | 0.728 |
| | 16 chips, **4 groups** | 0.87 | 60 | **0.886** |
| One-die custom | 20 chips, 10 groups | 1.00 | 24 | 0.678 |
| | 20 chips, **5 groups** | 0.96 | 47 | **0.893** |
| | 20 chips, 20 groups | 0.91 | 11 | 0.343 |
| GDDR7 leader | 32 chips, 8 groups | 1.00 | 11 | 0.645 |
| | **4 replicas of 8 chips, tensor-parallel attention** | 0.77 | — | **1.041** |
| | 2 replicas of 16, tensor-parallel | 0.68 | — | 0.842 |
| | 32 chips, 4 groups | 0.73 | 16 | 0.598 |

Best-layout corrected scores: **2×2 custom 0.571, GDDR7 0.582, one-die custom 0.530; 2×2 ÷ GDDR7 = 0.98**, inside the
"not separated" band. All cells qualify. Fewer, larger attention groups (or tensor-parallel attention where MLA's
replicated latent cache is affordable) recover most of the loss, at 4–23% of steady-state rate.

### Reading

The steady-state evaluator overstates every chassis on real DeepSeek-R1 traffic, by 0.50–0.68× at its own layout
choice and by 0.89–1.04× when the layout may adapt. Group imbalance is a first-order term, larger than the gaps between
families, and must be inside the search objective, together with the layout choice it drives. The independent review
of EXP30 (`results/EXP30/independent_review.md`, same day) separately puts the 2×2 design at 0.62 (0.57–0.66). Both
results re-rule EXP30: custom memory with split logic is a seed, not separated from GDDR7.

Caveats: AISim's default decode routing is used on both sides; a context-aware router would shrink skew on both, more
on the side with fewer sequences per group. Two Mooncake traces only (the Bailian 2,000-request windows failed the
half-window rule in EXP20). B300 denominators are EXP13's archived cells (same build path; the pooled chassis replay
reproduced exactly). 0.25 CPU-hours, zero GPU.

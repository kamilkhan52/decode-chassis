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

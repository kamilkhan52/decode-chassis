# EXP55: calibrate the Qwen-family B300 reference with speculative decoding on measured frontiers

Preregistered 2026-12-12 02:45 PT (Claude Opus 5.5, research session), before any EXP55 computation.

## Question
After EXP53 the Qwen3-235B B300 reference is our step model with drafts (α 0.6) × DeepSeek-R1's measured ÷ model factor (1.546
at 35 tok/s). R1's factor was fitted with MTP in the model, so it is R1's uplift beyond speculation. Is the Qwen family's own
uplift beyond speculation the same? EXP03's Qwen3.5-397B GB300 factor (2.59 at 35 tok/s) was against a model without drafts, so
it includes the speculation gain. As with Llama (EXP52), the model's own family data should set its reference.

## Method
- Measured decode-only frontiers (tok/s per decode GPU against tok/s per user; disaggregated runs, none + MTP rows pooled, Pareto),
  as `tools/run_exp03.measured_frontier` builds R1's, for Qwen3.5-397B on GB300 and B300 (FP4 and FP8, 8k/1k; every group
  with ≥ 3 points), and the same for DeepSeek-R1 on B300 FP4 as the control (must reproduce 1.546 at 35 tok/s within 3 %).
- Model frontier with drafts allowed (α 0.6 for Qwen3.5, 0.708 for R1), same lengths, `best_at_target`.
- Factor f(u) = measured ÷ model at u = 35 (and 50).
- **Rule:** if the Qwen3.5 factor at 35 tok/s (best group, GPU-favourable) differs from R1's by more than 10 %, the Qwen3 reference
  uses the Qwen3.5 factor (a same-family measurement beats a cross-family one, as decided for Llama on 12 Dec 02:30) and the
  R1-factor version is kept as a labelled bound; Qwen3 ratios with speculation are then recomputed (steady ∝ 1 / reference,
  traffic factors held) and slides 65 and 69 updated. Otherwise the current reference stands.
- GB300 vs B300: B300 rows are used if they exist with ≥ 3 points; a GB300 factor is applied to the HGX B300 model only as
  "B300-equivalent" if no B300 group qualifies (stated).

Budget < 0.1 CPU-h. Runner `tools/exp55_qwen_factor.py` → `results/EXP55/`.

## Result (2026-12-12 02:52 PT; review running)
[model against measured, `results/EXP55/factors.json`, `results/EXP55/applied.json`] Control: R1 B300 FP4 at 35 tok/s, measured
45,281 vs model (drafts, α 0.708) 29,284 tok/s per server → **1.546, reproduced exactly**; R1 GB300 FP4 1.41. Qwen3.5-397B with
drafts (α 0.6): **GB300 FP4 1.18 (87,193 vs 73,793), GB300 FP8 0.99**; no B300 disaggregated Qwen3.5 rows. At 50 tok/s: R1 1.62,
Qwen3.5 FP4 1.56. By the rule (> 10 % apart at 35 tok/s) the Qwen3 reference uses the Qwen-family factor, 1.18 (best group,
GB300 as B300-equivalent as preregistered). Qwen3-235B with speculation on both sides, chat / coding:

| | Qwen factor 1.18 (rule) | 1.30 (× R1's B300 ÷ GB300) | R1 factor 1.546 (EXP53, bound) |
|---|---|---|---|
| HBM4 per chip | **1.08 / 1.21** | 0.99 / 1.10 | 0.83 / 0.92 |
| HBM3E per chip | **1.00 / 1.25** | 0.91 / 1.13 | 0.77 / 0.95 |
| GDDR7 via chiplets | 0.78 / 0.96 | 0.71 / 0.88 | 0.60 / 0.74 |

Not on the deck until the fresh review (`results/EXP55/review_2026-12-12.md`) is read.

## After the fresh review (2026-12-12 02:57 PT; `results/EXP55/review_2026-12-12.md`): the switch does not stand
- **Blocker accepted.** Qwen3.5's disaggregated GB300 runs start at 45.6 tok/s per user (FP4) and 54.6 (FP8); below the slowest
  run `interp_frontier` returns that run's throughput, so "1.18 at 35" divided a throughput measured at 45.6 tok/s by a model
  value at 35, the reading least favourable to the GPU (FP8's 0.99 has the same flaw). **In range** the Qwen3.5 factor is
  close to R1's: 1.44 vs 1.62 at 45.6 tok/s (11 %), 1.56 vs 1.62 at 50 (4 %). The preregistered trigger (> 10 % at 35 tok/s)
  cannot be evaluated at 35 and is not met at 50. **Ruling: the Qwen3 reference keeps R1's factor; Qwen3 HBM4 per chip with
  speculation on both sides stays 0.83 chat / 0.92 coding** (Qwen3.5 in-range factor 1.44 would give 0.89 / 0.99; the clamped
  1.18 gives 1.08 / 1.21, an upper bound for the chassis, not an estimate). EXP54 part A holds under both defensible references
  (0 designs ≥ 1.0 on both windows; best HBM4 0.91 / 0.94, or 0.97 / 1.01 at 1.44); part B is not triggered.
- **Majors accepted:** GB300 NVL72's slowest Qwen3.5 runs use 16-GPU layouts an HGX B300 cannot run; `gpu_baseline.layouts`
  omits `qwen35_397b` from its MoE list (no expert parallelism for Qwen3.5 in the model) — both push the factor up; the "scaled"
  1.30 variant has no sound basis (R1's B300 ÷ GB300 swings 1.10–1.31 with speed); `applied.json`'s α band held the factor
  fixed (with the factor refitted per α the band runs 0.79 / 0.89 / 1.04 for HBM4 chat at α 0.5 / 0.6 / 0.7).
- **Follow-ups (not done tonight):** EXP03's `qwen_factors` (2.59 at 35, used for the Qwen3.5 workload in `gpu_reference`)
  probably rests on the same clamp; add `qwen35_397b` to the MoE layouts and re-derive; both affect only the Qwen3.5 workload.

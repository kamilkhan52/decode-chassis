# EXP55: calibrate the Qwen-family B300 reference with speculative decoding on measured frontiers

Preregistered 2026-12-12 02:46 PT (Claude Opus 5.5, research session), before any EXP55 computation.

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

# EXP57: the Qwen3-235B B300 reference after EXP56's expert-parallel fix

Preregistered 2026-12-12 03:05 PT (Claude Opus 5.5, research session), before any Qwen3 ratio is computed under the new factor.
Known before writing this (EXP56 secondary, `results/EXP56/exp55_recheck.json`): with `qwen35_397b` in the MoE layouts and
drafts in the model (α 0.6), Qwen3.5's in-range GB300 FP4 measured ÷ model factor is **1.19 at 50 tok/s** and 1.50 at 75
(FP8: 0.80 at 54.6), against DeepSeek-R1's B300 FP4 1.62 / 1.64. EXP55's "within 4–11 %" came from the dense-only model. Since
the reference scales tokens/s linearly, the arithmetic consequence of a switch is also known: Qwen3 ratios × 1.546 / f.

## Question
EXP55's preregistered rule: if the Qwen-family factor differs from R1's by more than 10 %, the Qwen3 reference uses the Qwen
family's factor and R1's becomes a labelled bound. At 35 tok/s Qwen3.5 has no in-range data (slowest run 45.6); at 50 the gap is
now 27 %. Does the rule apply, and with what factor at 35?

## Method and rule (fixed now)
1. Factor at 35 = the in-range factor at the slowest measured Qwen3.5 speed at or above 35 that is a target in our grid (50
   tok/s, FP4, best group = max over FP4 / FP8 where both in range): f_Q = 1.19. A factor is held, never the throughput.
2. Two checks, each able to block the switch:
   (a) **kernel-maturity confound:** the fraction of our model's zero-overhead (roofline) ceiling that the measured runs reach,
       Qwen3.5 GB300 FP4 at 50 vs R1 B300 FP4 at 50. If Qwen3.5 reaches < 0.8× R1's fraction, its low factor may reflect
       immature kernels for its hybrid (Gated DeltaNet) attention, which Qwen3-235B (plain grouped-query attention) does not
       have; then the switch is blocked and the Qwen-factor numbers are a labelled chassis-favourable bound.
   (b) **reference plausibility:** the Qwen3 B300 reference with f_Q must stay ≥ 0.6 of its own zero-overhead ceiling.
3. If neither blocks: Qwen3 ratios with speculation (EXP53 basis) × 1.546 / f_Q become primary; R1's factor is the labelled
   GPU-favourable bound. Slides 65, 69, 70 and the cover / headline slides are updated.
4. A fresh adversarial review (Claude Fable 5.2 subagent: this decides the direction of a headline) reads this note and the
   results before anything reaches the deck; its blockers are applied.

Budget < 0.1 CPU-h. Runner `tools/exp57_qwen3_reference.py` → `results/EXP57/`.

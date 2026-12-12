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

## Result (2026-12-12 03:13 PT; after a fresh Fable 5.2 review, `results/EXP57/review_fable_2026-12-12.md`, "stands with changes")
[model against measured; model × sim for the ratios; `results/EXP57/result.json`, `same_layout_factors.json`, `applied.json`,
`exp54_requalify.json`; runners `tools/exp57_qwen3_reference.py` (main, `apply`), `tools/exp57_same_layout.py`.]
- **Checks as preregistered:** (a) Qwen3.5 GB300 reaches 0.935 / 1.00 of the zero-overhead ceiling at 50 / 75 tok/s, R1 B300
  1.084 / 0.871 → 0.86 / 1.15 (no block); (b) the Qwen3 reference with R1's factor is 1.13 / 1.21 of its ceiling, with 1.19
  0.87 / 0.93 (no block). **The review dropped both as evidence:** the "ceiling" keeps fitted efficiencies and R1's own
  measured runs exceed it (1.19× at 35), so neither tests kernel maturity or plausibility; (a) is 0.78 at 35.
- **Blocker applied: the 1.19 divides a measured TP16 / EP16 run by a model layout nobody ran (TP4 / EP4).** The Qwen3.5
  GB300 FP4 speculative frontier has three runs; "measured at 50" is 88 % the 45.6 tok/s TP16 / EP16 run. Same layout as
  measured (reproduced): **f = 1.3256** at α 0.6 (1.55 at 0.5, 1.14 at 0.7); TP8 / EP8 1.25; model's best 1.19; at the
  83.2 tok/s TP8 run itself 1.62. R1's 1.546 is also a same-layout factor (TP8 / EP8 both sides).
- **Blocker applied: why the factor is low.** Without speculation Qwen3.5's runs cover 35 tok/s (from 23.9) and its factor is
  1.60 at 35 against R1's 1.55: same kernel uplift. The whole gap is one speculative run gaining 1.29–1.35× where our draft
  model (α 0.6, depth 3) predicts 1.86×. f_Q rests on that one run; whether Qwen3-235B with an EAGLE-style head on an HGX
  B300 shares the shortfall is unmeasured. Floor from the dominated plain runs: f(35) ≥ 1.00.
- **Qwen3-235B with speculation on both sides, 35 tok/s per user, per four-year $, margin 0.5, chat / coding:**

  | | Primary (same-layout Qwen factor 1.33) | Chassis-favourable (1.19) | GPU-favourable bound (R1 1.546) | α 0.5–0.7 moved on both sides |
  |---|---|---|---|---|
  | HBM4 per chip | **0.97 / 1.08** | 1.08 / 1.20 | 0.83 / 0.92 | 0.97–1.00 / 1.03–1.19 |
  | HBM3E per chip | **0.89 / 1.11** | 1.00 / 1.24 | 0.77 / 0.95 | 0.81–1.04 / 0.98–1.38 |
  | GDDR7 via chiplets | **0.70 / 0.86** | 0.78 / 0.96 | 0.60 / 0.74 | 0.67–0.83 / 0.80–1.11 |

  Reading: **about even on Qwen3 (HBM4 0.97–1.08), not a win**; below 1 against the GPU-favourable bound. FP4 on both sides
  was checked in EXP45 (HBM4 1.51 vs FP8 1.58 without speculation): precision does not drive it.
- **Rule, labelled exploratory (review Major 2):** EXP55's rule ("at 35") cannot be evaluated and EXP57's checks were fixed
  after 1.19 was known. Frozen in Decisions 12 Dec 03:13: primary = same-layout family factor; the R1 bound is always shown
  beside it; a win claim needs the bound ≥ 1.0 as well; no further Qwen reference change without new public runs.
- **EXP54 part A re-qualified** (proxies × 1.546 / 1.3256): **4 of 10,516 designs reach 1.0 on both windows** (best HBM4,
  9 chips × 6 stacks, 175 FLOP/byte: 1.06 / 1.09); none at the bound. The reference moved 14 % (> 10 %), so EXP54 part B
  is triggered by its own preregistration (an AISim replay of the best qualifier, not a search; corrected 03:20).
- Public draft acceptance (`docs/lit/public_draft_acceptance_2026-12-12.md`): Qwen3-235B EAGLE-3 heads α 0.62–0.72 on chat-like
  benchmarks, 0.74–0.84 on code; on coding traffic a higher α favours the B300 (HBM4 coding at α 0.8 with the factor held:
  0.95 primary). Not applied: card α and our calibrated α are different bases.

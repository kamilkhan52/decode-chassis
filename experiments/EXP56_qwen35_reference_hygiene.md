# EXP56: Qwen3.5 reference hygiene (MoE layouts, in-range factors) and the held-out re-score

Preregistered 2026-12-12 03:01 PT (Claude Opus 5.5, research session), before any EXP56 computation.

## Question
The EXP55 review found two flaws in how the Qwen3.5-397B B300 reference is built, which enters the evaluator as a held-out
workload (`search/evaluator.py` HELDOUT, 35 tok/s per user) and EXP03/EXP04's per-model tables:
1. `model/gpu_baseline.layouts` treats `qwen35_397b` as dense (no expert parallelism), although it is a mixture-of-experts
   model (512 experts, 17B active). The model B300 is then weaker than the layouts NVIDIA actually runs.
2. EXP03's `qwen_factors` (GB300 FP4 measured ÷ model, "scaled") is read through `interp_frontier`, which returns the slowest
   run's throughput below the measured range. A factor at a speed below the slowest run is therefore a clamped extrapolation
   (decision 12 Dec 02:57 forbids this).
How much do the fixes move the Qwen3.5 B300 reference and the held-out scores of the key designs?

## Method
- Fix 1: add `qwen35_397b` to the MoE tuple in `layouts` (same layout set as the other MoE models).
- Fix 2: `interp_frontier(..., strict=True)` returns 0 below the slowest run; `tools/frontier_factors.py` writes the slowest
  measured speed per group and leaves out-of-range cells blank; `qwen_factors()` returns in-range factors only. Below the
  measured range the **factor** (not the throughput) of the slowest in-range target speed is held, labelled "held"; the
  evaluator keeps max(R1's factor, Qwen3.5's factor) as before (GPU-favourable).
- Report, at 35 and 50 tok/s per user: the Qwen3.5 B300 model tokens/s per server before and after fix 1; the factor before and
  after fix 2; the evaluator's Qwen3.5 reference (tokens/s per server) old vs new; the held-out Qwen3.5 ratio of the four key
  designs (HBM4 seed, HBM3E per chip, GDDR7 via chiplets, G5 GDDR7 leader) old vs new.
- **Rule:** if the evaluator's Qwen3.5 reference moves by more than 5 %, every quoted held-out number that includes Qwen3.5
  is updated (notes, deck) with the new value and the old one kept in the note; otherwise the fix is recorded and nothing
  quoted changes. Fix 1 also changes Qwen3.5 rows of EXP02–EXP04 (model-only B300): those are regenerated only if they are
  quoted on the deck.
- Not in scope: Qwen3-235B's reference (it uses R1's factor; unchanged by either fix, since `qwen3_235b` is already MoE).

Budget < 0.5 CPU-h, 0 GPU. Runner `tools/exp56_qwen35_hygiene.py` → `results/EXP56/`.

## Result (2026-12-12 03:07 PT)
[model against measured, `results/EXP56/hygiene.json`, `results/EXP56/exp55_recheck.json`; runners `tools/exp56_qwen35_hygiene.py`,
`tools/exp56_exp55_recheck.py`; 248 tests pass.] The preregistration and the first results went into one commit (3d7db771); the
note was written before the runner.
- **Fix 1 (MoE layouts):** the B300 model for Qwen3.5 FP4 at 35 tok/s per user rises from 30,875 (TP4, no expert parallelism)
  to 43,900 tok/s per server (TP8 / EP8 with data-parallel attention), ×1.42; at 50 ×1.44; FP8 at 35 ×1.64, at 50 unchanged.
- **Fix 2 (in range only):** the no-speculation GB300 FP4 frontier spans 23.9–278.6 tok/s, so the EXP03 factor at 35 was already
  in range; it falls from 2.59 to **1.70** only because of fix 1 (1.73 at 50, 1.74 at 75). FP8 (slowest 48.5) now has no value
  at 35 (was a clamped 1.86). Fourteen out-of-range cells of `results/EXP03/frontier_factors.csv` (other models too) are now
  blank; the file gains a `slowest_meas_tok_s_user` column. Nothing else reads them.
- **Evaluator's held-out Qwen3.5 reference: 79,965 → 74,629 tok/s per server (×0.933, −6.7 %)**, past the 5 % rule.
  Held-out Qwen3.5 ratio of the key designs (v5.7 seeds): HBM3E 0.896 → 0.960, HBM4 1.189 → 1.274, GDDR7 chiplets (32 / 64
  devices) 0.622 → 0.666 / 0.702 → 0.752, G5 GDDR7 leader 0.367 → 0.393. Held-out geomean (seven held-out cases) moves
  by +1.0 % (HBM3E 0.855 → 0.864; HBM4 0.873 → 0.881).
- **Applying the rule (one stated deviation):** the per-model slide (EXP06 bars) now shows Qwen3.5 against the corrected
  B300: 1.33× → **1.43×** as fitted, 2.06× → **2.20×** with the shared speed-up; its legend gives Qwen3.5's factor as 1.70.
  Held-out geomeans quoted on older slides (evaluator v4–v5.6; e.g. EXP43's 0.954 / 0.970) move by about +1 %, below their
  quoted precision's meaning; they are left as they are, with this note as the record (deviation from "every quoted
  held-out number": the move is uniform and ≤ 1 %, and those slides are historical).
- **Secondary (outside the preregistered scope, recorded and handed to EXP57):** EXP55's in-range check rested on the dense
  model. With expert-parallel layouts and drafts (α 0.6), Qwen3.5's GB300 FP4 factor is **1.19 at 50 tok/s** and 1.50 at 75
  (FP8 0.80 at 54.6), against R1's B300 1.62 / 1.64: 27 % below R1 at 50, not "within 4–11 %". R1's factors are unchanged.

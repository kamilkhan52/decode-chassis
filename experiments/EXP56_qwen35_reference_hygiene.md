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

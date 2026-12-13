# EXP68: where do the final HBM designs lose tokens per TB/s against the B300?

Preregistered 2026-12-13 01:07 PT (Claude Opus 5.5, research session), before any counterfactual is run. Model only.

## Question

The final report's best designs, HBM3E per chip (9 chips × 8 stacks, 74 TB/s, 300 FLOP/byte) and HBM4 per chip (9 × 7 stacks,
129 TB/s, 150 FLOP/byte), have 1.2–2.0× the HGX B300's memory bandwidth (64 TB/s) but, with speculative decoding on both sides,
deliver only 0.42–0.61× its Qwen3-235B coding tokens (`docs/final_report.md` Section 2.4): about 0.26–0.42× its tokens per TB/s.
The report explains this only with an [estimate] list (Section 5.2 "Where the bandwidth goes"). EXP42 split the same gap for the
abandoned 32-chip GDDR7 design without speculation. **Which differences between the HBM designs and the B300 account for the gap
on the speculation basis, and how much does each cost?**

## Method (fixed now)

Counterfactual decomposition in the chassis step model (`model.chassis.evaluate`, evaluator v5.7 reference setting
`search.evaluator.SETTING` = mid inputs, 53 µs per layer, collective factor 1.0, memory efficiency 0.62), steady model, as in EXP42
(`tools/exp42_decompose.py`). Cases at 35 tok/s per user:
1. Qwen3-235B FP8, Bailian coding lengths (5,836 in / 796 out), EAGLE-style drafts on both sides at α 0.6 (EXP53 path: Qwen3 added
   to the draft-capable set, fitted parameters with mtp_alpha 0.6 for both sides).
2. Qwen3-235B FP8, Bailian chat lengths (2,151 in / 416 out), same.
3. DeepSeek-R1 FP4, 8k in / 1k out, multi-token prediction on both sides (α 0.708, the evaluator default).

Starting from each design, swap in the B300's value for each of six terms, in all 2^6 = 64 combinations, and record tokens/s per
TB/s of the design's own memory bandwidth (held fixed):
- **A compute per byte:** per-chip FP8 / FP4 / BF16 peaks raised to the B300's FLOP per byte (562.5 / 1,687.5 / 281).
- **B fabric bandwidth per byte:** per-chip link raised to the B300's NVLink per byte of memory bandwidth (900 GB/s ÷ 8 TB/s).
- **C memory efficiency:** 0.62 → the B300's fitted value.
- **D serving term:** the evaluator's busiest-attention-group charge (chassis only, ≤ 32k in) off.
- **E chip granularity:** 9 chips → 8 chips with the same totals (bandwidth, capacity, compute, link scaled by 9/8).
- **G memory capacity per TB/s:** per-chip capacity raised to the B300's 33.5 GB per TB/s (268 GB usable ÷ 8 TB/s).

Shapley values on log(tokens per TB/s) give each term's share. Outside the chassis model, **F evaluation asymmetry**: the B300
reference is its model × its measured ÷ model factor (R1 1.546; Qwen3 1.546 at the R1 end, 1.33 at the Qwen end); its share is its
log. **Closure:** with A–G all swapped, the chassis model should reproduce the B300's own modelled tokens per TB/s
(`model.gpu_baseline.best_at_target("b300", …)` with the same draft setting) within ±10 %; otherwise the remainder is a named
residual.

## What the result means

- A term is **material** if its Shapley share is ≥ 15 % of the log gap on Qwen3 coding.
- If A (compute per byte) is material on Qwen3 with drafts but not without (compare EXP42), the report's statement that drafts
  favour the higher-compute design is confirmed as the main mechanism, and a speculation-aware search should explore compute per
  byte above 300 with its power and area cost.
- If G (capacity per TB/s) is material, the final designs are short of KV room for speculation; a search should explore 36 GB
  stacks (allowed) and more stacks per chip.
- If F is the largest single term, the chassis loses mainly to the GPU's measured software advantage (as on R1 in EXP42).
- Prior (written now): Qwen3 coding, HBM4: A 25–40 %, G 15–25 %, F 20–30 %, D under 10 %, B under 10 %, C about 10 %, E under 5 %;
  HBM3E: A smaller (10–20 %), G smaller, F larger.

Budget: under 0.2 CPU-hour on the Mac, single process. Script `tools/exp68_decompose.py` → `results/EXP68/analysis.json`. No
pricing follow-up in this experiment (that would be the speculation-aware search's job).

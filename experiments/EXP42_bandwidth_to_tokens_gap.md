# EXP42 · Why does the chassis turn memory bandwidth into about 5× fewer tokens than B300?

Preregistered 2026-12-11 01:55 PT, Claude research, Plan Phase 7 (follow-up of EXP41). Written after EXP41 and after
reading one step-time breakdown of each side (below); no counterfactual had been run.

## Question

EXP41 found that the GDDR7 leader (32 chips × 16 GDDR7, 61.44 TB/s, $176k) has about HGX B300's memory bandwidth
(64 TB/s, $425k) but at 35 tok/s per user on DeepSeek-R1 serves 133 tok/s per TB/s of bandwidth against B300's 708
(measured frontier; 458 in our calibrated model). That gap, not memory cost, is why the chassis loses to both GPU
systems (0.46–0.53× per four-year $). Kamil's hypothesis assumes compute "sized only to sit near the knee of the
roofline". **Which differences between the two sides account for the gap, and how much does each one cost?**

Breakdown read before writing this (R1, 35 tok/s per user, ms per MTP step) [model]:
chassis attention 16.4, fabric communication 14.9, fixed per-layer 10.8, expert weights 9.7, other weights 3.6,
draft 2.0 at batch 234 (draft depth 2); B300 model attention 21.6, communication 6.5, fixed 9.0, experts 7.5, other
3.3, draft 0.9 at batch 837 per 8 GPUs (depth 1).

## Method

Counterfactual decomposition in the chassis step model (`model/chassis.evaluate`, evaluator v5.5 reference setting,
`search.evaluator.SETTING`), on the four search workloads at 35 tok/s per user. Starting from the GDDR7 leader, swap
in B300's value for each of five terms, in all 2^5 = 32 combinations, and record tokens/s per TB/s of chassis memory
bandwidth (bandwidth itself is held at 61.44 TB/s):

- **A compute per byte:** per-chip FP8/FP4/BF16 peaks raised to B300's FLOP per byte (562.5 FP8, 1,687.5 FP4,
  281 BF16 against the chassis's 323 / 646 / 161).
- **B fabric bandwidth per byte:** per-chip link raised to B300's NVLink per byte of memory bandwidth
  (900 GB/s ÷ 8 TB/s = 0.1125 → 216 GB/s per chip against 150).
- **C memory efficiency:** 0.62 (the chassis reference) → 0.762 (fitted on B300).
- **D serving term:** the v5.4 busiest-attention-group charge (chassis only) off.
- **E chip granularity:** 32 chips → 8 chips of four times the bandwidth, capacity, compute and link each (same
  totals), as B300's 8 GPUs.

Shapley values on log(tokens per TB/s) give each term's share of the gap, independent of order. Outside the chassis
model, **F evaluation asymmetry**: B300's reference is raised from its model to its measured frontier (1.546× on R1;
GPU-favourable rule of EXP03), which the chassis never gets; its share is its log, exactly.

**Closure test.** With A–E all swapped, the chassis model should reproduce B300's own modeled tokens per TB/s
(`model.gpu_baseline.best_at_target("b300", …)`) within ±10% on each workload. If it does not, the remaining
difference is reported as a residual term and the cause named if it can be found.

## What the result means

- A term is **material** if its Shapley share is ≥ 15% of the log gap on R1.
- If A (compute) is material, the premise "compute sized near the knee of the roofline is enough for decode" fails
  for this workload set; the size of A says how much more compute per byte the chassis would need and what that buys.
- If F is the largest single term, the chassis loses mainly because the GPU side is measured and the chassis side is
  modelled with GPU-derived overheads; that is a fairness question for the evaluation, not a hardware fact, and the
  verdicts of EXP35–EXP41 would need a chassis-side bound with the same factor.
- Prior (written now): F about 30% of the log gap, B (fabric) 20–30%, A 15–25%, E 10–20%, C about 10%, D under 10%.

Follow-up (only if a chassis-side term is material): price the swap (more compute die area, more SerDes lanes, fewer
larger chips) in evaluator v5.5 and report tokens per four-year $ against B300 and NVL72. Budget: CPU < 1 hour, Mac.

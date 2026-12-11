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

## Result (2026-12-11 01:50 PT)

Run: `python3 -B tools/exp42_decompose.py` → `results/EXP42/analysis.json` (3 s). Figure:
`deck_figs/exp42_gap.py` → `slides_deck/figs/exp42_gap.png`.

**Closure passes on all four workloads.** With A–E swapped, the chassis model gives 0.976–0.989 of B300's own
modeled tokens per TB/s (residual 1.1–2.4%) [model]. The decomposition therefore accounts for the modeled gap.

Tokens/s per TB/s of memory bandwidth at 35 tok/s per user, and each term's factor (Shapley, exp of the log share):

| Workload | chassis | B300 model | B300 reference | gap | F GPU measured ÷ model | E 32 small chips | A compute per byte | D serving charge | B fabric | C memory efficiency |
|---|---|---|---|---|---|---|---|---|---|---|
| DeepSeek-R1 8k | 133 | 458 | 708 | 5.30× | 1.55 (26%) | 1.53 (25%) | 1.50 (24%) | 1.22 (12%) | 1.12 (7%) | 1.09 (5%) |
| Qwen3-235B 8k | 93 | 310 | 479 | 5.14× | 1.55 (27%) | 1.83 (37%) | 1.00 (0%) | 1.16 (9%) | 1.12 (7%) | 1.36 (19%) |
| Llama-3.1-70B 8k | 100 | 258 | 399 | 4.01× | 1.55 (31%) | 1.80 (42%) | 1.02 (1%) | 1.00 (0%) | 1.13 (9%) | 1.24 (15%) |
| DeepSeek-V3.2 128k | 108 | 250 | 387 | 3.57× | 1.55 (34%) | 1.70 (42%) | 1.18 (13%) | 1.00 (0%) | 1.03 (3%) | 1.09 (7%) |

Material on R1 (≥ 15% of the log gap): **F, E and A**, about a quarter each. Prior: F right (26% vs ~30%); E larger
than expected (25–42% vs 10–20%); fabric bandwidth smaller (3–9% vs 20–30%).

**Mechanisms (from the layouts in `combos`).**
- **E, many small chips (largest hardware term on every workload, 1.53–1.83×).** Each chip holds 64 GB, so a model
  replica must span more chips: R1 runs expert-parallel over 32 chips with 4-way tensor-parallel attention instead of
  over 8; Llama-3.1-70B needs 8-way tensor parallelism instead of 2-way. Wider layouts pay more collective time (R1:
  14.9 → 6.3 ms per step with 8 large chips) and more per-layer fixed time (10.8 → 9.0 ms), so less of the 28.6 ms
  per-token budget is left for batch-proportional work: batch 234 → 361.
- **A, compute per byte (R1 1.50×, V3.2 1.18×, others ≈ 1.0).** DeepSeek's latent attention is compute-bound on a chip
  with 323 FLOP per byte at batch 234 and 8.7k context (attention 16.4 ms per step). Raising to B300's 562 FLOP per byte
  lets attention use 2-way instead of 4-way tensor parallelism and raises the batch to 322. The premise "compute sized
  near the roofline knee" fails for latent attention at 8k context.
- **F, evaluation asymmetry (1.55× everywhere).** B300 is credited with its measured frontier, 1.55× above our
  calibrated model on R1 (and that factor is applied to its model-only workloads), while the chassis is scored by the
  model alone. This is the GPU-favourable rule (EXP03). **Crediting the chassis with the same factor gives 0.82× B300
  and 0.82× NVL72 per four-year $ (GDDR7), 0.76× and 0.75× (custom torus)** [model, `credited_F`]: still below
  parity, so the EXP41 verdict holds without the asymmetry.
- D (busiest-group charge, chassis only) 1.16–1.22× on the two ≤ 32k MoE workloads; B and C are small.

**Can the chassis buy back E or A? (preregistered follow-up, evaluator v5.5)** [model, `pricing`]
- More compute per byte is infeasible: the leader already provisions 13.98 kW at unfavourable inputs; 400 FLOP/byte
  needs 15.4 kW, 562.5 needs 18.4 kW. Without the power cap it is worth only +2% (search score 0.4575 → 0.466): R1
  gains 1.26×, but the energy cost lowers Qwen3 and Llama.
- Fewer, larger chips are infeasible with GDDR7: 16 devices per chip is the shoreline limit (32 or 64 rejected).
  Keeping 16 devices but fewer chips removes bandwidth: 24 chips 0.369, 16 chips 0.297.
- More SerDes lanes (16 or 24) break the provisioning cap.

**Ruling.** The chassis loses on converting bandwidth into tokens, not on memory cost. About a quarter of the gap is
the GPU's measured software uplift; the rest is mostly structural for commodity memory: a GDDR7 chip can only
attach 16 devices (64 GB, 1.92 TB/s), so replicas span many chips and pay collective and fixed time, and the compute
that latent attention wants does not fit the 14 kW budget. This is consistent with EXP31–EXP41 (wider layouts lost
more on real traffic). A design that escapes it needs much more memory bandwidth and capacity per compute chip
(HBM-class attach, or a memory that stacks many devices behind one edge), which is what the GPU already has. The
custom-DRAM family is the project's partial attempt (40 dies, 4.8 TB/s and 90 GB per chip on 16 chips) and is
limited by package reach (EXP18, EXP28, EXP38); this decomposition was run only on the GDDR7 leader.

Deviations: none from the method. CPU < 0.01 h, no GPU.

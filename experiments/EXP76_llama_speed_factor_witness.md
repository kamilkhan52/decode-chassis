# EXP76: does a Llama-own measured ÷ model factor hold or fall between 35 and 75 tok/s per user? (B200 witness)

Preregistered 2026-12-16 04:13 PT (Claude Opus 5.5, research session), before any EXP76 computation. Plan "Next candidates
(15 Dec 23:24)" item (a).

## Question
EXP74's 75 tok/s cell is undecided (HBM3E full mesh 0.87–1.00, torus 0.83–0.96 per four-year $) because the GPU-favourable
B300 reference borrows R1's measured ÷ model factor, and no measured B300 R1 run lies between 42.5 and 95.2 tok/s; the R1
witnesses disagree (B200 FP4 holds its factor to 76 tok/s, B300/B200 FP8 fall by about a quarter). No public B300 Qwen3 or Llama
run exists in our snapshot, but InferenceX has 132 B200 Llama-3.3-70B FP8 runs (TRT-LLM and vLLM, TP1–8, 1k/1k, 1k/8k, 8k/1k)
and 132 B200 FP4 runs. Does the Llama-own factor (measured aggregated frontier ÷ the Llama-refit step model's best decode-only
layout at the same speed) hold or fall from 35 to 75 tok/s? This is a third witness for the 75 tok/s cell, from a dense model.

## Method
1. For u in 20, 25, 30, 35, 40, 45, 50, 60, 75, 90 tok/s per user and each length pair (1k/1k, 1k/8k, 8k/1k), B200 FP8:
   measured = best output tok/s per GPU with median TPOT ≤ 1/u over all frameworks (`tools/exp52_llama_b300.py::b200_frontier`);
   model = `best_at_target("b200", "llama31_70b", "fp8", isl + osl/2, isl + osl, 1/u, P_trt)` with EXP52's TRT refit (the
   parameters of the central Llama reference C_trt). Factor f(u) = measured ÷ model.
2. Same with the FP4 runs as a check (the model's FP8 path is used for both; FP4 only reads as a trend, not a level).
3. Statistic: r = f(75) ÷ f(35) per length pair; also f(75) ÷ max(f(35), f(50)).

## Decision rule (on the FP8 median of r over the length pairs that have a measured point at both speeds)
- r ≥ 0.95: the Llama witness says the factor **holds** → leans to the GPU-favourable end of the 75 tok/s cell (0.87 / 0.83).
- r ≤ 0.85: the factor **falls** → leans to the factor-interpolated (chassis-favourable) end (1.00 / 0.96).
- between: no lean.
Whatever the result, the cell stays a range in the deck and report (one witness on a different model and an aggregated
frontier cannot replace a B300 run); only the stated lean may change. Caveat stated with the result: aggregated runs include
prefill, whose share changes with concurrency.

Budget: < 0.1 CPU-h on the Mac. No GPU. Runner: `tools/exp76_llama_speed_factor.py` → `results/EXP76/factors.json`.

## Result (2026-12-16 04:14 PT; `results/EXP76/factors.json`)
Preregistered statistic, grid frontier (best measured run with TPOT ≤ 1/u ÷ model at u), r = f(75) ÷ f(35), FP8:
1k/1k 1.17, 1k/8k 0.88, 8k/1k 0.90; **median 0.90 → between 0.85 and 0.95: no lean** (FP4 check: 1.13 / 0.73 / 0.82, median 0.82).
The grid statistic is a step function: the measured runs sit at concurrency 16/32/64/128 and TP 1/2/4/8, so between runs the same
measured point is compared against a model that keeps rising with u, and f(u) zig-zags by ±20 % (e.g. FP8 1k/8k 0.87 → 0.93 → 0.74 →
0.89 → 0.76 → 0.99 from 40 to 90 tok/s). It cannot resolve a trend of the size in question (EXP74's FP8 R1 witnesses fall by ~25 %).

## Exploratory addendum (04:14 PT, not preregistered, no review): factor on each measured Pareto run at its own speed
The method of EXP74's R1 witness (`tools/exp76_pareto_points.py` → `results/EXP76/pareto_points.json`). B200 Llama-3.3-70B, measured ÷
EXP52 TRT-refit model (decode-only, same speed), the runs nearest 35–50 and 70–95 tok/s:

| precision, lengths | ~35–50 tok/s | ~65–75 tok/s | ~95–100 tok/s |
|---|---|---|---|
| FP8 1k/8k (decode-dominated) | 0.98 (47.6) | 1.00 (68.7) | 1.10 (94.9) |
| FP8 1k/1k | 0.50 (33.4), 0.60 (53.1) | 0.68 (74.5) | 0.79 (101.5) |
| FP8 8k/1k | 0.33 (44.1) | 0.32 (66.2) | 0.35 (92.9) |
| FP4 1k/8k | 1.03 (38.9), 1.18 (52.3) | 1.05 (70.3) | 1.09 (94.7) |
| FP4 1k/1k | 0.69 (45.1) | 0.85 (64.9) | 0.86 (82.6) |
| FP4 8k/1k | 0.43 (34.0), 0.43 (52.3) | 0.39 (73.2) | 0.41 (100.1) |

Read run by run, the Llama factor **holds or rises** from 35–50 to 70–75 tok/s on every FP8 length pair and on the decode-dominated
FP4 pair (the FP4 1k/8k run at 52 tok/s is the one high outlier, so r = 0.89 against it); it falls only past ~120 tok/s (TP8,
concurrency ≤ 16). The levels differ by length pair because aggregated runs carry prefill (8k/1k: ~0.3–0.4); the trend within a
pair is what this witness reads. This is the B200 FP4 R1 witness's shape (holds to 76 tok/s), not the FP8 R1 witnesses' (fall ~25 %).

**Reading.** Preregistered rule: no lean. The run-by-run reading leans to the GPU-favourable end of EXP74's 75 tok/s cell (HBM3E full
mesh ~0.87, torus ~0.83 on the monotone basis), now on two witnesses (B200 FP4 R1, B200 Llama FP8 and FP4) against two (B300 FP8 R1,
B200 FP8 R1). Caveats: Llama is dense with no expert parallelism, so its factor need not follow R1's; aggregated runs; B200, not
B300. **The cell stays a range (0.87–1.00 / 0.83–0.96); no number changes. The verdict "no parity at any speed" is unaffected
either way.** Compute: < 0.01 CPU-h. [measured (InferenceX B200, snapshot 2026-12-04), model (EXP52 TRT refit)]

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

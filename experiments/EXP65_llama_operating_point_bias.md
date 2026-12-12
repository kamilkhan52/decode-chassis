# EXP65: Llama step-model bias at the operating point (B200 FP8, 35–50 tok/s per user)

Written 2026-12-12 04:36 PT (Opus 5.5). Exploratory reading of existing EXP52 data; not preregistered (20-minute
session), no new runs, no review.

**Question.** Does the Llama-calibrated B300 reference (EXP52 C_trt) rest on large-batch low-precision Blackwell runs at
the operating speed, and is the model ≈ measured there? If yes, the "R1 uplift" bound (B_trt = calibrated × R1's 1.55/1.62)
has no Llama-specific support.

**Data.** `results/EXP52/points.json`: 132 InferenceX B200 Llama-3.3-70B points, all **FP8** (no FP4 Llama runs in the
snapshot), TRT-LLM and vLLM, concurrency ≤ 128. Band: measured TPOT 20.0–28.6 ms (35–50 tok/s per user).

**Result** [model against measured, `results/EXP65/llama_operating_point_bias.json`]. 16 points in the band, concurrency
8–128, up to 4,784 output tok/s per GPU (TRT TP1, 128 requests, 1k/8k, 37 tok/s). Model ÷ measured TPOT:
- TRT refit (the central reference's parameters): median 0.935 (0.62–1.05); TRT points only 0.958 (0.86–1.05, n 8).
- The two largest-batch TRT points (128 requests): 0.88 and 0.98.
- An R1-like uplift would need the model ≈ 1.55–1.62× *slower* than measured. Every point is ≤ 1.05.

**Reading.** At the operating speed and at the largest public batches, the Llama-calibrated model matches or slightly
beats measured B200 FP8 (GPU-favourable by ~4–7 %). Nothing in the Llama data supports the R1-uplift bound; with EXP64
(batch 16, model 0.73–0.85 of measured, no uplift) the two checks agree. Limits: B200 not B300, FP8 not FP4, concurrency
≤ 128 while the reference extrapolates to ~140 per replica, aggregated serving (prefill shares the GPU, which slows the
measured side, so the true decode-only bias may be a little higher than these medians). The bound stays on the deck as a
labelled GPU-favourable bound; the central Llama range (1.0–1.65) is unchanged.

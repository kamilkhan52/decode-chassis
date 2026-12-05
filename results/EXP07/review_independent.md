# EXP07 independent adversarial review (2026-12-05, Claude Opus 5.5, fresh context)

**Verdict:** the measurements are sound and the qualitative conclusion holds: with a launch-day kernel, DeepSeek-R1 stays below parity. The 0.45× headline is overstated as a point value. R = 0.25 mostly describes our plain Triton kernel on Hopper, and mapping R onto the fitted 0.318 is an assumption no one has checked. Defensible readings of the same data span about 0.45–0.78×. There are no blockers, four major findings and four minor ones.

What checks out (Question 1): the FLOP count (2·128·(576+512) per key per query token) matches `attn_decode_flops`. Bytes are the unique KV bytes. Triton 3.2's `do_bench` flushes a 256 MB buffer before each repetition. Each headline cell holds at least 300 MB of KV, far more than the 50 MB L2. Autotuning runs in the untimed `f()` call (bench_mla.py:260). FlashInfer's split ckv/kpe copies are made outside the timed region. The contiguous cache used by the torch path does not enter R. The FlashMLA scale bug was handled honestly. R is 0.252 with FlashMLA excluded, and the extra 0.078 grid point was disclosed and is better than extrapolating.

## 1. R ≈ 0.25 measures this Triton kernel, not "launch-day kernels" (major)
Evidence (H100 cases.jsonl, 8k context):
- The fused generic kernel is no faster than the unfused path. That path makes two cuBLAS batched matrix multiplies and materialises fp32 scores. The unfused path is faster in 10 of the 16 headline cells, for example at B=256, q_len 4: 22,598 µs unfused against 25,107 µs Triton, and at B=128, q_len 3: 8,255 µs against 9,386 µs. A sound fused kernel should beat it by a wide margin.
- Triton holds flat at 93–104 TFLOPS for every batch ≥ 8 and every q_len. That is 0.11 of the spec peak and 0.19 of the attained GEMM rate, a throughput ceiling of the kernel itself, not of the workload.
- FlashInfer fa2 does not use TMA or wgmma and is portable CUDA, yet it is 1.7–2.3× faster than our kernel in the headline cells.

Likely causes, from triton_mla.py:
- Each program keeps the full 512-wide fp32 accumulator (`acc`, line 55) plus a BLOCK_M×576 query tile. Only small BLOCK_M values fit without register spills, and on Hopper those compile to mma.sync instead of wgmma.
- Every BLOCK_M row tile of the 128·q_len rows streams the whole KV range again. That is up to 32 passes at q_len 4.
- The grid puts batch fastest (lines 38–40), so tiles of the same sequence are not co-scheduled for L2 reuse.
- `num_splits` hard-codes BLOCK_M = 32 (line 99) and leaves a redundant fp32 stage-2 pass when ns = 1.
- The autotuner's chosen config is never logged, so none of these causes can be confirmed.

My estimate `[estimate]` is that a competent engineer could plausibly reach fa2-level speed (R ≈ 0.5 on H100) within days, but that is not shown.

**Fix:** time the public portable Triton MLA decode kernels (SGLang's grouped `decode_attention` kernel and vLLM's `triton_decode_attention.py`) in the same environment. Log `_stage1.best_config` per shape. Report R as a range rather than a single kernel's value.

## 2. The anchor 0.318 is a lumped fit parameter, not the best kernel's efficiency (major)
- `eta_new = R × 0.318` (exp07_analyze.py:99) is valid only if 0.318 is what a FlashMLA-class kernel attains on the chassis.
- EXP06's split fit gives 0.304 for TensorRT-LLM and 0.177 for the other frameworks (results/EXP06/fit_trtattn.json). EXP06 line 158 calls the as-fitted 1.01× "kernel quality like the average of the public frameworks". EXP07 lines 17–18 and the deck call the same number "near-TensorRT-LLM" or "mature".
- The fit also absorbs model mis-specification. One example is the measured draft-depth ratio of 3.33 against the model's 4.0 (Finding 7).
- Multiplying a measured speed ratio onto a closure parameter compounds unknowns.

**Fix:** say outright that the mapping is an assumption. Add an absolute-anchor reading: the generic kernel's measured fraction of peak is 0.114 on the H100 and 0.151 on the L40S. Carried over as a fraction of FP8 peak, these give about 0.57× and 0.66× by interpolation in summary.json.

## 3. R does not transfer across chips or data types (major)
- R_H100 = 0.25 and R_L40S = 0.51 differ by a factor of two, so R is a property of each chip, not a constant.
- On the H100 the gap splits into two factors: Triton to fa2 (≈ 0.45–0.6) and fa2 to fa3 (≈ 0.53). The second factor is Hopper's asynchronous programming model (TMA, wgmma, warp specialisation), which a chassis chip's matrix engine need not share.
- The preregistration itself calls the L40S "close to a chassis chip" (line 41). R there is 0.63 at the chassis batches.
- The BF16 to FP8 transfer has an unknown sign but probably works against the chassis. Generic FP8 MLA is harder (FP8 MMA operand layouts, scaling). If a launch kernel ran BF16 math on FP8 hardware, the efficiency would halve.

**Fix:** report the launch-day DeepSeek number as a range, every point below parity:

| Reading | DeepSeek-R1 |
|---|---|
| H100, our Triton kernel | 0.45× |
| H100, FlashInfer fa2 (R 0.53) | ≈ 0.70× |
| L40S, all headline cells | 0.68× (analysis.json `new_chip_if_this_R`) |
| L40S, chassis batches | ≈ 0.78× |

## 4. Parts of the verdict text overstate (major)
- "The large-batch speed-up … is kernel software": EXP07 measured neither Blackwell nor TensorRT-LLM. EXP06's follow-up explained only about half of that speed-up and is marked "exploratory, not adopted". Reword to "attributed in EXP06 to".
- "A generic kernel gives a quarter of the best kernel's speed … takes DeepSeek-R1 to 0.45×" should read "our plain Triton kernel, on Hopper". The slide title ("a new chip with textbook kernels would sit at about 0.45×") needs the same qualifier.
- R_Ada − R_H100 = 0.26, which is above 0.2, so the preregistered rule requires both to be shown. The deck shows the L40S value of R but not the DeepSeek number it implies (0.68×).
- The preregistration makes the launch-day number the central one when R < 0.8. The verdict lists three numbers without naming which is central. State it, and attach the range from Finding 3.
- "A FlashMLA-class kernel is needed for parity" is supported, but it nearly follows from the model alone: parity needs eta ≈ 0.31 in Part A, which is the fitted value itself.

## 5. Number errors (minor)
- The note's table gives R at B300 batches as "0.26". analysis.json has `R_gpu_cells` = 0.245, and the deck shows 0.24.
- "FlashMLA within ±10 % of fa3 in every headline cell" is false in two cells: B=32, q_len 3 (640 against 577 µs, 10.9 %) and B=128, q_len 1 (990 against 896 µs, 10.5 %). Say "within about 11 %".

## 6. The correctness gate is too loose (minor)
- An absolute tolerance of 0.05 compares against reference outputs whose maximum is only about 0.08–0.20. I checked with numpy at the same scales: 1,000-, 777- and 130-token sequences.
- The wrong softmax scale produced 0.047 at q_len 1 and passed that check. Only q_len 2–4 caught the bug.

**Fix:** use a relative tolerance, for example 1 % of max|ref|. Every correct kernel here is at or below 1.1 × 10⁻³.

## 7. The draft-depth reading is misattributed (minor)
- The sub-linear 4-to-1 ratio comes mostly from inefficient q_len 1 cells: FlashMLA runs at 295 TFLOPS at B=128, q_len 1, against 384–395 at q_len 2–4. At q_len 1 the workload sits at 242 FLOP/B (BF16), near the H100 NVL's attained ridge of 169, so this is not KV sharing.
- What matters for the chassis is the draft-2 point. There t(3)/t(1) for the best kernel at B=32–64 is about 2.6–2.8, against the model's 3.0. The model therefore overstates draft-2 attention by about 10 % for both sides.

**Fix:** reword the interpretation and record the 10 % as a known model bias.

## 8. Measurement hygiene (minor)
- The largest cells get about 6 repetitions (rep = 150 ms against kernels of about 25 ms).
- "Best" is the minimum of two noisy kernels per cell, which biases t_best down by a few percent.
- Some fa3 cells are non-monotonic: at B=8, q_len 3 takes 198 µs and q_len 4 takes 184 µs.

None of these moves R materially. Increase `rep` for the large cells in any rerun.

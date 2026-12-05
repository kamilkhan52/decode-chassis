# EXP07: how much MLA decode-attention speed does a new chip lose to kernel immaturity?

Preregistered 2026-12-05 01:06 PT (Claude Opus 5.5, session 6), before any GPU job. Plan items 3.8 and 6.2.

## Why
EXP06 left the DeepSeek-R1 answer hanging on one unexplained effect. The B300 runs at batch 1–2k and 8k context are
about 40 % faster than any global fit of our step model allows. The follow-up (EXP06 note, "Plan 3.8 follow-up") traced
the residual to TensorRT-LLM at large batch on every Blackwell GPU: SGLang runs fit, and a TensorRT-LLM-only attention
efficiency explains about half. So the residual is software. A chassis chip shares it only if its own MLA decode kernels
are as good as NVIDIA's best. The two EXP06 readings bracket that: "as fitted" (1.01× tokens per dollar at GPU-equal
overheads) and "shared error" (1.57×). Neither is a hardware fact. What can be measured on GPUs we can reach is the
**kernel-maturity gap**: how far a generic, portable kernel (the kind a new chip has at launch) falls behind the most
mature public kernel on the same silicon, at the shapes that matter.

The chassis step model gives attention a large share of the step: in the EXP06 headline design (24 chips × 16 GDDR7 ×
3 GB, 750 FLOP per byte, MTP draft 2) attention is 17.1 ms of a 63 ms step `[model]` results/EXP06/run/cases/
deepseek_v3_fp4_35_gpu_equal_overheads.json. Its attention efficiency is EXP01's fitted 0.318 of FP8 peak, fitted
mostly on TensorRT-LLM Blackwell runs, so the chassis is already credited with near-TensorRT-LLM attention.

## Questions
1. **Maturity ratio R:** at the headline shapes, what fraction of the fastest available kernel's throughput does a generic
   Triton kernel reach? (R = t_best / t_generic.)
2. **Draft-depth scaling:** does the best kernel's time grow in proportion to the query tokens per sequence (q_len 1–4,
   i.e. MTP draft 0–3), as the compute-bound model assumes, or more slowly?
3. **Model check:** is the best kernel's attained efficiency on H100 consistent with the model's Hopper attention
   efficiency (EXP01 fit: 0.60 of BF16 peak)?

## Part A (model only): the headline as a function of the chassis's attention efficiency
`tools/run_exp07_eta.py` reruns EXP06's DeepSeek-R1 35 tok/s per user case (full chassis design search, GPU side
unchanged) with the chassis's eta_attn set to 0.10, 0.15, 0.18, 0.25, 0.318, 0.40, 0.50, 0.60 and 0.80, in the
GPU-equal-overheads and reference settings. At 0.318 it must reproduce EXP06 (1.01× and 0.89×); that is the check that
the override works. **Deviation, stated now:** Part A was launched at 01:02, about four minutes before this note was
written. It is a deterministic sweep over a grid fixed in the script; no choice in it depends on its output.

## Part B (GPU measurement)
**Hardware** (Cashew; no Blackwell GPU is reachable, and Alpine has no live ControlMaster):
- **H100 NVL** (engineering-gpu1, partition coe_gpu): HBM3 3.9 TB/s, BF16 dense 835.5 TFLOPS `[vendor spec]`
  (NVIDIA H100 datasheet: 1,671 TFLOPS with sparsity). Hopper, so the most mature public MLA kernels run here.
- **L40S or RTX 6000 Ada** (barnes-gpu1 / chiu-gpu1, partition all; probes 839492–839493, driver 560.35.03): GDDR6
  864 / 960 GB/s, BF16 dense 362 / 364 TFLOPS `[vendor spec]` (NVIDIA L40S datasheet, 733 TFLOPS sparse; RTX 6000 Ada
  datasheet, 1,457 FP8 TFLOPS sparse). A GDDR part with about 400 BF16 FLOP per byte, close to a chassis chip, and with
  less mature MLA kernels (no FlashMLA, no FlashInfer fa3).
- Achievable peaks are measured in the same job (8192³ BF16 GEMM; 2 GiB device copy), so no conclusion rests on the
  spec sheets alone.

**Kernels** (each skipped with the reason recorded if unavailable): FlashMLA (DeepSeek, Hopper only; HEAD, or the last
commit before 2025-04-01 if HEAD does not build with nvcc 12.4), FlashInfer `BatchMLAPagedAttentionWrapper` with the fa3
(Hopper) and fa2 backends, **triton_generic** (`calib/gpu/triton_mla.py`: textbook flash-decoding, split-KV with online
softmax and a reduction, autotuned over eight tile shapes, nothing else), and torch_unfused (two cuBLAS batched GEMMs and
a softmax, no fused kernel). torch 2.6.0 + CUDA 12.4. TensorRT-LLM is not attempted: its current wheels need CUDA 12.8+,
the nodes' driver supports 12.6, and its MLA generation kernels target Blackwell, which we cannot reach.

**Shapes:** DeepSeek-V3/R1 weight-absorbed MLA, 128 query heads (attention data-parallel, as in the B300 runs and the
chassis optimum), latent 512 + rope 64, BF16 KV in 64-token pages with a shuffled page table. Batch per GPU 1, 8, 32,
64, 128, 256, 512; context 2k, 8k, 16k; query tokens per sequence 1–4 (causal among the drafts). Cases that do not fit
in memory are skipped. Timing: Triton `do_bench`, median, L2 flushed between repetitions, after a warm-up call that
includes JIT compilation and autotuning. Each kernel is first checked against an fp32 reference (3 sequences of
unequal length, q_len 1–4); a kernel whose maximum absolute error exceeds 0.05 is excluded from the analysis.

**Headline cells:** context 8k; batch 32 and 64 (the chassis regime: the EXP06 design runs about 35 sequences per
attention group) and 128 and 256 (the B300 regime: 1–2k sequences over 8 GPUs); q_len 1–4. 16 cells per GPU.

**Frozen code (sha256):** bench_mla.py 0c6a2183…537d, triton_mla.py 0a034988…58ac, bench.sbatch 6e2e1afd…b6,
env_build.sbatch ec2c189a…c0a8, tools/run_exp07_eta.py f1d43410…f9 (full hashes in the session 6 log). Any later change
to them is a logged deviation.

**Budget:** GPU: two jobs of at most 1.5 h (H100 NVL and one Ada GPU), ≤ 3 GPU-hours; one rerun each if a job is
pre-empted or fails for an environment reason (≤ 6 GPU-hours total). CPU: environment build ≤ 32 CPU-hours (16 cores ×
2 h, mostly idle), Part A ≈ 3 CPU-hours on the Mac. All logged in the compute ledger.

## Analysis (fixed now)
- **R** per GPU = median over the headline cells of t_best / t_generic, where "best" is the fastest correct kernel in
  that cell. Report R for the chassis cells (batch 32–64) and the B300 cells (128–256) separately, and per q_len.
- **New-chip attention efficiency** eta_new = R_H100 × 0.318. H100 is used because there the best kernel (FlashMLA) is
  the most mature public MLA kernel, as TensorRT-LLM's is on Blackwell. The new-chip DeepSeek-R1 ratio is read from
  Part A at eta_new by linear interpolation, in the GPU-equal-overheads and reference settings.
- **Draft-depth scaling:** t(q_len 4) / t(q_len 1) for the best kernel at the headline cells, against the model's
  prediction for the same GPU (`model/gpu_step.py` attention term: max of memory time and compute time).
- **Model check:** the best kernel's attained BF16 efficiency at the headline cells against EXP01's 0.60.

## What supports or refutes what
- **R_H100 ≥ 0.8:** kernel maturity is cheap. A new chip can expect near-best attention, the as-fitted reading is not
  optimistic for a new chip, and Plan 3.8's "shared error" reading stays admissible as the mature-software upper bound.
  The DeepSeek range stays [as fitted, shared error].
- **0.5 ≤ R_H100 < 0.8:** maturity costs real speed. The deck reports three DeepSeek numbers: at launch (eta_new),
  with mature software (as fitted), and the shared-error bound. The verdict's central number becomes the at-launch one.
- **R_H100 < 0.5:** as above, and the risk list gains "the chassis needs a FlashMLA-class kernel effort before it
  matches the GPU" as a first-order risk.
- **Draft-depth ratio ≤ 3.0 for the best kernel while the model predicts ≥ 3.6:** the model misses multi-query KV
  sharing. That is a structural change to the attention term for both sides; it gets its own follow-up, and EXP06's
  verdict is not changed by EXP07 alone.
- The Ada GPU's R is reported as a second data point (a GDDR chip where the best public kernel is itself less mature).
  If R_Ada and R_H100 differ by more than 0.2, both are shown and the H100 rule above still decides.

## Prior (written before any measurement)
R_H100 ≈ 0.4–0.6 (FlashMLA is hand-scheduled for Hopper's TMA and warp-group MMA; a textbook Triton kernel usually
reaches roughly half). R_Ada ≈ 0.6–0.9 (FlashInfer fa2 is less specialised there). Draft-depth ratio for FlashMLA ≈ 3.2–3.8.
Best-kernel BF16 efficiency on H100 at the headline cells ≈ 0.5–0.65, consistent with EXP01's 0.60.

## Limitations stated in advance
- Hopper and Ada stand in for Blackwell; TensorRT-LLM itself is not measured. R measures the gap between generic and best
  public kernels on a mature GPU, not the gap TensorRT-LLM opens on B300.
- BF16 attention only. The chassis model runs DeepSeek attention in FP8; R is assumed to carry over.
- A single attention layer is timed in isolation; launch overheads between layers are part of the per-layer fixed cost
  in the step model, not of this measurement.
- The generic kernel is ours. It is frozen before measurement and deliberately plain; a better generic kernel would
  raise R. Its source is in the repo for anyone to improve.

## Amendments before any GPU job ran (2026-12-05 01:08–01:13, session 6)
All are environment or resource changes; none changes a shape, a kernel's code, the timing method or the analysis.
1. **bench.sbatch resources:** 4 cores and 40 GB host memory instead of 8 and 64 (the only free GPU slot, on barnes-gpu1,
   had 4 free cores).
2. **FlashMLA version:** HEAD (98cea92, 2026-12-02) requires nvcc 13.1; Cashew has 12.4. The build script's fallback (last
   commit before 2025-04-01) gives **b31bfe7 (2025-03-01)**, the first public FlashMLA release line. It was compiled on the
   login node (niced, 2 jobs) because compute nodes have no C++ compiler. Consequence: FlashMLA here is the
   March-2025 kernel, not the latest; that makes "best" weaker and R higher (favourable to the chassis). Stated as a bias.
3. **FlashInfer version:** the current release failed to import with `--no-deps` (missing tvm_ffi), so the build script's
   fallback installed **0.2.5**. Same bias direction as 2.
4. **C++ compiler for FlashInfer's JIT on GPU nodes:** conda-forge g++ 11.4 in `exp07/cxx`, put first on PATH as g++/c++ and
   passed to nvcc with `NVCC_PREPEND_FLAGS=-ccbin`. Triton keeps the system gcc.
5. **env_build.sbatch:** git added to PATH (compute nodes have none); FlashMLA was cloned on the login node.
6. The generic Triton kernel was checked on CPU with Triton's interpreter (`calib/gpu/test_interp.py`, fp32, three
   shapes including four KV splits): maximum absolute error ≤ 1.2e-7 against the reference. The kernel code is unchanged.
New hashes: bench.sbatch b265a443…50b9, env_build.sbatch 7e889962…5ad56. Jobs 839556 (coe_gpu, H100 NVL) and 839557
(all, barnes/chiu Ada) submitted 01:13; 839557 started on barnes-gpu1 (L40S) at once, 839556 waits for engineering-gpu1 (free about 02:25).

## Results (2026-12-05, session 6) `[measured]` Cashew jobs 839556 (H100 NVL, engineering-gpu1) and 839557 (L40S, barnes-gpu1); tools/exp07_analyze.py → results/EXP07/analysis.json
**Attained peaks** (same jobs): H100 NVL 486 TFLOPS BF16 GEMM (0.58 of the 835.5 spec; the NVL card is power-capped at
400 W) and 2.88 TB/s copy; L40S 198 TFLOPS (0.55 of spec, 350 W cap) and 673 GB/s.

**Correctness.** FlashInfer fa2/fa3, the generic Triton kernel and the unfused path match the fp32 reference within
1.1 × 10⁻³. FlashMLA showed 0.047–0.057 and was excluded by the preregistered 0.05 rule. Cause: bench_mla.py did not pass
`softmax_scale`, so FlashMLA used its default 1/√576 while the reference used 1/√192 (a harness bug, not a kernel error).
Job 839600 reran FlashMLA's check with the scale passed: maximum error 7.4 × 10⁻⁴ (q_len 1–4), and the timing is the
same either way (4,457 vs 4,454 µs at batch 256, 8k, q_len 3), so **FlashMLA is included** (deviation: a re-check after
a harness bug). It is within 11 % of FlashInfer fa3 in every headline cell; R is 0.246 with it and 0.252 without.

**Headline cells (8k context, batch 32–256 per GPU, 1–4 query tokens per sequence):**

| | H100 NVL | L40S |
|---|---|---|
| Fastest kernel (of 16 cells) | FlashMLA 7, FlashInfer fa3 9 | FlashInfer fa2 16 |
| **R = generic Triton ÷ fastest, median** | **0.246** | **0.51** |
| R at chassis batches (32–64) / B300 batches (128–256) | 0.248 / 0.245 | 0.63 / 0.41 |
| R by query tokens 1 / 2 / 3 / 4 | 0.29 / 0.25 / 0.25 / 0.25 | 0.55 / 0.49 / 0.50 / 0.50 |
| Fastest kernel, share of BF16 spec peak (of attained GEMM) | 0.46 (0.79) | 0.31 (0.57) |
| Generic Triton, share of BF16 spec peak | 0.11 | 0.15 |
| Time for 4 vs 1 query tokens, fastest kernel (model) | 3.33 (4.0) | 3.46 (4.0) |
| Other kernels ÷ fastest: FlashInfer fa2 / unfused cuBLAS | 0.53 / 0.27 | — / 0.27 |

L40S R at 2k and 16k context: 0.48 and 0.51 (8k is representative).

**Against the preregistered rules.**
1. **R_H100 = 0.25 < 0.5: maturity costs real speed, and it is a first-order risk.** Our plain Triton kernel
   reaches a quarter of the best public MLA decode kernel on the same Hopper silicon. Even FlashInfer's portable fa2 kernel
   (mature software, but not specialised for Hopper) reaches only 0.53 of its own Hopper-specialised fa3 path.
2. **New-chip attention efficiency** eta_new = 0.246 × 0.318 = **0.078** of FP8 peak. Part A's grid starts at 0.10, so the
   case was computed directly at 0.078 instead of extrapolated (deviation: one grid point added after the measurement).
   **DeepSeek-R1 at 35 tok/s per user with launch-day attention kernels: 0.45× the B300's tokens per dollar at GPU-equal
   overheads (0.11× throughput), 0.40× in the reference setting** `[model]` results/EXP07/eta/. With mature kernels (as
   fitted) it is 1.01×, and with the shared-error reading 1.57×.
3. **Draft-depth ratio 3.33 / 3.46 > 3.0:** the best kernels gain somewhat from sharing the latent KV across 2–4 query
   tokens, but not enough to require a structural change to the attention term under the preregistered rule.
4. **Model check:** the fastest Hopper kernel attains 0.46 of BF16 spec peak at the headline cells, against the model's
   Hopper value of 0.60 (EXP01). The H100 NVL's power cap explains most of it: relative to attained GEMM it is 0.79.

**Prior vs result.** I expected R_H100 0.4–0.6 and R_Ada 0.6–0.9; both came out lower (0.25 and 0.51). Draft-depth ratio
expected 3.2–3.8: 3.33–3.46. Best-kernel efficiency expected 0.5–0.65: 0.46 (0.79 of attained GEMM).

**Limitations that bite.** R depends on how good the generic kernel is, and ours is plain by design (each 16–64-row tile of
heads rereads the KV; no warp specialisation). A chip team would hand-tune its own MLA kernel, so R is a launch-day lower
bound, not a steady state. The other side of that bound: FlashInfer fa2, a well-engineered portable kernel, still reaches
only 0.53 of the specialised one on H100. Hopper and Ada stand in for Blackwell, and TensorRT-LLM itself was not measured.

**Part A (model):** DeepSeek-R1 at 35 tok/s per user, chassis ÷ B300 tokens per dollar (throughput) against the chassis's
attention efficiency, GPU-equal overheads: 0.078 → 0.45× (0.11×); 0.10 → 0.53×; 0.18 → 0.73×; 0.25 → 0.89×; 0.318 → 1.01×
(reproduces EXP06); 0.40 → 1.15×; 0.60 → 1.42×; 0.80 → 1.60× (0.52×). The support threshold (1.5× and 0.5× throughput) is
crossed only near 0.75 (per dollar at about 0.69, throughput at about 0.74), about 2.3× the efficiency fitted to TensorRT-LLM on Blackwell. Reference setting: 0.40× at 0.078,
0.89× at 0.318. Full table: results/EXP07/eta/summary.json.

**Verdict for Plan 3.8.** The large-batch speed-up that separates the "as fitted" (1.01×) and "shared error" (1.57×)
readings is kernel software, and kernel quality on a new chip is a large, measurable risk: a generic kernel gives a
quarter of the best kernel's speed on the same silicon, which by itself takes DeepSeek-R1 to 0.45×. The deck now shows
three DeepSeek numbers (at launch 0.45×, as fitted 1.01×, shared error 1.57×; revised after the independent review below:
at launch 0.45–0.78×). The verdict stays **conditional**, and
the condition is now explicit: the chassis needs a FlashMLA-class MLA kernel (or hardware that makes MLA decode easy to run
near peak) before it reaches parity on DeepSeek-R1. This is added to the risk list.

## Response to the independent review (results/EXP07/review_independent.md, 2026-12-05 ~02:05)
A fresh reviewer found no blocker and four major issues; all are accepted.
1. **R ≈ 0.25 describes our plain Triton kernel more than "launch-day kernels".** On the H100 it is no faster than the
   unfused cuBLAS path (which wins 10 of 16 headline cells) and stays near 93–104 TFLOPS at every shape. Wording changed to
   "our plain Triton kernel" everywhere, including the slide title. Follow-up (next GPU job): time the public Triton MLA
   decode kernels of SGLang and vLLM in the same harness, which are what a new chip's team would port first.
2. **0.318 is EXP01's single fitted value, not "mature kernels".** EXP06's split fit gives 0.30 for TensorRT-LLM and 0.18
   for the other frameworks. The "as fitted" reading (1.01×) is therefore close to TensorRT-LLM-grade attention; with the
   other frameworks' 0.18 it is 0.73×.
3. **R does not carry over cleanly across chips, and the preregistration requires both GPUs to be shown** (they differ by
   0.26 > 0.2). The at-launch reading is now a range, all below parity, GPU-equal overheads (reference setting):

   | Attention efficiency from | eta | DeepSeek-R1 per $ (throughput) |
   |---|---|---|
   | H100, our plain Triton kernel (preregistered rule) | 0.078 | 0.45× (0.11×); ref 0.40× |
   | H100, FlashInfer's portable fa2 kernel | 0.169 | 0.70× (0.19×); ref 0.63× |
   | L40S, our plain Triton kernel | 0.162 | 0.68× (0.19×); ref 0.62× |
   | L40S, our plain kernel at chassis batches | 0.201 | 0.78× (0.23×); ref 0.70× |
   | Other public frameworks' fitted value (EXP06) | 0.18 | 0.73× (0.20×); ref 0.66× |

   The preregistered number is 0.45×; **the defensible at-launch range is 0.45–0.78×.** The BF16→FP8 transfer is untested and
   probably runs against the chassis (FP8 kernels are harder to bring up).
4. **Overstatements fixed:** "the speed-up is kernel software" comes from EXP06's framework split, not from EXP07; the
   three DeepSeek numbers now say which is central: **as fitted (1.01×) stays the central reading, with an at-launch
   range of 0.45–0.78× below it and the shared-error reading (1.57×) above it.**
Minor: the 0.248/0.245 and "within 11 %" corrections are applied above. The 0.05 correctness tolerance was loose (it could not
catch a wrong softmax scale at one query token); future runs use a relative tolerance. The draft-depth sublinearity comes
mostly from inefficient single-query cells rather than KV sharing; at draft depth 2 the model overstates attention time by
about 10 % on both sides, which leaves the ratio unchanged. The largest cells had about 6 repetitions; noted.

## Follow-up B2, preregistered 2026-12-05 02:19 PT before submission (independent review, finding 1)
**Question:** what R does a *public, production* portable kernel give? SGLang's Triton MLA decode kernel (vendored unchanged
from commit 9f635ea except a ROCm-check stub, `calib/gpu/sglang_decode_attention.py`; vLLM's Triton MLA decode path is
adapted from this version) is timed on the same 16 headline cells on both GPUs, with SGLang's default 8 KV splits
(`calib/gpu/bench_sglang.py`, `calib/gpu/sglang.sbatch`; sha256 31661ede…, 2cd71064…, 4af5d822…). q_len 1 is its native
case; q_len 2–4 run each draft as its own decode query over its causal prefix (KV re-read per draft), which is what a
decode-only kernel must do. Correctness: maximum error relative to the reference's largest output ≤ 2 % (the review's
point that 0.05 absolute was too loose).
**Analysis (fixed now):** R_sgl = median over the 16 cells of t_best (from the main run, FlashMLA included) / t_sglang, per
GPU, and separately for q_len 1. eta = R_sgl × 0.318, read from Part A (interpolated; computed exactly if outside the grid).
**Use:** it becomes a row of the at-launch range. If R_sgl,H100 ≥ 0.5 the range's lower end moves up to its value (our plain
kernel then stops being the bottom of the range); otherwise the range stands. Budget: two jobs of ≤ 15 min (≤ 0.5 GPU-hours).
**Prior:** R_sgl,H100 ≈ 0.3–0.45 at q_len 1, lower at q_len 2–4 (KV re-read per draft).

### Follow-up B2 results (2026-12-05 ~02:40) `[measured]` jobs 839781 (H100 NVL), 839782 (L40S); tools/exp07_sglang.py → results/EXP07/sglang_followup.json
SGLang's kernel is correct (max error 0.24–0.34 % of the reference's largest output on both GPUs).

| | H100 NVL | L40S |
|---|---|---|
| R_sgl = best ÷ SGLang Triton, 16 headline cells (q_len 1 only) | **0.149** (0.157) | **0.408** (0.321) |
| SGLang Triton time ÷ our plain kernel's time (median) | 1.75× slower | 1.39× slower |
| eta = R_sgl × 0.318 → DeepSeek-R1 per $ (throughput), GPU-equal / reference | 0.047 → 0.31× (0.07×) / 0.28× | 0.130 → 0.60× (0.16×) / 0.54× |

**Reading.** The review's concern (finding 1) was that R ≈ 0.25 says more about our weak kernel than about launch-day
kernels. A production portable Triton kernel, the one SGLang shipped and vLLM adapted, is slower still on both GPUs. Our
plain kernel is therefore not an outlier at the bottom; it sits above the public portable kernel. Under the preregistered
rule (R_sgl,H100 < 0.5) the at-launch range **stands at 0.45–0.78×**, and the public kernel's reading (0.31×, H100) is
reported as a further, lower data point. Prior (0.3–0.45 at q_len 1): wrong, the result is 0.16. Limitation: the vendored
SGLang version is from early 2025; vLLM's current version adds tensor descriptors and other tuning that may be faster.
The 0.047 point was computed exactly in Part A (outside the grid, as preregistered).

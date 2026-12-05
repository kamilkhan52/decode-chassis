# Literature cluster D: LLM decode on CPU / DDR5 servers and hybrid CPU+GPU MoE serving

Access date for all sources: 2026-12-04. Provenance tags: [paper], [vendor spec], [vendor claim], [press],
[community benchmark], [estimate]. Vendor and community figures are claims unless stated otherwise.
Source numbers in square brackets, e.g. (S3), refer to the numbered list at the end.
Status: first complete pass (2026-12-04). Gaps are listed in the last section before the sources.

**Method for "implied bandwidth".** Implied GB/s = (bytes of weights read per generated token) × (tokens/s).
Bytes per token = active parameters × average bytes per parameter of the quantisation. The average comes
from the GGUF file size divided by total parameters where known. DeepSeek-V3/R1 has 37 B active parameters
of 671 B. Q4_K_S is taken as about 4.6 bits per weight, Q4_K_M as 0.60 B/param (404 GB file), Q8_0 as
1.0625 B/param, and INT8/FP8 as about 1.0 B/param plus scales. KV-cache reads are ignored, because all
the runs used here have short contexts (≤1 K tokens, or tg128). Efficiency = implied GB/s ÷ theoretical
peak DRAM bandwidth (channels × MT/s × 8 B). Every implied number is **[estimate]** and has about ±10 %
uncertainty from the bytes-per-token assumption. Where only part of the model runs on the CPU (hybrid
systems), only CPU-side bytes are counted, and the result is marked as a lower bound if GPU time is included.

## Summary

- **Raw DRAM bandwidth is reachable.** The best measured kernels reach 75–99 % of theoretical DDR5 peak.
  Examples: likwid load kernel 92 % on Turin with DDR5-6400 (S1); Intel MLC all-reads about 90 % on
  dual Xeon 6980P (S4, S5); Chips and Cheese read test about 99 % of 576 GB/s on an EPYC 9575F (S6); a
  hand-tuned FP8 GEMV at 947 GB/s, 77 % of 1,228 GB/s, on dual EPYC 9355 (S8). The STREAM-triad-like mix
  is lower: 72–78 % (S4, S5, S7).
- **End-to-end decode reaches much less, and how much depends on matrix size.** Dense 70 B at FP16 on a
  single socket reaches **67–81 %** of peak with llama.cpp (S1). Fine-grained MoE models (DeepSeek-R1,
  Qwen3-235B, Kimi-K2.5) at batch 1 reach only **25–51 %** of peak with the best CPU-only software.
  Examples: SGLang with AMX on dual 6980P plus MRDIMM, 33 % for R1 INT8 (S2); ik_llama.cpp on one 6980P
  socket, 36–48 % (S3); llama.cpp, 39–51 % per socket (S1). The best hybrid CPU-side MoE kernel reaches
  about **60–64 %** (S8).
- **Vendor kernel claims overstate end-to-end efficiency.** SGLang/Intel claim "85 % memory bandwidth
  efficiency, 1.45 TB/s" for the INT8 MoE kernel (S2). The same blog's DeepSeek-R1 TPOT of 68 ms implies
  about 550 GB/s, or 33 % of the 1.69 TB/s peak **[estimate]**. Attention, routing, synchronisation and
  small operators take roughly half the token time.
- **Crossing sockets is where CPU decode collapses.** With NUMA-oblivious llama.cpp, a second socket adds
  2–11 % for DeepSeek-R1 (S1). On dual 6980P it *reduces* throughput: 7.8 → 5.3 tok/s, which is about 10 %
  of the 1.23 TB/s peak (S3). NUMA-aware tensor parallelism recovers most of the loss: KTransformers
  reports up to 1.63× (S9), and SGLang puts cross-NUMA communication at about 3 % of time with TP=6
  across sub-NUMA domains (S2). Measured cross-socket bandwidth is about a third to a half of local:
  125 vs 220 GB/s on Sapphire Rapids (S9), and 112–119 vs 348 GB/s on GH200 Grace (S10). Remote idle
  latency is 449 vs 131 ns on the 6980P (S3).
- **Batching MoE on a CPU gains little.** On dual EPYC 9355, the best hybrid system's aggregate
  throughput rises only 1.56× at batch 2 and 1.61× at batch 6 (S8). KTransformers' per-request speed
  falls from 22.7 to 13.6 tok/s at batch 2 (S8). Each extra sequence pulls in new experts. For DeepSeek-V3,
  the expected number of distinct routed experts per layer is 8 at batch 1, 57 at batch 8, 163 at
  batch 32, and 252 of 256 at batch 128 **[estimate, uniform-routing assumption]**.
- **Dense batching works until compute runs out.** A single EPYC 9555 socket (64 Zen 5 cores, 12×DDR5-6400)
  serves Llama-3.1-8B BF16 at 680 output tok/s with 76 concurrent users under a 100 ms TPOT SLA (S11). That is
  about 11 TFLOP/s, roughly 30–40 % of the socket's AVX-512 BF16 peak **[estimate]**. So the knee for a
  modern 64-core socket on BF16 dense decode sits at a few tens of concurrent sequences.
- **AMX helps prefill, not decode.** KTransformers' AMX MoE kernel reaches 21.3 TFLOPS per socket (S9,
  S12). For decode the authors switch back to AVX-512, because AMX tiles are inefficient on
  vector-matrix work (S9). A PyTorch/oneDNN AMX MoE layer reached only 5.4 TFLOPS, 7 % of the 73.7 TFLOPS
  peak (S9).
- **Best single-user speeds for a 671 B model.** CPU only: 14.7 tok/s (TPOT 68 ms) on dual Xeon 6980P
  with MRDIMM-8800 and INT8 (S2). Hybrid with two RTX 5090s: 21.5 tok/s at FP8 and 28 tok/s at
  Q4_K_M (S8). For comparison, 8-GPU servers target ≥50–100 tok/s per user. **CPU-class DDR5 nodes meet
  "human reading speed" but not GPU-class per-user speed** without much higher aggregate bandwidth per
  model replica.
- **Recommended prior (details below).** For our analytical model, take the attained fraction of
  theoretical DDR5 peak in batch-1 decode as **0.55 for MoE with purpose-built software (range 0.30–0.70)**
  and **0.70 for dense or large-matrix work (range 0.60–0.80)**. Apply a further 0.5–0.9 multiplier when a
  layer spans memory domains, depending on how well the partitioning is engineered.

## 1. llama.cpp on dual-socket AMD EPYC Genoa/Turin (fairydreaming et al., discussion #11733)

**Setup** (S1), all [community benchmark], llama.cpp builds 4663–4748, Feb 2025:
- P0: 1× EPYC 9374F (Genoa, 32 cores), 12× DDR5-4800, NPS2. Theoretical 230.4 GB/s.
- P1: 2× EPYC 9175F (Turin, 16 cores, 16 CCDs), 16× DDR5-6400 (8 channels per socket). Theoretical 409.6 GB/s per socket.
- P2: 2× EPYC 9654 (Genoa, 96 cores), 24× DDR5-4800. Theoretical 460.8 GB/s per socket.

**Measured bandwidth** (likwid-bench load, read-only):

| Platform | One socket, GB/s (% of theoretical) | Two sockets, GB/s (% of theoretical) |
|---|---|---|
| P0 | 185.3 (80.4 %) | — |
| P1 | 378.3 (92.3 %) | 753.6 (91.9 %) |
| P2 | 359.9 (78.1 %) | 679.2 (73.6 %) |

Turin uses its DRAM bandwidth far better than Genoa.

**Token generation (tg128):**
- Llama-3.1-70B F16: P1 2.35 tok/s on one socket and 4.30 on two (182.9 % scaling). P2 2.19 and 3.97.
- Mixtral-8x22B Q8_0: P1 6.80 → 10.58 (155.5 %). P2 7.02 → 10.23.
- DeepSeek-R1 Q4_K_S: P1 9.08 → 9.79 (107.8 %). P2 8.48 → 8.67 (102.2 %).
- DeepSeek-R1 Q8_0 on P2: 6.03 → 6.69.
- Prompt processing scales better: R1 pp512 rises 19.94 → 34.30 on P1.

**Diagnosis.** A matrix-multiply benchmark shows the cause:
- A large 28672×8192 matrix scales 163–188 % from one to two sockets.
- DeepSeek's expert-sized 7168×2048 matrix scales only 105 % on the plain benchmark (162 % on the NUMA bench).
- On two CPUs, 45 % of time falls outside the multiply loop (barriers, synchronisation), against 27 % on one CPU.
- Remote-to-local memory access ratio was 1.4 in slow runs and 0.0 in fast ones. Weight placement after
  `llamafile_sgemm` repacking ends up on the wrong node.

**Implied efficiency [estimate].**
- Dense 70 B F16 on one P1 socket: 332 GB/s, **81 %** of theoretical (88 % of likwid).
- Dense 70 B, two P1 sockets: 607 GB/s, 74 %.
- Genoa dense: 61–67 %.
- Mixtral Q8_0, one P1 socket: 69 %.
- DeepSeek-R1 Q4_K_S: 47 % on one P1 socket, 39 % on one P2 socket, and **20–25 % with two sockets**.

**Implication.** Dense decode with large matrices on Turin is close to bandwidth-bound at about 80 %. Small
MoE expert matrices lose 30–40 points to per-operator overhead and synchronisation, even inside one socket.

## 2. Intel Xeon 6980P (Granite Rapids), llama.cpp and ik_llama.cpp (ubergarm, discussion #12088)

**Setup** (S3) [community benchmark]: 2× Xeon 6980P (128 P-cores each, AMX), 24× 64 GB DDR5-6400.
Theoretical 614.4 GB/s per socket, 1,228.8 GB/s total. SNC on gives 6 NUMA nodes; SNC off gives 2.

**Memory bandwidth, Intel MLC, dual socket.**
- All-reads: 1,126 GB/s with SNC on (92 %), 1,108 GB/s with SNC off (90 %).
- Triad-like: 940 / 919 GB/s (76 % / 75 %).
- Idle latency: 131 ns local, 449 ns cross-socket.

**DeepSeek-R1 671 B tg128, one socket, SNC off:**

| Software and quant | tok/s | Implied GB/s | Efficiency |
|---|---|---|---|
| ik_llama.cpp Q4_K_M (64 threads) | 10.02 | ≈223 | **36 %** |
| ik_llama.cpp Q8_0 (64 threads) | 7.52 | ≈296 | **48 %** |
| llama.cpp Q4_K_M (86 threads) | 7.82 | — | 28 % |
| llama.cpp Q8_0 | 6.15 | — | 39 % |

Implied GB/s and efficiency are **[estimate]**.

**Dual socket, llama.cpp Q4_K_M:** best 5.34 tok/s, which is *slower than one socket* and about 10 % of
theoretical. More threads make it slower: 5.02 at 86 threads, 3.37 at 296. ubergarm reports that
`--numa numactl` beats `--numa distribute`. Prompt processing on ik_llama.cpp is about 3× mainline
(143–153 vs 47–57 tok/s), but token generation gains only about 1.3×.

**Implications.**
1. On the same socket, Q8_0 attains a higher fraction of bandwidth than Q4_K_M. Dequantising 4-bit
   k-quants costs enough compute that batch-1 decode is no longer purely bandwidth-bound on 64–128 cores.
2. Peak token generation comes at about half the cores. Adding threads adds synchronisation cost faster
   than it adds bandwidth.

## 3. SGLang CPU backend with Intel AMX on Xeon 6980P plus MRDIMM-8800 (Intel PyTorch team, LMSYS blog)

**Setup** (S2) [vendor claim]: 2× Xeon 6980P, 24× 64 GB MRDIMM at 8,800 MT/s (theoretical 1,689.6 GB/s).
SNC on, TP=6 (one rank per sub-NUMA domain), concurrency 1, 1,024 input and 1,024 output tokens.
Baseline: llama.cpp Q8 with SNC off.

**TPOT (ms):**

| Model | SGLang | llama.cpp | Implied tok/s → GB/s → efficiency [estimate] |
|---|---|---|---|
| DeepSeek-R1 INT8 | 67.99 | 172.01 | 14.7 → 552 → **33 %** |
| DeepSeek-R1 FP8 (weight-only, converted to BF16) | 77.72 | — | 12.9 → 483 → 29 % |
| Qwen3-235B-A22B INT8 | 51.84 | 214.9 | 19.3 → 424 → **25 %** |
| R1-Distill-Llama-70B INT8 | 76.53 | 194.97 | 13.1 → 922 → **55 %** |
| Llama-3.2-3B BF16, one socket | 16.98 | 55.35 | 58.9 → 379 → 45 % |

**Claims in the blog.**
- "85 % memory bandwidth efficiency … 1.45 TB/s" for the INT8 MoE kernels (method not stated).
- MLA kernel optimisation gives 1.9×.
- Multi-NUMA all-reduce and all-gather take about 3 % of end-to-end time.
- FP8 reaches 80–90 % of INT8 speed, because FP8 → BF16 conversion costs 60–70 cycles.

For context, heise measured the same platform at 1.21 TB/s (MLC triad-like) and about 1.51 TB/s
(all-reads), against 1.69 TB/s theoretical (S4).

**Implications.**
- Even the most optimised vendor CPU stack, with AMX, sub-NUMA tensor parallelism and fused MoE kernels,
  attains only about a third of peak on fine-grained MoE. A dense 70 B model with large matrices attains
  over half.
- The gap between the claimed 85 % kernel figure and the 25–33 % end-to-end figure is the most important
  calibration point in this cluster. Non-GEMV work and per-layer overhead dominate at batch 1 when each
  matrix is small.
- At concurrency 1, MRDIMM-8800 buys less than its 1.375× bandwidth ratio. Intel's own deck shows about
  1.31× on STREAM Triad but smaller gains on Llama-3-8B (S13).

## 4. KTransformers (SOSP 2025): CPU experts plus GPU attention

**Paper setup** (S9) [paper]:
- 2× Xeon Platinum 8452Y (36 cores each), 1 TB DDR5 per socket.
- MLC: 220 GB/s within a socket, 125 GB/s across sockets.
- GPUs: A100-40GB or RTX 4080, over PCIe 4.0.
- Workload: batch 1, 32-token prompt, up to 512 output tokens.
- DeepSeek-V3 places 17 B parameters on the GPU and 654 B on the CPU.

**Results.**
- Decode speedups of 1.25–1.76× over llama.cpp and 2.42–4.09× over Fiddler at full precision, and
  1.77–1.93× over llama.cpp when quantised.
- NUMA-aware tensor parallelism splits every expert matrix across sockets rather than placing whole
  experts on one socket. It gives up to **1.63×** decode over a NUMA-oblivious baseline.
- CUDA Graph capture of the whole decode step: up to 1.23×.
- "Expert Deferral" (running some experts one layer late, overlapped with the next attention): up to
  1.45×, raising CPU/GPU utilisation from 74 %/28 % to 100 %/37 %.
- Absolute decode numbers appear only in a bar chart (Fig. 12). Read from the axes, they are roughly
  ≤25 tok/s at BF16 and ≤40 tok/s quantised; exact values were not extractable.

**AMX vs AVX-512.**
- The AMX MoE kernel reaches 21.3 TFLOPS per socket, 3.98× PyTorch.
- PyTorch's AMX path reached 5.4 TFLOPS, about 7 % of the 73.7 TFLOPS peak.
- In decode, the AVX-512 kernel beats the AMX kernel, giving up to 2.22× over baseline, because of the
  "low latency of AVX-512 instructions in lightweight vector-matrix multiplications".

**Project tutorial numbers** (S14) [vendor claim]:
- Hardware: 2× Xeon Gold 6454S (32 cores each), DDR5-4800, 8 channels per socket (307.2 GB/s theoretical per socket), RTX 4090D.
- Model: DeepSeek-V3 Q4_K_M.
- Decode: **8.73 tok/s on one socket, 12.21 on two** (8 experts), 13.69 with 6 experts; llama.cpp 4.51.
- To avoid cross-node traffic, the critical matrices are duplicated in each socket's memory, which doubles DRAM use (382 GB → about 1 TB).

**Implied CPU-side efficiency [estimate, lower bound because GPU time is included].** Routed experts
total about 20.4 B parameters per token (58 layers × 8 experts × 44 M), roughly 12.4 GB at Q4_K_M. That
gives about 108 GB/s (**35 %**) on one socket and 151 GB/s (25 %) on two. The OSDI '26 paper (S8)
independently puts KTransformers' effective bandwidth at about 221 GB/s, "roughly 50 % of nominal", on a
dual-socket Xeon.

**Multi-GPU KTransformers in SGLang** (S12) [vendor claim]: 8× L20 plus 2× Xeon 6454S running DeepSeek-R1-0528:
- At concurrency 1, eight GPUs give only 26 % more throughput than one GPU.
- At concurrency 8, about 20 tok/s per request.
- On ShareGPT, 87.6 output tok/s total, with median inter-token latency 299 ms and P99 1,935 ms.

## 5. Hybrid MoE systems 2025–2026: OSDI '26 "cloud-grade SLOs", Fiddler, HybriMoE, MoE-Lightning, MoE-Lens

**OSDI '26, arXiv 2606.10493 (Wang et al., Tsinghua)** (S8) [paper]. This is the strongest recent
calibration point.

*Setup:* 2× EPYC 9355 (Turin), 24× DDR5-6400 48 GB (theoretical 1,228 GB/s), 2× RTX 5090, PCIe 5.0.
Routed experts run on the CPU; attention and dense layers run on the GPU.

*Kernel microbenchmarks (GEMV):*

| Kernel | GB/s |
|---|---|
| Tiled AVX-512 FP8 GEMV (this paper) | 947.1 (77 %) |
| AOCL-BLAS FP32 | 992.7 |
| OpenBLAS FP32 | 844.4 |
| AOCL-BLAS BF16 | only 422.3 |

*Decode:*
- DeepSeek-R1 FP8: **21.5 tok/s** single stream, about 20 at 32 K context.
- Kimi-K2 FP8: 22.4 tok/s.
- DeepSeek-R1 Q4_K_M: **28 tok/s** at 1–8 K context, 19 at 128 K.
- On the same machine, KTransformers reaches 22 tok/s and ik_llama.cpp about 14.

*Time breakdown:* CPU MoE is about 60 % of decode time, roughly 450 µs per layer against 350 µs for
attention.

*Implied CPU-side efficiency [estimate]:* 20.4 GB of FP8 experts in 26–28 ms gives 730–780 GB/s,
**60–64 % of theoretical**. This is the best end-to-end MoE number on DDR5 found.

*Batch scaling:*
- Aggregate throughput is 1.56× at batch 2, 1.58× at batch 4 and 1.61× at batch 6.
- Per-request speed at batch 2 drops 21.7 %. KTransformers drops 40 % (22.7 → 13.6 tok/s).
- Mixing prefill with decode inflates TPOT up to 1.54×; KTransformers inflates up to 2.45×.

**Fiddler** (ICLR 2025, S15) [paper]. Fiddler runs experts on the CPU, because at small batch moving
expert weights over PCIe costs more than computing on the CPU. It reaches about 3 tok/s on unquantised
Mixtral-8x7B with one 24 GB GPU. KTransformers' profiling found that Fiddler issues more than 7,000 CUDA
launches per token, with over 20 % of decode lost to launch overhead (S9).

**HybriMoE** (DAC 2025, S16) [paper]. Built on KTransformers. It adds dynamic intra-layer CPU/GPU
scheduling, prefetching and expert caching, and reports 1.70× decode and 1.33× prefill on average over
the prior hybrid state of the art.

**MoE-Lightning** (S17) and **MoE-Lens** (S18) [paper]. Both are throughput-oriented: large batches, with
attention or KV on the CPU and the GPU doing the matrix multiplies. MoE-Lens reports 4.6× on average (up
to 25.5×) over MoE-Lightning, and a performance model that predicts the throughput upper bound with 94 %
accuracy. Neither is a batch-1 decode result. They mainly show that CPU memory capacity, not CPU compute,
sets the batch-size ceiling in offload systems.

**Implication for us.** Hybrid systems are a weaker form of our idea: DDR5 holds the experts and fast
compute holds attention. Even with ideal kernels, they reach a single-user ceiling of about 20–28 tok/s
for a 671 B model on roughly 1.2 TB/s of DDR5, and batching barely helps.

## 6. AMD EPYC vendor results (vLLM + ZenDNN; llama.cpp ZenDNN backend)

**AMD's rebuttal of an Intel vLLM claim** (S11) [vendor claim]. Model: Llama-3.1-8B BF16, under a TPOT
≤ 100 ms SLA. Peak output throughput while meeting the SLA:

| Machine | 128 in / 256 out | 256 / 512 | 1,024 / 1,024 |
|---|---|---|---|
| 1P EPYC 9555 (64 cores, 12× DDR5-6400) | **680.6 tok/s at 76 concurrent prompts** | 586.2 at 68 | 378.0 at 43 |
| 1P Xeon 6767P (64 cores, 8× MRDIMM at 8,000) | 386–436 at 60 | 388–420 | 250–267 |

AMD also states that MRDIMMs "are more expensive than DDR5 DIMMs".

*Implied compute [estimate]:* 2 × 8.0 B × 680 ≈ 10.9 TFLOP/s. Zen 5 AVX-512 BF16 peak is about 128 FLOP
per cycle per core, so about 26–36 TFLOP/s for 64 cores at 3.2–4.4 GHz. Utilisation is therefore about
30–40 %, and the socket is compute- or overhead-bound at this batch, not bandwidth-bound: 16 GB per step
at ≤100 ms needs only ≥160 GB/s.

**ZenDNN 6.0** (S19) [vendor claim]: 1P EPYC 9755 (DDR5 running at 6,000), one vLLM instance on 96
cores, Llama-3.1-8B, under a looser SLA (TPOT p95 ≤ 400 ms): 169 tok/s native BF16, 203 zentorch BF16,
253 INT8. With seven 32-core instances on two sockets: 224 / 306 / 630 tok/s. Multi-instance,
NUMA-local serving is AMD's recommended mode. The numbers sit well below the S11 figures despite the
looser SLA, which shows how sensitive CPU serving throughput is to the software stack.

**llama.cpp ZenDNN backend** (S20, Aug 2026) [vendor claim]: up to 4.5× prompt processing on a 9755. AMD
states that token generation "tracks the native CPU backend", because small-batch decode deliberately
falls back to the generic CPU path. In other words, AMD's matrix library does not yet help batch-1
decode.

## 7. Memory bandwidth reference points (STREAM / MLC)

| Platform | Theoretical | Measured | Source |
|---|---|---|---|
| 1× EPYC 9575F, 12× DDR5-6000 | 576 GB/s | read ≈99 % (≈570); write ≈435; add ≈453 | S6 [press] |
| 2× EPYC 9005, DDR5-6000 (AMD Volcano) | 1,152 GB/s | MLC triad-like "just under 900" (≈78 %) | S7 [press] |
| 2× EPYC 9654, 24× DDR5-4800 | 921.6 GB/s | MLC 704 (triad-like) / 745 (all-read); likwid 679 | S4, S1 |
| 2× Xeon 6980P, 24× DDR5-6400 | 1,228.8 GB/s | MLC all-read 1,108–1,126; triad-like 919–940 | S3 [community] |
| 2× Xeon 6980P, 24× MRDIMM-8800 | 1,689.6 GB/s | MLC triad-like 1,210; all-read ≈1,510 | S4 [press] |
| MRDIMM-8800 vs DDR5-6400, Xeon 6 | 1.375× | STREAM Triad ≈1.31× | S13 [vendor] |
| Grace CPU Superchip (2 dies, 144 cores, LPDDR5X) | — | STREAM Triad ≥800 GB/s expected; example 806.8 | S21 [vendor] |
| GH200, one Grace (72 cores, 480 GB) | — | Triad 348 local (best at 32 threads); 112–119 cross-socket | S10 [community] |

**Two notes on memory population.** First, decode is almost read-only, so the all-read figures (90–99 %)
matter more than triad. Second, DIMM population costs speed. On Turin, DDR5-6400 is supported only at one
DIMM per channel (1DPC) on validated boards; 2DPC drops to 4,400 MT/s, and 1DPC on a 2DPC-capable board
runs at 5,200 MT/s (S6). Capacity therefore trades directly against bandwidth: 2DPC gives −31 % versus
6,400.

## 8. Arm: Grace, Graviton4, Neoverse, and Apple M-series

- **Grace.** No public measured batch-1 LLM decode result on a Grace CPU Superchip (CPU only) was found;
  this is a gap. Grace bandwidth data are in Section 7. One more caution: on GH200, unified "managed"
  memory accessed alternately by CPU and GPU reached only 18–29 GB/s (S10).
- **Graviton4** (S22) [vendor claim]: Llama-3-70B at 4-bit on c8g.16xlarge, "5–10 tokens/s" at batch 1.
  Exact numbers are only in figures. Too vague to calibrate against.
- **Neoverse N2, two NUMA nodes** (S23) [vendor]: NUMA-aware barriers and per-node buffers raised llama.cpp
  token generation from 26.5 to 41.2 tok/s (+55 %). Before the fix, node 1's memory delivered 0.2 GB/s
  against 70.6 GB/s from node 0; after it, 97–99 GB/s per node. This is the same failure as on x86: the
  default allocator and the global barrier ignore NUMA.
- **Apple M-series** (S24) [community benchmark, Metal GPU on LPDDR, not CPU]. Llama-2-7B token
  generation and implied efficiency **[estimate]**:

  | Chip | F16 | Q8_0 | Q4_0 |
  |---|---|---|---|
  | M2 Ultra (800 GB/s) | 41.0 tok/s (69 %) | 66.6 (60 %) | 94.3 (45 %) |
  | M4 Max (546 GB/s) | 31.6 (78 %) | — | 83.1 (58 %) |

  The fraction attained falls as bits per weight drop. Per-token compute and overhead stop scaling with
  bytes, which matches the x86 Q4-vs-Q8 result in Section 2.

## 9. Other characterisation work

**Na et al., "Understanding Performance Implications of LLM Inference on CPUs"** (Georgia Tech, S25)
[paper]. Platforms: Ice Lake (156 GB/s) and Sapphire Rapids Max 9468 (DDR5 233.8 GB/s plus HBM 588 GB/s;
AMX BF16 peak 206.4 TFLOPS per the paper's table). Findings:
- Using 96 cores across two sockets performed *worse* than 48 cores on one socket, because of UPI traffic.
- SNC-4 mode degraded performance compared with quadrant mode, unless data placement is managed.
- At batch 32, AMX plus HBM gave 6.3× the throughput of Ice Lake. As batch grows, LLC misses per
  thousand instructions fall and core utilisation rises, so decode shifts towards compute-bound.

**Kimi-K2.5 (1.04 T, Q4_K_S, about 522 GB) on 1× EPYC 9175F, 12× DDR5-6400** (S26)
[community benchmark, llama.cpp, CPU only]:
- Decode 12.94 tok/s at 8 K context with 16 threads, 9.34 at 128 K.
- That is about 214 GB/s, 35 % of 614 GB/s **[estimate]**.
- Decode plateaus by 13–16 threads. A 16-core part is probably core-limited here.

**ServeTheHome, 2× EPYC 9965, DeepSeek-R1 FP16 under Ollama** (S27) [press]: 1.4 tok/s at default
settings, about 2.0 after tuning. Memory configuration is not stated. Assuming 24× DDR5-6000, that is
about 13 % of peak **[estimate]**. This shows how far untuned software falls below the hardware.

## Results table

All "Implied GB/s" and "Eff." values are [estimate] (method at top). Peak is theoretical DRAM bandwidth
for the memory actually used. All rows are batch 1 unless stated.

| Hardware | Peak GB/s | Model | Quant | tok/s | Implied GB/s | Eff. | Source |
|---|---|---|---|---|---|---|---|
| 1× EPYC 9175F, 8 ch DDR5-6400 | 409.6 | Llama-3.1-70B | F16 | 2.35 | 332 | 81 % | S1 |
| 2× EPYC 9175F | 819.2 | Llama-3.1-70B | F16 | 4.30 | 607 | 74 % | S1 |
| 1× EPYC 9654, 12 ch DDR5-4800 | 460.8 | Llama-3.1-70B | F16 | 2.19 | 309 | 67 % | S1 |
| 1× EPYC 9374F, 12 ch DDR5-4800 | 230.4\* | Llama-3.1-70B | F16 | 1.25 | 176 | 77 % | S1 |
| 1× EPYC 9175F | 409.6 | Mixtral-8x22B | Q8_0 | 6.80 | 282 | 69 % | S1 |
| 1× EPYC 9175F | 409.6 | DeepSeek-R1 | Q4_K_S | 9.08 | 193 | 47 % | S1 |
| 2× EPYC 9175F | 819.2 | DeepSeek-R1 | Q4_K_S | 9.79 | 208 | 25 % | S1 |
| 1× EPYC 9654 | 460.8 | DeepSeek-R1 | Q8_0 | 6.03 | 237 | 51 % | S1 |
| 2× EPYC 9654 | 921.6 | DeepSeek-R1 | Q8_0 | 6.69 | 263 | 29 % | S1 |
| 1× Xeon 6980P, 12 ch DDR5-6400 | 614.4 | DeepSeek-R1 | Q4_K_M (ik) | 10.02 | 223 | 36 % | S3 |
| 1× Xeon 6980P | 614.4 | DeepSeek-R1 | Q8_0 (ik) | 7.52 | 296 | 48 % | S3 |
| 2× Xeon 6980P (llama.cpp) | 1,228.8 | DeepSeek-R1 | Q4_K_M | 5.34 | 119 | 10 % | S3 |
| 2× Xeon 6980P, MRDIMM-8800 (SGLang) | 1,689.6 | DeepSeek-R1 | INT8 | 14.7 | 552 | 33 % | S2 |
| 2× Xeon 6980P, MRDIMM-8800 (SGLang) | 1,689.6 | Qwen3-235B-A22B | INT8 | 19.3 | 424 | 25 % | S2 |
| 2× Xeon 6980P, MRDIMM-8800 (SGLang) | 1,689.6 | R1-Distill-Llama-70B | INT8 | 13.1 | 922 | 55 % | S2 |
| 2× Xeon 6980P, MRDIMM-8800 (llama.cpp) | 1,689.6 | DeepSeek-R1 | Q8 | 5.8 | 229 | 14 % | S2 |
| 1× Xeon 6454S + 4090D (KTransformers) | 307.2 | DeepSeek-V3, CPU experts only | Q4_K_M | 8.73 | ≥108 | ≥35 % | S14 |
| 2× Xeon 6454S + 4090D (KTransformers) | 614.4 | DeepSeek-V3, CPU experts only | Q4_K_M | 12.21 | ≥151 | ≥25 % | S14 |
| 2× EPYC 9355, 24 ch DDR5-6400 + 2× 5090 | 1,228.8 | DeepSeek-R1, CPU experts only | FP8 | 21.5 (CPU part ≈36–38) | 730–780 | 60–64 % | S8 |
| 2× EPYC 9355 + 2× 5090, batch 6 | 1,228.8 | DeepSeek-R1 | FP8 | 1.61× batch 1 | — | — | S8 |
| 1× EPYC 9175F, 12 ch DDR5-6400 | 614.4 | Kimi-K2.5 | Q4_K_S | 12.94 | 214 | 35 % | S26 |
| 1× EPYC 9555, 12 ch DDR5-6400, vLLM, 76 users | 614.4 | Llama-3.1-8B | BF16 | 680 aggregate | compute-bound | — | S11 |
| M2 Ultra (Metal GPU) | 800 | Llama-2-7B | F16 / Q4_0 | 41.0 / 94.3 | 553 / 361 | 69 % / 45 % | S24 |

\*P0 ran in NPS2 on one socket; the number is the single-NUMA-half result as reported.

## Recommended prior: attained fraction of peak DDR5 bandwidth in decode

The fraction is "attained ÷ theoretical channel peak", for weight streaming at batch 1–4.

| Regime | Central | Range | Basis |
|---|---|---|---|
| Kernel or streaming ceiling (pure reads, local memory) | 0.85 | 0.75–0.95 | S1, S3, S4, S6, S8 |
| Dense model, large matrices (≥8 K × 8 K), local memory, good software | 0.70 | 0.60–0.80 | S1 (67–81 %), S2 70 B (55 %, across 6 SNC domains) |
| Fine-grained MoE (DeepSeek, Kimi, Qwen3 class), purpose-built kernels, NUMA-local | 0.55 | 0.30–0.70 | S8 (60–64 %), S3 ik Q8 (48 %), S1 (39–51 %), S2 (25–33 %) |
| Layer spans memory domains, NUMA-aware tensor parallelism | multiply by 0.75 | 0.5–0.95 | S9 (1.4× for 2× sockets), S2 (3 % comm), S1 dense (181–183 % scaling) |
| Layer spans memory domains, NUMA-oblivious | multiply by 0.3 | 0.2–0.5 | S1 (102–111 % scaling), S3 (slower than one socket) |
| 4-bit vs 8-bit quantisation, same software | multiply by 0.75 | 0.6–0.9 | S3 (36 vs 48 %), S24 (45 vs 60 %) |

For the decode chassis model, **use 0.55 (sensitivity range 0.35–0.70) for MoE decode and 0.70
(0.60–0.80) for dense**. This assumes the design achieves NUMA locality by construction: each compute die
reads only its own DIMMs, and experts or tensor slices are partitioned so that no weight crosses a link.
Do not use vendor kernel-level claims (85 %, S2) as end-to-end values.

## Implications and threats for the decode chassis

1. **Bandwidth per die is achievable; utilisation per token is the problem.** DDR5 channels deliver
   90–99 % on reads. The 35–50 % lost in MoE decode is per-layer fixed cost: barriers, routing, attention
   and MLA, small-operator launches, and dequantisation. DeepSeek-V3 has 61 layers with about 3–4
   synchronisation points each. At a 20 ms TPOT, that is roughly 80 µs per synchronisation point
   **[estimate]**. A chassis with many small chips multiplies the number of parties at each barrier. The
   interconnect and synchronisation design must keep per-layer collective latency in the low microseconds,
   or it will reproduce the dual-socket collapse in S1 and S3, where a second socket made decode slower.
   This is the most direct threat.

2. **Expert-sized matrices are small.** A 7,168 × 2,048 expert slice at FP8 is 14.7 MB. Spreading one
   expert across many dies gives each die too little work per barrier; S1's matrix benchmark scaled only
   105 % on two sockets for this shape. Prefer **expert placement** (whole experts per die, with
   load-balancing replicas) over tensor splitting within an expert. That in turn exposes us to routing
   imbalance, which KTransformers avoided only by splitting every expert (S9).

3. **Batching MoE does not reach the roofline knee; it grows the bytes per step.** Distinct routed experts
   per layer grow from 8 (batch 1) to 57 (batch 8), 163 (batch 32) and about 252 of 256 (batch 128)
   **[estimate]**. Above batch ≈64–128, every decode step reads essentially the whole model. For DeepSeek-
   V3 at FP8, that is about 0.67 TB per step. At a 20 ms TPOT this needs about 34 TB/s attained, or about
   61 TB/s of theoretical DDR5 at 0.55 efficiency: roughly 1,200 DDR5-6400 channels **[estimate]**. That
   is the same order as an HGX B300's HBM bandwidth (about 8 × 8 TB/s [vendor spec, to be confirmed in
   the GPU baseline cluster]). The chassis therefore cannot rely on batching to amortise weight reads.
   It must match the GPU on aggregate bandwidth, and its cost advantage must come from cheaper bytes/s and
   cheaper capacity. The measured CPU batch scaling (1.6× at batch 6, S8) is consistent with this.

4. **Where compute becomes the limit.**
   - Dense BF16 on a 64-core Zen 5 socket saturates at a few tens of concurrent sequences, at about 11
     TFLOP/s attained (S11).
   - For MoE, per-expert arithmetic intensity is about batch × 8 / 256 tokens per expert, so compute stays
     far from binding until batch is in the hundreds. Before that, the binding limits are per-layer
     overhead (item 1) and dequantisation at 4 bits (S3, S24).
   - Size compute for (a) dequantisation throughput of FP4/INT4 at full channel bandwidth, (b) attention
     over long KV (MLA at 32–128 K context costs 25–30 % throughput in S8 and S26), and (c) a modest batch.
     Do not size it for prefill, which disaggregation moves to GPUs.
   - AMX-style matrix units do not help batch-1 decode (S9). Wide vector or dot-product units are the
     right shape.

5. **NUMA and SNC exist inside a socket too.** Xeon 6 with SNC-3 and EPYC with NPS2/4 show that sub-socket
   locality matters (S2, S3, S25). SGLang ran one tensor-parallel rank per sub-NUMA domain to get its
   numbers. A chassis of many independent die+DIMM nodes is the extreme form of this, which fits the idea
   *if* the software is written as distributed from the start.

6. **Capacity versus speed in DIMM population.** Turin runs 2DPC at DDR5-4400, about −31 % versus 6,400
   (S6), and MRDIMM-8800 is 1DPC only. MRDIMM gave only about 1.31× STREAM for 1.375× nominal (S13), at
   a price premium that AMD stresses (S11). Plan on 1DPC at the highest validated speed. Count DIMMs at the
   population speed, not the headline speed.

7. **Per-user speed floor.** The best public 671 B single-user decode on DDR5 is 14.7 tok/s CPU only
   (68 ms TPOT, about 1.7 TB/s peak, S2) and 21.5–28 tok/s hybrid (S8). To reach about 50 tok/s per user
   (20 ms TPOT) with a 37 GB FP8 active set at 0.55 efficiency, one replica needs at least 3.4 TB/s of
   theoretical DDR5. That is about 66 DDR5-6400 channels, all participating in every token **[estimate]**.
   Item 1's synchronisation cost scales with that count.

8. **Cost and power of the closest CPU realisations** [press / vendor spec, 2024–2025 list prices; check
   against 2026 street prices].
   - Xeon 6980P: 500 W TDP; $17,800 at launch, cut to $12,460 per 1,000 units in Jan 2025; retail seen near half of list (S28).
   - EPYC 9755: 500 W, $12,984. EPYC 9965: $14,813. EPYC 9355: $3,694. EPYC 9175F: $4,256 (S28, S29).
   - A dual-socket 1.2–1.7 TB/s DDR5 server therefore uses about 1 kW of CPU TDP before DIMMs. 24 RDIMMs at
     roughly 10–15 W each **[estimate]** add another 250–350 W.
   - DIMM prices dominate the BOM in 2026. Use the project's `assets/prices.csv` rather than this note.

9. **Software maturity risk.** Moving from untuned to tuned software changes results 2–7× on the same
   hardware: Ollama FP16 1.4 → 2.0 (S27); llama.cpp → SGLang 2.5–4.1× (S2); llama.cpp → OSDI '26 about
   2× (S8). Our model should assume *best published* software, and state that this requires a
   purpose-built runtime. That is a real engineering cost that GPU stacks have already paid.

## Gaps and next steps

- No measured CPU-only decode was found for Grace, AmpereOne, or Graviton4 with exact figures. No
  CPU-only Llama-3.1-405B or Kimi-K2 (original) Q4 numbers on 12-channel Turin were found either.
- Phoronix (STREAM tables for Turin and for MRDIMM) blocked automated fetches (HTTP 403 / Cloudflare). Its
  absolute STREAM numbers are therefore missing; heise, Chips and Cheese and community MLC runs cover
  most of the gap.
- KTransformers SOSP absolute decode numbers are only in a bar chart, so they were not extracted.
- Candidate for our own measurement: a `llama-batched-bench` / SGLang concurrency sweep (batch 1–64) of
  DeepSeek-V3 on a Cashew or Alpine CPU node, to measure the expert-union batch scaling directly.

## Sources

1. fairydreaming et al., "Dual Epyc Genoa/Turin token generation performance bottlenecks", llama.cpp Discussion #11733 (Feb 2025). https://github.com/ggml-org/llama.cpp/discussions/11733
2. Intel PyTorch team / LMSYS, "Cost Effective Deployment of DeepSeek R1 with Intel Xeon 6 CPU on SGLang" (2025-07-14). https://www.lmsys.org/blog/2025-07-14-intel-xeon-optimization
3. ubergarm et al., dual Xeon 6980P DeepSeek-R1 benchmarks, llama.cpp Discussion #12088 (Feb–Mar 2025). https://github.com/ggml-org/llama.cpp/discussions/12088
4. heise / c't, "Intel Xeon 6: Full steam ahead with 128 fast cores" (2024). https://www.heise.de/en/news/Intel-Xeon-6-Full-steam-ahead-with-128-fast-cores-9951785.html
5. (same platform as S3, MLC table) https://github.com/ggml-org/llama.cpp/discussions/12088
6. Chips and Cheese, "AMD's Turin: 5th Gen EPYC Launched" (2024). https://chipsandcheese.com/p/amds-turin-5th-gen-epyc-launched
7. heise / c't, "AMD Epyc 9005 server CPU: First test confirms high performance and efficiency" (2024). https://heise.de/-9976883
8. Wang, Hou, Ji, Qu, Zhang, "Achieving Cloud-Grade SLOs for Local Mixture-of-Experts Inference through CPU-GPU Hybrid Design", OSDI '26, arXiv:2606.10493. https://arxiv.org/html/2606.10493
9. Chen et al., "KTransformers: Unleashing the Full Potential of CPU/GPU Hybrid Inference for MoE Models", SOSP '25. https://madsys.cs.tsinghua.edu.cn/publication/ktransformers-unleashing-the-full-potential-of-cpu/gpu-hybrid-inference-for-moe-models/SOSP25-chen.pdf
10. D. Ng (dnhkng), "What 2x GH200 delivers: memory paths for LLM inference". https://dnhkng.github.io/posts/gh200-benchmarking/
11. AMD, "Unlocking Optimal LLM Performance on AMD EPYC CPUs with vLLM" (2025-11-05), footnotes 9xx5-255/256. https://www.amd.com/en/blogs/2025/unlocking-optimal-llm-performance-on-amd-epyc--cpus-with-vllm.html
12. LMSYS, "Accelerating Hybrid Inference in SGLang with KTransformers CPU Kernels" (2025-10-22). https://lmsys.org/blog/2025-10-22-KTransformers
13. Intel, "HPC and AI Workloads with Intel Xeon 6 Processors" (slide deck; MRDIMM-8800 vs DDR5-6400 chart and configuration footnotes). https://cdrdv2-public.intel.com/852810/HPC-and-AI-Workloads-with-Intel-Xeon-6-Processors.pdf
14. kvcache-ai, KTransformers DeepSeek-R1/V3 tutorial (benchmarks for V0.2/V0.2.1/V0.3-preview). https://github.com/kvcache-ai/ktransformers/blob/main/doc/en/DeepseekR1_V3_tutorial.md
15. Kamahori et al., "Fiddler: CPU-GPU Orchestration for Fast Inference of Mixture-of-Experts Models", ICLR 2025, arXiv:2402.07033. https://arxiv.org/abs/2402.07033
16. Zhong et al., "HybriMoE: Hybrid CPU-GPU Scheduling and Cache Management for Efficient MoE Inference", DAC 2025, arXiv:2504.05897. https://huggingface.co/papers/2504.05897
17. Cao et al., "MoE-Lightning: High-Throughput MoE Inference on Memory-constrained GPUs", arXiv:2411.11217. https://arxiv.org/abs/2411.11217
18. Yuan, Ma, Talati, "MoE-Lens: Towards the Hardware Limit of High-Throughput MoE LLM Serving Under Resource Constraints", arXiv:2504.09345. https://arxiv.org/abs/2504.09345
19. AMD, "ZenDNN 6.0: FP16 Inference and MoE Acceleration on AMD EPYC CPUs" (2026-07-10), footnotes ZD-063/064. https://www.amd.com/en/developer/resources/technical-articles/2026/zendnn-6-0-fp16-inference-and-moe-acceleration.html
20. AMD, "Accelerate llama.cpp on AMD EPYC: ZenDNN Delivers Up to 4.5x the Prompt Processing" (2026-08-18). https://www.amd.com/en/developer/resources/technical-articles/2026/llama-cpp-on-amd-epyc.html
21. NVIDIA, Grace CPU Benchmarking Guide, STREAM. https://nvidia.github.io/grace-cpu-benchmarking-guide/foundations/STREAM/index.html
22. Arm, "Running Llama 3 70B on AWS Graviton4" (2024). https://developer.arm.com/community/arm-community-blogs/b/servers-and-cloud-computing-blog/posts/running-llama-3-70b-on-aws-graviton4
23. Arm, "Introduce the cross-NUMA problem and optimization in llama.cpp with Llama3 running on Neoverse N2". https://developer.arm.com/community/arm-community-blogs/b/ai-blog/posts/introduce-the-cross-numa-problem-and-optimization-in-llama-cpp-with-llama3-model-running-in-neoverse-n2
24. llama.cpp Discussion #4167, "Performance of llama.cpp on Apple Silicon M-series". https://github.com/ggml-org/llama.cpp/discussions/4167
25. Na, Jeong, Ahn, Young, Krishna, Kim, "Understanding Performance Implications of LLM Inference on CPUs" (Georgia Tech). https://par.nsf.gov/servlets/purl/10576248
26. "Why EPYC 9175F's 512MB L3 Cache Accelerates MoE Inference: Hypothesis Validation with a 1T Model" (community write-up, Kimi-K2.5). https://website-7t7.pages.dev/en/docs/tech/llm-research/epyc-9175f-l3-cache-moe-hypothesis
27. ServeTheHome, "Running the DeepSeek-R1 671B Model at FP16 Fidelity Alongside AMD Virtualized Workloads". https://www.servethehome.com/running-the-deepseek-r1-671b-model-at-fp16-fidelity-alongside-amd-virtualized-workloads/2/
28. Tom's Hardware, "Intel quietly slashes prices of Xeon 6 CPUs by up to $5,340" (Jan 2025). https://www.tomshardware.com/pc-components/cpus/intel-quietly-slashes-prices-of-xeon-6-cpus-by-up-to-usd5-340
29. AMD product page, EPYC 9355 (1 kU price) and Wccftech Turin launch price table. https://www.amd.com/en/products/processors/server/epyc/9005-series/amd-epyc-9355.html ; https://wccftech.com/amd-5th-gen-epyc-turin-cpus-launch-192-cores-500w-5-ghz-outperforming-xeon/

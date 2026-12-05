# F. Fixed overheads per decode step: per-layer overhead and per-collective latency (Plan 3.4)

Compiled 2026-12-04 by a Claude Opus 5.5 subagent from public sources only. Every number has a tag:
`[measured]` means someone measured it and published it (the author is named), `[vendor claim]` means it is
marketing or a datasheet value, and `[derived]` means we did the arithmetic, which is shown. "All-in per layer"
means per-token latency divided by layer count. It includes compute, weight streaming and communication, so it is an
**upper bound** on fixed per-layer overhead. "Non-bandwidth per layer" subtracts an estimated weight-streaming time,
using the assumption stated in each case.

Our model's current assumptions, for reference: a fixed per-layer time of 53 µs on GPU (fitted on InferenceX), with the
chassis at 20 µs (design case) or 5 µs (optimistic); and a fixed latency per collective of 14 µs for each tensor-parallel
all-reduce and 50 µs for each expert-parallel all-to-all (dispatch or combine) on NVLink (fitted), with the chassis at
0.5x/1x/1.5x/2x/3x those values.

## 1. Summary table

### 1a. Collective fixed latency (small messages)

| # | Quantity | Value | Conditions | Type | Source | Date |
|---|---|---|---|---|---|---|
| C1 | All-reduce, 8x B300 NVLink, SGLang custom AR v2 | 3.49 µs (1 KB), 4.92 µs (128 KB), 12.36 µs (1 MB) | 8 ranks, CUDA Graph | measured (Wang et al.) | [flash-comm, arXiv 2611.06634, Table 4](https://arxiv.org/html/2611.06634) | 2026-11-04 |
| C2 | Same, flash-comm (self-synchronising) | 3.33 / 4.74 / 7.08 µs | as C1 | measured | same | 2026-11-04 |
| C3 | Barrier alone on 8x B300; empty-kernel floor | 4.33 µs; 0.525 µs | CUDA Graph | measured | same, Tables 1 and 8 | 2026-11-04 |
| C4 | All-reduce, 8x H200 NVLink, best baseline (two-shot) vs SiFAR | 5.11 µs vs 2.44 µs | TP=8, 8 KB; barriers are 3.15 µs of the 5.11 µs | measured (Taneja et al.) | [SiFAR, arXiv 2607.08973](https://arxiv.org/html/2607.08973) | 2026-07-09 |
| C5 | All-reduce, GB200, NCCL ring vs low-latency kernel | 11.0 µs vs 2.37 µs | 4 GPUs, small messages | measured (NVIDIA/ETH) | [Every µs Matters, arXiv 2607.16100](https://arxiv.org/html/2607.16100) | 2026-07-17 |
| C6 | Speed-of-light floor for a small collective on GB200 | 1.40 µs = 2x0.306 (L2 round trip) + 0.792 (remote store) | 2 GPUs, 128 B line | measured parts, model sum | same | 2026-07-17 |
| C7 | Same paper, 64 GPUs on NVL72, multicast one-shot | about 70 % above the 1.40 µs floor, so about 2.4 µs | small messages | measured ratio, µs derived by us | same | 2026-07-17 |
| C8 | Tenstorrent Blackhole all-reduce, fixed part | 4.4 µs + 3.9 µs x N/2 (ring); 4.4 µs + 4.4 µs x (N-1) (line) | Ethernet mesh, fitted for N = 2, 4, 8; 8-ring gives **20.0 µs** | measured fit (Tenstorrent) | [tt-metal CCL_bandwidth.md](https://github.com/tenstorrent/tt-metal/blob/main/tech_reports/CCLs/CCL_bandwidth.md) | updated 2026-09-24 |
| C9 | Tenstorrent Blackhole all-to-all, fixed part | 1.8 µs + 2.2 µs x N/2 (ring); 1.8 µs + 1.4 µs x (N-1) (line) | 8-ring gives **10.6 µs**, 8-line 11.6 µs | measured fit | same | 2026-09-24 |
| C10 | Tenstorrent Wormhole all-reduce, fixed part | 9.1 µs + 5.3 µs x N/2 (ring) | 8-ring gives 30.3 µs | measured fit | same | 2026-09-24 |
| C11 | Tenstorrent per-hop forwarding latency | Blackhole 515 ns (1D) / 619 ns (2D); Wormhole 711 / 874 ns | round-trip slope / 2 | measured | same | 2026-09-24 |
| C12 | pplx-kernels dispatch / combine at **1 token per GPU** | NVLink EP8: 41.6 / 41.7 µs. IBGDA EP16: 102.7 / 62.7 µs; EP32: 115.7 / 55.4; EP64: 121.0 / 58.6; EP128: 125.9 / 63.2 µs. Torch (NCCL) all-to-all EP8: 24.4 µs | H100 class (sm90a build), hidden size not stated | measured (Perplexity) | [pplx-kernels README](https://github.com/perplexityai/pplx-kernels) | 2025-04 (repo deprecated 2025-11) |
| C13 | pplx vs DeepEP at 128 tokens per GPU | pplx NVLink EP8 83.6 / 102.3 µs; DeepEP (internode, quoted there) 163–192 / 318–369 µs at EP8–128 | as C12 | measured | same | 2025-04 |
| C14 | DeepEP low-latency kernels (pure RDMA) | dispatch 77 / 118 / 155 / 173 / 192 µs and combine 114 / 195 / 273 / 314 / 369 µs at EP 8 / 16 / 32 / 64 / 128 | H800 + CX7 400G IB, **128 tokens/rank**, hidden 7168, top-8, FP8 dispatch, BF16 combine (includes transfer time, about 7 MB per rank) | measured (DeepSeek) | [DeepEP README @2be0d4f](https://github.com/deepseek-ai/DeepEP/blob/2be0d4f8e9/README.md) | data 2025-04; README 2025-10 |
| C15 | MORI-EP (AMD) dispatch / combine | MI355X EP8 31 / 36 µs; MI300X EP8 35 / 47 µs; MI355X EP16 84 / 108 µs, EP32 152 / 187 µs | 128 tokens, hidden 7168, top-8, FP8/BF16; EP8 = XGMI only | measured (AMD), undated, some rows marked stale | [ROCm/mori wiki](https://github.com/ROCm/mori/wiki) | viewed 2026-12-04 |
| C16 | UCCL-EP low-latency mode on AWS EFA | H200 EP16 226 / 293 µs, EP32 465 / 694 µs; B200 EP16 228 / 318 µs; MI300X+CX7 RoCE EP8 65 / 92 µs | 128 tokens, hidden 7168, top-8 | measured (UCCL team) | [UCCL-EP full results](https://uccl-project.github.io/posts/uccl-ep-full/) | 2026-04-06 |
| C17 | GB300 decoder layer, attention output projection + TP reduction | 10.9 µs (SGLang) → 9.4 µs (plugin) | DeepSeek-V4.1-Flash, 4 GPUs, 1 request; GEMM and all-reduce together | measured (LMSYS) | [SGLang low-latency mode](https://www.lmsys.org/blog/2026-10-18-sglang-low-latency-mode) | 2026-10-18 |

### 1b. Fabric hop latency (wire plus switch only)

| # | Quantity | Value | Type | Source | Date |
|---|---|---|---|---|---|
| H1 | Broadcom Tomahawk Ultra switch latency | 250 ns at 51.2 Tb/s, 64 B packets at line rate; in-network all-reduce | vendor claim | [Broadcom press release](https://www.broadcom.com/company/news/product-releases/63341) | 2025-07-15 |
| H2 | Scale-Up Ethernet (SUE) XPU-to-XPU | under 400 ns including switch transit | vendor claim | same | 2025-07-15 |
| H3 | UALink 1.0 target | request-to-response round trip under 1 µs, cables under 4 m, fixed 64 B / 640 B payloads | spec goal, not a requirement | [UALink 1.0 white paper](https://ualinkconsortium.org/wp-content/uploads/2025/04/UALink-1.0-White_Paper_FINAL.pdf) | 2025-04 |
| H4 | UALink switch port-to-port | 100–150 ns "feels right" (consortium chair); latency is not enforced by the spec | informal estimate | [The Next Platform](https://www.nextplatform.com/connect/2025/04/08/ualink-fires-first-gpu-interconnect-salvo-at-nvidia-nvswitch/1638483) | 2025-04-08 |
| H5 | Broadcom PEX89000 PCIe Gen5 switch | 115 ns port-to-port (every part in the family) | datasheet | [Broadcom selection guide BC00-0445EN](https://docs.broadcom.com/doc/BC00-0445EN) | undated |
| H6 | CXL switch, added latency | load latency about 270–510 ns through a switch vs 170–210 ns direct; Melody cites about 600 ns | secondary, part not named | [Melody, ASPLOS'25](https://people.cs.vt.edu/huaicheng/p/asplos25-melody.pdf) | 2025 |
| H7 | NVLink5 remote store, one way (GB200) | 0.792 µs | measured | C6 source | 2026-07-17 |
| H8 | Tenstorrent Ethernet hop | 0.52–0.87 µs | measured | C11 | 2026-09-24 |

### 1c. Per-layer fixed overhead and launch cost

| # | System | Value | Derivation / conditions | Type | Source | Date |
|---|---|---|---|---|---|---|
| L1 | Hazy "no bubbles" megakernel, Llama-3.2-1B, H100, batch 1 | **13 µs/layer** non-bandwidth | under 1 ms per forward pass at 78 % of bandwidth: 2.48 GB / (0.78 x 3.35 TB/s) = 0.949 ms; ideal 0.740 ms; (0.949 − 0.740) / 16 layers = 13 µs | measured, then derived | [Hazy Research blog](https://hazyresearch.stanford.edu/blog/2025-05-27-no-bubbles) | 2025-05-27 |
| L2 | Same, B200 | 37.5 µs/layer all-in; **18 µs/layer** non-bandwidth; 7.5 µs/layer pure setup and sync | 600 µs / 16 = 37.5. Ideal 2.48 GB / 8 TB/s = 310 µs, so (600 − 310) / 16 = 18. Blog breakdown: setup 80 µs + sync 40 µs, so 120 / 16 = 7.5 | measured, then derived | same | 2025-05-27 |
| L3 | Kernel launch cost, H100 | 2.1 µs on a stream; 1.3 µs inside a CUDA graph (dummy kernel) | about 7 kernels per layer in vLLM and SGLang | measured (Hazy) | same | 2025-05-27 |
| L4 | Gap at a kernel boundary, H100, Llama-3.2-1B batch 1 | about 1 µs of all-SM idle per boundary; 80 boundaries per step add 50–100 µs; separate kernels with CUDA Graph are 98 µs per step slower than persistent (6.1 µs per layer); PDL recovers about 159 µs per step (2.0 µs per boundary) | 5 kernels per layer x 16 layers | measured (Qiang et al.), per-layer and per-boundary values derived | [Understanding GPU Megakernels, arXiv 2611.00495](https://arxiv.org/html/2611.00495) | 2026-10-31 |
| L5 | MPK (Mirage megakernel), batch 1 | 1.0–1.7x lower per-token latency than vLLM and SGLang; Qwen3-8B on A100 14.5 → 12.5 ms (floor 10 ms) | A100 / H100 / B200 | measured (Cheng et al., OSDI'26) | [arXiv 2512.22219](https://arxiv.org/html/2512.22219v1) | 2025-12-22 |
| L6 | SGLang on GB300, whole decoder layer, 1 request | 96.8 µs → 68.4 µs with the low-latency plugin (PDL and fusion) | DeepSeek-V4.1-Flash, 4 GPUs; includes weight reads | measured (LMSYS) | C17 source | 2026-10-18 |
| L7 | AMD MI355X small kernel | 2–4 µs per small kernel | launch overhead | measured / stated (LMSYS) | same | 2026-10-18 |
| L8 | Cerebras WSE-3, Llama 3.1 8B / 70B, 16-bit | 1,800 / 450 tok/s, so **17.4 / 27.8 µs/layer** all-in | 1/1800 / 32 layers; 1/450 / 80 layers. Launch figures, no speculative decoding mentioned | vendor claim, then derived | [Cerebras launch blog](https://www.cerebras.ai/blog/introducing-cerebras-inference-ai-at-instant-speed) | 2024-08-27 |
| L9 | Cerebras, gpt-oss-120B | 2,700 tok/s (Artificial Analysis, quoted by Cerebras); 3,000 claimed. **9.3–10.3 µs/layer** all-in | 1/2700 / 36 layers = 10.3 µs. Use of speculative decoding not disclosed | third-party measurement relayed by vendor, then derived | [Cerebras blog](https://www.cerebras.ai/blog/cerebras-launches-openai-s-gpt-oss-120b-at-a-blistering-3-000-tokens-sec) | 2025-08-05 |
| L10 | SambaNova SN40L, Llama 3.1 8B, 16 sockets, BF16, **no speculative decoding** | 1,042 tok/s/user, so **30 µs/layer** all-in; about **9.5–12.6 µs/layer** non-bandwidth | 16.06 GB / (16 x 1.8 TB/s) = 0.558 ms at 100 % (0.656 ms at the paper's "over 85 %"); (0.960 − 0.558 or 0.656) / 32. Weights partly in SRAM would raise this | measured (paper), then derived | [SN40L, arXiv 2405.07518 v2, Table IV](https://arxiv.org/pdf/2405.07518) | 2024-11-05 |
| L11 | Groq LPU v1, Llama 2 70B | 241 tok/s (Artificial Analysis) / 300 tok/s (Groq), so **42–52 µs/layer** all-in | 1/241 / 80 = 51.9; 1/300 / 80 = 41.7. SRAM only, about 576 chips, pipelined | third-party measurement and vendor claim, then derived | [Groq / Artificial Analysis post](https://groq.com/artificialanalysis-ai-llm-benchmark-doubles-axis-to-fit-new-groq-lpu-inference-engine-performance-results/) | 2024-02 |
| L12 | Tenstorrent Galaxy (32 Wormhole), Llama 3.3 70B, TP=32 | 72.5 t/s/u at batch 32; 14.01 ms at batch 1, so **172–175 µs/layer** all-in; about **80–100 µs/layer** non-bandwidth | weights about 55 GB (bfp8 attention and w2, bfp4 w1/w3, from the model code); 32 x 288 GB/s = 9.2 TB/s, so 6.0 ms at 100 % or 7.5 ms at 80 %; (14.0 − 6.0 or 7.5) / 80 | measured (Tenstorrent), then derived | [tt-metal README](https://github.com/tenstorrent/tt-metal), [PERF.md](https://github.com/tenstorrent/tt-metal/blob/main/models/demos/llama3_70b_galaxy/PERF.md) | 2025-07-25 and v0.65 |
| L13 | Tenstorrent gap between ops with trace | "typically below 6 µs"; lower limit "single-digit microseconds" | Wormhole | measured / stated | [tt-metal LLMs tech report](https://github.com/tenstorrent/tt-metal/blob/main/tech_reports/LLMs/llms.md) | Nov 2024 statement |
| L14 | AWS Inferentia2, Llama-2 7B, TP=24 (12 chips), batch 1, BF16 | 7.9 ms/token, so 247 µs/layer all-in; about **204 µs/layer** non-bandwidth | 13.5 GB / (12 x 0.82 TB/s) = 1.37 ms; (7.9 − 1.37) / 32. The blog divides end-to-end latency by output tokens, so prefill is included and the value is overstated | measured (AWS/PyTorch), then derived | [PyTorch blog](https://pytorch.org/blog/high-performance-llama/) | 2023 (page updated 2024-11) |
| L15 | Positron Atlas, Llama 3.1 8B BF16 | 280 tok/s/user, so 112 µs/layer all-in | 1/280 / 32. Batch is unclear: Positron's page frames the comparison at batch 8 | vendor claim | [Tom's Hardware](https://www.tomshardware.com/tech-industry/artificial-intelligence/positron-ai-says-its-atlas-accelerator-beats-nvidia-h200-on-inference-in-just-33-percent-of-the-power-delivers-280-tokens-per-second-per-user-with-llama-3-1-8b-in-2000w-envelope) | 2025 |
| L16 | SN40L hardware-sequenced kernel launch | 1.4–8x decode speed-up from moving launches to hardware; "entire decoders" fused into one kernel call | qualitative plus ratio | measured (paper) | L10 source | 2024-11-05 |

Not usable (reasons are in §2): Cerebras 70B at 2,100 tok/s (speculative decoding), SambaNova 70B/405B (speculative
decoding), Groq Llama 3.3 70B at 1,665 tok/s (speculative-decoding endpoint), Trainium2 (only speculative-decoding inter-token
latencies are public: 19.7 ms p50 for Llama 3.3 70B), TPU v5e (the published 7B figure is below the bandwidth floor), and
Etched (no per-user latency published).

## 2. Notes per source

**flash-comm (arXiv 2611.06634, 8x B300).** This is the most relevant collective source, because it runs on our main
baseline hardware. A small all-reduce on 8x B300 costs 3.3–3.5 µs at 1 KB and 4.7–4.9 µs at 128 KB. At 1 MB, about
batch 64 x 7168 x 2 B, it costs 7–12 µs. A barrier alone costs 4.33 µs and an empty kernel 0.525 µs. In the representative
profile they cite, all-reduce is 11.4 % of decode time (1.68 of 14.73 ms). **Implication:** our fitted 14 µs NVLink
all-reduce is about 3–4x the measured kernel at decode message sizes. If our model also charges bytes over bandwidth
separately, the 14 µs is absorbing something else: fusion breaks around the collective (norm, residual), rank skew and
launch. That is fine as an empirical "per-collective cost", but it is not a fabric latency.

**SiFAR (arXiv 2607.08973, 8x H200).** At TP=8 with 8 KB messages the best baseline (two-shot) takes 5.11 µs, and
barriers account for 3.15 µs of that (62 %). SiFAR removes synchronisation and reaches 2.44 µs. Synchronisation, not
data movement, dominates small all-reduces. The paper confirms two all-reduces per layer for tensor parallelism.

**Every µs Matters (arXiv 2607.16100, GB200 NVL72; NVIDIA and ETH).** This paper gives a physical floor of 1.40 µs. The
one-way NVLink remote store through the switch measures 0.79 µs, and each memory fence costs more than 1 µs. NCCL's ring
takes 11.0 µs at 4 GPUs against 2.37 µs for their kernel. At 64 GPUs the multicast one-shot stays about 70 % above the
floor, about 2.4 µs by our derivation. The figure values for 8–64 GPUs could not be extracted. **Adversarial point:**
a scale-up switch is not slow. SUE claims under 0.4 µs XPU-to-XPU, against 0.79 µs measured on NVLink5. What costs time
is the endpoint: fences, flag polling, barriers and kernel boundaries. A cheap chip gets a 3–5 µs all-reduce only if it
has memory-semantic remote stores, cheap fences and hardware flags. With a NIC-style DMA and doorbell path it lands in the
tens of µs (C12, C16).

**Tenstorrent CCL report (tt-metal, updated 2026-09-24).** This is the best public analogue of a chassis built from
inexpensive chips with Ethernet links and no switch. It is measured with device profilers. Per-call costs on Blackhole
are: launch 1.4 µs, open connections 0.7 µs, entry barrier 0.3 µs + 0.64 µs per hop, first packet 0.8 µs, exit wait
0.3 µs + 0.64 µs per hop, close 0.5 µs. "At eight devices the two barriers are about three quarters of the total." The
fitted fixed latencies give these values. Our extrapolation to N = 16 and 32 goes beyond the fitted range of N ≤ 8.

| Collective (Blackhole) | N = 8 | N = 16 | N = 32 |
|---|---|---|---|
| all-reduce, ring | 20.0 µs | 35.6 µs | 66.8 µs |
| all-reduce, line | 35.2 µs | 70.4 µs | 140.8 µs |
| all-to-all, ring | 10.6 µs | 19.4 µs | 37.0 µs |
| all-to-all, line | 11.6 µs | 22.8 µs | 45.2 µs |

These are fixed latency only. The bandwidth term is added on top. In a ring or mesh the cost grows with hop count. A
switched single-tier fabric collapses the hop term to one or two hops but still pays the fan-in.

**pplx-kernels README (Perplexity).** This is the only public table at **1 token per GPU**, which isolates the fixed
cost of an MoE dispatch or combine. NVLink EP8 costs about 42 µs each way. NIC-initiated RDMA (IBGDA) costs 103–126 µs
for dispatch and 55–63 µs for combine at EP16–128, and it is almost flat in EP size, so it is dominated by fixed cost.
CPU-proxied RDMA (IBRC) costs 290–800 µs. Perplexity calls its kernels portable and about 2x slower than specialised
ones, so treat these as a mid-to-pessimistic software level. NCCL all-to-all at EP8 with 1 token is 24.4 ± 16.3 µs.

**DeepEP (DeepSeek).** The low-latency table is at 128 tokens per rank, so it includes about 7 MB of transfer per rank.
EP8 dispatch moves 128 x 8 x 7168 B ≈ 7.3 MB at 98 GB/s ≈ 75 µs, which is almost all of the 77 µs. **It is not a fixed
latency** and should not be used as one. Use it to check the bandwidth term instead. The current README (V2.6,
2026-11) publishes no latency numbers. An NVIDIA branch, nvDev, claims "Compute Fabric Transport … better latency on small
token sizes", without numbers.

**MORI-EP (AMD).** On MI355X, EP8 over XGMI takes 31 / 36 µs at 128 tokens, comparable to or better than DeepEP on NVLink.
Across nodes it scales to 152 / 187 µs at EP32. Some rows are flagged stale and the table is undated.

**UCCL-EP.** On AWS EFA at EP16–32 it takes 226–694 µs at 128 tokens. A secondary summary puts the pure network delay at
about 15 µs on EFA. This shows what a commodity NIC-based Ethernet scale-out path costs for MoE, and it is the high end of
anything a chassis should accept.

**SGLang low-latency mode (LMSYS, GB300).** A whole decoder layer of DeepSeek-V4.1-Flash at one request on 4 GPUs takes
96.8 µs, or 68.4 µs with PDL and fusion. The output projection plus TP reduction takes 9–11 µs. On AMD, small kernels cost
2–4 µs each. This is the latest public number for per-layer time on the newest NVIDIA hardware, and it shows software
alone cuts about 30 % of per-layer time.

**Hazy Research megakernel.** H100 kernel launch costs 2.1 µs, or 1.3 µs in a CUDA graph. About 7 kernels per layer in
vLLM. Fusing Llama-1B into one persistent kernel reaches 78 % of bandwidth on H100. Derived non-bandwidth time is 13 µs per
layer on H100 and 18 µs on B200. The B200 breakdown gives 7.5 µs per layer of pure setup and sync; the rest is
activation hand-off between SMs. Llama-1B has a small hidden size (2048), so the per-layer fixed parts are a large share,
which makes this a fair floor for "what fixed cost a GPU still pays once launches are gone".

**Understanding GPU Megakernels (arXiv 2611.00495).** A kernel boundary costs about 1 µs of all-SM idle. With 5
kernels per layer that is 50–100 µs per 16-layer step. PDL recovers about 2 µs per boundary against CUDA Graph
dependencies. The paper's main point is that persistent megakernels gain little over separate kernels with PDL. So the
GPU baseline can reach most of the megakernel benefit with standard tooling, which matters for fairness (§3).

**SN40L (SambaNova paper, v2 2024-11).** Table IV gives 1,042 tok/s/user for Llama 3.1 8B on 16 sockets, BF16, with
speculative decoding used **only** for 70B and 405B. Each socket has 1.8 TB/s of HBM, and the paper says it reaches "over
85 %" of HBM bandwidth. Derived non-bandwidth time is about 10–13 µs per layer, including 16-socket TP collectives. This
is the best evidence that a fused dataflow chip streaming weights from off-chip DRAM can get per-layer overhead near
10 µs. Caveat: 16 x 520 MB of SRAM could hold up to half of an 8B model. If it does, the weight time is shorter and the
true overhead is higher, up to the 30 µs all-in bound.

**Cerebras.** All weights sit in SRAM, so all-in per-layer time is about 10–28 µs: 8B at 17 µs, 70B on 4 wafers at
28 µs, gpt-oss-120B at 10 µs. These include compute, pipeline hops between wafers, and attention. It is the strongest
evidence that 5–10 µs per layer is physically reachable, but only with no DRAM in the loop and only on vendor-tuned
models. The Oct 2024 70B figure of 2,100 tok/s used speculative decoding (per the Cerebras blog and changelog) and is
excluded.

**Groq.** Llama 2 70B runs at 42–52 µs per layer all-in, on about 576 chips with deterministic, compiler-scheduled
chip-to-chip links. Groq's ISCA'22 paper is quoted (via a mirror snippet) as "less than 3 µs end-to-end system latency",
but the PDF could not be fetched to confirm the context. Even a design with zero launch overhead and no DRAM spent about
40–50 µs per layer in 2024 software, though most of that is pipelined compute across many small chips, not fixed overhead.

**Tenstorrent Llama 3.3 70B on Galaxy.** This is the closest existing product to our chassis: 32 inexpensive chips, each
with GDDR6 at 288 GB/s, joined by an Ethernet mesh. At 14 ms per token it spends 172–175 µs per layer all-in, of which an
estimated 80–100 µs is not weight streaming. The time is nearly the same at batch 1 and batch 32 (14.0 ms), so the step
is dominated by overhead. The model code issues several CCLs per layer (reduce-scatter after w1 and w3, all-gather before
w2, all-reduce after w2, and similar in attention) on a 4x8 mesh. At 10–35 µs each (C8, C9) those likely explain most of
the 80–100 µs. **This is the main adversarial data point:** today's real many-small-chip Ethernet system pays about 2x
the GPU's fitted 53 µs per layer, not 0.1–0.4x.

**Inferentia2 and TPU v5e (2023 software).** Inf2 Llama-2 7B on 12 chips spends about 200 µs per layer that is not weight
streaming (L14). The figure is overstated because it includes prefill, and the software is old, but it shows TP across
many accelerator chips over a proprietary link can be overhead-bound. The PyTorch/XLA TPU blog reports "1.2 ms/token"
for Llama-2 7B BF16 at batch 1 on v5e-4. The bandwidth floor is 13.5 GB / (4 x 0.819 TB/s) = 4.1 ms, so the figure cannot be
a batch-1 per-token latency, and we exclude it. Its "17 ms/token" for 70B INT8 has an unstated batch and is also
excluded.

**Fabric hops (H1–H8).** All switch and hop latencies are 0.1–0.9 µs, an order of magnitude below the per-collective
costs we charge. Over 32–64 ranks with one or two switch tiers, the fabric adds at most about 1–2 µs per collective. The
rest is endpoint software and hardware. Every fabric number here is a vendor or informal claim except Tenstorrent's and
NVIDIA's, which are measured. UALink explicitly does not enforce latency.

## 3. What this means for our 5 / 20 / 53 µs per layer and 0.5–3x collective assumptions

**Separate the two kinds of overhead.** The evidence splits per-step fixed cost into (a) per-layer compute-side cost
(kernel boundaries, sequencing, activation hand-off, small-GEMM inefficiency) and (b) per-collective synchronisation.
Systems that look slow (Tenstorrent at 80–100 µs per layer, Inf2 at about 200 µs) are mostly slow in (b), with many
collectives per layer, plus software maturity. Our model charges (b) separately, so (a) must not be loaded with
collective time, or it is counted twice. Check whether the 53 µs InferenceX fit absorbed some all-reduce time.

### 3.1 Per-layer fixed overhead (excluding collectives and weight streaming)

| Case | Recommended | Previous | Evidence and reasoning |
|---|---|---|---|
| Low | **8 µs** | 5 µs | Best measured systems with off-chip DRAM: SN40L about 10–13 µs per layer *including* 16-way collectives (L10); GPU megakernel pure setup and sync 7.5 µs on B200 (L2); about 1 µs per kernel boundary x 5 boundaries (L4). No measured system with weights in DRAM shows below about 7 µs. 5 µs appears only on SRAM-only wafers where *all-in* time is about 9–17 µs (L8, L9). Keep 5 µs only as an "ideal hardware-sequenced ASIC" bound in sensitivity runs. |
| Mid | **20 µs** | 20 µs | Unchanged. It matches non-bandwidth time per layer of a fused single-chip GPU kernel (13–18 µs, L1–L2) and the upper end of SN40L (L10). It assumes a dedicated decode chip whose compiler fuses each layer into a few hardware-sequenced steps, like SN40L. That is an assumption about *our* software stack, not something cheap chips get by default. |
| High | **50 µs** | (53 µs was the GPU value) | This is what you get with GPU-class software on a new chip. Tenstorrent's gap between ops is about 6 µs with trace, and 8–10 ops per layer gives 50–60 µs (L13). Groq's all-in time is 42–52 µs (L11). The fitted GPU value is 53 µs. |
| Stress | 100 µs (including collectives) | none | Tenstorrent Galaxy Llama 70B today: 80–100 µs per layer non-bandwidth, including CCLs (L12). Use it as an end-to-end sanity check: with our collective charges added, the model run on a Galaxy-like configuration should reproduce about 14 ms per token. That gives a public, falsifiable calibration point for the chassis model, from public numbers. |

**Fairness to the GPU baseline.** Megakernels and PDL cut GPU per-layer time too: MPK by 1.0–1.7x, SGLang on GB300 from
96.8 to 68.4 µs per layer, and per-layer non-bandwidth time of 13–18 µs for a fully fused kernel. If the chassis is
credited with 8–20 µs from compiler fusion, the B300 baseline should get a matching sensitivity case of about 25–35 µs
per layer. That is the 53 µs fit cut by the observed 1.3–1.7x software gains. Otherwise the comparison credits our
design with software gains the GPU also gets.

### 3.2 Tensor-parallel all-reduce fixed latency per call (32–64 ranks, single switch tier)

| Case | Recommended | As multiple of 14 µs | Evidence and reasoning |
|---|---|---|---|
| Low | **4 µs** | 0.3x | This needs memory-semantic remote stores, hardware flags or atomics, and one-shot or in-switch reduction (Tomahawk Ultra INC, NVLS-like multicast). Measured: 3.3 µs on 8x B300 at 1 KB (C1), 2.4 µs on 8x H200 (C4), 2.37 µs on 4x GB200 and about 2.4 µs at 64 GPUs (C5, C7). The physical floor is about 1.4 µs, and a SUE or UALink hop (under 0.4 µs) is faster than NVLink5 (0.79 µs). This is below our previous 0.5x low case, so the fabric is *not* the obstacle. |
| Mid | **14 µs** | 1x | NCCL-class software on a good fabric: GB200 NCCL ring 11 µs (C5); Tenstorrent Blackhole 8-ring 20 µs (C8). It is also our fitted NVLink value, so "parity with the GPU" is the defensible design case. |
| High | **45 µs** | about 3x | Chips without memory semantics that pass messages over Ethernet links or NICs at 16–32 ranks: Tenstorrent ring formula 36 µs at 16 and 67 µs at 32 (C8, extrapolated); NIC-initiated RDMA is in the same tens-of-µs range (C12). For a switchless 2D mesh or ring at 32+ ranks, add a stress case of about 70 µs (5x). |

The 0.5–3x range we used is about right in width but sits too high at the low end. Replace it with 0.3x / 1x / 3x, plus
a 5x stress case for switchless meshes. Also make the fixed term grow with rank count for meshes:
`L(N) ≈ a + b·hops(N)`, where a ≈ 4 µs and b ≈ 0.6–0.9 µs per hop for each of the two barriers (Tenstorrent measured),
so a ring is about 4 µs + 4 µs x N/2. For a switched fabric, use a ≈ 3–5 µs plus about 0.05 µs per extra rank of fan-in
(our estimate). Check that bytes over bandwidth is not counted twice: at 1 MB the measured B300 all-reduce (7–12 µs)
already includes transfer.

### 3.3 Expert-parallel all-to-all fixed latency per dispatch or combine (32–64 ranks)

| Case | Recommended | As multiple of 50 µs | Evidence and reasoning |
|---|---|---|---|
| Low | **15 µs** | 0.3x | Single-phase dispatch into fixed slots with remote stores and flags, on a switched memory-semantic fabric. Tenstorrent measures an 8-rank all-to-all floor of 10.6–11.6 µs (C9); NCCL EP8 with 1 token takes 24 µs (C12). No public 32–64-rank system shows below about 40 µs today, so this is an engineering target, not a demonstrated value. |
| Mid | **50 µs** | 1x | pplx NVLink EP8 at 1 token: 42 µs (C12). MORI MI355X EP8 at 128 tokens: 31–36 µs (C15). IBGDA combine at EP16–128: 55–63 µs (C12). It matches our NVLink fit. |
| High | **125 µs** | 2.5x | NIC-initiated RDMA at EP16–128 with 1 token: dispatch 103–126 µs (C12). DeepEP low-latency at EP32–64 reaches 155–173 µs, though at 128 tokens (C14). Commodity EFA paths are worse (C16, over 200 µs) and should count as out of envelope for a decode chassis. |

### 3.4 Bottom line for the hypothesis

1. The fabric hop is not the problem. Every scale-up switch claim (115–400 ns) is under 1 µs and is lower than or equal
   to NVLink5's measured 0.79 µs. A chassis that pays 2–3x the GPU per-collective cost is paying for its *endpoints and
   software*, not for Ethernet or PCIe.
2. The cheap-chip model fails, if it fails, on collectives per layer times ranks. The only public product like our
   chassis (Tenstorrent Galaxy, 32 chips, Ethernet mesh) runs Llama 70B at about 14 ms per token, with an estimated
   80–100 µs per layer beyond weight streaming, which is roughly twice the GPU's fitted 53 µs. Getting to our 20 µs plus
   0.3–1x collectives needs memory-semantic endpoints, switched topology and SN40L-style fused sequencing. All three are
   available as parts, but none is proven together at 32–64 ranks.
3. Per-layer overhead of 5 µs has been demonstrated only by SRAM-only wafer systems. For a DRAM-fed chip, 8 µs is the
   best-evidenced low value.

## 4. Gaps and what we could not get

- Actual small-message collective latency on Tomahawk Ultra / SUE, UALink, Ultra Ethernet or a PCIe or CXL switch
  fabric: none is published. Only switch-hop claims exist.
- Gaudi 3 (Ethernet scale-up) HCCL small-message latency: not found.
- Trainium2 per-step batch-1 latency: only speculative-decoding inter-token latencies are public.
- Groq ISCA'22 collective numbers: PDF not retrievable (the server returned HTML).
- Etched: no per-user latency published.
- The Every µs Matters figure values for 8–64 GPUs and the SiFAR NCCL curve are only in plots and were not extracted.
- Hidden size for the pplx-kernels 1-token table is not stated (probably 7168, matching the 128-token table that
  quotes DeepEP's DeepSeek-V3 setting).

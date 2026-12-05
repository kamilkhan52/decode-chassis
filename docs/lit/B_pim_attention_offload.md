# Literature cluster B: attention offload and near-/in-memory processing for LLM decode

Access date for all sources: 2026-12-04. Provenance tags: [paper], [vendor spec], [press], [estimate].
Status: IN PROGRESS (file created early; sections appended as sources are read).

## What this cluster tells us

(pending)

## Per-work notes

### 1. Lamina: attention offloading / model-attention disaggregation (Tsinghua and others; arXiv 2405.01814, v1 May 2024, v2 April 2025)

**Read:** full text of v1 and v2 (arXiv HTML) [S1, S2].

**What was proposed.** Split each decoder layer at the attention operator. Compute-optimised accelerators run
the weight-bound parts (QKV/O projections, FFN), batched across many requests. Cheaper "memory-optimised"
devices hold the KV cache and run only the attention kernel. The two device pools exchange per-layer
query/key/value vectors and attention outputs over the datacentre network. v2 adds "rotational staggered
pipelining" (n batches on n-1 model replicas so neither pool idles) and a host-bypassed RDMA stack.

**Hardware assumed.** v1: testbed of A100-40G GPUs emulating heterogeneity; the memory device's *cost* is
modelled with RTX 3090 pricing. v1 Table 1 gives $/(GB/s): H100 10.90, A100-80G 9.04, RTX 3090 1.71,
RX 7900 XTX 1.04, Arc A770 0.63 [paper, S1]. v2: real H100 (model workers) plus H20 (attention workers;
96 GB HBM3, 4.0 TB/s, 148 BF16 TFLOPS) with one ConnectX-7 400 Gb/s RoCE NIC per GPU [paper, S2].
The H20's $4.63/h price is *estimated* by the authors because it was not on cloud price lists [paper, S2].

**Evaluation.** Real cluster runs (decode only; vLLM with prefill removed as baseline), LLaMA-33B, LLaMA-65B,
LLaMA3-70B in FP16, with length-only traces (Azure Conversation/Code, Kimi) filled with dummy tokens [paper, S2].

**Headline numbers.**
- v2: 16.1-90.1 % higher decode throughput than vLLM at comparable hourly hardware cost; average batch size 2.39x
  vLLM's; per-token latency (time between tokens) *higher* than vLLM, described as still within interactive SLOs
  "in most cases" (no headline latency number in the text) [paper, S2].
- v1: 1.48-12.1x estimated throughput per dollar vs vLLM, 10.7-64x larger batches, advantage concentrated
  at long contexts; rotational pipelining roughly doubles latency at small batch [paper, S1].
- Network: required bandwidth between the pools stays below ~20 GB/s (v1, 13B-65B models, batch 128-1024;
  e.g. 7.6-15.9 GB/s for LLaMA-65B) and below ~30 GB/s at batch ~300 for <=20 % latency overhead (v2). Measured
  round trip 33 us (custom stack) vs 66.6 us (NCCL); 45.7 GB/s achieved on 400 Gb/s [paper, S1, S2].

**Assumptions that inflate the result.** Baseline is homogeneous H100 vLLM with tensor parallelism, not a tuned
FP8 / large-batch / disaggregated stack. The H20 price is an estimate, and v1's memory-device cost is RTX 3090
retail pricing. Gains shrink sharply with grouped-query attention: overlap optimisations cut time between tokens by up to 13.2 %
on LLaMA-65B (multi-head) but only 3.5 % on LLaMA3-70B (GQA group 8, KV 8x smaller) [paper, S2]. Dense models
only; MoE is discussed but not evaluated.

**Implications for the decode chassis.** (a) Split: KV-bound attention on the memory pool, weight-bound linear
layers on the compute pool. This is the *opposite* of our plan to put weights on DDR too. Lamina keeps
weights on HBM accelerators because batched GEMMs need FLOPs. (b) Interconnect: ordinary 200-400 Gb/s RDMA
suffices *for attention-only offload*, because only per-token vectors cross the link. That number matters to us:
it bounds the inter-chip traffic if our chassis is used as an attention/KV tier behind GPUs. (c) No CXL.
(d) Latency gets worse, not better. The paper wins throughput by enlarging the batch, which raises time per output token.

### 2. AttAcc: HBM-PIM for the attention layer (Seoul National University and UIUC; ASPLOS 2024)

**Read:** full text (ACM open-access PDF via a public mirror; DOI 10.1145/3620665.3640422) [S3]. Simulator
public at github.com/scale-snu/attacc_simulator.

**What was proposed.** A heterogeneous platform: GPUs (xPUs) run the batched FC layers. "AttAcc" devices,
HBM3 stacks with GEMV units in the DRAM dies (bank level) and softmax units on the buffer die,
run the attention GEMVs over the KV cache using the internal bank bandwidth. The two are linked by "commercial
high-bandwidth interconnects, such as PCIe, NVLink, or CXL" [paper, S3]. Design-space exploration puts the GEMV
unit per bank (AttAcc_bank), the best energy-delay-area product under a power cap.

**Hardware assumed.** Baseline DGX A100 with 40 HBM3 stacks, 640 GB and 26.8 TB/s (DGX_Base). DGX_Large is the same
with 1,280 GB. DGX+AttAcc adds 40 more HBM3-PIM stacks (total 1,280 GB). AttAcc's aggregate *internal*
bandwidth is 242 TB/s, 9x the baseline's external bandwidth, "considering power constraint" [paper, S3]. Area
overhead is 10.84 % per DRAM die (14.59 % for full-FP GEMV) [paper, S3].

**Evaluation.** In-house Ramulator-based simulator, validated against a real DGX A100 on OPT-66B. Logic
synthesised in the ASAP7 7 nm predictive PDK and scaled to a 1z-nm DRAM process [paper, S3]. No silicon.

**Headline numbers.** Up to 3.49x / 3.91x / 5.93x throughput over DGX_Base and 2.81x / 2.39x / 2.01x over
DGX_Large for LLaMA-65B, GPT-3 175B and MT-NLG 530B; up to 2.67x energy efficiency [paper, S3]. Under a 30 ms
per-token SLO with 2,048/2,048 lengths, DGX_Large is limited to batch 1 even though memory holds batch 48. A
50 ms SLO on a DGX A100 caps batch near 16 for GPT-3 [paper, S3]. Offloading attention to *host CPU DRAM*
(DGX_CPU) was *slower than the baseline* because CPU memory bandwidth throttles attention [paper, S3].
AttAcc beats 2xDGX by up to 1.72x.

**Assumptions that inflate the result.** Multi-head attention (no GQA/MLA). The paper itself says that "as
the group size of GQA increases... the benefit of AttAcc diminishes" because GPUs reuse shared KV from cache [paper,
S3]. Baseline is A100-generation and FP16. PIM HBM is assumed purchasable at HBM-like terms. There is no cost
analysis.

**Implications.** (a) Same split as Lamina: KV on memory-side compute, weights on GPU. (b) The win depends on
*internal* DRAM bandwidth (~9x external), which commodity RDIMMs do not expose. A DDR5 chassis sees only
external pin bandwidth, so the AttAcc bandwidth multiplier is not available to us. (c) The DGX_CPU result is a
direct warning: DDR attached to a host CPU was *too slow* for attention at that scale. Our design has to put
far more DDR channels per token than a CPU socket does. (d) The per-token latency SLO (30-70 ms) is the binding
constraint on GPU batch size for long contexts. That favours a memory tier which removes attention time from the GPU's
critical path.


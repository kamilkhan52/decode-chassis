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

### 3. NeuPIMs: NPU-PIM heterogeneous acceleration for batched LLM inference (KAIST and others; ASPLOS 2024, arXiv 2403.00579)

**Read:** full text (arXiv HTML) [S4].

**What was proposed.** An NPU (8 systolic arrays of 128x128 plus vector units at 1 GHz) paired with Newton-style
HBM-PIM channels (32 PIM channels per chip, 1 GB per channel). Attention score and attend GEMVs run on PIM,
softmax on NPU vector units, and QKV/projection/FFN GEMMs on the NPU. Two additions make the two sides run
*concurrently* rather than in turn: dual row buffers per bank (3.11 % area) and sub-batch interleaving [paper, S4].

**Evaluation.** Cycle-level simulation (ONNXim NPU simulator plus a DRAMsim3-based PIM simulator), GPT-3-style
multi-head models 7B-175B, batch 64-512, ShareGPT and Alpaca length distributions. No latency/TPOT results;
throughput only. HBM power rises from 364 mW to 635 mW on average [paper, S4].

**Headline numbers.** 3x throughput over an A100 GPU, 2.4x over NPU-only, 1.6x over a naive NPU+PIM (13 % to 3x
range) [paper, S4].

**Assumptions that inflate the result.** Multi-head attention only, so each request's KV is read once per
token with no sharing. Short sequences (ShareGPT average 80 in / 296 out). GPU baseline is A100 PyTorch, not a
tuned serving engine. PIM capacity (1 GB/channel) is small, so long-context KV would not fit.

**Implications.** The key systems insight carries over even without PIM: if attention and FFN live on different
units, a *serial* hand-off leaves both idle half the time. Sub-batch ping-pong is mandatory. The same idea
appears in Lamina (rotational pipelining) and MegaScale-Infer (ping-pong). Our chassis model must account for it,
or charge the idle time.

### 4. Samsung HBM-PIM, LPDDR-PIM and CXL-PNM (Hot Chips 2023; HPCA 2024)

**Read:** Hot Chips 35 slide deck in full (text extracted) [S5]. HPCA 2024 CXL-PNM paper: **abstract only**,
via search-index summaries; the full text is IEEE paywalled [S6].

**HBM-PIM (measured silicon).** AMD MI100 GPUs built with Samsung HBM-PIM (24 GB, 4 stacks; 4.9 TFLOPS PIM vs
184.6 TFLOPS FP16 GPU). GPT-J 6B at batch 1 shows 1.79-2.24x energy efficiency and 2.16-2.33x speed-up vs the same
GPU with normal HBM. A 96-GPU cluster (12 nodes, 200 Gb/s InfiniBand) running a T5-MoE gives up to 3.61x energy
efficiency and 2.06-2.71x speed-up [vendor spec/measured by vendor, S5]. Samsung's own A100 profiling of GPT-J
6B found GEMV at 82.3 % of generation time at batch 1 [vendor, S5].

**LPDDR-PIM (simulation).** 102.4 GB/s peak internal bandwidth per device, 8x the base LPDDR product via bank-level
parallelism. Simulated 4.51x / 2.85x / 4.47x speed-up and 72.5 / 58.5 / 70.6 % energy reduction on RNNT /
Transformer / GPT-2 [vendor, S5].

**CXL-PNM.** A CXL Type-3 memory expander whose controller contains a PNM engine (PE array for GEMM, adder tree
for GEMV) over LPDDR5X packages. Concept spec: **512 GB and 1.1 TB/s per device** [vendor spec, S5]. Slides:
an 8-device CXL-PNM appliance vs 8 "A-GPUs" (an A100-class GPU, FasterTransformer) on OPT-66B (64 in / 1,024 out)
gives 4.4x tokens per joule and 1.53x tokens/s. A single device on OPT-13B gives 2.89x energy efficiency at
10.8 % lower throughput [vendor, S5]. HPCA 2024 abstract: an 8-device appliance gives "23 % lower latency, 31 % higher
throughput, and 2.8x higher energy efficiency at 30 % lower hardware cost" than an 8-GPU appliance. The
paper compares LPDDR5X- against GDDR6- and DDR5-based CXL memory designs [paper abstract, S6]. The slide and
abstract numbers differ (1.53x vs 1.31x throughput), probably different configurations. The full text was not read.

**Assumptions that inflate the result.** The GPU is A100-generation in FP16 at small batch (FasterTransformer
batch-1 style), which is the GPU's worst regime. 1.1 TB/s at 512 GB per device implies a very wide LPDDR5X
interface (about 128 x16 channels at 8.5 Gb/s [estimate: 1.1e12 / (8.5e9 x 2 B x 64) ~ 1 ... i.e. ~16 x64-equivalent
LPDDR5X packages]) inside one card. The "hardware cost" basis is not visible in the abstract. CXL is used only as
the host attach. Model weights and compute stay *inside* the device, so the CXL link carries only tokens.

**Implications.** This is the closest published analogue to our chassis: capacity-optimised DRAM (LPDDR5X, 512 GB)
with GEMV/GEMM logic beside it, whole model resident, GPU-free decode. Its existence shows the idea is
taken seriously by a DRAM vendor. Its evidence is weak, though: an A100 baseline at small batch, a concept device, and no product.
Note the design choice: Samsung put the compute *in the CXL controller next to the DRAM*, not behind a CXL link from
a host. That supports our "compute die per memory pool" approach over "host plus CXL expanders".

### 5. SK hynix GDDR6-AiM and AiMX (ISSCC 2022; Hot Chips 2023 and 2024; SC23 exhibitor forum)

**Read:** Hot Chips 2023 and 2024 slide decks and the SC23 exhibitor-forum deck (text extracted) [S7, S8, S9];
SK hynix newsroom release of 2023-09-18 [S10].

**Device.** GDDR6-AiM die: 32 GB/s external, 512 GB/s internal, 512 GFLOPS BF16 at 1 GHz per die (ISSCC'22
reports 1 TFLOPS at 16 Gb/s/pin) [vendor spec, S8]. AiMX card prototype: 2 Xilinx VU9P FPGAs x 16 AiM packages, 16 GB,
170 GB/s at 2.67 Gb/s (1/6 of GDDR6's 16 Gb/s peak, limited by FPGA I/O), PCIe Gen3 x8x8. Extended card
(2024): 32 packages, 32 GB, still 170 GB/s [vendor spec, S8]. Proposed LPDDR-AiM package: 4-16 GB, 76.8 GB/s
external, 614.4 GB/s internal, 1.23 INT8 TOPS [vendor spec (proposal), S8]. Future target: up to 256 GB per card [vendor, S8].

**Results.** 2023 decks: effective GEMV bandwidth "expected to approach 6 TB/s" per card at 16 Gb/s (6x GDDR6 peak),
from a cycle-accurate model checked against the 2.67 Gb/s proof of concept. Tokens/s charts vs an A100 at batch 1
(FasterTransformer) for GPT-3 2.7B/6.7B and 20B multi-card scaling. The values are shown only graphically and could not
be extracted [vendor, S7, S9]. Press: ">10x" faster than GPU systems at one-fifth the power on OPT-13B, *conditional
on an ASIC control hub* (i.e. projected, not FPGA-measured) [press/vendor, S10]. 2024: "FC layers in GPU, MHA in AiMX
when batch size > 1". The OPT-30B result vs H100 is "estimated by in-house performance model" with the number of AiMX
cards matched to the H100's 80 GB capacity [vendor, S8].

**Assumptions that inflate the result.** Batch-1 comparisons against GPUs; projected ASIC performance; 16-32 GB per
card (an 8-card system holds only 128-256 GB). SK hynix's own 2024 slide concedes that at datacentre batch sizes
the FC layers become GEMM and belong on the GPU. Only multi-head attention stays GEMV.

**Implications.** PIM vendors themselves have converged on "GPU for FC, memory device for attention" in the datacentre.
Weight-GEMV-on-PIM is pitched only for batch-1 and on-device use. For our chassis, which must also stream weights, that is
a warning: at the batch sizes needed to match HGX B300 throughput, weight reads are amortised over the batch and the
FC layers become compute-bound unless per-chip batch is kept small.


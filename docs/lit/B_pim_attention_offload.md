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
interface inside one card: about 1,000 data pins at ~8.5 Gb/s, for example eight 512 Gb (64 GB) packages each
128 bits wide [estimate: 1.1e12 B/s x 8 / 8.5e9 b/s ~ 1,035 pins; the slide shows a "512Gb DRAM package"]. The "hardware cost" basis is not visible in the abstract. CXL is used only as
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

### 6. CENT, "PIM Is All You Need": a CXL-enabled GPU-free system for LLM inference (Michigan, ETH, Intel/Google; ASPLOS 2025, arXiv 2502.07578)

**Read:** full text (arXiv HTML v3, first ~100k characters, which cover all methods and results) [S11].

**What was proposed.** No GPU at all. A host CPU (Xeon Gold 6430L) connects over a CXL 3.0 switch (PCIe 6.0 PHY,
host x16, each device x4) to 32 CXL devices. Each device holds 16 GDDR6-PIM chips (32 channels, AiM-style near-bank
MAC units, BF16) plus a controller with "PNM" units (accumulators, exponent units, 8 small RISC-V cores) for softmax,
normalisation and residuals. System: 512 GB, 512 TB/s *internal* bandwidth, 512 TFLOPS PIM plus 96 TFLOPS PNM [paper, S11].

**Split.** *Everything*, weights and KV, runs as GEMV in the PIM banks. Mapping is pipeline-parallel (each
transformer block on a group of channels), tensor-parallel, or hybrid. In TP mode the FC layers are split across devices
but attention stays on one "master" device to avoid all-reduce. Batching is *not* used within a pipeline stage. Throughput
comes from one request per stage in flight. GQA is handled by unrolling GEMM into GEMVs [paper, S11].

**Interconnect.** Inter-stage traffic is ~16 KB per token (one 8K-wide embedding) for Llama2-70B. TP traffic is ~135 KB per
block. The authors argue CXL bandwidth is therefore not a bottleneck. Latency grows with TP degree (more broadcast and gather), and
one switch caps the system near 64 devices [paper, S11].

**Evaluation.** Simulation only: Ramulator2 for PIM, an analytical CXL model, and controller logic synthesised at 28 nm and
projected to 7 nm (19 mm^2). Llama2-7B/13B/70B, 512 prompt plus 3,584 generated tokens. Baseline: 1/2/4 A100-80GB with
vLLM at batch 128 [paper, S11].

**Headline numbers.** 2.3x throughput (geomean), 2.9x tokens per joule (the conclusion says 2.3x; the paper is
inconsistent), 5.2x tokens per dollar. Decode throughput 2.5x the GPUs', prefill throughput 2.5x *lower*. Decode latency
1.7-2.0x lower at max batch, 4.6x lower end-to-end latency at batch 1, and up to 3.3x decode throughput at 32K context.
32.4 W average per device on Llama2-70B [paper, S11]. Cost basis: A100 at $10,000 (list ~$20,000 less a 50 % margin),
4xA100 system $42,128. CENT system $14,873, of which 512 GB PIM is $11,873, **PIM priced at 10x standard DRAM**,
32 CXL controllers $381 and the switch $490 [paper, S11].

**Assumptions that inflate the result.** A100 FP16 vLLM baseline in 2024 software, not H100/B200 with FP8 and tuned
batching. PIM-GDDR6 at 10x commodity DRAM cost is not a market price, since no such part is sold in volume. The 7 nm
controller costs ~$12 each, which assumes 3 million units. Llama2-70B uses GQA, so the "everything as GEMV" mapping
wastes the KV reuse a GPU exploits. Per-device capacity is 16 GB, so large modern MoE models (DeepSeek-V3 class, ~700 GB
FP8) need more than one switch domain.

**Implications.** CENT is the strongest published case *for* our thesis: a GPU-free, CXL-linked, memory-centric decode
box with a cost model. Three points carry over. (i) Pipeline parallelism across many memory devices needs only ~16 KB
per token per stage boundary, so PCIe/CXL x4 links are enough *if each stage keeps its weights local*. (ii) Their
throughput comes from deep pipelines of batch-1 stages. That raises per-user time per output token: a token must traverse
all stages serially, so TPOT is roughly the sum of stage times. CENT reports only *relative* latency, no absolute TPOT.
(iii) Their bandwidth comes from in-bank PIM (~16 TB/s per 16 GB device). A DDR5 RDIMM chassis has ~1/50th of that
bandwidth per GB, so CENT's tokens/s per GB do not transfer to our design.

### 7. IANUS: integrated accelerator based on an NPU-PIM unified memory system (KAIST, SK hynix, SAPEON; ASPLOS 2024, arXiv 2410.15008)

**Read:** full text (arXiv HTML) [S12].

**What was proposed.** A commercial NPU (SAPEON-class, 4 cores, 184 TFLOPS peak) whose *only* main memory is SK hynix
GDDR6-AiM (8 GB, 256 GB/s external, 4 TB/s internal, 1 TFLOPS per chip). PIM serves as both NPU memory and GEMV engine.
"PIM Access Scheduling" handles the fact that PIM compute and normal reads cannot overlap. In generation, FC layers go to
PIM or to the matrix unit depending on an analytical cost model. Attention runs on the matrix unit, because PIM efficiency for
QK^T is "only 6.25 %" at head dimension 64 [paper, S12].

**Evaluation.** Cycle-accurate simulator (validated within 5 % against hardware parts) plus an FPGA (VCU118) prototype
of the PIM controller with a real AiM card; the NPU itself is simulated. GPT-2 up to 2.5B and BERT, **batch 1** [paper, S12].

**Headline numbers.** GPT-2 2.5B at (128 in, 64 out): ~5.7 ms per token vs 29.9 ms on an A100. 4.3x average vs A100 and
6.2x in the abstract. 3.6-4.0x vs the same NPU with plain GDDR6. Dynamic energy only, 3.6-4.4x better [paper, S12].

**Assumptions that inflate the result.** Batch 1 on small models, against an A100 that is badly under-used at batch 1. Static
energy is excluded. 8 GB capacity. Strong scaling is only 2.5x for 4x devices.

**Implications.** IANUS is evidence that PIM attacks *latency at batch 1*, not datacentre throughput. Its note that PIM is
poor at attention (6.25 % efficiency) contradicts the AttAcc/NeuPIMs view. The difference is that IANUS's attention runs at
batch 1 with short contexts, while AttAcc's batched long-context attention is pure bandwidth.

### 8. Duplex: a device for LLMs with mixture of experts, grouped-query attention and continuous batching (SNU and Samsung; MICRO 2024, arXiv 2409.01141)

**Read:** full text (arXiv HTML) [S13].

**What was proposed.** One device, an H100-class xPU whose HBM3 is replaced by "Logic-PIM": compute on the HBM logic die,
fed by ~4x more TSVs, giving ~4x the conventional HBM bandwidth at 8 Op/B (21.3 TFLOPS per stack). Low-intensity work (MoE
experts that received few tokens, and decode attention with GQA at ~4-8 Op/B) runs on Logic-PIM. High-intensity work runs on the
xPU. The paper's motivation is explicitly that GQA and MoE *raise* the arithmetic intensity of attention and experts beyond
what bank-level PIM (~1 Op/B) suits [paper, S13].

**Evaluation.** Ramulator-based cycle-accurate simulator with a continuous-batching scheduler; synthetic Gaussian lengths,
uniform expert routing, Poisson arrivals; Mixtral, GLaM, Grok-1, OPT, Llama 3 in FP16; baseline is a *simulated* H100 and
2xH100 over NVLink [paper, S13].

**Headline numbers.** Up to 2.67x throughput (2.07x average), up to 42 % less energy (28 % average), up to 2.57x lower
end-to-end latency, and median time between tokens 58 % lower on GLaM. Tail TBT is sometimes *worse* than 2xGPU at high load.
Logic-die area: +17.8 mm^2 (14.7 % of a 121 mm^2 die) [paper, S13].

**Assumptions that inflate the result.** 4x TSV count at no cost; uniform expert routing (real routing is skewed, and the
paper concedes hot experts cut the gain); FP16 baseline; no production serving stack.

**Implications.** (a) Modern models (GQA, MLA, MoE) push both attention and experts to 4-32 Op/B at serving batch. Our
"compute sized at the roofline knee" must target that intensity, not 1 Op/B. For DDR5 at, say, 0.5 TB/s per compute die,
8-32 Op/B implies only 4-16 TFLOPS per die, which is cheap. (b) Expert sparsity means many experts see only a few tokens
per step, so expert FFNs *are* memory-bound even at large global batch. That favours a bandwidth-rich chassis for experts.

### 9. MegaScale-Infer: disaggregated expert parallelism (ByteDance Seed and Peking University; arXiv 2504.02263, 2025)

**Read:** full text (arXiv HTML, first ~100k of 144k characters) [S14].

**What was proposed.** For MoE decode, attention modules (with KV cache, data-parallel) and expert FFNs (expert-parallel)
run on *separate* GPU nodes. A "ping-pong" pipeline of 3-4 micro-batches keeps both busy. A custom "M2N" RDMA library
(CPU-driven RDMA write with immediate plus GDRCopy) replaces NCCL all-to-all: at 256 KB messages, 68 % lower median latency and
4.2x throughput [paper, S14].

**Hardware.** Homogeneous: 8x8 Ampere 80 GB GPUs with 8x200 Gb/s InfiniBand per node. Heterogeneous: **H20 for attention**
(high bandwidth per dollar) and **L40S for experts** (high FLOPS per dollar, GDDR6, PCIe), with normalised prices L20 1.00,
L40S 1.08, H20 1.85, A800 2.26, H800 5.28 [paper, S14].

**Headline numbers.** Up to 1.90x per-GPU decode throughput (homogeneous). Heterogeneous: up to 3.24x per-cost decode throughput
vs vLLM and 1.86x vs TensorRT-LLM. 1.5-2.0x serving cost reduction in production on nearly 10,000 GPUs. TBT SLO 150 ms. Per-token
latency is comparable to the baselines, not better, and ping-pong does not cut single-micro-batch latency [paper, S14].

**Implications.** The production evidence (about 10k GPUs) shows that attention and expert FFNs can live on *different
hardware types* connected by ordinary RDMA NICs at an acceptable TBT. Note which way the heterogeneity runs: ByteDance put
**attention on the bandwidth-rich part (H20) and experts on the FLOPS-rich part (L40S)**. Experts at large EP batch are
compute-bound. That is the opposite of a design that puts expert weights on slow, cheap DRAM. Also note the 150 ms TBT
SLO: much looser than the 20-50 ms targets in most GPU benchmarks.

### 10. Step-3 and attention-FFN disaggregation (StepFun; arXiv 2507.19427, July 2025)

**Read:** full text (arXiv HTML) [S15].

**What was proposed.** A model-system co-design: a 321B-parameter MoE (38B active) with "multi-matrix factorisation
attention" (MFA) whose arithmetic intensity (128 at 8-bit KV) sits *below* the rooflines of mid-range accelerators, plus AFD,
which runs attention and FFN on separate instances in a 3-stage pipeline (attention, FFN, communication). Each stage gets
16.6 ms of a 50 ms TPOT budget, about 272 us per layer per stage across 61 layers [paper, S15].

**Hardware and numbers.** "Hopper GPUs", 2 attention plus 2 FFN instances (32 GPUs) at 4K context in FP8: **4,039 tokens/s per GPU
at a 50 ms TPOT SLA**, vs 2,324 for DeepSeek-V3's published profile. 2,643 at 8K context (48 GPUs). Total batch 6,144 in three
micro-batches. Networking: 8x400 Gb/s NICs per H800/H20 server; an L20 server with 4x200 Gb/s is judged sufficient [paper, S15].
Attention arithmetic intensity at 8-bit KV: GQA (Qwen3) 32, MFA 128, MLA (DeepSeek-V3) 512. Hardware rooflines: H800 591, H20 74,
A800 156 [paper, S15].

**Explicit memory-bandwidth reasoning.** An L20 (864 GB/s) can read ~235 MB per 272 us stage, leaving room for ~328K KV tokens
(batch < 41 at 8K context) as an attention device. An **L4 (300 GB/s) is "unlikely usable"** for attention. For FFN, ~48 L20s would
be needed for ~300 GB of weights [paper, S15]. Cost model (USD per million tokens, hourly prices H800 $2.00, H20 $0.80): Step-3
at 8K about $0.055 (H20 attention $0.040 plus H800 FFN $0.015), at 32K about $0.129, vs DeepSeek-V3 $0.068 / $0.211 [paper, S15].

**Implications for us (important).** (a) The per-layer stage budget is the binding constraint. At a 50 ms TPOT with a
3-stage pipeline, *each device must finish its share of one layer in ~270 us*. A device with 300 GB/s is judged unusable
for attention. Any DDR5 compute node must therefore have enough channels behind it that its KV *plus* weight slice for one
layer reads in ~270 us. At 0.3-0.5 TB/s per node that is only ~80-135 MB per node per layer. (b) FFN on GPUs is cheap per
token ($0.015 per million) because the large AFD batch makes the FFN compute-bound. **Most of the decode cost is attention/KV**, which is
exactly where a capacity- and bandwidth-rich DRAM chassis could compete. Weight streaming at large batch is not where the
GPU is weak. (c) Model architecture moves the target: MLA's intensity of 512 suits GPUs, while GQA at 32 suits bandwidth-heavy
hardware.


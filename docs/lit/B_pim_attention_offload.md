# Literature cluster B: attention offload and near-/in-memory processing for LLM decode

Access date for all sources: 2026-12-04. Provenance tags: [paper], [vendor spec], [press], [estimate].
Status: complete first pass, 2026-12-04 (Claude Opus 5.5 literature worker, cluster B).

## What this cluster tells us

1. **The attention/FFN split is established practice, and the link between the halves is cheap.** Attention (bound by KV reads)
   and FFN/experts (bound by weight reads, compute-bound at large batch) run on different hardware in production (MegaScale-Infer,
   ~10k GPUs; Step-3 AFD) and in nearly every PIM proposal. Traffic between them is <=20-30 GB/s per GPU (Lamina), or ordinary 200-400 Gb/s
   NICs at 50-150 ms TBT [paper, S2, S14, S15].
2. **Everyone keeps weights on the FLOPS side.** Lamina, AttAcc, NeuPIMs, SK hynix (2024), PNM-KV and MegaScale-Infer put FC/expert
   weights on GPUs. Only the GPU-free designs (CENT, Samsung CXL-PNM) put weights in memory-side compute, and only in simulation or as concepts.
3. **Attention/KV is the expensive part of long-context decode.** Step-3's cost model: attention $0.040 of $0.055 per million tokens at 8K,
   and $0.114 of $0.129 at 32K [paper, S15]. That is the most promising entry point for a DRAM-capacity chassis.
4. **Most PIM headline gains (2-20x) are against A100 FP16 at small batch** and rest on in-bank bandwidth (6-16x pin bandwidth)
   that DDR5 RDIMMs do not expose. None compares against B200/B300 with FP4/FP8 and modern serving. These numbers must not enter our model.
5. **Plain host DDR was too slow for attention** in the one published head-to-head (AttAcc's DGX_CPU) [paper, S3]. A commodity CXL DDR5 pool
   measured ~1 TB/s for 8 TB and 26 GB/s per GPU (Beluga) [paper, S17]. CXL helps only as a link to devices that compute locally.
6. **Per-user latency is the binding constraint, and the literature mostly dodges it.** Pipelined and ping-pong designs report equal or worse
   TBT. CENT gives no absolute TPOT. Step-3's 50 ms TPOT leaves ~270 us per layer per role, and a 300 GB/s device is "unlikely usable"
   for attention [paper, S15]. Pope et al. show that collective time does not shrink with chip count as fast as weight-read time [paper, S21].
7. **Capacity alone does not win at interactive speed.** At matched bandwidth, disaggregated LPDDR5X beats HBM on tokens per joule only below
   ~6 tokens/s per user; HBM is 25-29 % better above 20 tokens/s per user (TokenJoule model) [paper, S24]. We must win on bandwidth per dollar
   and per watt.
8. **Closest analogue to our design:** Samsung CXL-PNM, an LPDDR5X node with 512 GB, 1.1 TB/s and ~150 W, compute in the controller
   (HPCA 2024; the 1M-token follow-up). The claimed 8-device result is +31 % throughput and -30 % hardware cost vs 8xA100 [abstract, S6, S18].
9. **Flash:** keep KV off NAND. Flash pays off for weights, prefill and low load only [paper, S27].

## Per-work notes

### 1. Lamina: attention offloading / model-attention disaggregation (Chen, Zhang, Wu et al.; arXiv 2405.01814, v1 May 2024, v2 April 2025)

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

### 3. NeuPIMs: NPU-PIM heterogeneous acceleration for batched LLM inference (Heo, ..., J. Park; ASPLOS 2024, arXiv 2403.00579)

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

### 7. IANUS: integrated accelerator based on an NPU-PIM unified memory system (Seo et al., with SK hynix and SAPEON co-authors; ASPLOS 2024, arXiv 2410.15008)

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

### 11. Helix Parallelism (NVIDIA; arXiv 2507.07120, July 2025)

**Read:** full text (arXiv HTML) [S16]. (Grouped here with MegaScale-Infer because it also re-maps attention and FFN onto
different shardings. It is *not* a hardware disaggregation paper.)

**What was proposed.** On the *same* GPUs, attention is sharded by sequence (KV parallelism, KVP) times tensor parallelism across
KV heads. After attention, an all-to-all exchanges partial outputs and the GPUs are re-provisioned as TP (dense) or TPxEP (MoE)
for the FFN. HOP-B overlaps the all-to-all with attention compute [paper, S16].

**Evaluation.** An in-house GB200 NVL72 simulator with FP4 weights and KV (8,000 GB/s HBM in the roofline) [paper, S16].

**Headline numbers.** Up to 1.5x lower token-to-token latency at fixed batch, and up to 32x larger batch at the same latency budget for
DeepSeek-R1 at 1M-token context. Llama-405B: 1.13x higher maximum interactivity and 4x throughput vs TP. The all-to-all volume
is independent of context length and scales with batch x hidden size [paper, S16].

**Implications.** This is the GPU side's answer to long-context decode, and it sets a strong baseline: on GB300 NVL72 the
GPU rack can shard one user's KV across many GPUs to cut per-user latency, using a 72-GPU NVLink domain. A chassis of
DDR-attached chips can do the same sequence-sharding (attention partials combine via a small all-to-all), but it needs a
low-latency fabric. Helix's existence means our comparison must be against *Helix-style* B300/GB300 decode at long context,
not plain TP.

### 12. CXL memory for KV cache and CXL-PNM for attention (2025-2026)

**12a. Beluga (Alibaba Cloud; arXiv 2511.20172, SIGMOD 2026).** *Read:* full text, first ~100k of 142k characters [S17].
A real CXL 2.0 memory pool: an XConn XC50256 switch (256 PCIe 5.0 lanes, ~2 TB/s forwarding) connecting up to 16 servers to
8 TB of DDR5 in 32x256 GB devices, about **1 TB/s aggregate, ~22.5 GB/s per 256 GB device**. Switch latency ~750 ns per 64 B.
GPUs reach the pool by P2P copy through the CPU root complex: **26 GB/s per GPU** measured (vs 55.4 GB/s for PCIe), and the root
complex is the stated bottleneck [paper/measured, S17]. Attention is *not* computed in the pool; KV is copied to GPU HBM. The
use case is prefix and KV caching for prefill reuse: cache-hit TTFT 13.0 s to 1.36 s and QPS 7.35x vs Mooncake (RDMA). The
introduction says "up to 4.79x", an internal inconsistency [paper, S17]. **Implication:** this is a hard, measured number on
commodity CXL DRAM pools. Bandwidth per GB is tiny (~0.09 GB/s per GB), so a CXL-pooled DDR5 tier is a *capacity* tier for
cold KV and prefixes. It is not a decode-bandwidth tier unless compute sits on the device side of the link.

**12b. Scalable PNM for 1M-token inference (Hanyang University and Samsung; arXiv 2511.00321).** *Read:* full text [S18].
The KV cache lives in CXL-PNM modules (LPDDR5X, **512 GB and 1.1 TB/s per module, 8 TFLOPS FP16, ~150 W per module of which
~90 W is the 7 nm controller**, CXL 3.0 x8 per device). PNM selects token pages and computes attention. The GPU does the FC layers
("PNM-KV"), or the GPU also computes attention over a "steady" subset of tokens ("PnG-KV"). Only batched FC activations cross the
link, so traffic is context-independent [paper, S18]. Simulation (cycle-level, from synthesised 7 nm timing and power). Llama-3.1
8B/70B/405B at 128K-1M context. Baseline is **8xA100 with FasterTransformer** plus CXL memory expansion. Up to 21.9x throughput,
60x lower energy per token, 7.3x cost efficiency. Server-level averages are 2.7x throughput and 4.9x energy [paper, S18]. No
absolute TPOT reported. Hourly cost model: A100 $0.761/h hardware vs CXL-PNM $0.266/h [paper, S18]. **Implication:** this
confirms the Samsung CXL-PNM device class (512 GB, 1.1 TB/s) as the reference "memory-node" for long-context attention. Its
~150 W per 1.1 TB/s module is a useful power anchor: ~136 W per TB/s, against B300 HBM3E at 8 TB/s per ~1.1-1.4 kW GPU
[estimate, from S18 and NVIDIA's B300 spec; B300 numbers to be checked in the GPU-baseline note]. The A100 baseline makes the
21.9x headline unusable as is.

**12c. CXL-SpecKV (arXiv 2512.11920; comments say FPGA'26 oral).** *Read:* **abstract only** [S19]. KV caches go to FPGA memory
over CXL, with speculative prefetch and FPGA (de)compression ("up to 4x" bandwidth reduction). It claims up to 3.2x throughput
vs GPU-only and 2.8x lower memory cost [paper abstract, S19]. Two authors, no hardware details in the abstract. Treat as
weak evidence.

**12d. HPU (arXiv 2504.16112, 6-page preprint).** *Read:* **abstract only** [S20]. A PCIe FPGA add-in card as a "high-bandwidth
processing unit" taking memory-bound attention/KV work from the GPU. It claims up to 4.1x performance and 4.6x energy efficiency vs
GPU-only [paper abstract, S20]. Memory type is not stated in the abstract.

### 13. Hardware analyses of decode: per-user latency, rooflines and memory economics

**13a. Pope et al., "Efficiently Scaling Transformer Inference" (Google; arXiv 2211.05102, MLSys 2023).** *Read:* full text
(ar5iv) [S21]. TPU v4: 275 TFLOPS, 32 GiB HBM at 1,200 GB/s, 270 GB/s ICI in a 3D torus. Analytical partitioning model plus
measurements on PaLM 540B over 64 chips. **28.5 ms/token at batch 64 with int8 weights (36.9 ms in bf16)**. Generate MFU
only 33 % even at batch 512. Lowest cost per token needs batch above ~512, and minimum latency is ~3x lower than the batch-512
latency [paper, S21]. Mechanisms: at small batch the time to load weights dominates. 1D weight-stationary communication time
(2BLE / bandwidth) is roughly *constant* in chip count, while 2D weight-stationary scales as 1/sqrt(n_chips) and wins above ~16
chips. Eventually all layouts become communication-limited [paper, S21]. Multi-query attention is what makes long context
feasible: at batch 512 the maximum context is 330 tokens for multi-head vs 10,700 for optimised multi-query [paper, S21].
**Implications:** (i) Per-user latency has a floor set by *per-chip interconnect bandwidth and latency*, not just aggregate
memory bandwidth. Spreading weights over many chips cuts weight-read time as 1/n, but the per-layer collectives do not
shrink as fast. This is the central risk for "many small chips". (ii) The latency-versus-cost Pareto frontier is
explicit: cheap tokens need big batches, and big batches cost per-user speed.

**13b. "LLM Inference Unveiled: Survey and Roofline Model Insights" (arXiv 2402.16363, 2024).** *Read:* **abstract only**
[S22]. A survey with an open roofline tool, LLM-Viewer, for memory-bound decode analysis. It is useful as a cross-check tool for our
analytical model. No numbers were extracted.

**13c. Ma and Patterson, "Challenges and Research Directions for LLM Inference Hardware" (arXiv 2601.05047; IEEE Computer
2026).** *Read:* **abstract only** [S23]. They argue that decode is limited by memory and interconnect, not compute, and propose four directions:
high-bandwidth flash (~10x capacity at HBM-like bandwidth), processing-near-memory, 3D memory-logic stacking, and low-latency
interconnect. This is an authoritative statement that our premise (decode is memory and interconnect bound) is mainstream.
It also says that low-latency interconnect is a first-class problem.

**13d. TokenJoule (UCLA and imec; arXiv 2611.31509, Nov 2026).** *Read:* relevant section of full text [S24]. An analytical
energy model (validated on A100/H100) compares A100-class compute with HBM (40 GB, 13.1 pJ/b total), direct GDDR7 (128 GB,
18.5 pJ/b) and *disaggregated LPDDR5X* (640 GB, 24.0 pJ/b), all at a matched 1.555 TB/s, serving Qwen3-235B-A22B. **Above
~20 tokens/s per user all three run the same batch, and HBM gives 25-29 % more tokens per joule than LPDDR5X. LPDDR5X wins only
below ~6 tokens/s per user**, where its capacity admits bigger batches [paper, S24]. **Threat:** at matched bandwidth,
capacity buys nothing at interactive speeds. Our design wins only if it buys *more bandwidth per dollar*, not just more capacity.

**13e. "HBM Is Not All You Need" (SJTU; arXiv 2606.29986, June 2026).** *Read:* relevant parts of full text [S25]. Real
testbed: Tenstorrent Blackhole (GDDR6) for prefill, A100-80GB for decode, 100 Gb RoCE. Up to 4.8x goodput per dollar vs
homogeneous disaggregation. It states that HBM3e is "roughly $15/GB", about 3x GDDR, and that HBM is 35-45 % of accelerator
manufacturing cost (unsourced; the introduction says 18 % for A100 and 45 % for B200). It concludes that GDDR parts are "too
bandwidth-starved to decode on their own" [paper, S25]. Note that this paper moves the *cheap memory to prefill*, the
opposite of our direction.

**13f. SPAD (Princeton; arXiv 2510.08544).** *Read:* **abstract only** [S26]. Specialised chips: prefill chips with large
systolic arrays and GDDR (8 % faster than H100 at 52 % lower hardware cost); *decode chips keep high memory bandwidth with
reduced compute* (97 % of H100 decode performance at 28 % lower TDP). Cluster hardware cost falls 19-41 % in simulation
[paper abstract, S26]. This supports "compute sized to the knee" for decode. Their decode chip still keeps HBM-class bandwidth.

**13g. "Is High-Bandwidth Flash Cost-Effective?" (Li et al.; arXiv 2612.03685, 2 Dec 2026).** *Read:* relevant parts of full
text [S27]. Model parameters: an HBF stack at 1.5 TB/s and 512 GB, 2 us read and 75 us program latency. Key results: **keeping KV off flash
is the strongest lever** (weight-only or hierarchical placement is 75 % cheaper than placing KV on HBF). In decode, HBM gives >15 %
lower cost per token and <50 % of the P95 TPOT. Placing HBF in prefill instead of decode gives 33.9 % lower cost per token. Read
disturb and endurance matter: lowering the read-disturb threshold from 10^6 to 10^5 costs 15-23 % throughput [paper, S27].
**Implication for our SLC NAND tier:** use it for cold weights only, never for KV, and expect it to help mainly at low load.

## Comparison table

| Work | Venue / year | Memory on the "memory side" | Evaluation | Headline result (as claimed) | Key assumption that flatters it |
|---|---|---|---|---|---|
| Lamina | arXiv 2024/2025 | H20 HBM3 (v2); consumer GDDR6X cost model (v1) | Real H100+H20 cluster, decode only | +16-90 % throughput at equal hourly cost; 2.39x batch; higher TBT | Estimated H20 price; vLLM TP baseline; gains shrink with GQA |
| AttAcc | ASPLOS 2024 | HBM3-PIM, 40 stacks, 242 TB/s internal | Ramulator sim, validated on DGX A100 | Up to 2.81x perf, 2.67x energy vs same-capacity DGX A100 | Multi-head attention; FP16; no cost model |
| NeuPIMs | ASPLOS 2024 | HBM-PIM (Newton-like), 1 GB/channel | Cycle-level sim | 3x vs A100, 1.6x vs naive NPU+PIM | MHA, short sequences, no latency reported |
| Samsung HBM-PIM | Hot Chips 2023 | HBM2-PIM on MI100 (24 GB) | Vendor silicon (96-GPU cluster) | ~2x speed, 1.8-3.6x energy (GPT-J, T5-MoE) | Batch-1 / small models |
| Samsung CXL-PNM | Hot Chips 2023; HPCA 2024 | LPDDR5X, 512 GB, 1.1 TB/s per device | Concept device; HPCA paper not read beyond abstract | 8 devices vs 8 A100: +31 % throughput, 2.8x energy, -30 % HW cost | A100 FP16 small-batch baseline; concept device |
| SK hynix AiM/AiMX | ISSCC 2022; HC 2023/24 | GDDR6-AiM, 16-32 GB/card, 170 GB/s (FPGA-limited) | FPGA prototype plus performance model | ">10x faster, 1/5 power" vs GPU (OPT-13B) | Batch 1; assumes future ASIC hub |
| CENT | ASPLOS 2025 | GDDR6-PIM, 32 CXL devices, 512 GB, 512 TB/s internal | Ramulator2 plus analytical CXL | 2.3x throughput, 5.2x tokens per dollar vs 4xA100 vLLM | PIM at 10x DRAM price; A100 at $10k; no absolute TPOT |
| IANUS | ASPLOS 2024 | GDDR6-AiM as unified NPU memory, 8 GB | Sim plus FPGA PIM-controller prototype | 5.7 vs 29.9 ms/token (GPT-2 2.5B) vs A100 | Batch 1, small models, dynamic energy only |
| Duplex | MICRO 2024 | HBM3 Logic-PIM (~4x BW via extra TSVs) | Ramulator sim | Up to 2.67x throughput, -42 % energy vs H100 | 4x TSVs free; uniform expert routing |
| MegaScale-Infer | arXiv 2025 (ByteDance) | H20 for attention, L40S for experts | Production plus testbed | 1.9x per-GPU, up to 3.24x per-cost decode; 1.5-2x cost cut in production | 150 ms TBT SLO; normalised prices |
| Step-3 AFD | arXiv 2025 (StepFun) | Hopper (H800/H20) | Real deployment plus cost model | 4,039 tok/s/GPU at 50 ms TPOT (4K ctx) | Model designed for AFD (MFA attention) |
| Helix | arXiv 2025 (NVIDIA) | GB200 HBM3E (sharded KV) | In-house simulator | 1.5x lower TTL; 32x batch at same latency (1M ctx) | NVL72 NVLink domain |
| Beluga | SIGMOD 2026 (Alibaba) | CXL 2.0 DDR5 pool, 8 TB, ~1 TB/s | Real hardware | 7.35x QPS, -89.6 % TTFT vs Mooncake (prefix hits) | Prefix-cache workload; not decode attention |
| PNM-KV / PnG-KV | arXiv 2025 (Hanyang + Samsung) | CXL-PNM LPDDR5X 512 GB, 1.1 TB/s | Cycle-level sim | Up to 21.9x throughput, 60x energy/token (1M ctx) | 8xA100 FasterTransformer baseline |
| CXL-SpecKV | FPGA'26 (per arXiv comment) | FPGA memory over CXL | Not checked (abstract only) | 3.2x throughput, 2.8x lower memory cost | Unknown |
| Pope et al. | MLSys 2023 (arXiv 2022) | TPU v4 HBM | Analytical plus measured | 28.5 ms/token PaLM 540B int8 on 64 chips | Multi-query attention |
| TokenJoule | arXiv Nov 2026 | HBM vs GDDR7 vs disaggregated LPDDR5X at equal BW | Analytical model (validated A100/H100) | HBM +25-29 % tokens/J above 20 tok/s/user; LPDDR5X wins below ~6 | Matched bandwidth, A100-class compute |
| HBF cost study | arXiv Dec 2026 | HBF (NAND) vs HBM | Simulator (2 % error vs GPU) | KV on flash is the worst placement; HBM cheaper per token in decode | Price ratio swept, not fixed |

## Implications and threats for the decode chassis

**What supports the hypothesis.**
1. *The split is now mainstream.* Attention/KV and FFN/expert work have different arithmetic intensities and are run on
   different hardware in production (MegaScale-Infer on ~10k GPUs, Step-3 AFD) and in most PIM proposals. The bandwidth
   needed between the two sides is modest: <=20-30 GB/s per GPU for dense-model attention offload (Lamina). AFD and
   MegaScale-Infer use 200-400 Gb/s NICs at 50-150 ms TBT. A chassis that serves as the KV/attention tier behind GPUs
   is well supported by published evidence.
2. *Attention/KV is where decode money goes at long context.* In Step-3's cost model, attention is ~$0.040 of $0.055 per
   million tokens at 8K and ~$0.114 of $0.129 at 32K, while FFN costs only $0.015 on H800 [paper, S15]. AttAcc shows a
   30 ms SLO capping a DGX at batch 1 for 2K/2K GPT-3 because of attention time [paper, S3].
3. *A DRAM vendor's own concept is close to our design.* Samsung's CXL-PNM (512 GB LPDDR5X, 1.1 TB/s, ~150 W, compute in the
   controller) is a GPU-free capacity-plus-bandwidth node. CENT shows GPU-free decode over CXL with only ~16 KB per token at
   pipeline boundaries.
4. *Compute sized to the knee is plausible:* SPAD's decode chip keeps 97 % of H100 decode performance with reduced compute
   [paper abstract, S26]. Duplex puts the decode knee for GQA/MoE at ~4-32 Op/B.

**What threatens it.**
1. **Almost every headline is against A100 FP16 at small batch** (AttAcc, NeuPIMs, CENT, CXL-PNM, PNM-KV, SK hynix, IANUS).
   None compares against B200/B300 FP4/FP8 with TensorRT-LLM/SGLang, disaggregated prefill, and Helix or wide-EP. Treat every
   2-20x claim as an upper bound for 2026-era comparisons. Our model must not import them.
2. **PIM's advantage is internal bank bandwidth (6-16x the pins), which RDIMMs do not have.** AttAcc, CENT, AiM and Duplex all
   rely on it. A DDR5-RDIMM chassis gets only pin bandwidth, roughly 0.4-0.6 TB/s per 12-channel node, versus ~8 TB/s per B300.
   The only published attempt at plain host-DDR attention (AttAcc's DGX_CPU) was *slower than the GPU baseline* [paper, S3].
3. **Capacity alone does not win at interactive speed.** TokenJoule finds that at matched bandwidth, LPDDR5X's capacity helps only
   below ~6 tokens/s per user, and HBM is 25-29 % more energy-efficient above 20 tokens/s per user [paper, S24]. Our design must win on
   *bandwidth per dollar and per watt*, with capacity as a side benefit.
4. **The per-layer time budget forces wide parallelism, and the collectives do not shrink.** At a 50 ms TPOT, Step-3 gives each
   role ~270 us per layer and judges a 300 GB/s device unusable for attention [paper, S15]. Pope et al. show that communication time is
   constant (1D) or falls only as 1/sqrt(n) (2D) with chip count [paper, S21]. Rough sizing [estimate]: to hold a
   ~700 GB FP8 MoE whose experts are all touched each step at large batch, at a 20 ms TPOT, with ~0.43 TB/s attained per node
   (12x DDR5-6400 at ~70 %), each node may read at most ~8.6 GB per step. That means **>=80 nodes** before any KV, and every one of the
   ~60 layers needs 1-2 cross-node collectives inside ~150-300 us. This is the Pope/Helix regime, and it needs an NVLink-class
   low-latency fabric, which is exactly what a cheap chassis lacks.
5. **Weights belong on FLOPS at large batch.** MegaScale-Infer puts experts on L40S (cheap FLOPS) and attention on H20
   (cheap bandwidth). Lamina, AttAcc, NeuPIMs, SK hynix 2024 and the PNM-KV paper all keep FC/FFN on the GPU. Our "weights on DDR
   too" plan is out of step with the literature. It is defensible only for sparse MoE, where per-expert token counts are small
   (Duplex), or for a strict per-user-speed regime where the GPU's batch is SLO-capped.
6. **Pipelining costs per-user latency.** CENT, Lamina and MegaScale-Infer gain throughput with deep pipelines or ping-pong micro-batches,
   and every one reports equal or worse per-token latency (CENT reports no absolute TPOT). Our matched-TPOT comparison is the right test,
   and the literature mostly avoids it.
7. **Model architecture is moving against bandwidth-heavy hardware.** MLA (DeepSeek) attention has arithmetic intensity ~512, above
   an H800's roofline. GQA is ~32, MFA ~128 [paper, S15]. As KV compression improves, attention becomes GPU-friendly, and the KV-tier
   argument weakens. The AttAcc authors concede that their benefit "diminishes" as GQA group size grows.
8. **CXL as a remote pool is slow.** Beluga measured ~1 TB/s for 8 TB and 26 GB/s per GPU through the root complex [paper, S17].
   CXL works only as a *host link to devices that compute locally* (CENT, CXL-PNM), not as a remote bandwidth source.
9. **NAND for KV is a bad idea.** The HBF study finds KV-on-flash placements cost far more than weight-only placements [paper, S27].

**Design consequences to carry into the model.**
- Model at least two chassis roles: (A) a *KV/attention tier* behind GPU FFN (Lamina, AFD-style; ~20-30 GB/s per GPU of
  traffic), and (B) a *full GPU-free decode box* (CENT-style). Compare both against Helix-style B300/GB300 at matched TPOT.
- Charge ping-pong idle time or require >=3 micro-batches (MegaScale-Infer, NeuPIMs, Lamina).
- Use per-layer time budgets (Step-3: TPOT / pipeline stages / layers) as the feasibility check for each node's bandwidth.
- Size compute per node at ~8-32 Op/B for GQA/MoE decode (Duplex, Step-3), not ~1 Op/B.
- Keep KV in DRAM, and put only cold weights on SLC NAND.

## Sources (all accessed 2026-12-04)

1. [S1] Chen et al., "Efficient and Economic Large Language Model Inference with Attention Offloading" (Lamina v1), arXiv 2405.01814v1. https://arxiv.org/html/2405.01814v1 (full text read)
2. [S2] Chen et al., "Efficient Heterogeneous Large Language Model Decoding with Model-Attention Disaggregation" (Lamina v2), arXiv 2405.01814v2. https://arxiv.org/html/2405.01814v2 (full text read)
3. [S3] Park, Kwon, Kim, Ahn et al., "AttAcc! Unleashing the Power of PIM for Batched Transformer-based Generative Model Inference", ASPLOS 2024. https://doi.org/10.1145/3620665.3640422 (ACM open-access PDF read via a public mirror, since dl.acm.org blocked automated download: https://drahfegbijaczmxmhopc.supabase.co/storage/v1/object/public/blog-figures/pdf-019d6c0ce0d478bd90e734fcf97da5a1/source.pdf). Simulator: https://gh.ali360.cloudns.ch/scale-snu/attacc_simulator
4. [S4] Heo et al., "NeuPIMs: NPU-PIM Heterogeneous Acceleration for Batched LLM Inferencing", ASPLOS 2024, arXiv 2403.00579. https://arxiv.org/abs/2403.00579 (full text read)
5. [S5] Kim et al. (Samsung), "Samsung PIM/PNM for Transformer based AI: Energy Efficiency on PIM/PNM Cluster", Hot Chips 35 (2023). https://hc2023.hotchips.org/assets/program/conference/day1/PIM/23_HC35_PIM_PNM_Samsung_final.pdf (slides read)
6. [S6] Park et al. (Samsung), "An LPDDR-based CXL-PNM Platform for TCO-efficient Inference of Transformer-based Large Language Models", HPCA 2024, DOI 10.1109/HPCA57654.2024.00078. https://ieeexplore.ieee.org/document/10477465 (abstract only, via search-index text; full text paywalled)
7. [S7] Kwon et al. (SK hynix), "Memory-Centric Computing with SK hynix's Domain-Specific Memory", Hot Chips 35 (2023). https://www.hc2023.hotchips.org/assets/program/conference/day1/PIM/HC35_SKhynix_DSM_YongkeeKwon_rev3.pdf (slides read)
8. [S8] Kim et al. (SK hynix), "SK hynix AI-Specific Computing Memory Solution: From AiM Device to Heterogeneous AiMX-xPU System for Comprehensive LLM Inference", Hot Chips 2024. https://www.hc2024.hotchips.org/assets/program/conference/day1/11_HC2024.SKhynix.GuhyunKim.rev920240822.pdf (slides read)
9. [S9] SK hynix, "Cost effective LLM inference solution using SK hynix's AiM", SC23 Exhibitor Forum. https://sc23.supercomputing.org/proceedings/exhibitor_forum/exhibitor_forum_files/exforum133s2-file2.pdf (slides read)
10. [S10] SK hynix Newsroom, "SK hynix Debuts First GDDR6-AiM Accelerator Card 'AiMX' for Generative AI", 2023-09-18. https://news.skhynix.com/sk-hynix-debuts-first-gddr6-aim-accelerator-card-aimx-for-generative-ai/ [press]
11. [S11] Gu, Khadem et al., "PIM Is All You Need: A CXL-Enabled GPU-Free System for Large Language Model Inference" (CENT), ASPLOS 2025, arXiv 2502.07578. https://arxiv.org/html/2502.07578v3 (full text read, first ~100k of 128k characters)
12. [S12] Seo et al., "IANUS: Integrated Accelerator based on NPU-PIM Unified Memory System", ASPLOS 2024, arXiv 2410.15008. https://arxiv.org/html/2410.15008v1 (full text read)
13. [S13] Yun et al., "Duplex: A Device for Large Language Models with Mixture of Experts, Grouped Query Attention, and Continuous Batching", MICRO 2024, arXiv 2409.01141. https://arxiv.org/html/2409.01141v1 (full text read)
14. [S14] Zhu et al. (ByteDance Seed, PKU), "MegaScale-Infer: Serving Mixture-of-Experts at Scale with Disaggregated Expert Parallelism", arXiv 2504.02263. https://arxiv.org/html/2504.02263 (full text read, first ~100k of 144k characters)
15. [S15] StepFun, "Step-3 is Large yet Affordable: Model-system Co-design for Cost-effective Decoding", arXiv 2507.19427. https://arxiv.org/html/2507.19427 (full text read)
16. [S16] Bhatia et al. (NVIDIA), "Helix Parallelism: Rethinking Sharding Strategies for Interactive Multi-Million-Token LLM Decoding", arXiv 2507.07120. https://arxiv.org/html/2507.07120v1 (full text read)
17. [S17] Yang et al. (Alibaba Cloud), "Beluga: A CXL-Based Memory Architecture for Scalable and Efficient LLM KVCache Management", SIGMOD 2026, arXiv 2511.20172. https://arxiv.org/html/2511.20172v2 (full text read, first ~100k of 142k characters)
18. [S18] (Hanyang University and Samsung), "Scalable Processing-Near-Memory for 1M-Token LLM Inference: CXL-Enabled KV-Cache Management Beyond GPU Limits", arXiv 2511.00321. https://arxiv.org/html/2511.00321v1 (full text read)
19. [S19] Liu and Yu, "CXL-SpecKV: A Disaggregated FPGA Speculative KV-Cache for Datacenter LLM Serving", arXiv 2512.11920 (comments: FPGA'26). https://arxiv.org/abs/2512.11920 (abstract only)
20. [S20] Rhee et al. (affiliation not verified), "HPU: High-Bandwidth Processing Unit for Scalable, Cost-effective LLM Inference via GPU Co-processing", arXiv 2504.16112. https://arxiv.org/abs/2504.16112 (abstract only)
21. [S21] Pope et al. (Google), "Efficiently Scaling Transformer Inference", arXiv 2211.05102 (MLSys 2023). https://arxiv.org/abs/2211.05102 ; full text via https://ar5iv.labs.arxiv.org/html/2211.05102
22. [S22] Yuan et al., "LLM Inference Unveiled: Survey and Roofline Model Insights", arXiv 2402.16363. https://arxiv.org/abs/2402.16363 (abstract only)
23. [S23] Ma and Patterson, "Challenges and Research Directions for Large Language Model Inference Hardware", arXiv 2601.05047 (IEEE Computer 2026). https://arxiv.org/abs/2601.05047 (abstract only)
24. [S24] Karfakis et al. (UCLA, imec), "TokenJoule: Energy Modeling for Distributed Training and Inference of LLMs", arXiv 2611.31509. https://arxiv.org/html/2611.31509 (memory-comparison section read)
25. [S25] Wei et al. (SJTU), "HBM Is Not All You Need: Efficient Disaggregated LLM Serving across Memory-heterogeneous Accelerators", arXiv 2606.29986. https://arxiv.org/html/2606.29986 (relevant parts read)
26. [S26] Zhang, Patel, Ning, Wentzlaff, "SPAD: Specialized Prefill and Decode Hardware for Disaggregated LLM Inference", arXiv 2510.08544. https://arxiv.org/abs/2510.08544 (abstract only)
27. [S27] Li et al., "Is High-Bandwidth Flash Cost-Effective? A Cross-Layer Analysis of When and Where It Pays Off in LLM Serving", arXiv 2612.03685. https://arxiv.org/html/2612.03685 (relevant parts read)

**Not found or not verified:** no paper titled exactly "Helix" from ByteDance exists. The ByteDance work is MegaScale-Infer [S14],
and "Helix Parallelism" is NVIDIA's [S16]. Exact AiMX tokens/s values appear only in charts and were not extractable. The
HPU authors' affiliation was not verified.

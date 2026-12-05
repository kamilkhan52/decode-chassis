# Cluster A: decode-specialised and memory-centric inference accelerators

Access date for all sources: 2026-12-04. Provenance tags: [vendor spec], [paper], [press], [estimate].
Vendor performance figures are **claims** unless stated otherwise.

_Work in progress: sections are appended as research proceeds._

## A useful lens: memory "sweep time" (capacity ÷ bandwidth)

Decode reads every active weight once per step and every live user's KV cache once per step. So the time
it takes a device to read its *entire* memory once — capacity divided by bandwidth — is the floor on time
per output token (TPOT) if that memory is fully used for weights and KV that are touched every step. Memory
beyond `bandwidth × target TPOT` can only hold data *not* touched every step (inactive experts, idle
sessions' KV, other models). This lens is used throughout below; all sweep times are [estimate] =
capacity ÷ stated bandwidth.

| Device | Capacity | Bandwidth | Sweep time |
|---|---|---|---|
| NVIDIA B300 GPU (reference) | ~270–288 GB HBM3e | ~8 TB/s | ~34–36 ms |
| Positron Asimov (target) | up to 864 GB on-package LPDDR5X | 2.76 TB/s realizable | ~310 ms |
| Positron Asimov CXL tier | up to ~1.4 TB extra | ~256 GB/s | ~5.6 s |
| SambaNova SN40L DDR tier | 1.5 TiB DDR5 | >200 GB/s | ~8 s |
| d-Matrix Corsair LPDDR tier | 256 GB LPDDR5 | 400 GB/s | ~640 ms |
| One CPU socket, 12× DDR5-6400 RDIMM 128 GB | 1.5 TB | ~614 GB/s peak | ~2.5 s |

B300 figures: NVIDIA's HGX page lists 2.1 TB total GPU memory per 8-GPU HGX B300 (≈262–270 GB per GPU;
the GPU is marketed at 288 GB), 108 PFLOPS dense FP4 and 14.4 TB/s total NVLink [vendor spec][40]; ~8 TB/s
per GPU HBM3e bandwidth is the commonly quoted Blackwell Ultra figure, not on that page [press]; the DDR5 socket line is [estimate] from 12 channels × 6400 MT/s × 8 B. The point is that every
memory-centric product in this cluster that uses cheap DRAM for *capacity* pairs it with a much faster tier
(SRAM or HBM) for the per-step working set, or accepts a TPOT measured in hundreds of milliseconds for
data in the slow tier. Positron Asimov is the only one that bets decode itself on LPDDR.

## 1. Positron AI — Atlas (shipping) and Asimov / Titan (announced)

**What it is.** A US start-up selling transformer-inference servers. *Atlas* (shipping since 2025) is an
x86 4U-class server with eight "Archer" accelerator cards; trade press describes Archer as built on FPGAs
with HBM (EE Asia, BittWare, a board partner, sells it) [press][5][6]. *Asimov* is a custom ASIC
announced February 2026, positioned explicitly against NVIDIA Rubin, built on commodity LPDDR5X instead of
HBM; *Titan* is the multi-chip system built from it [vendor spec][2].

**Atlas specifications.** 8 × Archer, 32 GB HBM each, 256 GB total accelerator memory; host 2 × AMD EPYC
9374F with 384 GB DDR5 RDIMM (24 × 16 GB, expandable to 2 TB); 2,000 W system power; chassis 177 mm high
(= 4U, my conversion; the page does not say "4U"); no accelerator bandwidth or FLOPS published
[vendor spec][1].

**Atlas decode claims.** Llama 3.1 8B, BF16, no speculative decoding and no paged attention: 280
tokens/s/user at 2,000 W versus 182 tokens/s/user for an 8-GPU DGX H200 at 5,900 W, giving claimed 3.08×
performance per dollar and 4.54× performance per watt; batch size not stated [vendor spec, claim][1]. An
earlier version of the page claimed Llama 2 70B at batch 8: 151.9 vs 46.8 tokens/s/user against DGX-H100,
$175k vs $309k, 1,800 W vs 3,800 W (seen only in a search snippet of the same page, not re-verified)
[vendor spec, claim][1]. Tom's Hardware stresses these need third-party verification [press][4].
Deployment: more than 50 racks at Oracle Cloud Infrastructure, customers Parasail, Jump Trading, i3d.net
[press][7].

*Reading of the Atlas claim.* Per-user speed on an 8B model at small batch is the regime where an 8-GPU
H200 box is grossly under-used: 16 GB of BF16 weights split 8 ways is a ~2 GB working set per GPU; the
GPU's TPOT is dominated by kernel-launch and all-reduce latency, not bandwidth. Winning there does not
show that cheaper memory wins at the throughput-optimal operating point, which is what our baseline must
use. The comparison is also against Hopper, not Blackwell.

**Asimov specifications (targets, not silicon).** LPDDR5X, "288 GB to 2.3 TB" per chip, realizable
bandwidth 2.76 TB/s, ~400 W TDP, 512×128 systolic array at 2.0 GHz reconfigurable to 128×512 for attention
GEMV, formats TF32/BF16/FP16/FP8/NVFP4/INT4, Arm v9 cores on-chip, dual-"hemisphere" design each with its
own memory subsystem, 16 Tbps (≈2 TB/s) direct chip-to-chip links with no switches or NICs, ring/torus/mesh
topologies up to 16,384 chips, host interface PCIe Gen 6 ×32 with CXL [vendor spec][2]. The Register
(Feb 2026) reports 864 GB on-package plus CXL expansion to 2.3 TB, CXL link ≈256 GB/s, and a 512×512 array
(conflicting with the vendor page's 512×128) [press][3]. **Peak FLOPS are not published.** [estimate]: a
512×128 MAC array at 2 GHz is 65,536 MACs × 2 FLOP × 2 GHz ≈ 262 TFLOPS at its native precision (≈1.05
PFLOPS if 512×512); at 2.76 TB/s that is a ridge point of ~95 FLOP/byte (or ~380), i.e. compute sized
near the decode roofline knee for batched dense decode — essentially the design point our project
proposes.

**Asimov claims.** 5× tokens per dollar and 5× tokens per watt versus NVIDIA Rubin "in core workloads";
>90 % realized memory bandwidth on transformer workloads versus <30 % for GPUs [vendor spec, claim][2].
No model, batch or TPOT is given. Titan: 4 Asimov chips per system per The Register, "four to eight" per
Tech Times [press][3][7]. Tape-out targeted late 2026 on TSMC N3P, production H2 2027 [press][7]. Funding:
$230 M Series B (Feb 2026), $875 M Series C at $5 B post-money (Sep 2026) [press][7].

**Adversarial notes.** The Register computes that even granting the 30 % vs 90 % utilization claim,
Rubin's 22 TB/s memory delivers ~2.4× Asimov's effective bandwidth per chip [press][3]. The <30 %
GPU-utilization figure is not consistent with public measurements of well-tuned decode kernels on
Hopper/Blackwell, which typically reach 70–90 % of HBM peak on large GEMV/GEMM (to be checked in our own
calibration runs) [estimate]. The CXL tier is ~11× slower than the on-package tier, so it is capacity-only.
Mesh topologies without switches are hard to re-partition (Google added optical circuit switches; AWS moved
Trainium 3 to switched fabrics) [press][3].

**Implication for us.** Positron is the closest public analogue to the decode-chassis idea: a chip
with ~400 W, compute sized to the roofline knee, a single commodity DRAM type, and direct chip-to-chip
links. Two lessons: (1) even they used *LPDDR5X on-package* (~2.8 TB/s per chip), not RDIMMs — DDR5
RDIMMs give roughly 5× less bandwidth per chip for similar pin budgets; (2) they needed ~2 TB/s of
chip-to-chip bandwidth per chip, comparable to the memory bandwidth, to split models across chips. A
DIMM-based chassis needs an equivalent scale-up fabric or it cannot run tensor/expert parallelism at
matched TPOT. Positron's investors' willingness (US$1.1 B raised) supports the economic thesis but proves
nothing technically until Asimov silicon exists.

## 2. SambaNova SN40L (Reconfigurable Dataflow Unit)

**What it is.** A two-die dataflow accelerator (TSMC 5 nm, CoWoS) with a three-tier memory system,
described in a MICRO 2024 paper [paper][8]. SambaNova sells it as SambaNova Cloud and as on-premises racks.

**Specifications per socket** [paper][8]: 520 MiB on-chip SRAM (distributed PMUs, "hundreds of TB/s"
aggregate); 64 GiB co-packaged HBM at ~1.8–2 TB/s; up to 1.5 TiB DDR on pluggable DIMMs at >200 GB/s;
638 BF16 TFLOPS from 1,040 pattern compute units. A node is 8 sockets plus an x86 host; DDR→HBM copy
bandwidth exceeds 1 TB/s per node. Inter-socket link bandwidth, power, and rack units are not given in
the paper.

**Decode results** [paper, claim][8]: on 16 sockets (2 nodes), BF16, 8K context: Llama 3.1 8B 1,042
tokens/s/user; 70B 457 tokens/s/user; 405B 129 tokens/s/user; speculative decoding used for 70B and 405B;
batch sizes not stated; no GPU decode comparison for these numbers.

**Composition of Experts (Samba-CoE).** 150 Llama-2-7B experts (>1 T parameters total) behind a router.
One SN40L node can hold up to 850 such experts; matching that on DGX requires 19 nodes ("up to 19×
footprint reduction"); model-switch time 15× faster than DGX H100 and 31× faster than DGX A100 (32 GB/s
host link); end-to-end CoE speed-up 3.7× vs DGX H100 and 6.6× vs DGX A100 at batch 8, 20 output tokens; DGX
runs out of memory at 150 experts and latency spikes beyond ~50 experts as experts spill to host DRAM
[paper, claim][8].

**Implication for us.** This is the most rigorous public evidence that cheap, high-capacity DDR on the
accelerator helps inference — but *only as a capacity tier*. SambaNova explicitly copies each expert
DDR→HBM and runs decode from HBM; DDR bandwidth (>200 GB/s per socket, ~8 s sweep) is far too low to
stream weights at interactive TPOT. Their win is in many-model/many-expert serving where most parameters
are idle in any one step. That maps onto our design as: high-capacity DRAM is valuable for MoE experts with
low activation rates, multi-tenant model zoos, and idle-session KV caches; it does *not* by itself make
dense decode cheap. The comparison baselines (DGX A100/H100 with 32–64 GB/s host links) are weak relative
to Grace-Blackwell systems with 900 GB/s NVLink-C2C to 480 GB LPDDR5X per Grace, which now give GPUs a
similar capacity tier.

## 3. d-Matrix — Corsair (shipping) and Raptor (announced 3D-DRAM successor)

**What it is.** Corsair is a PCIe accelerator card using digital in-memory compute (multipliers inside SRAM
bit cells), launched November 2024 at SC24 and in production during 2025–2026 [vendor spec][9][press][12].

**Corsair specifications.** Per card: 2 packages × 4 chiplets (TSMC 6 nm); 2 GB SRAM at ~150 TB/s; 256 GB
LPDDR5 at 400 GB/s (128 GB and 200 GB/s per package); 9.6 PFLOPS MXINT4, 2.4 PFLOPS MXINT8, 600 TFLOPS
MXINT16; no BF16/FP16 support [press][10][11]. Power: Hot Chips slide shows 275 W at 800 MHz and 550 W at
1.2 GHz [press][11]; a 600 W TDP appears in secondary summaries of the Hot Chips 2025 slides (not verified on a
primary page). Chiplet-to-chiplet ~1 TB/s, 115 ns all-to-all
latency across a 16-chiplet two-card group joined by a passive top bridge; PCIe 5.0 ×16 host; 8 cards per
standard server [press][11].

**Corsair claims** [vendor spec, projection][9]: Llama 3 8B 60,000 tokens/s at 1 ms/token in one server;
Llama 3 70B 30,000 tokens/s at 2 ms/token in one rack (4K context, 8-bit, "projections … vs H100"). Two
operating modes: weights in SRAM (eight cards hold Llama 3 8B at MXINT8) or weights in LPDDR5 "at a
performance cost" (one card holds two Llama 3 70B at MXINT8) [press][10].

*Reading.* 30,000 tokens/s at 500 tokens/s/user is only ~60 concurrent streams per rack. A 70 GB model in 2
GB SRAM cards needs ≥35 cards (≥5 servers). This is an ultra-low-TPOT tier, not a throughput tier. The
LPDDR mode (640 ms sweep per card) gives TPOT of ~175 ms for a 70 GB model on one card [estimate] — a
capacity fallback, not the product.

**Raptor (target 2027).** TSMC N4P compute die face-to-face bonded at 36 µm pitch onto a custom DRAM die;
32 GB per card at >100 TB/s; 0.37 pJ/bit vertical interface (claimed measured on test silicon) vs ~2.4
pJ/bit into an HBM4 base die; 422 W per package of which 296 W is the vertical interface at full rate;
projected 988 tokens/s/user on Kimi K3 (2.8 T parameters) at 1 M context; DRAM supplier never named
[press][13]. NVL144-style MGX rack with 144 Raptor XPUs, Vera CPUs, NVLink Fusion; projected ~3,000
tokens/s/user for GLM 5.2 and ~1,000 for Kimi K3 per rack; rack availability Q4 2027 [press][14].
Counterpoint Research calls Raptor "a capacity product, not a bandwidth one" relative to Corsair SRAM
(16× the fast-tier capacity at ~2/3 the bandwidth) [press][15, search snippet only].

**Implication for us.** d-Matrix moved *away* from cheap commodity DRAM: its LPDDR tier was too slow to be
the decode tier, so its successor stacks custom DRAM directly under logic to get SRAM-like bandwidth
(sweep time ~0.3 ms). Its market is the ultra-fast TPOT tier (≥500 tokens/s/user), and it has now chosen
to *attach to* NVIDIA racks via NVLink Fusion rather than replace them. That undercuts the idea that a
standalone non-GPU decode box can win commercially, and shows the frontier of "decode specialisation" is
pushing to *more* bandwidth per byte, the opposite direction from DIMMs.

## 4. Groq LPU (GroqChip v1) and NVIDIA "Groq 3 LPX"

**What it is.** A deterministic VLIW "tensor streaming" processor with no external DRAM at all: weights,
KV cache and activations live in on-chip SRAM. NVIDIA paid about US$20 B for Groq's IP and engineering
staff (announced Dec 2025) and in March 2026 announced the Groq 3 LPU in "LPX" racks paired with Vera
Rubin NVL72 [press][17].

**GroqChip v1 specifications** [vendor spec][16]: GlobalFoundries 14 nm, ~725 mm² (die size from
SemiAnalysis [press][18]); 230 MB SRAM; up to 80 TB/s on-die bandwidth; 750 TOPS INT8, 188 TFLOPS FP16 at
900 MHz; 16 chip-to-chip "RealScale" links; TDP 215 W, max 300 W (search snippet of the product brief; the
brief URL now returns 404). GroqNode: 4U, 8 cards (1.76 GB SRAM total); GroqRack: 42U with 9 nodes (72
chips, 64 active) [vendor spec][16].

**Chips per model.** Llama 2 70B demo (INT8, 512 in / 1,024 out): 576 chips across 8–9 racks, "above 300
tokens/s/user", Groq claimed 1–3 J/token vs 10–30 J/token for GPUs [press][19]. SemiAnalysis (free part)
counts Mixtral 8×7B on 576 chips (8 racks × 9 servers × 8 chips) needing 144 host CPUs and 144 TB of host
RAM, versus 2 CPUs per 8-GPU server, and concludes that in throughput-optimised settings NVIDIA systems
give roughly an order of magnitude better performance per dollar on a bill-of-materials basis
[press][18]. 

**Groq 3 LPU / LPX (2026).** 500 MB SRAM per chip, 150 TB/s, 1.2 PFLOPS FP8 (no 4-bit block formats until
"LP35"), 96 × 112 Gb/s SerDes = 2.5 TB/s bidirectional per chip; 8 LPUs per liquid-cooled tray, 32 trays,
256 LPUs per rack (~128 GB SRAM per rack, my arithmetic); a trillion-parameter model needs 4–8 LPX racks
(1,024–2,048 LPUs) at 4- or 8-bit [press][17]. **Crucially, in NVIDIA's design the LPX is not a
standalone decode system:** GPUs do prefill and decode attention (which needs KV capacity), while
bandwidth-bound feed-forward layers are offloaded to LPUs over Ethernet, orchestrated by Dynamo; or the
LPUs run the draft model for speculative decoding. Target: 500–1,000+ tokens/s/user on trillion-parameter
models, a premium tier Jensen Huang suggested could be priced up to US$150 per million tokens [press][17].

**Implication for us.** Groq is the extreme opposite corner of the design space from the decode chassis
(maximum bandwidth per byte, minimum capacity). Its history is evidence *for* a capacity-heavy design in
one respect: SRAM-only machines need hundreds of chips, hosts and racks per model, and the KV cache does
not fit, which is why NVIDIA split attention (KV-heavy) back onto HBM GPUs. It is evidence *against* us in
another: the commercially valued decode niche that justified US$20 B was ultra-low TPOT, which a DIMM-based
system cannot reach. The attention/FFN split is a template worth noting: our chassis could be the
capacity side (KV cache, idle experts) of a split rather than the whole decode.

## 5. Cerebras WSE-3 / CS-3 (and MemoryX)

**What it is.** A wafer-scale processor (TSMC N5, 84 dies, ~4 T transistors) with 44 GB of distributed
SRAM at ~21 PB/s; marketed 125 PFLOPS FP16 (sparse; SemiAnalysis estimates ~15.6 PFLOPS dense); off-wafer
I/O 12 × 100 GbE (~150 GB/s), which SemiAnalysis calls its weakest part; the wafer draws ~25 kW; each rack
also holds a KV-storage server ("KVSS", dual AMD CPU, 6 TB DDR5) for KV offload; ~US$450 k per CS-3 + KVSS
rack (SemiAnalysis estimate, raised from US$350 k after 2026 memory price rises) [vendor spec][20][press][21].
MemoryX (1.5 TB to 1.2 PB of DRAM+flash per CS-3) streams weights layer by layer for *training*
[press][22]; for inference Cerebras keeps weights resident in SRAM and pipelines layers across wafers,
passing only activations [vendor spec][23][press][24]. Cerebras now acts mainly as a decode tier, with
prefill offloaded to other hardware (AWS Trainium, AMD GPUs) per The Register [press, search snippet
only][25].

**Decode claims.** Llama 3.1 8B on one CS-3 at 16-bit: >1,800 tokens/s/user (vs 242 on the best H100 cloud
instance); 70B on 4 CS-3s: 450 tokens/s/user at launch (Aug 2024), later 2,100; 405B: 969 tokens/s/user at
16-bit (Nov 2024); batch size not disclosed ("not mature") [press][24][vendor spec][26]. Kimi K3 (~3 T
parameters) at 4-bit weights / 8-bit KV needs **59 wafers**, one or two layers per wafer, KV kept in the
leftover SRAM; 1,000–2,000+ tokens/s/user claimed for multi-trillion-parameter models [vendor spec][23].
SemiAnalysis: "the throughput gap is well in favour of HBM-based GPUs"; SRAM is far more expensive per bit
than HBM, and Cerebras's advantage is low-latency decode, not total throughput [press][21].

**Implication for us.** 59 wafers × ~25 kW ≈ 1.5 MW of silicon for one copy of a 3 T-parameter model
[estimate] illustrates the capacity cost of bandwidth-first designs, which is our thesis's opening. But
note what Cerebras did *not* do: it built MemoryX (DRAM + flash) for weight streaming in training, where a
large batch amortises each weight read, and abandoned that path for inference decode, where it does not.
Weight streaming from slow capacity memory only works when per-weight reuse (batch × speculative tokens) is
high enough — exactly the regime where TPOT suffers. Their KVSS (6 TB DDR5 per rack) is, again, DRAM used
as a capacity tier for KV offload, not the decode tier.

## 6. Tenstorrent Wormhole / Blackhole and Galaxy

**What it is.** RISC-V-plus-Tensix accelerators with commodity GDDR6 and native Ethernet links between
chips, sold as cards and as the Galaxy server [vendor spec][27][28].

**Blackhole card (p150a/b)** [vendor spec][27]: 120 Tensix cores (cut from 140 by firmware in Feb 2026,
SRAM from 210 to 180 MB [press, via flopper.io search snippet][29]), 180 MB SRAM, 32 GB GDDR6 at 16 GT/s =
512 GB/s, 664 TFLOPS block-FP8, 300 W board power, 4 × QSFP-DD 800G ports, US$1,399. **Wormhole n300**: 24
GB GDDR6, 576 GB/s, 466 FP8 TFLOPS, 300 W (search snippet only) [press][29].

**Galaxy Blackhole server** [vendor spec][28]: 6U; 32 Blackhole chips; 1 TB GDDR6 at 16 TB/s; 6.2 GB SRAM;
23 PFLOPS block FP8; 10 × 400 GbE per chip (32 TB/s total fabric); up to 56 × 800 GbE scale-out ports;
power 8–10 kW average, 12 kW max (configurable to 14.5 kW). Price US$110 k at launch (The Register, Apr
2026) vs "starting at US$160 k" elsewhere [press][30].

**Decode claim** [vendor claim via press][30]: DeepSeek V3 on a four-Galaxy "supercluster" (24U, 128
chips): up to 300 tokens/s/user, target 350 after software updates; batch 8–64, unspecified for the
headline. The Register's earlier hands-on found limited model support, unoptimised models and poor
scaling [press][31].

**Implication for us.** Galaxy is the nearest *shipping* thing to "many modest chips with commodity DRAM
in a chassis". Per rack unit it offers ~170 GB and ~2.7 TB/s, versus HGX B300's ~2.1 TB and ~64 TB/s in
roughly 10U (~210 GB/U and ~6.4 TB/s/U) [estimate, from cited vendor specs; B300 chassis height from
partner servers, to be confirmed]. So GDDR6 at 32 GB/chip neither beats HBM on bandwidth density nor on
capacity density; its argument is price (~US$110 k vs several hundred thousand). The chip ratio is also
instructive: 664 TFLOPS against 512 GB/s is a ridge of ~1,300 FLOP/byte, far above the decode knee —
Tenstorrent sized compute for training/prefill, not for decode. Software maturity, not hardware, is the
most-cited weakness.

## 7. MatX (MatX One)

**What it is.** A start-up of ex-Google TPU engineers; MatX One uses a "splittable systolic array" (one
large array that can be divided for small/MoE matrices), weights mostly in on-chip SRAM and KV cache in
HBM [vendor spec][32][press][33]. US$500 M Series B (Feb 2026), tape-out "in under a year", first units
2027.

**Numbers.** None published: no SRAM/HBM capacity, bandwidth, FLOPS, power or interconnect figures
[vendor spec][32]. Claims are qualitative: "higher throughput on LLMs than any announced system" while
"matching the latency of SRAM-first designs". Press reports >2,000 tokens/s for a large 100-layer MoE
(unverified, secondary) [press][33].

**Implication for us.** Same split as NVIDIA LPX: hot weights in the fastest memory, KV cache in the
capacity tier. MatX chose HBM, not DDR, for the KV tier — because the KV cache is read in full every step
and so is itself bandwidth-bound. This is a direct warning: in long-context decode, KV is not "cold" data;
putting it on slow, cheap memory costs TPOT linearly.

## 8. Etched Sohu

**What it is.** A transformer-only ASIC (TSMC 4 nm), 144 GB HBM3E per chip (6 stacks), bandwidth not
published (The Register estimates ~4 TB/s), compute and power not published [press][34][35]. Announced June
2024 while still in FPGA emulation; no confirmed general availability as of this survey.

**Claims** [vendor claim][34][35]: one 8-Sohu server >500,000 tokens/s on Llama 3 70B FP8 (2,048 in / 128
out, 8-way model parallel, no sparsity), vs ~23,000 for 8×H100 and ~45,000 for 8×B200; "batch sizes in the
thousands without any performance degradation".

**Implication for us.** Etched is a compute-heavy, high-batch design — the opposite bet to ours. Its claim
only makes sense at batch sizes in the thousands, where decode becomes compute-bound and KV capacity is the
limit (The Register's critique) [press][35]. That critique is our opening: at large batch, the binding
constraint becomes KV-cache *capacity*, which DDR5 provides cheaply. But the 128-output-token benchmark
hides KV growth, and no shipping evidence exists.

## 9. Other relevant products (brief)

**Qualcomm Cloud AI 100 Ultra (shipping).** PCIe card of four AI 100 SoCs behind a PCIe switch; 128 GB
LPDDR4x at 548 GB/s, 576 MB SRAM, 870 INT8 TOPS / 288 FP16 TFLOPS (dense vs sparse not labelled), 150 W;
claim: a 100 B-parameter model on one 150 W card, 175 B on two [vendor spec][36]. [estimate]: a 100 GB
INT8 model read at 548 GB/s is ≥180 ms per token, i.e. ≤5.5 tokens/s/user before any KV traffic —
a vivid example of capacity without bandwidth.

**Qualcomm AI200 / AI250 (2026 / 2027).** AI200: up to 768 GB LPDDR per card; rack ~160 kW, direct liquid
cooling, PCIe scale-up and Ethernet scale-out; no bandwidth, compute, card power or cards-per-rack disclosed;
first customer HUMAIN, 200 MW from 2026. AI250: "near-memory computing" with ">10× higher effective memory
bandwidth" (baseline unstated) [vendor spec][37][press][38]. Qualcomm's own roadmap moves from plain LPDDR
(AI200) to a near-memory-compute redesign (AI250) to recover bandwidth — the same retreat d-Matrix made.

**Intel Crescent Island (sampling H2 2026).** Inference-only Xe3P GPU with 160 GB LPDDR5X (ODM designs up
to 480 GB), air-cooled, "power and cost optimised" [vendor spec][39]; bandwidth not official — a leak cites
LPDDR5X-9600 and ~1.5 TB/s, and the board has pads for 20 LPDDR5X packages [press, unconfirmed][39].

**NVIDIA Rubin CPX (announced Sep 2025).** 128 GB GDDR7, 30 PFLOPS NVFP4; designed for the *prefill*
(context) phase while HBM Rubin GPUs do decode; Vera Rubin NVL144 CPX rack = 144 CPX + 144 Rubin + 36 Vera,
~100 TB "fast memory"; SemiAnalysis: GDDR7 cuts cost per GB by >50 % vs HBM [vendor spec][41][press][42].
The Register (March 2026) reported CPX deprioritised, with NVIDIA saying the concept may return [press][17].

**Huawei Ascend 950PR / 950DT.** Same compute die (1 PFLOPS FP8, 2 PFLOPS FP4, 2 TB/s interconnect);
**950PR** for prefill and recommendation with 128 GB in-house low-cost "HiBL 1.0" HBM at 1.6 TB/s
(shipping Atlas 350 card reportedly 112 GB, ~1.4 TB/s, 600 W); **950DT** for decode and training with 144 GB
"HiZQ 2.0" at 4.0 TB/s, Q4 2026 [vendor spec][43][press][44].

**FuriosaAI RNGD.** 48 GB HBM3 at 1.5 TB/s, 256 MB SRAM, 512 TFLOPS FP8, 180 W TDP (earlier 150 W);
server of 8 cards = 384 GB, 3 kW. Vendor slide: Llama 3 70B, 7 RNGD servers 48,727 tokens/s vs 1 DGX H100
13,853 tokens/s (per-user speed and batch not given) [vendor spec][45].

*Not covered in depth:* Rebellions (REBEL, HBM3E), AWS Inferentia 2 / Trainium, Intel Gaudi 3. All use HBM
as the decode memory; none found to use DDR/LPDDR for decode weights.

**Pattern across the extras.** Two of the three largest chip vendors that built a "cheap-memory" variant
(NVIDIA Rubin CPX with GDDR7, Huawei 950PR with HiBL) assigned the cheap memory to **prefill**, which is
compute-bound, and kept the expensive high-bandwidth memory for **decode**. This is the mirror image of our
hypothesis and the strongest piece of industrial evidence against it. The LPDDR cards that target decode
(Qualcomm AI 100 Ultra/AI200, Intel Crescent Island, Positron Asimov) sell on tokens per dollar and capacity
per card, not on per-user speed.


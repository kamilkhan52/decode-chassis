# Cluster A: decode-specialised and memory-centric inference accelerators

Access date for all sources: 2026-12-04. Provenance tags: [vendor spec], [paper], [press], [estimate].
Vendor performance figures are **claims** unless stated otherwise.

## What this cluster tells us

- **Commodity DRAM is everywhere in these products, but almost always as a capacity tier, not the decode
  tier.** SambaNova SN40L (1.5 TiB DDR per socket at >200 GB/s), d-Matrix Corsair (256 GB LPDDR5 per card
  at 400 GB/s) and Cerebras (MemoryX for training, a 6 TB DDR5 KV server per rack) all stage data into
  SRAM or HBM before decoding from it. Only Positron Asimov (LPDDR5X, 2.76 TB/s, ~400 W, 2027, not yet
  taped out) bets decode itself on cheap DRAM, and it uses on-package LPDDR5X, not RDIMMs.
- **The sweep time (capacity ÷ bandwidth) separates the designs.** HBM GPUs about 35 ms, Positron Asimov
  about 310 ms, SN40L DDR tier about 8 s, one 12-channel DDR5 socket about 2.5 s, SRAM machines a few
  microseconds. At a 20–50 ms time per output token, DDR capacity beyond about 50 ms × bandwidth can only
  hold data that a step does not read (idle experts, idle sessions' KV, other models).
- **Large vendors put cheap memory on prefill and kept HBM for decode.** NVIDIA Rubin CPX (GDDR7, now
  reportedly deprioritised) and Huawei Ascend 950PR (low-cost HiBL HBM) do this, while Huawei 950DT (4 TB/s
  HiZQ) is the decode part. Qualcomm (LPDDR AI200 → near-memory AI250) and d-Matrix (LPDDR → custom
  3D-stacked DRAM, Raptor) are moving away from plain commodity DRAM. This is the strongest evidence
  against the hypothesis.
- **The valuable decode niche is ultra-low time per token** (500–3,000 tokens/s/user: Groq, which NVIDIA
  bought for about US$20 B, Cerebras, d-Matrix Raptor, MatX). DRAM cannot reach it. A DIMM chassis
  competes only in the bulk tier, where a well-batched HGX B300 is strongest.
- **The evidence for us is about capacity cost.** Cerebras needs 59 wafers (about 1.5 MW) for one
  3-trillion-parameter model; Groq needed 576 chips and 144 hosts for a 70B model; SambaNova's DDR tier cut
  the footprint of serving many experts by up to 19×; NVIDIA's own LPX design sends KV-heavy attention back
  to HBM GPUs. High-capacity DRAM wins where the working set is large but sparsely touched.
- **Every multi-chip decode design needed chip-to-chip bandwidth comparable to its memory bandwidth:** about
  2 TB/s per chip for Asimov, 2.5 TB/s for Groq 3, about 0.5 TB/s for Tenstorrent. A chassis of many modest
  chips must pay for a comparable scale-up fabric, or use pipeline parallelism and accept more in-flight
  batches.
- **Bandwidth per rack unit is the binding number** (estimate). DIMMs give about 1.2–2.2 TB/s per U against
  about 6–8 TB/s per U for HGX B300, a 4–6× deficit, but 10–25× more capacity per U. The chassis can win
  only in capacity-bound regimes: many users with long contexts, sparse MoE, or many models. Later
  experiments must map those regimes precisely.
- **Most headline claims are unverified vendor numbers**, often against Hopper or at small batch (Positron
  Atlas, Etched), or projections for chips that do not yet exist (Asimov, Raptor, MatX One, Sohu). Software
  maturity (Tenstorrent, Groq 3, d-Matrix) is the most common practical failure.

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
staff and in March 2026 announced the Groq 3 LPU in "LPX" racks paired with Vera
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

## Comparison table

"n/p" = not published; "n/f" = not found. Per-chip values; where only card values exist, "card" is noted.
TFLOPS are dense at the lowest supported precision unless marked. All vendor performance figures are
claims; "proj." = projection on unreleased silicon. Sweep = capacity ÷ bandwidth [estimate].

| Product (status) | Decode memory type | GB / chip | GB/s / chip | Dense TFLOPS / chip (precision) | W / chip | Chips / system | Sweep | Claimed decode result |
|---|---|---|---|---|---|---|---|---|
| NVIDIA B300 (reference) | HBM3e | ~270–288 | ~8,000 | ~13,500 FP4 (108 PF / 8) | n/f here | 8 / HGX | ~35 ms | baseline |
| Positron Atlas / Archer (shipping) | HBM (FPGA-based) | 32 | n/p | n/p | ≤250 (2 kW system ÷ 8, incl. host) | 8 / 4U server | n/a | Llama 3.1 8B BF16: 280 tok/s/user vs 182 on DGX H200 |
| Positron Asimov (target 2027) | LPDDR5X (+CXL) | 288–2,304 (864 on-package per press) | 2,760 realizable; CXL ~256 | n/p (~262 est. from 512×128 array) | ~400 | 4 (–8) / Titan | ~310 ms (on-package) | 5× tokens/$ and tokens/W vs Rubin, no model/batch |
| SambaNova SN40L (shipping) | SRAM + HBM (DDR = capacity tier) | 0.52 / 64 / 1,536 | SRAM 100s TB/s / HBM ~1,800–2,000 / DDR >200 | 638 BF16 | n/f | 8 / node | HBM ~33 ms; DDR ~8 s | 16 sockets: Llama 3.1 70B 457, 405B 129 tok/s/user (spec. decoding) |
| d-Matrix Corsair (shipping) | SRAM (LPDDR5 = capacity tier) | card: 2 SRAM + 256 LPDDR5 | card: ~150,000 SRAM; 400 LPDDR | card: 9,600 MXINT4; 2,400 MXINT8 | card: 275–550 | 8 cards / server | SRAM ~13 µs; LPDDR ~640 ms | Llama 3 70B: 30,000 tok/s per rack at 2 ms/token (proj.) |
| d-Matrix Raptor (target Q4 2027) | custom 3D-stacked DRAM | card: 32 | card: >100,000 | n/p | 422 / package | 144 / rack | ~0.3 ms | Kimi K3: ~988–1,000 tok/s/user per rack (proj.) |
| Groq LPU v1 (shipping) | SRAM only | 0.23 | 80,000 | 750 INT8 TOPS; 188 FP16 | 215 TDP (300 max) | 8 / 4U node; 576 for 70B | ~3 µs | Llama 2 70B INT8: >300 tok/s/user on 576 chips |
| NVIDIA Groq 3 LPU (2026) | SRAM only | 0.5 | 150,000 | 1,200 FP8 | n/p | 256 / LPX rack | ~3 µs | target 500–1,000 tok/s/user, 1 T model on 4–8 racks with GPUs |
| Cerebras WSE-3 (shipping) | SRAM only (DRAM KVSS for KV offload) | 44 (wafer) | ~21,000,000 | ~15,600 FP16 dense (SemiAnalysis est.; 125,000 sparse marketed) | ~25,000 | 1 / CS-3; 4 for 70B; 59 for 3 T | ~2 µs | 70B 2,100; 405B 969 tok/s/user (16-bit) |
| Tenstorrent Blackhole (Galaxy, shipping) | GDDR6 | 32 | 512 | 664 block-FP8 | 300 (card) | 32 / 6U Galaxy | ~63 ms | DeepSeek V3: 300 tok/s/user on 4 Galaxies |
| MatX One (target 2027) | SRAM weights + HBM KV | n/p | n/p | n/p | n/p | n/p | n/a | >2,000 tok/s/user large MoE (secondary report) |
| Etched Sohu (not shipping) | HBM3E | 144 | ~4,000 (press est.) | n/p | n/p | 8 / server | ~36 ms | Llama 3 70B FP8: >500,000 tok/s per server |
| Qualcomm AI 100 Ultra (shipping) | LPDDR4x | card: 128 | card: 548 | card: 870 INT8 TOPS (dense/sparse unlabelled) | card: 150 | n/f | ~234 ms | 100 B model on one card (capacity claim only) |
| Qualcomm AI200 (2026) | LPDDR | card: 768 | n/p | n/p | n/p | n/p (rack 160 kW) | n/a | none |
| Intel Crescent Island (sampling H2 2026) | LPDDR5X | 160 (480 ODM) | ~1,500 (leak) | n/p | n/p | n/p | ~107 ms | none |
| FuriosaAI RNGD (shipping) | HBM3 | 48 | 1,500 | 512 FP8 | 180 | 8 / 3 kW server | ~32 ms | Llama 3 70B: 7 servers 48,727 tok/s vs 1 DGX H100 13,853 |
| NVIDIA Rubin CPX (announced; reportedly deprioritised) | GDDR7 | 128 | n/f | 30,000 NVFP4 | n/f | 144 + 144 Rubin / rack | n/a | prefill role, not decode |
| Huawei Ascend 950PR / 950DT | HiBL 1.0 / HiZQ 2.0 HBM | 128 / 144 | 1,600 / 4,000 | 1,000 FP8 | 600–900 (950PR card) | n/f | 80 ms / 36 ms | PR = prefill, DT = decode (vendor roles) |

## Implications and threats for the decode chassis

1. **Nobody shipping streams decode weights from DDR or LPDDR at competitive per-user speed.** SambaNova
   (DDR), d-Matrix Corsair (LPDDR5), Cerebras (MemoryX, KVSS), and Groq/NVIDIA LPX (host DRAM) all use
   commodity DRAM strictly as a *capacity* tier feeding a fast tier. The only design that bets decode on
   LPDDR is Positron Asimov, and it uses on-package LPDDR5X at ~2.8 TB/s per chip, not RDIMMs, and has not
   taped out. Our design must therefore either (a) show that a DDR5 RDIMM tier can itself be the decode tier
   at the target TPOT, which requires enough channels that the sweep time over the *touched* bytes fits
   inside TPOT, or (b) be reframed as a capacity tier attached to GPUs.

2. **Bandwidth per rack unit is the binding constraint, not cost per GB.** [estimate] A 1U board holds
   roughly 24–32 DIMM slots at one DIMM per channel; at DDR5-6400 (51.2 GB/s per channel) that is ~1.2–1.6
   TB/s per U, or ~1.7–2.2 TB/s with 8,800 MT/s MRDIMMs. HGX B300 offers ~64 TB/s in roughly 8–10U, i.e.
   ~6–8 TB/s per U. A DIMM chassis is therefore ~4–6× short on bandwidth per U while being ~10–25× ahead on
   capacity per U (3–6 TB/U vs ~0.2–0.26 TB/U). It can only win where the workload is capacity-bound:
   large aggregate KV (many concurrent users × long contexts) at modest per-user speed, sparse MoE with a
   small active fraction, or many-model serving (SambaNova's CoE result). Our experiments should define
   these regimes precisely, because the products above show no win outside them.

3. **The industry put cheap memory on prefill, not decode.** NVIDIA Rubin CPX (GDDR7) and Huawei 950PR
   (low-cost HiBL HBM) both pair a cheaper memory with the *compute-bound* phase and keep HBM for decode
   (Huawei 950DT: 4 TB/s). Qualcomm (AI200 → AI250 near-memory compute) and d-Matrix (LPDDR → 3D DRAM)
   moved away from plain commodity DRAM in their successors. This is the strongest evidence against our
   hypothesis and must be answered head-on in the deck.

4. **Per-user speed is where the money is, and DRAM cannot reach the premium tier.** The most valued
   decode-specialised products (Groq → NVIDIA US$20 B; Cerebras; d-Matrix Raptor; MatX) target 500–3,000
   tokens/s/user. The DIMM chassis competes only in the "bulk" tier (tens of tokens/s/user), where the HGX
   baseline at large batch is also strongest. We must compare at matched TPOT of roughly 20–50 ms and show the
   cost per token there, and state openly that we cede the low-TPOT tier.

5. **Interconnect is the hidden cost.** Every multi-chip decode product needed chip-to-chip bandwidth of the
   same order as its memory bandwidth: Positron Asimov ~2 TB/s per chip, Groq 3 LPU 2.5 TB/s, Tenstorrent
   Blackhole 10 × 400 GbE (~0.5 TB/s), d-Matrix ~1 TB/s die-to-die, Cerebras pipelines because its off-wafer
   I/O is only ~150 GB/s. A chassis of many modest chips must budget for a scale-up fabric that supports
   tensor and expert parallelism at sub-millisecond per-layer latency; pipeline parallelism (Cerebras's
   choice) avoids bandwidth but multiplies the number of in-flight batches needed to keep stages busy.

6. **Supporting evidence exists, but it is about capacity, not bandwidth.** SambaNova's 19× footprint
   reduction for many-expert serving, Cerebras needing 59 wafers (~1.5 MW) for one 3 T-parameter model,
   Groq needing 576 chips and 144 hosts for a 70B model, and Positron's investors' bet all show that capacity
   is expensive on bandwidth-first machines. The decode chassis is credible as the high-capacity tier for
   KV caches and idle experts, possibly in an attention/FFN or hot/cold split like NVIDIA LPX + Vera Rubin.

7. **Compute sizing at the knee is validated as a design choice.** Positron Asimov's ~95–380 FLOP/byte
   (estimate) and Qualcomm AI 100 Ultra's modest compute per GB/s show vendors do size compute to the decode
   roofline, while Tenstorrent (~1,300 FLOP/byte) and Etched (compute-heavy, batch in the thousands) show the
   opposite bet. Etched's critique by The Register — large batch is limited by KV capacity — is the argument
   for our capacity-heavy design, provided that per-user speed at those batches stays acceptable.

8. **Software is the most common failure point.** Tenstorrent's hands-on review, d-Matrix's lack of BF16,
   Groq 3's lack of CUDA and NVFP4 at launch, and SambaNova's dataflow compiler all show that a new
   accelerator spends years reaching parity with vLLM/SGLang/TensorRT-LLM on GPUs. Our cost model should
   include a software-maturity discount or use only kernels we can demonstrate.

9. **Claims to treat with suspicion.** Positron's "<30 % GPU bandwidth utilisation" (we should measure
   attained HBM bandwidth on decode in our GPU calibration runs), Atlas vs Hopper on an 8B model, Etched's
   500,000 tokens/s with 128 output tokens, d-Matrix projections, and every number for chips that have not
   taped out (Asimov, Raptor, MatX One, Sohu).

## Sources

All accessed 2026-12-04. "Snippet" means only a search-result summary was seen, not the full page.

1. Positron AI, Atlas product page (specs, Llama 3.1 8B benchmark table). https://positron.ai/atlas
2. Positron AI, Asimov product page (memory, bandwidth, TDP, array, interconnect, claims vs Rubin). https://positron.ai/asimov
3. The Register, "Positron: we don't need no fancy HBM to compete with Nvidia's Rubin", 2026-02-04. https://www.theregister.com/2026/02/04/positron_hbm_no_need/
4. Tom's Hardware, "Positron AI says its Atlas accelerator beats Nvidia H200 on inference in just 33% of the power" (snippet). https://www.tomshardware.com/tech-industry/artificial-intelligence/positron-ai-says-its-atlas-accelerator-beats-nvidia-h200-on-inference-in-just-33-percent-of-the-power-delivers-280-tokens-per-second-per-user-with-llama-3-1-8b-in-2000w-envelope
5. EE Times Asia, "Startup takes on Nvidia with FPGA-based AI" (title/snippet only). https://www.eetasia.com/startup-takes-on-nvidia-with-fpga-based-ai/
6. BittWare, Positron Atlas page (snippet). https://www.bittware.com/products/positron-atlas/
7. Tech Times, "Positron AI raises $875M to prove commodity memory can beat HBM inference", 2026-09-12. https://techtimes.com/articles/327400/20260912/positron-ai-raises-875m-prove-commodity-memory-can-beat-hbm-inference.htm
8. Prabhakar et al., "SambaNova SN40L: Scaling the AI Memory Wall with Dataflow and Composition of Experts", arXiv:2405.07518v2 (MICRO 2024). https://arxiv.org/html/2405.07518v2
9. d-Matrix, "d-Matrix launches Corsair for AI inference without GPUs, HBM" and homepage projections (snippet). https://www.d-matrix.ai/announcements/d-matrix-launches-corsair-for-ai-inference-without-gpus-hbm/
10. Chips and Cheese, "d-Matrix Corsair: 256GB of LPDDR for …". https://chipsandcheese.com/p/d-matrix-corsair-256gb-of-lpddr-for
11. ServeTheHome, "d-Matrix presents Corsair, an in-memory computing architecture for inference at Hot Chips 2025". https://www.servethehome.com/d-matrix-presents-corsair-an-in-memory-computing-architecture-for-inference-at-hot-chips-2025/ (slides: https://hc2025.hotchips.org/assets/program/conference/day2/24_dMatrix_Bhoja_final.pdf, not read)
12. Converge Digest, "d-Matrix ramps Corsair AI inference platform into full production" (title only). https://convergedigest.com/d-matrix-ramps-corsair-ai-inference-platform-into-full-production/
13. Tom's Hardware, "d-Matrix stacks its AI accelerator directly on custom DRAM for 100 TB/s per card", 2026-08-26. https://www.tomshardware.com/tech-industry/semiconductors/d-matrix-stacks-its-ai-accelerator-directly-on-custom-dram-for-100-tbs-per-card
14. The Next Platform, "Startup d-Matrix will pair its Raptor memory-based XPU to Nvidia rackscale iron", 2026-09-10. https://www.nextplatform.com/compute/2026/09/10/startup-d-matrix-will-pair-its-raptor-memory-based-xpu-to-nvidia-rackscale-iron/5295601
15. Counterpoint Research, "The trillion bottleneck: d-Matrix, HBM, DRAM" (snippet only). https://counterpointresearch.com/cn/insights/the-trillion-bottleneck-dmatrix-hbm-dram-ai-blog
16. Groq, GroqChip Processor Product Brief v1.7 (now 404; figures via search snippet and ALCF docs), GroqNode and GroqRack briefs (snippets). https://groq.com/wp-content/uploads/2024/08/GroqChip™-Processor-Product-Brief-v1.7.pdf ; https://docs.alcf.anl.gov/ai-testbed/groq/system-overview/ ; https://groq.com/wp-content/uploads/2024/02/GroqRack™-Compute-Cluster-Product-Brief-v1.0-1.pdf
17. The Register, NVIDIA LPX / Groq 3 deep dive, 2026-03-19. https://www.theregister.com/2026/03/19/nvidia_lpx_deep_dive/
18. SemiAnalysis, "Groq Inference Tokenomics: Speed, But At What Cost?" (free portion only). https://newsletter.semianalysis.com/p/groq-inference-tokenomics-speed-but
19. The Next Platform, "Groq says it can deploy 1 million AI inference chips in two years", 2023-11-27. https://www.nextplatform.com/2023/11/27/groq-says-it-can-deploy-1-million-ai-inference-chips-in-two-years/
20. Cerebras, press release on the third-generation Wafer Scale Engine (snippet). https://www.cerebras.ai/press-release/cerebras-announces-third-generation-wafer-scale-engine
21. SemiAnalysis, "Cerebras: Faster Tokens Please" (free portion only). https://newsletter.semianalysis.com/p/cerebras-faster-tokens-please
22. The Next Platform, "Cerebras goes hyperscale with third-gen waferscale supercomputers", 2024-03-14 (MemoryX capacities via snippet). https://www.nextplatform.com/ai/2024/03/14/cerebras-goes-hyperscale-with-third-gen-waferscale-supercomputers/1642584
23. Cerebras blog, "How we deploy trillion-parameter frontier models on Cerebras". https://www.cerebras.ai/blog/how-we-deploy-trillion-parameter-frontier-models-on-cerebras
24. The Register, Cerebras AI inference launch, 2024-08-27. https://www.theregister.com/2024/08/27/cerebras_ai_inference/
25. The Register, Cerebras as a decode tier with prefill offloaded (snippet only). https://www.theregister.com/a/5289286
26. Cerebras, "Cerebras Inference: Llama 3.1 405B" press release (snippet). https://www.cerebras.ai/press-release/cerebras-inference-llama-405b
27. Tenstorrent, Blackhole product page. https://tenstorrent.com/hardware/blackhole
28. Tenstorrent, Galaxy product page. https://tenstorrent.com/hardware/galaxy
29. flopper.io, Tenstorrent Galaxy Blackhole spec sheet (snippet). https://flopper.io/system/tenstorrent-galaxy-blackhole/spec-sheet
30. The Register, "Tenstorrent Galaxy Blackhole AI servers GA", 2026-04-28. https://theregister.com/2026/04/28/tenstorrent_galaxy_blackhole_ai_servers_ga
31. The Register, "Tenstorrent QuietBox tested", 2025-11-27 (cited via [30]). https://www.theregister.com/2025/11/27/tenstorrent_quietbox_review/
32. MatX, "MatX One and our Series B", 2026-02-24. https://matx.com/research/series_b
33. SiliconANGLE, "Chip startup MatX raises $500M …", 2026-02-24 (snippet). https://siliconangle.com/2026/02/24/chip-startup-matx-raises-500m-speed-large-language-models/
34. TechPowerUp, "AI startup Etched unveils transformer ASIC claiming 20x speed-up over NVIDIA H100", 2024-06-25 (snippet). https://www.techpowerup.com/323887/
35. The Register, Etched Sohu, 2024-06-26. https://www.theregister.com/2024/06/26/etched_asic_ai/
36. Qualcomm, Cloud AI 100 Ultra product page and launch blog (snippets). https://www.qualcomm.com/data-center/cloud-ai-100-ultra ; https://www.qualcomm.com/news/onq/2023/11/introducing-qualcomm-cloud-ai-100-ultra
37. Qualcomm, "Qualcomm unveils AI200 and AI250" press release, 2025-10 (snippet). https://www.qualcomm.com/news/releases/2025/10/qualcomm-unveils-ai200-and-ai250-redefining-rack-scale-data-cent
38. ServeTheHome, "Qualcomm announces new integrated AI racks with 768GB cards and a 200MW AI deal". https://www.servethehome.com/qualcomm-announces-new-integrated-ai-racks-with-768gb-cards-and-a-200mw-ai-deal/
39. Intel Newsroom, "Intel to expand AI accelerator portfolio with new GPU" (Crescent Island); TechSpot and Tom's Hardware on capacity and board (snippets). https://newsroom.intel.com/artificial-intelligence/intel-to-expand-ai-accelerator-portfolio-with-new-gpu ; https://www.techspot.com/news/112608-intel-crescent-island-gpu-supports-up-480gb-lpddr5x.html
40. NVIDIA, HGX platform page (HGX B300 / B200 specs). https://www.nvidia.com/en-us/data-center/hgx/
41. NVIDIA, "NVIDIA unveils Rubin CPX" press release, 2025-09 (snippet). https://nvidianews.nvidia.com/news/nvidia-unveils-rubin-cpx-a-new-class-of-gpu-designed-for-massive-context-inference
42. SemiAnalysis, "Another giant leap: the Rubin CPX specialized accelerator rack" (snippet only). https://newsletter.semianalysis.com/p/another-giant-leap-the-rubin-cpx-specialized-accelerator-rack
43. Huawei, Eric Xu keynote at Huawei Connect 2025 (snippet). https://www.huawei.com/en/news/2025/9/hc-xu-keynote-speech
44. Tom's Hardware, "Huawei unveils Ascend roadmap backed by in-house HBM" (snippet); TrendForce on Atlas 350, 2026-03-23 (snippet). https://tomshardware.com/tech-industry/semiconductors/huawei-unveils-ascend-roadmap-backed-by-in-house-hbm ; https://www.trendforce.com/news/2026/03/23/news-huawei-debuts-atlas-350-on-ascend-950pr-with-in-house-hbm-touting-2-8x-h20-performance/
45. FuriosaAI, RNGD product and spec pages (snippets). https://furiosa.ai/rngd ; https://furiosa.ai/renegade-spec

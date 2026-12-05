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
1.2 GHz; 600 W TDP is quoted in press [press][11][12]. Chiplet-to-chiplet ~1 TB/s, 115 ns all-to-all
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


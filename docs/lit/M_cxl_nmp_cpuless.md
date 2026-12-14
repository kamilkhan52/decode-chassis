# Literature cluster M: CPU-less boxes of CXL memory devices with near-memory processing

Compiled 2026-12-13 (23:12 PST) by a Claude Opus 5.5 literature worker and four research subagents. Public sources only.
**Access date for every source: 2026-12-13.** Tags: `[vendor spec]`, `[paper]`, `[press/analyst]`, `[estimate]` (the reasoning
is given beside each one). "Abstract only", "slides only" and "press only" are stated wherever the full source was not read.
This note builds on `docs/lit/B_pim_attention_offload.md` (sections 4, 6 and 12 there cover Samsung CXL-PNM, CENT, Beluga and
the 1M-token PNM paper). Those works are not re-described here except for the new detail found.

The question behind the note: what would a box of CXL Type-3 memory expanders look like if each expander had a near-memory
processing (NMP) engine beside its CXL controller and the box had no host CPU? Three variants are in scope:
(a) *switched*: devices talk to each other through a CXL 3.x switch;
(b) *switchless*: devices with extra ports wired directly into a torus or full mesh;
(c) *hybrid*: the NMP box serves as the KV-cache and attention tier beside a GPU server, over CXL or the network.

## Findings in brief

1. **The HPCA 2024 Samsung CXL-PNM paper is still closed.** Semantic Scholar, OpenAlex, arXiv, author pages and repositories
   were all tried; none has a copy. The best open description is the Samsung co-authored follow-up (arXiv 2511.00321, Table 2):
   - FP16 near-memory accelerator: 32 vector tiles with 4,096 multipliers and 4,064 adders in adder trees, **peak 8 TFLOPS**, at 1.0 GHz in 7 nm.
   - 2.25 MB on-chip buffer and a **1,024-bit DRAM interface**.
   - **About 150 W per device: about 90 W controller plus accelerator, about 40 W LPDDR5X.** The 90 W figure is itself an estimate cited
     to an NVIDIA keynote, not a measurement.
   - CXL 3.0 x8 per device, host on x16, behind a switch, in an Intel 4th-generation Xeon server.
   - Evaluation is by a cycle-level simulator [paper, S1].
   - That works out to **7.5 FLOP per byte/s** [estimate: 8.19 TFLOPS ÷ 1.09 TB/s].
2. **The 1.1 TB/s figure is simply 64 LPDDR5X x16 channels at 8,533 MT/s:** 64 × 17.07 GB/s = 1.09 TB/s on 1,024 data pins, i.e.
   eight x128 packages of 64 GB [estimate, consistent with S1 Table 2 and the 512 Gb package on the Hot Chips slide, S2]. At
   9,600 MT/s the same 64 channels give 1.23 TB/s, the figure used by KARAT [paper, S3].
3. **Compute beside the memory is now argued to need far more than CXL-PNM's 7.5 FLOP/B.** KARAT (POSTECH, arXiv 2608.03555, full
   text, simulation) models a 512 GB, 1.2 TB/s LPDDR5X device with 18 GPU-SM-like cores:
   - **250 TFLOPS FP8**, about 208 FLOP/B;
   - 286 mm², of which 58 % is LPDDR5X PHY and controllers;
   - 175 W TDP, on a PCIe/CXL x4 link;
   - 2.1–6.1x throughput per TDP against H200-only at a 100 ms P99 time-between-tokens SLO [paper, S3].
4. **Shipping near-memory CXL silicon is CPU-core class, at about 8–16 FLOP/B and 200–270 GB/s per device:**
   - **Marvell Structera A 2504:** 16 Neoverse V2 cores, 4 × DDR5-6400 (about 200 GB/s), up to 4 TB, CXL 2.0 x16, 5 nm. Sampling since
     Q4 2024; power not public [vendor spec, S4]. SK hynix's CMM-Ax (formerly CMS 2.0) is built on it [press/analyst, S5].
   - **XCENA MX1:** Samsung 4 nm, 3,072 RISC-V cores, about 3 TFLOPS, 4 × DDR5-8400 = 268.8 GB/s, up to 2 TB, PCIe 6 x8
     [press only, S6].
5. **The only hybrid LLM-decode number on real near-memory CXL hardware is a vendor claim** (Samsung and XCENA, Hot Chips 2026):
   - Setup: Llama-3.1-70B INT8 at 100K context, on 2 servers × 5 MX1 plus an RTX Pro 6000.
   - Result: **17.7 vs 5.50 tokens/s** and **4.31 vs 1.12 tokens/kJ**, against a GPU-only path [press, S6].
   - SK hynix's CMM-Ax claims up to 5.5x one GPU for long-context KV work [press, S5]. No absolute decode latency is published.
6. **Plain CXL expanders attain only 18–52 GB/s per device**, at 210–400 ns idle and 400–600 ns loaded:
   - **Micron CZ120:** 128/256 GB, E3.S 2T, PCIe 5 x8, up to 36 GB/s, 27/31 W [vendor spec, S7].
   - **Micron CZ122 measured:** 8 devices gave 205 GB/s, about 26 GB/s each [paper, S8].
   - **Samsung CMM-D:** 28–35 GB/s measured, at 390–520 ns [vendor-measured, S9].
   - Second-generation CXL 3.2 modules double this: SK hynix 256 GB at 80 GB/s [vendor spec, S10]; Samsung CMM-D MD310 at 72 GB/s [vendor spec, S11].
7. **CXL 2.0 has no device-to-device path.** CXL 3.0 added peer-to-peer over CXL.io: Unordered I/O (UIO) to back-invalidate-coherent
   device memory (HDM-DB) through a switch. **CXL 3.1 added direct peer-to-peer CXL.mem, but only from an accelerator (Type-1/2) to a
   Type-3 device, both on edge downstream ports of a port-based-routing (PBR) switch** [vendor spec, S12, S13, S14].
   - A Type-3 device is always the subordinate on CXL.mem.
   - **An NMP device that must read a peer's memory should therefore present itself as a Type-2 accelerator, not a Type-3 expander.**
8. **No host CPU is needed for fabric management.**
   - The CXL Fabric Manager may be firmware on a BMC, inside a switch or on a dedicated device, reached over MCTP [paper by spec
     authors, S14].
   - Shipping kits already use small Arm boards: XConn's evaluation kit uses an MX8 board as "management host and fabric manager"
     [paper, S15].
   - **Something must still act as the root complex** that enumerates each hierarchy and programs device address decoders. G-FAM
     devices (GFDs) are the exception: the Fabric Manager configures them. The root could be a BMC-class SoC, a self-hosted DPU, or
     an embedded root port in one NMP controller [estimate from S14, S16].
9. **No standard defines a direct device-to-device CXL link.** Every CXL link runs from a downstream port to an upstream port.
   - The spec-conformant switchless mesh or torus puts a small PBR switch inside each node. Links between switches are symmetric,
     and PBR allows mesh, ring and torus shapes of up to 4,096 nodes [vendor spec, S13, S14].
   - That means custom controller silicon, but standard links. No product does this today.
10. **CXL 3.x PBR switches are at the sample stage only.**
    - **Panmnesia:** CXL 3.2 PCIe 6 switch with PBR, samples Nov 2025, mass production planned for 2H 2026, controller round trip
      "double-digit ns" [vendor spec, S17].
    - **XConn Apollo 2 (CXL 3.1):** samples Aug 2025 [press, S18].
    - **Marvell Structera S 30260** (260 lanes, CXL 3.x, under 460 ns round trip): samples Q3 2026 [vendor spec, S19].
    - The shipping CXL 2.0 XConn XC50256 (256 lanes, 32 × x16) had a **$5,800 B1 sample price** [paper, S20] and a vendor-quoted
      ~750 ns minimum latency [vendor via paper, S20]. That is about $181 per x16 port [estimate].
11. **Headless memory and storage boxes are established, and none has compute inside:**
    - **Liqid EX-5410C:** OpenBMC, 10 CXL add-in cards (up to 20 TB) in 4U behind one XC50256, four 1.5/3 kW PSUs [vendor spec, S21].
    - **Samsung CMM-B:** up to 22 E3.S CMM-D in 4U, XConn switch, 60–123 GB/s per box measured [vendor spec, S9].
    - **Supermicro BlueField-3 JBOF:** self-hosted DPUs replace the x86 host [vendor spec, S22].
    - **Enfabrica EMFASYS:** an Ethernet SuperNIC/switch chip is the CXL.mem master for up to 18 TB, at about 6 µs RDMA access
      [vendor spec, S23]. NVIDIA licensed the technology in Sep 2025, and its product status since is unknown [press, S24].
12. **DRAM dominates the device price.**
    - DDR5 RDIMM in Dec 2026 is about **$39/GB street** (range $27–47) [press/analyst and retail, S25, S26].
    - LPDDR5X is about **$10–27/GB** [press/analyst plus estimate, S27, S28].
    - Contract DRAM prices rose roughly 5–6x from 3Q25 to 4Q26 [estimate from TrendForce quarterly figures, S28].
    - A 512 GB LPDDR5X NMP device costs about $5.3k / $10.9k / $15.8k (low/mid/high), of which DRAM is over 85 % [estimate, section 6].
13. **Energy per bit supports putting compute beside the memory, as long as the link carries only activations.**
    - LPDDR5X device energy is about 5 pJ/bit [paper, S29]. Samsung's 40 W for 1.09 TB/s implies about 4.6 pJ/bit [estimate from S1].
    - Disaggregated LPDDR5X behind SerDes and a switch is 24 pJ/bit [paper, S29].
    - A PCIe 6 x16 retimer draws 11 W, about 5.4 pJ/bit per hop [estimate from S30].
14. **Capacity outruns bandwidth in these devices.**
    - A 512 GB, 1.1 TB/s device needs 0.47 s to read itself once.
    - An HGX B300 GPU (288 GB at about 8 TB/s) needs about 36 ms [estimate; B300 figures from our GPU-baseline note, to be re-checked there].
    - At a 30 ms TPOT, a CXL-PNM-class device can touch only about 33 GB (6 %) of its capacity per step. The rest can only hold
      parked sessions or prefix caches.
    - Matching one HGX B300's about 64 TB/s needs about 58 such devices, about 8.7 kW of device power at 150 W each [estimate].
15. **Industry co-authors are hedging on PNM-only designs.**
    - ANOR (KAIST + SK hynix, arXiv 2611.30417) says CXL-PNM devices "provide far less memory bandwidth than GPU HBM" and keeps GPUs
      in the loop [paper, S31].
    - Every published LLM design on CXL NMP either avoids device-to-device traffic (KARAT, 2511.00321) or simulates it (CENT, M2NDP,
      Sangam). **No published measurement of CXL device-to-device traffic for NMP exists** [paper, S1, S3, S32, S33].

## 1. CXL memory devices and controllers with or near compute

### 1.1 Samsung CXL-PNM: what the open sources add beyond note B

| Item | Parameter | Value | Tag | Source |
|---|---|---|---|---|
| CXL-PNM (HPCA 2024) | Access | Abstract only; full text closed on every route tried (IEEE, Semantic Scholar "CLOSED", OpenAlex not OA, no arXiv, no author copy) | — | S34 |
| | Headline (abstract) | 8-device appliance vs 8-GPU appliance: 23 % lower latency, 31 % higher throughput, 2.8x energy efficiency, 30 % lower hardware cost | [paper, abstract] | S34 |
| | Headline (Hot Chips 2023 slides; disagrees with abstract) | 8 vs 8 on OPT-66B (64 in / 1,024 out): 1.53x tokens/s, 4.4x tokens/J; 1 vs 1 on OPT-13B: 2.89x tokens/J, −10.8 % tokens/s. Baseline is "A-GPU server, 8 A-GPU, FasterTransformer" | [vendor spec] | S2 |
| | Compute | 32 vector tiles, each a 128-wide multiplier array plus 64-long adder tree; 4,096 multipliers / 4,064 adders; **peak 8 TFLOPS FP16**; 8,160 comparators (for top-k page selection in the follow-up) | [paper] (2511.00321, Table 2) | S1 |
| | Process / clock | 7 nm, 1.0 GHz, 1.0 V | [paper] | S1 |
| | On-chip memory | 2.25 MB buffer + 1 MB DMA buffers; I/O width DRAM 1,024 bits, SRAM 16,384 bits | [paper] | S1 |
| | Power split | ~90 W controller (CXL IP + accelerator), ~40 W LPDDR5X, ~150 W total. The 90 W cites a 2020 NVIDIA GTC keynote and the 40 W a third-party slide deck, so both are **estimates, not measurements** | [paper, secondary estimates] | S1 |
| | Memory | 512 GB, 1.1 TB/s; 512 Gb (64 GB) LPDDR5X package on the concept slide | [vendor spec] | S2 |
| | Channels needed | 64 × x16 at 8,533 MT/s = 1,092 GB/s; 1,024 DQ = 8 packages × x128 | [estimate, arithmetic] | — |
| | CXL link | CXL 3.0 on PCIe 6 PHY, x8 per device; host x16 to switch | [paper] | S1 |
| | Device-to-device | None used: "we do not consider CXL's peer-to-peer and collective communication primitives"; CXL setups "rely on host-mediated transfers" | [paper] | S1 |
| | Host | "integrate it into a server based on an Intel 4th-generation Xeon CPU". The HC2023 diagram shows CPU → CXL.mem → CXL controller → PNM device. The HPCA appliance host model and slot count are not public | [paper]; [vendor spec] | S1, S2 |
| | Measured or simulated | 2511.00321 evaluates with a cycle-level simulator from synthesised 7 nm models; HC2023 calls the module a "concept". No public evidence of CXL-PNM silicon measurements | [paper]; [vendor spec] | S1, S2 |
| | Software | User-level Python library and C++ library/runtime; kernel DAX driver plus CXL-PNM device driver. Data over CXL.mem, PNM registers over CXL.io; "native" path (auto-offload from PyTorch/Caffe) and "direct" path (explicit calls) | [vendor spec] | S2 |
| | TCO inputs | DRAM $/GB, controller cost and GPU price used in HPCA: **not public**. 2511.00321 hourly model: CXL-PNM $0.266/h vs A100 $0.761/h hardware; amortisation basis not stated | [paper] | S1 |
| AiDE (IEEE CAL 2025) | Claim | FFN on GPU, attention on CXL-PNM: up to 3.87x throughput, 2.72x lower p90 TPOT vs GPU-only "at comparable cost" | [paper, abstract via index page only] | S35 |

### 1.2 Commercial controllers and modules

| Item | Parameter | Value | Tag | Source |
|---|---|---|---|---|
| Marvell Structera A 2504 | Compute | 16 Arm Neoverse V2 at 3.2 GHz (SK hynix material: 3.0 GHz), 64 MB LLC, Cortex-M7 management cores, DMA | [vendor spec] | S4 |
| | Memory | 4 × DDR5-6400, 2 DIMMs per channel, up to 4 TB; "up to 200 GB/s" | [vendor spec] | S4 |
| | Link / node | CXL 2.0 on PCIe 5 x16 (single host); 5 nm; 35 × 35 mm package | [vendor spec] | S4 |
| | Other | 4 inline LZ4 engines (full speed only to 4 × DDR5-3200), inline AES-XTS | [vendor spec] | S4 |
| | FLOP/s | Not public. ~1.6 TFLOPS FP32 / ~3.3 BF16, i.e. ~8–16 FLOP/B [estimate: 16 cores × 3.2 GHz × 4 × 128-bit SIMD pipes] | [estimate] | — |
| | Power | Not public. Marvell's footnote (system 1 W per GB/s → 0.83 W per GB/s when one device adds 200 GB/s to a 400 W, 400 GB/s base) implies ~100 W added per device, probably including DIMMs | [estimate from vendor footnote] | S4 |
| | Status | Sampling announced for Q4 2024; no shipping announcement found | [vendor spec] | S4 |
| SK hynix CMM-Ax (was CMS 2.0) | Basis | Built on Structera A; 200 GB/s near-memory compute; tested at 512 GB. FMS 2026: up to 5.5x one GPU and 3.6x two GPUs on long-context KV work with SK hynix's NELSSA back end | [press/analyst] | S5 |
| SK hynix CMS 1.0 (2022) | Spec | 512 GB (4 × 128 GB DDR), PCIe 4 x4 CXL; SoC for KNN, filtering, load balancing; FLOP/s and bandwidth not public | [press] | S36 |
| SK hynix CMM-DDR5 | Gen 1 | 96 GB validated (2025-04), 36 GB/s, CXL 2.0 | [vendor spec] | S37 |
| | Gen 2 | 256 GB, CXL 3.2, 80 GB/s, ~30 % better energy efficiency (OCP 2026) | [vendor spec] | S10 |
| SK hynix AiMX | Status | Still an FPGA card (16–32 GB; see note B). 2025–2026 demos: 2 × H100 + 4 × AiMX in a Supermicro server on vLLM, attention offload. No ASIC version, power or tokens/s published | [vendor spec] | S38 |
| XCENA MX1 | Compute | Samsung 4 nm; 3,072 RISC-V "memory units" (24 × 4 × 32); ~3 TFLOPS dot product; 128 MB LLC | [press only] | S6 |
| | Memory / link | 4 × DDR5-8400 = 268.8 GB/s; up to 2 TB; SSD tier paged in at 64 KB; host link PCIe 6 x8 (64 GB/s). One report says CXL 3.2, dual x8 | [press] | S6, S39 |
| | FLOP per byte/s | ~11 | [estimate: 3 TF ÷ 268.8 GB/s] | — |
| | Decode result | Llama-3.1-70B INT8, 100K context, 2 servers × 5 MX1 + RTX Pro 6000: 17.7 vs 5.50 tok/s; 4.31 vs 1.12 tok/kJ (article claims 3.35x; its own numbers give 3.2x) | [press, vendor claim] | S6 |
| | Power | Not public ("about a quarter of host power") | [press] | S6 |
| Samsung CMM-D MD220 | Spec | 128/256 GB, E3.S 2T, CXL 2.0, PCIe 5 x8, DDR5 up to 6.4 Gb/s; up to 36 GB/s | [vendor spec] | S11, S40 |
| | Measured | 35 GB/s at 1:1 read/write, 28 GB/s read-only; 390 ns min, 520 ns avg behind the XConn switch | [vendor-measured] | S9 |
| Samsung CMM-D MD310 | Spec | 256 GB, E3.S 2T, CXL 3.2, PCIe 6, DDR5 7.2 Gb/s, up to 72 GB/s; lanes not listed; shipping vs early-2027 samples conflicts between reports | [vendor spec] / [press] | S11 |
| Samsung CMM-H | Spec | DRAM cache in front of NAND, add-in card; capacities not public; SNIA 2025 still calls it a research device | [vendor spec] | S41 |
| Samsung "CMM-DC" | — | No such compute product found | — | — |
| Micron CZ120 | Spec | 128 / 256 GB, E3.S 2T, CXL 2.0 Type 3, PCIe 5 x8, up to 36 GB/s (MLC 2:1 R/W); **27 W (128 GB) / 31 W (256 GB)** typical | [vendor spec] | S7 |
| Micron CZ122 | Spec | 128 / 256 GB, E3.S, CXL 2.0, PCIe 5 x8 | [vendor spec, catalogue] | S42 |
| | Measured | 8 × 128 GB on Xeon 6 6900P: 205 GB/s read-only (~25.6 GB/s per device), 214 GB/s at 3:1 | [paper] | S8 |
| Astera Leo (CXL 2.0) | Spec | CM50852 (x8), CM51652 (x16); 2 × DDR5-5600; up to 2 TB; power and latency not public | [vendor spec] | S43 |
| Astera Leo 2 | Spec | CM61654: CXL 3.2, PCIe 6, x16 or 2 × x8; 4 × DDR5-6400 (2 DPC); up to 4 TB; power not public | [vendor spec] | S43, S44 |
| Montage MXC | Spec | Gen 1: CXL 2.0, PCIe 5 x8, 2 channels DDR4-3200 / DDR5-5600 (sources conflict: 5600 vs 6400). M88MX6852: CXL 3.1 sampling Sept 2025, PCIe 6 x8 (splittable 2 × x4), 2 × DDR5-8000; announced as a CXL 3.2 part in 2026-07 | [vendor spec] | S45 |
| Microchip SMC 2000 | Spec | PM8702: x16 CXL 1.1/2.0, 2 DDR controllers (DDR5-4800 / DDR4-3200); PM8701: x8, 1 controller | [vendor spec] | S46 |
| Panmnesia CXL 3.1 controller IP | Spec | "Two-digit ns" round trip (vendor-measured); PCIe 7 / CXL 4.0 IP announced 2026 | [press] | S17 |

### 1.3 Published NMP and PIM prototypes on or near CXL

| Work | Compute beside memory | Memory | FLOP per byte/s | Evaluation | Headline (baseline) | Tag / source |
|---|---|---|---|---|---|---|
| KARAT (POSTECH, arXiv 2608.03555, Aug 2026; full text) | 18 GPU-SM-like cores at 1.83 GHz, 15 MB L2, 250 TFLOPS FP8 / 125 BF16, 286 mm² (58 % PHY+MC), 175 W TDP | LPDDR5X-9600, 64 ch, 512 GB, 1.2 TB/s; PCIe/CXL x4 | ~208 (FP8), ~104 (BF16) | Event-driven simulator; H200 profiled; device proxied by an H200 MIG slice | 2.09–6.13x throughput per TDP vs H200-only at 100 ms P99 TBT (GLM-5.2, MiniMax-M3, DeepSeek-V3.2; 8 nodes × 32 devices vs 64 H200); KV stays on one "home" device; no device-to-device traffic | [paper] S3 |
| ANOR (KAIST + SK hynix, arXiv 2611.30417, Nov 2026; full text) | General-purpose cores modelled on Structera A (M2NDP timing); 2.01 mm², 186 mW streaming buffer added | 4 × DDR5-6400, 200 GB/s, 512 GB; ~16 GB/s share of a Gen5 x16 through a switch | ~8–16 [estimate] | LLMServingSim + profiled H100 NVL | 2.3x decode throughput vs HiSparse; uses PNM↔GPU PCIe P2P DMA (assumed platform support) | [paper] S31 |
| M2NDP (POSTECH + SK hynix, MICRO 2024, arXiv 2404.19381; full text) | 32 NDP units at 2 GHz, RISC-V + 256-bit vectors, 26.4 mm² (7 nm scaled); ~3.5–4.1 TFLOPS FP32 [estimate] | 32-ch LPDDR5, 256 GB, 409.6 GB/s; CXL 3.0 x8 | ~8.5–10 | Cycle-level simulator | OPT-30B on 8 devices: 7.69x vs passive CXL memory; **specifies CXL 3.0 switch P2P (with back-invalidate)** for NDP kernels to read and update peer memory | [paper] S32 |
| Sangam (UVA + UCSD, arXiv 2511.12286; full text) | 7 nm logic chiplet beside DRAM bank chiplets: 8 × 8 FP16 systolic array + 16-lane SIMD per bank, 400 MHz | 32 GB per module, 12.8 TB/s *internal*; CXL Type 3, PCIe 6 x8, up to 16 modules per 144-lane switch | ~8 (internal) | DRAMsim3/Ramulator2 simulation | 2.82–4.22x end-to-end vs one H100 vLLM; inter-module P2P PCIe transactions through the switch (modelled at 32 GB/s); $62 per module manufacturing cost (model) | [paper] S33 |
| CENT (ASPLOS 2025) | See note B §6 | GDDR6-PIM, 32 devices, CXL 3.0 switch, x4 | — | Simulation | 2.3x throughput vs 4 × A100 | [paper] note B |
| TRACE / "CXL-NDP" (arXiv 2509.03377; abstract only) | Lossless bit-plane compression in the CXL controller, 7 nm, +7.2 % area, +4.7 % power | 256 GB/s per device | — | Model | GPT-OSS-120B at 128K: 16.3 → 69.0 tok/s when KV spills to CXL | [paper, abstract] S47 |
| Cambricon-LLM (MICRO 2024; abstract + secondary) | NPU chiplet + NAND chiplet computing in flash | NAND | not extracted | Simulation | 70B at 3.44 tok/s, 7B at 36.3 tok/s (edge, batch ≈ 1) | [paper, abstract] S48 |
| PIM-AI (UPMEM, arXiv 2411.17309; abstract only) | Compute in DDR5/LPDDR5 dies | — | not extracted | Simulation | Up to 6.94x lower 3-year TCO per QPS vs GPU (cloud) | [paper, abstract] S49 |
| UPMEM hardware (arXiv 2510.15927; abstract) | DPUs in DDR4 dies | DDR4-2400, 8 GB | — | Measured kernels | GEMV > 3x (INT8) / 10x (INT4) vs dual-socket CPU; no end-to-end tokens/s found | [paper, abstract] S50 |
| CXL-ANNS (USENIX ATC 2023; abstract only) | Near-data search over a CXL pool | — | — | Not verified | 111x QPS for graph ANN search (not LLM) | [paper, abstract] S51 |
| AttAcc / NeuPIMs / IANUS | HBM/GDDR6 PIM for attention; see note B | — | ~1 (bank PIM) | Simulation | See note B | note B |
| Beacon (MICRO 2022), HeteroCXL, SmartCXL | **Not read** / no paper found under these names | — | — | — | — | — |

**What this means for the CPU-less box.** Three device archetypes are on the table. The first is *CPU-core NMP on DDR5* (Structera A,
MX1): about 200–270 GB/s and 8–16 FLOP/B, available as silicon now. The second is a *GEMV engine on LPDDR5X* (CXL-PNM): 1.1 TB/s
at 7.5 FLOP/B, a concept with no product. The third is a *GPU-class core on LPDDR5X* (KARAT): 1.2 TB/s at about 200 FLOP/B, simulation only.
For decode, the arithmetic intensity on weights is about 2B FLOP per weight byte at FP8 for batch B. A 7.5 FLOP/B device therefore
saturates its compute at a batch of about 4 (FP8) to 7 (FP16). KARAT's 200 FLOP/B supports about 100. The project's "compute at the
roofline knee" target lies between the two, depending on the batch per device the latency budget allows.

## 2. CXL switches and fabrics

| Item | Parameter | Value | Tag | Source |
|---|---|---|---|---|
| XConn XC50256 "Apollo" (now Marvell Structera S 20256) | Lanes / ports | 256 lanes, 32 × x16 ports, CXL 2.0 / PCIe 5 | [vendor spec] | S20, S52 |
| | Switching capacity | 2 TB/s | [paper, quoting vendor] | S20 |
| | Latency | "~750 ns minimal 64-byte I/O latency" (vendor figure relayed by Beluga). NSDI'26 measured 220.5 ns load latency from a host through an XConn Apollo B2 kit (method not checked; conflicts with other figures) | [vendor spec via paper]; [paper] | S20, S15 |
| | Price | **$5,800 "B1 sample price, final price subject to change"** → ~$181 per x16 port, ~$23 per lane | [paper]; [estimate] | S20 |
| | Power | Not public | — | — |
| | Corporate | Marvell acquired XConn (~$540 M, close expected early 2026) | [press/analyst] | S19, S53 |
| XConn Apollo B2 / Titan kit | Config | 128 lanes, 14 ports, 12 CXL DIMMs on EDSFF backplane; **an MX8 Arm board is "management host and fabric manager"**; contention raised latency up to 13.4x and cut bandwidth up to 82.6 % | [paper] | S15 |
| XConn Apollo 2 (CXL 3.1 / PCIe 6.2) | Status | Announced 2025-03; samples Aug 2025; FMS 2025 demo on XC60064 (64-port Gen6); XC60256 roadmap entry "MP 2Q26" (ambiguous slide) | [press]; [vendor slide] | S18, S54 |
| Marvell Structera S 30260 | Spec | 260 lanes, CXL 3.x / PCIe 6, 16 or 32 hosts, up to 48 TB shared, 4 TB/s aggregate, round trip under 460 ns; samples Q3 2026. Sister S 60260 is a pin-compatible PCIe 6 part; PBR, ports, power not public | [vendor spec] | S19, S55 |
| Panmnesia Fabric (Fusion) Switch | Spec | PCIe 6.x / CXL 3.2, PBR and hierarchy-based routing on one chip; "direct peer-to-peer communication on PBR fabrics"; CXL.io/.cache/.mem; cascadable to "thousands of devices" | [vendor spec] | S17, S56 |
| | Latency / status | Controller "double-digit ns"; samples Nov 2025; mass production planned 2H 2026; ISCA'26 industry paper reports stable performance to 64 nodes; lanes, ports, power not public | [vendor spec]; [press] | S17 |
| Astera Scorpio P / X | Spec | PCIe 6 switches, 32–320 lanes; X-series 20 Tb/s "platform-specific protocol". **No CXL support stated** | [vendor spec] | S57 |
| Broadcom PEX90000 "Atlas 3" | Spec | PCIe 6, up to 144 lanes, 256 GB/s bidirectional per x16, embedded Arm, 4 NTB ports. Product brief does not mention CXL; a 2023 OCP roadmap slide did. Treat CXL as unconfirmed | [vendor spec] | S58 |
| Microchip Switchtec Gen 6 | Spec | 3 nm, up to 160 lanes; no CXL found | [vendor spec] | S59 |
| Enfabrica ACF-S "Millennium" | Spec | 3.2 Tb/s Ethernet + 160-lane PCIe switch with memory translation and embedded MCU; 144 CXL lanes to 9 x16 CXL.mem controllers; 400 GB/s aggregate per ACF-S; ~6 µs RDMA read | [vendor spec, slides] | S23 |
| Switch latency, projection | Value | Switch adds 62–70 ns to a round trip (2 ports × 21–25 ns + 10 ns arbitration + 10 ns wire); CXL.mem pin-to-pin target 80 ns | [paper, by spec authors] | S14 |
| Switch latency, measured elsewhere | Value | Direct-attached CXL memory 140–410 ns load-to-use; through a switch ~600 ns (borrowed figure); 400–550 ns loaded near peak | [paper] | S60, S61, S62 |
| Beluga pool (2 × XC50256) | Measured | Per x16 adapter: CPU read 46.2 GB/s, write 33 GB/s; GPU→pool 33 GB/s, pool→GPU 26 GB/s (through root complex) | [paper] | S20 |
| CXL 3.x / 4.0 port rates | Raw | x16 at 64 GT/s: 128 GB/s each way; CXL 4.0 at 128 GT/s, three bundled x16 ports 768 GB/s each way | [vendor spec] | S12, S63 |

**What this means.** Variant (a), devices peer to peer through a CXL 3.x PBR switch, depends on switches that are sampling, not
shipping. No public power or price exists for any CXL 3.x switch. The only hard price is the CXL 2.0 XC50256 sample price, and
CXL 2.0 has no peer-to-peer path. Real switched latency is a few hundred ns rather than the 62–70 ns projection, and it degrades sharply
under contention (13.4x in NSDI'26).

## 3. CPU-less and headless precedents

| Box | What manages it | Devices per box / per U | Fixed cost, power | Tag | Source |
|---|---|---|---|---|---|
| Liqid EX-5410C CXL chassis | OpenBMC (1 GbE out-of-band) + Liqid Matrix software; no CPU inside; hosts attach over 5 × CDFP Gen5 x16 (640 GB/s) | 10 double-wide FHFL CXL 2.0 x16 cards (8 DIMMs, ≤ 2 TB each) in 4U → **2.5 devices per U**; 1 XC50256 inside; 120 ns fabric latency (vendor) | 4 × 1,500/3,000 W N+1 Titanium PSUs, 4 × 80 mm fans; price not public | [vendor spec] | S21 |
| Same at PNNL | — | 10 Primemas cards × 4 TB = 40 TB per chassis | — | [press] | S64 |
| Samsung CMM-B | Cognos management console; XConn switch inside; no CPU | Up to 22 E3.S CMM-D (256 GB) = 5.6 TB in 4U (5.5 per U); up to 3 hosts; 60 GB/s read at 596 ns (3 upstream ports), 92–123 GB/s with 7 virtual NUMA nodes. Press says 8 × 2 TB; conflicts with white paper | Power and price not public | [vendor spec] | S9 |
| Inventec 96-DIMM box (OCP 2024) | AST2600 BMC on board; no CPU reported | 24 Astera Leo controllers × 4 DDR5-4800 DIMMs; 24 CDFP Gen5 x16 ports; height not stated | Not public | [press] | S65 |
| Enfabrica EMFASYS | ACF-S SuperNIC terminates RDMA and is the CXL.mem master; vendor test box also had a CXL 1.1 COM-HPC "infra host / management CPU" | "Thames" node: 4 × 800G OSFP, 4.5 TB CXL DDR5; up to 18 TB per system | "< $15/GB fully loaded" (slides) or "< $20/GB" (press); 664 Gb/s GET on 400G (vendor) | [vendor spec]; [press] | S23, S66 |
| SK hynix Niagara 1.0 / 2.0 | FPGA multi-headed device, hosts attach directly (no switch); 2.0 adds sharing and CXL 3.x DCD | 2U, up to 8 hosts, 4 × DDR4 = 1 TB (1.0); research platform | Not public | [press / conference] | S67, S68 |
| H3 Platform Falcon C5022 | CXL switch + fabric manager (Redfish/REST/GUI); hosts over PCIe 5 x16 | E3.S CXL modules; count, U height, power not found | Not public | [conference slides] | S69 |
| Kioxia EBOF prototype | **No CPU, DRAM or HBA**: Marvell 2.4 Tb/s Ethernet switch + an NVMe-oF bridge per SSD | 24 SSDs in 2U (12 per U), 600 Gb/s | Not public | [press] | S70 |
| Ingrasys ES2000 (production EBOF) | Ethernet switch + **Intel Atom management CPU with 8 GB DDR4** | 24 SSDs in 2U | Not public | [press] | S71 |
| Supermicro Gen5 JBOF with BlueField-3 | **Self-hosted BlueField-3 DPUs replace the x86 CPU, memory and NIC** (2 per canister, up to 4) | 32 E3.S or 24 U.2 in 2U (16 or 12 per U) | Vendor: control plane ~50 % less power than a storage server, system 10–15 % less; price not public | [vendor spec] | S22 |
| BlueField-3 B3220SH (self-hosted) | The card is the PCIe root complex: 16 Arm cores, 32 GB DDR, integrated BMC, 2 × 200 GbE, Gen5 x16 + x16 extension. CXL support: **not public** | — | Power see section 4 | [vendor spec] | S72 |
| CMM-MP (arXiv 2610.22716) | Pool discovery, composition and back-end network datapath offloaded to a purpose-built CXL + Ethernet device | Hundreds of TB; 23 GB/s; 2.7 µs application latency | Not given | [paper, abstract-level read] | S73 |
| CXL over Ethernet (FPGA, arXiv 2302.08055) | Host CPU + FPGA bridge, 100 Gb/s | Remote access 1.97 µs average, 415 ns on cache hit | — | [paper] | S74 |
| Microsoft Pond | Host-based external memory controller shared by 8–16 sockets, no switch | — | 7 % DRAM cost saving | [paper] | S75 |
| GigaIO FabreX / SuperNODE | PCIe fabric, host-based; no CXL memory box; sold to d-Matrix (Apr 2026) | — | — | [press] | S76 |

**What this means.** Every precedent runs its control plane on a small processor: BMC, Atom, Arm board, DPU or MCU. None runs a host
CPU in the data path. All but one export raw memory to outside hosts. Enfabrica is the exception: a NIC-switch chip acts as the
CXL.mem master, the closest existing pattern to "requests arrive over the network". The only shipping precedent where a small device
is the PCIe root complex for a box of endpoints is BlueField-3 in self-hosted mode, and it is used for flash. Box density for
high-power CXL cards is low: 2.5 double-wide cards per U (Liqid). E3.S density (11–16 per U) is reachable only for devices of about
25–31 W, which rules out 150 W NMP devices in E3.S.

## 4. Prices and power for the cost model

| Item | Parameter | Value (date) | Tag | Source |
|---|---|---|---|---|
| DRAM contract trend (TrendForce, QoQ) | Change | 4Q25 server +43–48 %; 1Q26 conventional +93–98 % (actual); 2Q26 +58–63 %; 2Q26 LPDDR5X +78–83 %; 3Q26 server +13–18 %; 4Q26 +10–15 %; 1Q27 forecast +3–8 % | [press/analyst] | S28, S77, S78, S79 |
| Same | Cumulative 3Q25→4Q26 | ~5.9x (midpoints, mixing server and conventional indices; order of magnitude only) | [estimate] | — |
| DDR5 16 Gb chip spot | Price | $54.00 average ($37.50–67.00) → $27/GB (2026-12-14 GMT+8) | [press/analyst] | S25 |
| DDR5 RDIMM 32 GB module spot | Price | $1,365 → $42.7/GB (2026-12-07) | [press/analyst] | S25 |
| DDR5 RDIMM retail | Price | 64 GB $2,537 ($39.6/GB); 96 GB $3,700; 128 GB $4,990 ($39.0/GB); 256 GB $10,000 ($39.1/GB) (2026-12-11) | [retail via price tracker] | S26 |
| DDR5-6400 RDIMM list | Price | 64 GB $3,000 ($46.9/GB); 128 GB $5,900 ($46.1/GB); 256 GB $39.2/GB (2026-11-30) | [retail] | S80 |
| LPDDR5 / LPDDR5X | Price | ~$10/GB contract after a 3x rise since 1Q25 (SemiAnalysis via press, 2026-05-04); long-term-agreement band $7.8–21/GB (unverified social-media figure via press) | [press/analyst] | S27 |
| Reference, pre-surge | Price | Marvell assumed $280 per 128 GB DDR5 DIMM (~$2.2/GB) in June 2024 | [vendor spec] | S4 |
| CXL module, used-market asking | Price | Micron CZ120 128 GB $2,807 ($21.9/GB); 256 GB $4,492 ($17.5/GB) (eBay; snippet only, page not opened) | [retail, unverified] | S81 |
| SMART CXA-4F1W / CXA-8F2W add-in cards | Price | Quote only; 8-DIMM card (2 controllers, up to 4 TB) draws > 75 W with DIMMs | [vendor spec] | S82, S83 |
| CXL controller ASIC | Price | Yole: "exceeding US$60" (2023); CENT model: $11.9 each at 3 M units (28 → 7 nm, 19 mm², incl. NRE); vendor selling prices not public | [press/analyst]; [paper] | S84, note B |
| CXL controller | Power | CENT: 1.06 W custom logic in 28 nm excluding PHY; no vendor controller power public | [paper] | note B |
| CXL switch | Price | XC50256 $5,800 sample (32 × x16) [paper, S20]; CENT assumed $490 for a 96-lane, 48-port switch (no derivation) | [paper] | S20, note B |
| Retimer | Power / price | Astera Aries 6 PCIe 6 x16: 11 W typical (STH measured 10–11 W); Gen5 x16 ~13 W; price not public | [vendor spec]; [press] | S30 |
| Cables | Price | MCIO 8i–8i Gen5 0.5 m ~$45; CDFP x16 Gen5 from $150 (seen 2026-12-13) | [retail] | S85, S86 |
| BMC | Price / power | AST2600 broker listings $38–399 (unreliable); AST2700 (12 nm, 4 × A35, PCIe Gen4) price and power not public | [retail broker]; [vendor spec] | S87, S88 |
| BlueField-3 B3220 (2 × 200 GbE) | Price / power | ~$3,700 (out of stock) to $5,959; SHI MSRP $8,430; **150 W max** (B3140H 75 W) | [retail]; [vendor spec via Lenovo] | S89, S90 |
| ConnectX-7 MCX755106AS-HEAT (2 × 200G) | Price / power | $1,700–2,018; **24.9 W typical** | [retail]; [vendor spec] | S91, S92 |
| 2U chassis + redundant PSU | Price | $1,124 (920 W) – $1,469 (1,200 W Titanium) Supermicro barebone chassis; 1U ~$900–950 | [retail] | S93 |
| Fans | Power | No sourced figure; ~10–25 W per 80 mm server fan at full speed, 30–40 % of that at moderate load (generic datasheet range) | [estimate] | — |

**What this means.** For a 512 GB device, DRAM costs $5k–14k at December 2026 prices, while the controller and NMP die cost tens to
hundreds of dollars before NRE. Price depends on memory first and silicon second. The surge also flattens the LPDDR5X versus DDR5 gap:
both now sit at about $10–47/GB, against about $2/GB in mid-2024. Every box-level item (NIC, chassis, BMC) is in the low thousands.
A single CXL 2.0 switch is $5.8k as a sample.

## 5. Bandwidth per device: the physics

| Interface | Width | Per channel (GB/s) | Per package or module | Channels for 1.1 TB/s | Tag | Source |
|---|---|---|---|---|---|---|
| LPDDR5X-8533 | x16 | 17.07 | x128 package 136.5 | 64 (gives 1.092 TB/s) | [vendor spec] rate; [estimate] arithmetic | S94 |
| LPDDR5X-9600 | x16 | 19.2 | x128 153.6 (= Samsung SOCAMM2 per-module figure) | 58 (64 give 1.23 TB/s) | [vendor spec] | S95 |
| LPDDR5X-10667 | x16 | 21.33 | x128 170.7 | 52 | [vendor spec] | S96 |
| LPDDR6-10667 | 24-bit (2 × 12-bit sub-channels) | 32.0 raw / 28.4 data | — | 39 | [vendor spec, JEDEC via press] | S97 |
| LPDDR6-14400 | 24-bit | 43.2 raw / 38.4 data | — | 29 | same | S97 |
| DDR5-6400 | 64-bit | 51.2 | 256 GB max RDIMM | 21.5 | [vendor spec] | JEDEC |
| DDR5-8000 | 64-bit | 64.0 | — | 17.2 | [vendor spec] | S98 |
| MRDIMM-8800 | 64-bit | 70.4 | 256 GB modules | 15.6 | [vendor spec] | S99 |
| MRDIMM-12800 | 64-bit | 102.4 | 32–128 GB (Q4 2026) | 10.7 | [vendor spec] | S100 |

LPDDR6's data rate is exactly 8/9 of raw, which suggests that one ninth of each burst carries metadata or ECC. The sources do not
say so; this is an inference.

**Capacity per package.** 32 GB LPDDR5X packages are public, and Samsung's CXL-PNM slide shows a 512 Gb (64 GB) package [vendor spec, S2].
Micron's 256 GB SOCAMM2 uses 32 Gb dies [press, S101]. SOCAMM2 modules come in 192 GB and 256 GB at 9.6 Gb/s; no price is public.
A 256 GB DDR5 RDIMM at 9,200 MT/s draws 11.1 W [press, S102].

**CXL/PCIe link per direction.**

| Generation | x8 (GB/s) | x16 (GB/s) | Basis | Source |
|---|---|---|---|---|
| PCIe 5 (32 GT/s, 128b/130b) | 31.5 | 63.0 | [vendor spec] | spec |
| PCIe 6 (64 GT/s, PAM4, FLIT 242/256) | 60.5 | 121 | [vendor spec] | S103 |
| PCIe 7 (128 GT/s) / CXL 4.0 | 121 | 242 | [vendor spec] | S63, S104 |

**What crosses the link when compute sits beside the memory.** A 1.09 TB/s CXL-PNM device on a PCIe 6 x8 link has 18x more local
bandwidth than link bandwidth. KARAT on x4 has about 75x. Only activations should cross:
- *Pipeline split:* about 16 KB per token per stage boundary for an 8K-hidden model in BF16 (CENT, note B). At 1,000 tokens/s per
  stage that is 16 MB/s, negligible.
- *Tensor parallelism:* two all-reduces per layer, each B × hidden × 2 bytes. For B = 64 and hidden 8,192 that is about 1 MB per
  all-reduce, about 17 µs on a 60 GB/s link, or about 2.8 ms per token over 80 layers before any latency term [estimate]. At a
  20–50 ms TPOT that is a real cost.
- *Data parallelism with KV kept on a home device* (KARAT, 2511.00321) removes device-to-device traffic for attention altogether.

**Energy per bit.**

| Item | Value | Tag | Source |
|---|---|---|---|
| LPDDR5X device | 5.0 pJ/b (from NVIDIA Grace white paper) | [paper] | S29 |
| LPDDR5X in CXL-PNM | ~4.6 pJ/b (40 W ÷ 8.7 Tb/s) | [estimate from S1] | S1 |
| LPDDR5X disaggregated behind SerDes and switch | 24.0 pJ/b = 5.0 device + 10.5 link and switch + 8.5 on-chip | [paper] | S29 |
| HBM (A100) device / system | 4.6 / 13.1 pJ/b; HBM3E 5.7–6.7 pJ/b | [paper] | S29, S105 |
| GDDR7 device / system | 10.0 / 18.5 pJ/b | [paper] | S29 |
| DDR5 RDIMM | No sourced pJ/b found. ~27 pJ/b if a 256 GB DIMM at 11.1 W streamed a full 51.2 GB/s channel (includes refresh and background) | [estimate] | S102 |
| LPDDR5X vs DDR5 | "up to 75 % lower power" (Micron); "1/8 the power per GB/s" vs 8-channel DDR5-4800 (NVIDIA Grace) | [vendor spec] | S94 |
| SerDes | 112G VSR 1.15 pJ/b (Credo Weaver); 112G DSP PAM4 4.63 pJ/b; 64G PAM4 research ~5 pJ/b | [vendor spec]; [paper] | S106, S29 |
| Retimer hop (PCIe 6 x16) | ~5.4 pJ/b (11 W ÷ 2.05 Tb/s both directions) | [estimate from S30] | S30 |

**What this means.** Moving the compute to the memory saves the 10.5 pJ/b link and switch term in TokenJoule's breakdown on every
streamed byte. That is the physical case for NMP. In CXL-PNM's power budget, however, the controller and accelerator (about 90 W) cost
more than the DRAM (about 40 W). A 1 TB/s-class LPDDR5X PHY plus controller is large: KARAT's takes 166 mm² of a 286 mm² die. The
non-DRAM silicon, not the DRAM, decides watts per TB/s.

## 6. What CXL allows without a host

This section answers one question precisely: can CXL Type-3 devices in a box with no host CPU talk to each other, and what else
would the box need? The sources are the CXL Consortium white papers for 3.0, 3.1 and 4.0 [S12, S13, S63], a 2024 OpenFabrics
workshop deck on CXL 3.1 fabric features [S16], and an overview by spec authors (Das Sharma et al., arXiv 2306.11227) [S14]. The
specification text itself was not read.

**The protocol is asymmetric in every version.** CXL.mem has only master-to-subordinate requests and subordinate-to-master responses.
A Type-3 device is always the subordinate. From CXL 3.0, the only CXL.mem message it originates is a back-invalidate snoop (BISnp),
sent to a caching master. A **Type-3 device therefore cannot issue CXL.mem reads or writes to a peer** [S14]. Configuration is
host-driven: "software configures the system through instructions executing in the host processor, which generates the
configuration transactions" [S14].

**What each version adds:**

- **CXL 2.0.** Single-level switches, multi-logical-device pooling and the Fabric Manager (FM). There is no peer-to-peer path into
  device memory; a device reaching memory behind a switch goes through the host [S14].
- **CXL 3.0.**
  - *Unordered I/O (UIO):* CXL.io (PCIe-layer) reads and writes on separate virtual channels.
  - *Back-Invalidate (BI):* creates device-coherent device memory (HDM-DB).
  - Together they give "direct peer-to-peer communication between a CXL/PCIe device through CXL.io UIO access to HDM-DB memory". "The
    switch does not route these UIO transactions to the host"; the memory device serves the access, back-snooping the host only when
    a line is cached there [S14].
  - *Port-based routing (PBR):* fabrics of up to 4,096 nodes with 12-bit IDs, in "tree, mesh, ring, star, butterfly, and
    multi-dimensional topologies" [S16]. Edge ports translate between ordinary hierarchy-based messages and PBR, and links between
    switches are symmetric [S14].
  - *Global Fabric-Attached Memory (G-FAM) devices:* sit on the PBR fabric, can be shared by up to 4,095 nodes, and are configured by
    the FM rather than discovered by each host [S14].
  - *Dynamic Capacity Devices* also arrive in 3.0 [S12].
- **CXL 3.1.**
  - "Direct peer-to-peer .mem support through PBR switches". "Accelerators can directly access (peer-to-peer, without going through
    host) CXL.Mem, using PBR transactions … consistency is ensured by the Type-3 devices using the back-invalidate semantics" [S13].
    Condition: "The accelerator and Type-3 device must each be directly connected to an Edge Downstream Port" [S16].
  - *Global Integrated Memory (GIM):* host-to-host and accelerator access across domains [S13, S16].
  - An FM API for PBR switches, and the TEE Security Protocol (TSP).
- **CXL 3.2.** Security and HDM-DB protection updates; no new peer-to-peer semantics found [S107].
- **CXL 4.0** (Nov 2025). 128 GT/s on the PCIe 7 PHY, native x2, up to four retimers, and Bundled Ports that aggregate device ports
  toward "one or more host Root Ports or switch upstream ports … without altering the enumeration model" [S63]. Nothing changes who
  may initiate.

**Fabric Manager without a host CPU.** The FM "can be software running on a host, firmware embedded within a BMC or within a CXL
switch, or a dedicated device". It reaches the switch in-band or out-of-band over MCTP (SMBus/I²C, PCIe VDM, USB, serial) [S14]. Shipping
practice matches. XConn's kit uses an MX8 Arm board as "management host and fabric manager" [S15]. Liqid uses OpenBMC [S21],
Samsung CMM-B a console [S9], and EMFASYS an infra host or management CPU [S23]. **An FM with no x86 host is standard and shipping.** The FM, however,
only binds ports and logical devices and programs PBR routes. Enumerating each virtual hierarchy and programming device address
decoders is still root-complex software; G-FAM devices are the one exception [S14].

**The three buckets.**

| Bucket | What falls in it |
|---|---|
| **Allowed by the specification today** | UIO peer reads and writes from any CXL/PCIe device to a peer's HDM-DB through a 3.0+ switch, without device caching. Whether a Type-3 controller may itself be a UIO requester is our inference from "any CXL/PCIe device"; the white papers do not say so explicitly. Direct peer-to-peer CXL.mem (cacheable) from an accelerator (Type-1/2) to a Type-3 device through PBR edge downstream ports (3.1+). G-FAM devices shared by up to 4,095 nodes. GIM (3.1). PBR meshes and tori of switches. The FM as BMC firmware, switch firmware or a dedicated device. Multi-headed and dynamic-capacity pooling without a switch (still host-initiated). |
| **Shipping in silicon (public evidence)** | CXL 2.0 hierarchy-routed switches (XC50256 / Structera S 20256). FMs on Arm boards and BMCs. Headless CXL 2.0 memory boxes (Liqid, Samsung CMM-B, Inventec). An Ethernet-fronted CXL memory node (Enfabrica, pilot; status after NVIDIA unclear). CXL 3.x PBR switches only as samples (Panmnesia, XConn Apollo 2, Marvell S 30260). **No shipping G-FAM device. No shipping Type-2 NMP device doing direct peer-to-peer CXL.mem. No public measurement of UIO peer-to-peer.** |
| **Needs custom ports or non-standard behaviour** | Cabling one endpoint directly to another (every CXL link runs from a downstream or root port to an upstream port). A Type-3 device originating CXL.mem. A switchless torus *without* PBR switch logic inside each node. Running with no root complex at all, since some host-like agent must enumerate. |

**What a CPU-less NMP box would need, by variant.**

- **(a) Switched.**
  - A CXL 3.1+ PBR switch.
  - Each NMP device presented as a **Type-2 accelerator with its own memory**, so that it can originate direct peer-to-peer CXL.mem to
    peers' memory. Whether a Type-2 device's own memory is a valid peer-to-peer target is not stated in the public material read; the
    3.1 text names Type-3 targets. The fallback is UIO (CXL.io) to HDM-DB through a 3.0 switch, without caching.
  - A small root: a BMC-class SoC, a self-hosted DPU, or an embedded root port in one controller, to enumerate and program decoders.
  - The FM on the BMC.
  - Status: spec-conformant; no product.
- **(b) Switchless.**
  - Spec-conformant only if each NMP controller embeds a small PBR switch: the "Shared Memory Controller" pattern, i.e. a switch plus
    memory controllers [S14].
  - Its fabric ports become symmetric links between switches, and PBR permits mesh and torus.
  - Status: custom silicon with standard links. Any other direct device-to-device wiring needs a non-standard port role.
  - Alternatives: PCIe non-transparent bridging, which needs a root complex on each side (Broadcom Atlas 3 has 4 NTB ports [S58]);
    UALink 1.0, which offers load, store and atomics between accelerators on 200 GT/s lanes with up to 1,024 per switch [S108]; or Ethernet.
- **(c) Hybrid.**
  - Today's GPUs do not originate CXL.mem to external devices; no public evidence for B300 was found.
  - The practical paths are host-mediated CXL: Beluga measured 26–33 GB/s per GPU through the root complex [S20]. Or PCIe
    peer-to-peer DMA between GPU and PNM device (ANOR assumes platform support [S31]). Or RDMA over 200–800 GbE into a
    NIC-fronted box (EMFASYS: about 6 µs per access, 400 GB/s per ACF-S [S23]).
  - Note B records that attention offload needs only about 20–30 GB/s per GPU (Lamina), so any of these paths has enough bandwidth.
    Latency per layer is the open question.

## 7. Inputs proposed for a cost-and-performance model

Low, mid and high are *plausible ranges per row*. They are not three self-consistent device designs; the archetype table after this
one gives those. "Device" means one CXL NMP card or module: memory, controller with NMP, board.

| Input | Low | Mid | High | Basis |
|---|---|---|---|---|
| Per-device capacity (GB) | 256 | 512 | 2,048 | Low: M2NDP model, CMM-D/CZ120 [paper S32; vendor spec S7, S11]. Mid: CXL-PNM, KARAT [S1, S3]. High: MX1 up to 2 TB, Structera A up to 4 TB [press S6; vendor spec S4] |
| Per-device memory bandwidth (GB/s) | 205 | 1,092 | 1,229 | Low: 4 × DDR5-6400 (Structera A) [vendor spec S4]. Mid: 64 × LPDDR5X-8533 x16 (CXL-PNM) [estimate from S1, S2]. High: 64 × LPDDR5X-9600 (KARAT) [paper S3]. LPDDR6 could exceed this; no device proposal found |
| NMP compute per device (TFLOP/s, FP8/INT8-equivalent) | 3 | 16 | 250 | Low: MX1 ~3 TF [press S6]; Structera A ~1.6–3.3 [estimate]. Mid: CXL-PNM 8.2 TF FP16, doubled on the **assumption** of FP8/INT8 support at twice the rate (not stated by Samsung) [estimate]. High: KARAT FP8 [paper S3] |
| FLOP per byte/s | 8 | 15 | 203 | Ratio of the two rows above per archetype: Structera-class ~8–16; CXL-PNM 7.5 (FP16) / ~15 (FP8 assumed); KARAT ~203 [estimate] |
| Per-device power (W) | 100 | 150 | 175 | Low: Structera A system increment implied by Marvell's footnote, probably including DIMMs [estimate S4]. Mid: CXL-PNM ~150 W (90 controller + 40 DRAM + rest) [paper S1]. High: KARAT TDP [paper S3]. Plain expanders for reference: 27–31 W at ~36 GB/s [vendor spec S7] |
| Watts per TB/s | 136 (CXL-PNM) | 142 (KARAT) | ~490 (Structera-class) | Device power ÷ bandwidth [estimate]; B300 reference in finding 14 |
| Per-device price ($), 512 GB LPDDR5X | 5,300 | 10,900 | 15,800 | DRAM 512 GB × $10 / $20 / $27 per GB [press/analyst S27, S28; estimate] **+** controller/NMP die $60 / $450 / $1,500 **+** board, PMIC, connector, heatsink $100 / $250 / $500 [estimate]. Die basis: Yole's >$60 for a plain expander controller [S84]; ~$150–180 manufacturing for a ~290 mm² 5 nm die (N5 wafer $18.5k from note H, ~150 good dies at D0 ≈ 0.1/cm², plus packaging and test) at ~60 % gross margin ≈ $450; high adds ~$800–1,000 NRE share ($80–200 M NRE from note H over 100–200k units) [estimate] |
| Same with DDR5 RDIMM (512 GB) | 14,000 | 20,700 | 26,100 | 512 GB × $27 / $39 / $47 [press/analyst S25, S26, S80] + controller and board as above. Used-market CZ120 at $17.5–21.9/GB [S81] lies inside this range |
| Device-to-device bandwidth, switched (GB/s per direction) | 26 | 60 | 121 | Low: measured through XC50256 (host-mediated, CXL 2.0) [paper S20]. Mid: PCIe 6 x8 (CXL-PNM link) [vendor spec S103]. High: PCIe 6 x16. Measured attainment on shipping parts is 55–80 % of link rate [paper S60, S8] |
| Device-to-device bandwidth, direct (GB/s per direction, per device) | 60 | 121 | 242 | 1, 2 or 4 PCIe 6 x8 ports per device (or PCIe 7 x8 × 2 for high) in a custom PBR-in-controller design [estimate]; no product |
| Device-to-device latency, switched (ns, one access) | 250 | 600 | 1,500 | Low: 220 ns NSDI'26 measured through an XConn kit [paper S15]; projection 62–70 ns switch adder [S14]. Mid: ~600–750 ns through a switch [paper S61; vendor via S20]. High: loaded or contended (400–550 ns loaded [S62]; up to 13.4x under contention [S15]) [estimate] |
| Device-to-device latency, direct (ns) | 150 | 300 | 500 | Direct-attached CXL load-to-use 140–410 ns measured (host to device, including DRAM) [paper S60]; Panmnesia "double-digit ns" controller round trip [vendor spec S17]; one fewer switch than the switched case [estimate] |
| Network-attached alternative latency | 2,000 | 2,700 | 6,000 | CXL-over-Ethernet 1.97 µs [S74]; CMM-MP 2.7 µs [S73]; EMFASYS ~6 µs RDMA read [S23] |
| Switch price per x16 port ($) | 80 | 180 | 360 | Low: CENT's $490 per 96-lane switch, i.e. 6 x16 equivalents [paper, note B]. Mid: XC50256 $5,800 ÷ 32 [paper S20]. High: assume ~2x for a PCIe 6 / CXL 3.x PBR part (no public price) [estimate] |
| Switch power per x16 port (W) | 3 | 6 | 10 | No public switch power. Basis: an Aries 6 retimer spends 11 W on two x16 Gen6 sides, about 5.5 W per x16 side, and a switch port carries similar SerDes plus routing logic [estimate from S30] |
| Per-box fixed cost without host CPUs ($), 2U | 3,300 | 10,000 | 22,000 | Low (switchless, NIC front end): 2U chassis + PSUs $1,124 [S93], BMC subsystem ~$150 [estimate; AST2600 broker $38+ S87], ConnectX-7 2 × 200G $1,700 [S91], cables ~$300 [S85, S86]. Mid (switched Gen5): chassis $1,300 + BMC $250 + CX-7 $2,000 + XC50256 $5,800 + cables/retimers $600. High (switched Gen6 + BlueField-3 as root and FM): larger-PSU chassis $2,500 [estimate] + BMC $300 + BlueField-3 $5,959 [S89] + two PBR switches $11,600 [estimate: 2 × XC50256 sample price] + cables/retimers $1,500 |
| Per-box fixed power without host CPUs (W) | 100 | 250 | 450 | Low: CX-7 25 W [S92] + BMC ~10 W + fans ~60 W at moderate load [estimate] + PSU loss ~4 % of load (Titanium). Mid: + switch ~100 W [estimate: 32 × x16 × ~3 W] + retimers. High: BlueField-3 150 W [S90] + 2 switches ~200 W + fans ~100 W [estimate] |
| Devices per 1U / 2U (150 W class) | 2.5 / 5 | 4 / 8 | 8 / 16 | Low: Liqid 10 double-wide add-in cards in 4U [vendor spec S21]. Mid: single-wide full-height cards, 8 per 2U [estimate, not sourced to a product]. High: OAM- or SOCAMM-style dense boards at ~1.2 kW per U [estimate]. E3.S density (11–16 per U, S9, S22) applies only to ~25–31 W plain expanders |

**Device archetypes for consistent scenarios.**

| Archetype | Capacity | Bandwidth | Compute | FLOP/B | Power | Price (mid) | Status |
|---|---|---|---|---|---|---|---|
| A. CPU-core NMP on DDR5 (Structera A / MX1 class) | 512 GB – 2 TB | 205–269 GB/s | ~3 TF | 8–16 | ~100 W | ~$20.7k at 512 GB DDR5 | Silicon sampling / shown (2024–2026) |
| B. GEMV engine on LPDDR5X (CXL-PNM class) | 512 GB | 1,092 GB/s | 8.2 TF FP16 | 7.5 | ~150 W | ~$10.9k | Concept / simulation |
| C. GPU-class cores on LPDDR5X (KARAT class) | 512 GB | 1,229 GB/s | 250 TF FP8 | ~203 | 175 W | ~$11–12k (larger die, same DRAM) | Simulation |

## 8. Gaps and what could not be read

1. **The HPCA 2024 CXL-PNM full text** is closed on every route tried. Not public:
   - controller area and power as measured by Samsung;
   - the appliance host and its CXL slot count;
   - the GPU price and DRAM $/GB used for the "30 % lower hardware cost";
   - whether any result comes from silicon;
   - the batch and sequence sweep.
   The 90 W / 40 W power split in 2511.00321 is a citation-based estimate. The abstract and the Hot Chips slides disagree (1.31x vs 1.53x throughput).
2. **Structera A** power, FLOP rate and shipping status: not public. Marvell's own pages refused automated fetches; the specs come from
   the product brief PDF and the investor-site release.
3. **XCENA MX1:** power and the confirmed CXL version and lanes are press only.
4. **No public power or price** exists for any CXL 3.x switch (Panmnesia, XConn Apollo 2, Marvell S 30260), for XC50256 power, or
   for any CXL controller (Leo, Montage, Microchip). **No public price** exists for any CXL memory box (Liqid, CMM-B, Inventec,
   EMFASYS) or for SOCAMM2 modules.
5. **Switch latency figures conflict:** 220 ns measured (NSDI'26, method not checked) vs ~600–750 ns (vendor and secondary). No
   measured Panmnesia hop latency was found.
6. **The CXL specification text was not read.** Two points rest on white papers and an overview paper, not normative text: whether a
   Type-3 device may itself be a UIO requester, and whether a Type-2 device's own memory is a valid target for 3.1 direct peer-to-peer
   CXL.mem. GIM transaction details are likewise unread.
7. **Broadcom CXL switch support** is unconfirmed (a 2023 roadmap says yes, the shipping brief says nothing). No CXL support was
   found in Astera or Microchip switches.
8. **BlueField-3 CXL root-port support** is not public. The self-hosted mode is documented as a PCIe root complex only.
9. **Not read at all:** Beacon (MICRO 2022), the SK hynix CMS paper (IEEE CAL 2023), NELSSA (MICRO 2026), and the CMM-Ax KV-cache
   white paper. HeteroCXL and SmartCXL: no paper was found under those names.
10. **Prices:** the eBay CZ120 listings could not be opened, so they are snippet asking prices only. TrendForce absolute LPDDR5X
    contract prices are paywalled; the low/mid/high band is press-sourced plus estimate. AST2600/AST2700 prices are unreliable broker
    listings, and AST2700 power is not public. No measured DDR5 RDIMM pJ/bit was found.
11. **Conflicts left unresolved:**
    - Samsung CMM-B: 22 slots and 5.6 TB in 4U (white paper) vs "8 modules, 2 TB" (press).
    - CMM-D MD310: shipping vs samples in early 2027.
    - Micron CZ120 DRAM type: DDR4 vs DDR5 (catalogue entries conflict).
    - Montage gen-1 DDR5 speed: 5600 vs 6400.
12. **Enfabrica EMFASYS** product continuity after NVIDIA's licence deal (Sep 2025) is unknown.

## 9. Sources (all accessed 2026-12-13)

1. [S1] Kim, Lee, Kim, Kwon, Jeong, Park, Yoon, Roh, Kwon, So, Choi (Hanyang University, Samsung), "Scalable Processing-Near-Memory for 1M-Token LLM Inference: CXL-Enabled KV-Cache Management Beyond GPU Limits", arXiv 2511.00321 (Table 2, §5). https://arxiv.org/pdf/2511.00321 (full text)
2. [S2] Samsung, "Samsung PIM/PNM for Transformer based AI", Hot Chips 35 (2023), slides 25–30. https://hc2023.hotchips.org/assets/program/conference/day1/PIM/23_HC35_PIM_PNM_Samsung_final.pdf (slides)
3. [S3] KARAT, "Heterogeneous LLM Serving with General-Purpose PNM for Retrieval-Based Sparse Attention" (POSTECH), arXiv 2608.03555. https://arxiv.org/abs/2608.03555 (full text)
4. [S4] Marvell, Structera A 2504 product brief (MV-SLA25041, rev. 07/24) https://jp.marvell.com/content/dam/marvell/en/public-collateral/assets/marvell-structera-a-2504-near-memory-accelerator-product-brief.pdf ; launch press release 2024-07-30 https://www.marvell.com/company/newsroom/marvell-introduces-breakthrough-structera-cxl-product-line-to-address-server-memory-bandwidth-and-capacity-challenges-in-cloud-data-centers.html
5. [S5] Herald Korea, SK hynix CMM-Ax at FMS 2026, 2026-08-05. https://heraldk.com/article/2026080518125476707 (press); SK hynix OCP 2024 page https://news.skhynix.com/2024-ocp-global-summit-advancing-ai-and-data-center-memory/
6. [S6] ServeTheHome, "XCENA MX1 CXL computational memory device at Hot Chips 2026". https://www.servethehome.com/xcena-mx1-cxl-computational-memory-device-at-hot-chips-2026/ (press)
7. [S7] StorageReview, Micron CXL expansion module launch (CZ120). https://www.storagereview.com/news/micron-launch-cxl-expansion-module-portfolio ; Tom's Hardware https://www.tomshardware.com/news/micron-unveils-128gb-256gb-cxl-2-expansion-modules
8. [S8] arXiv 2412.12491 (Micron and Intel authors), CZ122 on Xeon 6 with weighted interleave. https://arxiv.org/pdf/2412.12491
9. [S9] Samsung, CMM-B white paper V2. https://download.semiconductor.samsung.com/resources/white-paper/CMM-B_whitepaper-V2.pdf
10. [S10] SK hynix newsroom, OCP Global Summit 2026. https://news.skhynix.com/en/ocp-global-summit-2026/
11. [S11] Samsung CMM-D product page. https://semiconductor.samsung.com/cxl-memory/cmm-d/ ; MD310 report https://cryptobriefing.com/samsung-cxl-3-2-memory-module-samples/
12. [S12] CXL Consortium, CXL 3.0 white paper. https://computeexpresslink.org/wp-content/uploads/2023/12/CXL_3.0_white-paper_FINAL.pdf
13. [S13] CXL Consortium, CXL 3.1 white paper. https://computeexpresslink.org/wp-content/uploads/2023/12/CXL_3.1-White-Paper_FINAL.pdf
14. [S14] Das Sharma et al., "An Introduction to the Compute Express Link (CXL) Interconnect", arXiv 2306.11227. https://arxiv.org/pdf/2306.11227
15. [S15] Guo et al., NSDI 2026 (XConn Apollo B2 / Titan kit measurements). https://www.usenix.org/system/files/nsdi26-guo-zerui.pdf
16. [S16] OpenFabrics Alliance 2024 workshop, session 10 (CXL 3.1 fabric management features). https://www.openfabrics.org/wp-content/uploads/2024-workshop/2024-workshop-presentations/session-10.pdf
17. [S17] Panmnesia switch and controller: Blocks & Files 2024-08-01 https://blocksandfiles.com/2024/08/01/panmnesia-cxl-fabric/ ; BusinessWire 2025-11-12 https://www.businesswire.com/news/home/20251112667725/en/ ; StorageNewsletter 2026-07-01 https://www.storagenewsletter.com/2026/07/01/panmnesia-unveils-next-stage-cxl-switch-and-controller
18. [S18] TechPowerUp, XConn PCIe Gen 6 demo at FMS 2025. https://www.techpowerup.com/339633/xconn-technologies-to-demo-end-to-end-pcie-gen-6-at-fms25 ; HPCwire, Apollo 2 https://www.hpcwire.com/off-the-wire/xconn-unveils-apollo-2-hybrid-switch-with-cxl-3-1-and-pcie-6-2-integration/
19. [S19] Marvell press release 1017 (Structera S), 2026-03-17. https://investor.marvell.com/news-events/press-releases/detail/1017
20. [S20] Yang et al. (Alibaba Cloud), "Beluga", SIGMOD 2026, arXiv 2511.20172 (Table 1, §3–5). https://arxiv.org/abs/2511.20172
21. [S21] Liqid EX-5410C data sheet (2025-12-11). https://cdi.liqid.com/hubfs/Liqid-CXL%20EX5410C_121125.pdf
22. [S22] Supermicro, JBOF with NVIDIA BlueField-3 solution brief. https://supermicro.com/solutions/Solution_Brief_JBOF-Petascale-NVIDIA-BlueField3-DPU.pdf
23. [S23] Enfabrica, MUG'25 memory system tutorial slides. https://mug.mvapich.cse.ohio-state.edu/static/media/mug/presentations/25/mug25-Enfabrica-Memory-System-Tutorial.pdf
24. [S24] StorageNewsletter, NVIDIA–Enfabrica, 2025-09-30. https://www.storagenewsletter.com/2025/09/30/nvidia-swallowed-enfabrica-for-900-million/ ; DCD https://www.datacenterdynamics.com/en/news/nvidia-hires-staff-from-networking-firm-enfabrica-and-signs-tech-license-in-900m-deal-report/
25. [S25] TrendForce DRAM spot prices. https://www.trendforce.com/price/dram/dram_spot
26. [S26] Capital and Compute, server memory prices (2026-12-11). https://capitalandcompute.net/memory-prices/server/
27. [S27] Wccftech, mobile DRAM prices and LTAs, 2026-05-04. https://wccftech.com/mobile-dram-prices-expected-to-increase-by-100-quarter-over-quarter-as-long-term-agreements-now-getting-signed-at-prices-as-high-as-21-gb/
28. [S28] TrendForce press: 2026-02-02 https://www.trendforce.com/presscenter/news/20260202-12911.html ; 2026-03-31 https://www.trendforce.com/presscenter/news/20260331-12995.html ; 2026-05-14 https://www.trendforce.com/presscenter/news/20260514-13044.html ; 2026-06-01 https://www.trendforce.com/presscenter/news/20260601-13070.html
29. [S29] Karfakis et al., "TokenJoule", arXiv 2611.31509 (Table IV). https://arxiv.org/pdf/2611.31509
30. [S30] ServeTheHome, Astera Labs Aries 6. https://www.servethehome.com/this-is-the-astera-labs-aries-6-pcie-gen6-and-cxl-retimer/ ; Tom's Hardware (Gen5 power) https://www.tomshardware.com/pc-components/cpus/working-pcie-60-connectivity-demoed-at-gtc-astera-labs-aries-retimers-currently-power-nvidias-hgx-systems-with-eight-h100-gpus-likely-future-blackwell-systems-too
31. [S31] ANOR (KAIST + SK hynix), arXiv 2611.30417. https://arxiv.org/abs/2611.30417 (full text)
32. [S32] Ham et al., "Low-overhead General-purpose Near-Data Processing in CXL Memory Expanders" (M2NDP), MICRO 2024, arXiv 2404.19381. https://arxiv.org/abs/2404.19381 (full text)
33. [S33] Sangam, arXiv 2511.12286. https://arxiv.org/abs/2511.12286 (full text)
34. [S34] Park et al. (Samsung), "An LPDDR-based CXL-PNM Platform for TCO-efficient Inference of Transformer-based Large Language Models", HPCA 2024, DOI 10.1109/HPCA57654.2024.00078. https://api.openalex.org/works/doi:10.1109/HPCA57654.2024.00078 ; https://ieeexplore.ieee.org/document/10477465 (abstract only)
35. [S35] Kim, Kwon, Park, Lee, "AiDE", IEEE CAL 2025, DOI 10.1109/LCA.2025.3597323. https://www.bohrium.com/paper-details/aide-attention-ffn-disaggregated-execution-for-cost-effective-llm-decoding-on-cxl-pnm/1171092589273677824-2660 (index page only)
36. [S36] SK hynix CMS at OCP 2022. https://news.skhynix.com/en/sk-hynix-introduces-industrys-first-cxl-based-cms-at-the-ocp-global-summit/ ; https://www.tomshardware.com/news/sk-hynix-unveils-cxl-computational-memory-solution
37. [S37] SK hynix, CMM-DDR5 customer validation. https://news.skhynix.com/sk-hynix-completes-customer-validation-of-cxl-based-ddr5/
38. [S38] SK hynix AI Infra Summit 2025 https://news.skhynix.com/ai-infra-summit-2025/ ; OCP 2025 https://news.skhynix.com/sk-hynix-showcases-full-stack-ai-memory-portfolio-at-2025-ocp-global-summit/
39. [S39] StorageReview, XCENA MX1 with SK hynix at OCP 2026. https://www.storagereview.com/news/xcena-mx1-cxl-computational-memory-kv-cache-sk-hynix-ocp-2026
40. [S40] TrendForce, Samsung CXL roadmap, 2025-10-17. https://www.trendforce.com/news/2025/10/17/news-samsung-unveils-cxl-roadmap-cmm-d-2-0-samples-ready-3-1-targeted-for-year-end/
41. [S41] Samsung tech blog, CMM-H. https://semiconductor.samsung.com/news-events/tech-blog/samsung-cxl-solutions-cmm-h/
42. [S42] Red Hat hardware catalogue, Micron CZ122. https://catalog.redhat.com/hardware/components/detail/258657
43. [S43] Astera Labs Leo product brief and page. https://asteralabs.com/wp-content/uploads/2024/05/231220_Product_Brief_Leo_CXL_Smart_Memory_Controllers.pdf ; https://asteralabs.com/products/leo/leo-cxl-memory-connectivity-controllers
44. [S44] ServeTheHome, Astera Leo 2 (2026-09-15). https://www.servethehome.com (Leo 2 article; exact URL not recorded by the subagent)
45. [S45] TechPowerUp, Montage M88MX6852. https://www.techpowerup.com/340528/ ; https://www.techpowerup.com/351268/ ; Digitimes https://www.digitimes.com/news/a20250520PR202.html
46. [S46] Microchip SMC 2000 smart memory controllers. https://www.microchip.com/en-us/products/memory/smart-memory-controllers
47. [S47] TRACE (formerly CXL-NDP), arXiv 2509.03377. https://arxiv.org/abs/2509.03377 (abstract only)
48. [S48] Cambricon-LLM, MICRO 2024, arXiv 2409.15654. https://arxiv.org/abs/2409.15654 (abstract)
49. [S49] PIM-AI, arXiv 2411.17309. https://arxiv.org/abs/2411.17309 (abstract)
50. [S50] "UPMEM Unleashed", arXiv 2510.15927. https://arxiv.org/abs/2510.15927 (abstract)
51. [S51] Jang et al., CXL-ANNS, USENIX ATC 2023. https://www.usenix.org/conference/atc23/presentation/jang (abstract)
52. [S52] XConn XC50256 launch. https://www.prnewswire.com/news-releases/xconn-technologies-launches-the-industrys-first-and-only-hybrid-cxl-2-0-and-pcie-gen-5-switch-301895313.html
53. [S53] Yahoo Finance, Marvell to buy XConn. https://finance.yahoo.com/news/marvell-buy-xconn-technologies-540m-102855075.html
54. [S54] XConn roadmap slide. https://www.slideshare.net/slideshow/cxl-203x-switch-enabling-composable-memory-architecture-in-aihpc-computing/262688176 ; STH FMS 2025 https://www.servethehome.com/xconn-tech-shows-off-new-pcie-gen6-and-cxl-3-switch-chips-at-fms-2025/
55. [S55] Marvell press release 1016 (Structera S 60260). https://investor.marvell.com/news-events/press-releases/detail/1016 ; Futurum https://futurumgroup.com/insights/marvell-scales-ai-memory-to-48tb-behind-a-single-cxl-switch-at-fms-2026/
56. [S56] StorageNewsletter, Panmnesia to mass-produce switch, 2026-04-20. https://www.storagenewsletter.com/2026/04/20/panmnesia-to-mass-produce-pcie-6-4-cxl-3-2-fusion-switch/
57. [S57] Astera Labs Scorpio. https://asteralabs.com/products/scorpio-smart-fabric-switch ; The Register 2026-05-05 https://www.theregister.com/2026/05/05/nvlink_astera_big_swich/
58. [S58] Broadcom PEX90000 product brief. https://docs.broadcom.com/doc/PEX90000-PB ; OCP 2023 slides https://www.slideshare.net/slideshow/broadcom-pcie-cxl-switches-ocp-finalpptx/262688181
59. [S59] Microchip Switchtec Gen 6 press release. https://ir.microchip.com/news-events/press-releases/detail/1338/microchip-unveils-first-3-nm-pcie-gen-6-switch-to-power-modern-ai-infrastructure
60. [S60] Liu et al., "Dissecting CXL memory at scale", arXiv 2409.14317 (Table 1). https://arxiv.org/abs/2409.14317
61. [S61] Melody, ASPLOS 2025. https://people.cs.vt.edu/huaicheng/p/asplos25-melody.pdf
62. [S62] Wang et al. 2024, arXiv 2405.14209. https://arxiv.org/pdf/2405.14209
63. [S63] CXL Consortium, CXL 4.0 white paper (Nov 2025). https://computeexpresslink.org/wp-content/uploads/2025/11/CXL_4.0-White-Paper_FINAL.pdf ; webinar Q&A https://computeexpresslink.org/blog/introducing-the-cxl-4-0-specification-webinar-qa-recap-4386/
64. [S64] BusinessWire, PNNL Liqid deployment, 2026-08-04. https://www.businesswire.com/news/home/20260804535529/en/
65. [S65] ServeTheHome, Inventec 96-DIMM CXL box. https://servethehome.com/inventec-96-dimm-cxl-expansion-box-at-ocp-summit-2024-for-tbs-of-memory-astera-labs-intel-xeon-6/
66. [S66] Tom's Hardware, EMFASYS. https://www.tomshardware.com/tech-industry/nvidia-backed-startup-invents-ethernet-memory-pool-to-help-power-ai-claims-it-can-add-up-to-18tb-of-ddr5-capacity-for-large-scale-inference-workloads-and-reduce-per-token-generation-costs-by-up-to-50-percent
67. [S67] FMS 2024, Choi (SK hynix Niagara). https://files.futurememorystorage.com/proceedings/2024/20240807_CXLT-202-1_Choi.pdf
68. [S68] FMS 2025, Kim (SK hynix). https://files.futurememorystorage.com/proceedings/2025/20250807_CXLT-303-1_Kim_fnl.pdf
69. [S69] FMS 2024, Pan (H3 Platform). https://files.futurememorystorage.com/proceedings/2024/20240807_CXLT-202-1_Pan.pdf
70. [S70] Tom's Hardware, Kioxia Ethernet SSDs. https://www.tomshardware.com/news/ethernet-ssds-come-to-the-fore-as-kioxia-starts-sampling
71. [S71] Blocks & Files, Kioxia Ethernet JBOF, 2021-11-12. https://blocksandfiles.com/2021/11/12/its-a-roce-road-kioxias-ethernet-jbof-ssds/
72. [S72] ServeTheHome, BlueField-3 self-hosted. https://www.servethehome.com/nvidia-bluefield-3-self-hosted-version-arm-dpu/ ; NVIDIA docs https://docs.nvidia.com/networking/display/BF3DPUController/Introduction
73. [S73] CMM-MP, arXiv 2610.22716. https://arxiv.org/abs/2610.22716
74. [S74] CXL over Ethernet, arXiv 2302.08055. https://arxiv.org/abs/2302.08055
75. [S75] Li et al., Pond, ASPLOS 2023. https://www.microsoft.com/en-us/research/wp-content/uploads/2022/10/Pond-ASPLOS23.pdf
76. [S76] Converge Digest, d-Matrix acquires GigaIO SuperNODE. https://convergedigest.com/d-matrix-acquires-gigaio-supernode-and-pcie-fabric-for-rack-scale-ai-inference/
77. [S77] TrendForce, 4Q25. https://www.trendforce.com/presscenter/news/20251029-12758.html
78. [S78] TrendForce, 3Q26, 2026-07-09. https://www.trendforce.com/presscenter/news/20260709-13140.html
79. [S79] TrendForce, 4Q26, 2026-09-30. https://www.trendforce.com/presscenter/news/20260930-13258.html
80. [S80] NEMIX, DDR5 RDIMM price per GB, 2026-11-30. https://nemixram.com/blogs/news/ddr5-rdimm-price-per-gb
81. [S81] eBay listings, Micron CZ120. https://www.ebay.com/itm/326777377253 ; https://www.ebay.com/itm/326777356302 (snippet only)
82. [S82] Penguin Solutions, SMART CXA-8F2W. https://www.penguinsolutions.com/products/smart-modular/cxl-aic-cxa-8f2w
83. [S83] SMART Modular 8-DIMM CXL card data sheet (Mouser). https://mouser.com/pdfDocs/smart-mod-cxl-8-dimm-data.pdf
84. [S84] Yole Group, CXL controller market. https://www.yolegroup.com/?p=219032
85. [S85] Newegg, MCIO 8i cable. https://www.newegg.com/p/0TP-0347-00252
86. [S86] 10Gtek, CDFP x16 Gen5 cable. https://store.10gtek.com/cdfp-to-cdfp-x16-pcie5-0-cable-assembly-85ohm-29awg/p-29538
87. [S87] OEMsTrade, AST2600 listings. https://www.oemstrade.com/search/ast2600
88. [S88] ServeTheHome, ASPEED AST2700. https://www.servethehome.com/this-is-the-aspeed-ast2700-next-gen-bmc-arm/
89. [S89] SHI, BlueField-3 B3220 https://www.shi.com/Product/46572994 ; SabrePC https://www.sabrepc.com/900-9D3B6-00CV-AA0-NVIDIA-S7122749
90. [S90] Lenovo Press LP1809, BlueField-3 adapters. https://lenovopress.lenovo.com/lp1809-thinksystem-nvidia-bluefield-3-qsfp112-adapters
91. [S91] Newegg, ConnectX-7 MCX755106AS-HEAT. https://www.newegg.com/p/0XP-00VH-00099
92. [S92] NVIDIA ConnectX-7 specifications. https://networking-docs.nvidia.com/connectx7hw/specifications
93. [S93] Newegg, Supermicro CSE-826BE1C4. https://www.newegg.com/supermicro-cse-826be1c4-r1k23lpb/p/N82E16811152600 ; Aztek https://www.aztekcomputers.com/cse-826be16-r920lpb-2u-sc826b-chassis-with-redundant-920w-power-supply-supermicro/p
94. [S94] Micron, LPDDR for general-purpose AI workloads white paper. https://s25.q4cdn.com/621799436/files/doc_downloads/white_papers/lpddr-gen-purp-ai-wkloads-in-lg-scale-dc-deploy-white-paper-4.pdf
95. [S95] Samsung SOCAMM2. https://semiconductor.samsung.com/dram/module/socamm2
96. [S96] Wccftech, Samsung LPDDR5X 10.7 Gbps. https://wccftech.com/samsung-lpddr5x-10-7-gbps-fastest-on-market-32-gb-capacities-per-package/
97. [S97] TechPowerUp, JEDEC LPDDR6. https://www.techpowerup.com/338791/jedec-releases-new-lpddr6-standard-to-enhance-memory-performance
98. [S98] ServeTheHome, DDR5-8000 RDIMMs and MRDIMM Gen2. https://www.servethehome.com/next-gen-server-memory-on-display-ddr5-8000-rdimms-and-mrdimm-gen2-hits-ddr5-12800/
99. [S99] Tom's Hardware, Micron MRDIMM-8800. https://www.tomshardware.com/desktops/servers/micron-unveils-mrdimms-for-intel-xeon-6-up-to-256gb-ddr5-8800-modules
100. [S100] TechPowerUp, Innodisk MRDIMM-12800. https://www.techpowerup.com/351224/innodisk-introduces-high-speed-ddr5-12800-mt-s-mrdimm
101. [S101] TrendForce, Micron 256 GB SOCAMM2, 2026-03-04. https://www.trendforce.com/news/2026/03/04/news-socamm-war-heats-up-micron-ships-256gb-socamm2-samples-topping-industry-capacity/
102. [S102] Tom's Hardware, 256 GB DDR5 RDIMM power. https://www.tomshardware.com/pc-components/dram/intel-certified-256-gb-ddr5-stick-could-cut-xeon-memory-power-by-18-percent-saving-millions-of-dollars-a-32w-per-socket-reduction-could-save-millions-per-hyperscale-data-center
103. [S103] Glenn Lockwood, PCIe Gen6 notes https://glennklockwood.com/garden/PCIe-Gen6 ; Synopsys https://www.synopsys.com/articles/designing-effective-use-pcie6-bandwidth.html
104. [S104] PCI-SIG PCIe 7.0 release, 2025-06-11. https://www.businesswire.com/news/home/20250611299049/en
105. [S105] HBM3E energy: arXiv 2607.26491 https://arxiv.org/pdf/2607.26491 ; arXiv 2610.14244 https://arxiv.org/pdf/2610.14244
106. [S106] Credo OmniConnect Weaver brief. https://credosemi.com/wp-content/uploads/Credo-OmniConnect-Weaver.pdf
107. [S107] CXL Consortium, CXL 3.2 release, 2024-12-03. https://businesswire.com/news/home/20241203881716/en/CXL-Consortium-Announces-Compute-Express-Link-3.2-Specification-Release
108. [S108] UALink 1.0 white paper. https://ualinkconsortium.org/wp-content/uploads/2025/04/UALink-1.0-White_Paper_v3.pdf

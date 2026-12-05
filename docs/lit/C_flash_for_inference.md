# Literature cluster C: flash / NAND for LLM inference

Access date for all sources: 2026-12-04. Provenance tags: [paper], [vendor spec], [press], [estimate].
Vendor figures are **claims** unless stated otherwise. Status: first pass complete (2026-12-04). Sources marked "search summary only" or "abstract only" in the source list were not read in full.

## Summary

- **Latency is not the problem; bandwidth density, energy and read-disturb are.** A 60–70 µs TLC read (or 3–5 µs SLC/XL-FLASH read) fits easily inside a 30 ms decode step if reads are issued ahead, so the "latency does not matter" hypothesis holds for prefetchable weight streams [estimate, section 11]. It does not hold for MoE expert fetches through an NVMe stack (≈3 ms per expert load on a consumer SSD [paper, FlashMoE]).
- **1 TB/s from NAND takes ≈65 MB in flight (≈4,000 concurrent 16 KB TLC page reads), ≈510–760 TLC dies or ≈280 channels at 4.8 GT/s, or ≈36 PCIe Gen6 SSDs at 28 GB/s, and ≈0.8–0.9 kW** [estimate from vendor specs and a 102 pJ/bit flash read energy, paper]. An HGX B300 has 64 TB/s of HBM [vendor spec], so NAND can only be a capacity tier with a small bandwidth share.
- **Read-disturb is the decisive constraint for streaming weights or live KV from NAND.** Reading every page of a block once per decode step trips a 10⁶-senses-per-block SLC limit every ≈30 s; at 10⁵ P/E cycles the NAND lasts about a month (FLINT simulation: 29 days on average) [paper; estimate]. TLC would last under an hour [estimate].
- **Energy: NAND weight reads cost ≈25× HBM per bit** (102.4 vs 4.2 pJ/bit); DeepSeek-R1 with experts on SSD uses ≈4.9× the energy per token of HBM-resident experts [paper, Seoul National University 2025].
- **"Cold experts on flash" is an edge-device idea.** At batch 256 with 8-of-256 routing, the chance an expert is untouched in a step is 0.03 %, so at server batch every expert is hot [estimate].
- **SanDisk/SK hynix High Bandwidth Flash (HBF)** targets 512 GB and 1.6 TB/s per 16-die stack (OCP spec: up to 3.0 TB/s, UCIe), samples 2027, volume about 2028 [press]. It is a co-packaged part for GPU/ASIC makers, not a chassis component; if it ships, it strengthens the GPU baseline's capacity per dollar (FLINT simulates 2.2× decode throughput per GPU) [paper].
- **Industry practice puts SSD under KV only for reuse of idle-session/prefix KV**, loaded during prefill (CachedAttention, Mooncake, LMCache, NVIDIA Dynamo G3, DeepSeek 3FS); no production system reads NAND inside a decode step [paper, vendor spec].
- **Edge flash-inference results (LLM in a flash, PowerInfer-2, Cambricon-LLM) do not transfer**: they rely on batch-1 activation sparsity or custom in-flash compute, and report a few to ≈10 tokens/s for one user [paper].
- **Recommendation:** model NAND as capacity only (model images, idle-session KV), and carry an "SLC-in-the-loop" design only as a sensitivity case with explicit read-disturb lifetime accounting.

## Per-work notes

### 1. SanDisk High Bandwidth Flash (HBF), with SK hynix (2025–2026)

**What was proposed.** HBF stacks NAND dies with through-silicon vias on a base die, the way HBM stacks DRAM, and attaches the stack to a GPU or ASIC package so it can serve read-mostly data (model weights, possibly precomputed KV) at near-HBM bandwidth with many times HBM's capacity. SanDisk announced it at its February 2025 investor day. In August 2025 SanDisk and SK hynix signed a memorandum of understanding to standardise it. In February 2026 they opened an Open Compute Project (OCP) workstream, and in August 2026 they published the first open specification through OCP. Google and Tenstorrent joined during standardisation [press, src 4].

**Hardware and headline numbers (all vendor targets, none measured by a third party).**
- Generation 1: 16 stacked 256 Gb NAND dies, 512 GB per stack, up to 1.6 TB/s read bandwidth per stack [press citing SanDisk fact sheet, src 3, 5]. Generations 2 and 3 target more than 2 TB/s and 3.2 TB/s [press, src 3, 6].
- OCP spec (August 2026): 8-high and 16-high stacks, up to 512 GB per stack, three bandwidth grades from 0.4 to 3.0 TB/s, UCIe host interface ("xPU-HBF"), plus reliability, packaging and a software guide for reads and writes [press, src 4]. Neither the spec coverage nor any source I found gives read latency, endurance, or power.
- Positioning: "comparable bandwidth to HBM" with "8–16× the capacity of HBM at a similar cost" [vendor spec via press, src 1, 2]. SanDisk does not expect a power or price premium over HBM [press, src 3]. A SanDisk example pairs 2 HBM stacks plus 6 HBF stacks for 3.12 TB per accelerator [press, src 3].
- How bandwidth is achieved: each die is divided into many independently addressed sub-arrays read in parallel, with a re-architected internal read path to hide latency ("multi-array parallelism") [press, src 6 search summary; I did not see SanDisk's slide itself].
- Timeline: the August 2025 plan was first samples in the second half of 2026 and first inference devices in early 2027 [press, src 2]. At the August 2026 investor day SanDisk showed a taped-out die and listed "first HBF inference product samples: 2027"; analyst notes (Mizuho, Goldman Sachs, reported by TrendForce) put mass production in 2028 [press, src 7]. The schedule has slipped about half a year.

**Evaluation method.** None public beyond vendor claims and an unspecified SanDisk simulation reported as 12.8 TB/s and 4 TB per GPU (8 stacks × 1.6 TB/s, 8 × 512 GB) [press, src 6].

**Inflating assumptions.** (a) Bandwidth is per stack at package level, reached only with thousands of sub-arrays in flight; the per-access latency (microseconds, not tens of nanoseconds) is not disclosed [press, src 3]. (b) Writes are slow and wear the cells; The Register notes that swapping HBM for HBF "(probably) wouldn't perform very well" and would wear out quickly, so HBF is a read tier next to HBM, not a replacement [press, src 3]. (c) No GPU vendor has committed publicly [press, src 2]. (d) Endurance and read-disturb qualification are still ahead [press, src 7].

**Implication for us.** HBF is the strongest public signal that a NAND read path can be engineered for weight streaming at TB/s, but it is a co-packaged, TSV-stacked part sold to accelerator makers, not something a chassis built from contemporary parts can buy in 2026–2027. It is also a threat: if GPU makers adopt it by 2028, the GPU baseline gets cheap capacity for weights and our capacity argument weakens. For our design the relevant lesson is the architecture (many small independent arrays, wide internal parallelism, read-only placement), which a commodity ONFI/Toggle NAND package does not expose.

### 2. Cambricon-LLM (Yu et al., MICRO 2024)

**What was proposed.** A chiplet system for on-device 70B inference: an NPU chiplet plus a NAND flash chiplet that has a small compute core per die. Matrix-vector products (GeMV) are split: a fraction α = tR/(tR + t_rc) runs inside flash on data just read into the page buffer, the rest is shipped over the channels to the NPU. Weights never leave flash; the KV cache lives in LPDDR5X DRAM (about 700 MB for 70B at 1,000 tokens) [paper, src 8].

**Hardware assumed.** Three flash configurations with 8, 16 and 32 channels and 2, 4 and 8 chips per channel; 2 dies per chip, 2 planes per die, 16 KB pages, tR = 30 µs, channel bus 8 bit at 1,000 MT/s (about 1 GB/s per channel). NPU: 16×16 systolic array at 1 GHz, quoted as 2 TOPS. The in-flash compute core adds 1.2 % area and 4.5 % power (synthesised at TSMC 65 nm) [paper, src 8].

**Evaluation method.** Simulation: SSDsim extended with a read-compute command, a cycle-level C model of the NPU, RTL synthesis of the core. No silicon [paper, src 8].

**Headline numbers.** 3.44 tokens/s for 70B and 36.34 tokens/s for 7B (INT8), 22–45× faster than FlexGen's SSD offload; OPT-66B on the largest configuration 2.59 tokens/s [paper, src 8]. Raw NAND bit error rate of new 3D TLC about 1×10⁻⁴, aged chips above 1×10⁻²; without protection, accuracy collapses above about 1×10⁻⁵ BER, so the paper adds on-die ECC that duplicates the top 1 % outlier weights per page [paper, src 8].

**Inflating assumptions.** Batch size 1 (one phone user); the flash is a custom part with logic in each die; the largest configuration has 32 × 8 × 2 = 512 dies (1,024 planes), far more parallelism than a phone package. Internal read bandwidth of that configuration is about 1,024 planes × 16 KB / 30 µs ≈ 560 GB/s [estimate, from the paper's parameters], yet the result is only about 3.44 × 70 GB ≈ 240 GB/s of effective weight reads [estimate].

**Implication for us.** It confirms the physics: to stream a 70 GB model at even a few tokens per second one needs hundreds of dies reading in parallel, and the interface (channels) rather than the array is the bottleneck unless compute moves into the die. It also shows that weights in NAND need extra ECC for outliers. Batch 1 means the result says nothing about the high-batch decode the B300 runs.

### 3. LLM in a flash (Alizadeh et al., Apple, ACL 2024; arXiv December 2023)

**What was proposed.** Run models up to twice the available DRAM by keeping roughly half the model (attention, embeddings) in DRAM and streaming only the feed-forward neurons predicted to fire. Techniques: a low-rank sparsity predictor, "windowing" (keep neurons used by the last k = 4–5 tokens in DRAM), and row-column bundling (store the up-projection column next to the down-projection row to double the read chunk) [paper, src 9].

**Hardware.** Apple M1 Max (1 TB SSD), M2 Ultra, and a Linux box with an RTX 4090. Measured flash read throughput: 6.10 GB/s for large dense reads, 1.25 GB/s for sparse small reads, 2.25 GB/s with bundling; the paper notes usable throughput needs reads of 32 KiB or larger across multiple threads [paper, src 9].

**Headline numbers.** OPT-6.7B per-token latency: CPU 3,182 → 669 ms, GPU 2,218 → 84 ms (4–5× and 20–25× over naive loading) [paper, src 9].

**Inflating assumptions.** Relies on about 95–97 % activation sparsity of ReLU-family FFNs (OPT, ReLU-fied Falcon); Phi-2 was less sparse and needed 65 % of the model in memory. Batch size 1 only; the baseline is the "best theoretical" naive read [paper, src 9].

**Implication for us.** Activation sparsity collapses with batch: at batch 64 the union of active neurons approaches the whole matrix, so these gains disappear in server decode. The useful data point is the small-read penalty: dense 6.1 GB/s fell to 1.25 GB/s with small scattered reads on a consumer SSD.

### 4. FlexGen (Sheng et al., ICML 2023)

**What was proposed.** A throughput-oriented offloading engine for one commodity GPU: weights, activations and KV cache are spread across GPU, CPU DRAM and disk according to a linear-programming policy, with 4-bit compression of weights and KV. Zig-zag block scheduling reuses each weight load over a very large effective batch [paper, src 10; abstract only for numbers].

**Headline.** OPT-175B on one 16 GB GPU at 1 token/s total throughput with effective batch 144 [paper, src 10; from abstract].

**Inflating assumptions / implication.** 1 token/s aggregated over 144 sequences is about 144 s per token per user. FlexGen demonstrates that SSD offload trades per-user speed for throughput almost without limit; it is the opposite of our requirement of matched time per output token. It is the baseline every flash paper beats (Cambricon-LLM: 22–45×).

### 5. PowerInfer-2 (Xue et al., SJTU, arXiv June 2024)

**What was proposed.** Smartphone inference that splits FFN work into "neuron clusters": hot clusters stay in DRAM and run on the NPU, cold neurons are fetched from UFS flash and run on CPU cores, with a neuron-cluster-level pipeline that overlaps I/O and compute [paper, src 11].

**Hardware.** OnePlus 12 (Snapdragon 8 Gen 3, UFS 4.0, 24 GB DRAM). Measured UFS 4.0: 450 MB/s sequential at 4 KB rising to 4 GB/s at 512 KB; 3.5 GB/s random at 512 KB; about 1.08 GB/s random 4 KB on a big core; below 850 MB/s once the random range grows to 512 MB [paper, src 11].

**Headline.** TurboSparse-Mixtral-47B (about 3 B active parameters per token): 11.68 tokens/s with all 19 GB available, 9.96 tokens/s with half the FFN weights offloaded to flash; up to 27.8× over llama.cpp and 3.84× average over a reimplementation of LLM-in-a-flash. With only 1.8 % of FFN weights cached it falls to 2.13 tokens/s [paper, src 11].

**Inflating assumptions.** Requires sparsified models (TurboSparse ReLU fine-tunes); SiLU models get "more modest" gains; batch sizes 1–4; P99 per-token latency 40.9 % above the mean [paper, src 11].

**Implication for us.** Same lesson as LLM-in-a-flash: these wins depend on batch-1 activation sparsity. The small-read collapse (4 KB reads give about one tenth of 512 KB bandwidth) is a device-physics constraint we must design around: NAND wants large, page-aligned, highly parallel reads.

### 6. InstInfer (Pan et al., arXiv September 2024)

**What was proposed.** Move decode-phase attention and the KV cache into computational storage drives (CSDs), so the KV cache is read over the drive's internal flash channels instead of across PCIe. A flash-aware attention engine on the drive's FPGA, an optional sparse-attention filter (SparF, 1/8 compression, top-k tokens) and GPU-to-drive peer-to-peer transfers [paper, src 12].

**Hardware.** Prototype on a Daisyplus OpenSSD (Xilinx ZU17EG, 4 flash channels, 64 GB, PCIe Gen3 x4). The throughput results come from an *emulated* drive (NVMeVirt) with 8 channels at 1.4 GB/s each, 11.2 GB/s internal bandwidth, 4 KB page layout. Workload OPT-13B FP16 on one A6000, 1,024 input and 1,024 output tokens, batch 4–256 [paper, src 12].

**Headline.** Up to 11.1× throughput over FlexGen; versus DeepSpeed's peak only +4.6 % at batch 256; KV access still 76–81 % of decode latency [paper, src 12].

**Inflating assumptions.** The baseline (FlexGen SSD offload) is very weak; internal bandwidth is emulated; write endurance of KV appends is not discussed (new KV is buffered in drive DRAM and flushed in block-sized writes) [paper, src 12].

**Implication for us.** Putting *live* KV in NAND is plausible only with compute next to the flash channels and with sparse attention, and even then attention reads dominate time per token. A drive with about 11 GB/s internal bandwidth is two orders of magnitude short of a GPU's 8 TB/s HBM per device. KV appends during decode also mean NAND writes every step, which collides with endurance (section 11).

### 7. KV-cache tiers on SSD in production serving systems

These systems all use SSD for *reuse of finished KV* (prefix caching across turns and requests) to skip prefill, not for reads inside a decode step.

- **CachedAttention / AttentionStore (Gao et al., USENIX ATC 2024).** Saves a session's KV when it goes idle and reloads it, layer by layer and overlapped with prefill, when the conversation resumes; decouples positional encoding so truncated contexts stay valid. Testbed 4×A100-80GB, 128 GB DRAM, 10 TB SSD ("less than 5 GB/s"). Hit rates 71–90 %; time to first token down by up to 87 %, prefill throughput up to 7.8×, end-to-end cost down up to 70 % [paper, src 13]. The saved KV is read during **prefill**; decode writes new KV back asynchronously to host memory [paper, src 13].
- **Mooncake (Kimi / Moonshot AI, FAST 2025).** A KV-centric disaggregated architecture that pools the CPU, DRAM, SSD and RDMA resources of the GPU cluster into a distributed KV cache; RDMA up to 800 Gb/s per node. Up to 525 % throughput in simulation, about 75 % more requests on real Kimi traffic. The paper gives no SSD capacity, bandwidth or share of the cache on SSD; even with infinite capacity the LRU hit rate on the trace is about 51 % [paper, src 14].
- **LMCache (Cheng et al., arXiv October 2025).** An open KV layer for vLLM and SGLang with tiers in CPU memory, local disk, remote disk and Redis; batched, pipelined I/O with chunks larger than the engine page; up to 15× throughput on multi-round QA and document analysis [paper, src 15; abstract only].
- **NVIDIA Dynamo KV Block Manager (KVBM).** Four tiers: G1 GPU, G2 pinned host memory, G3 local NVMe SSD, G4 remote or network storage, moved by NIXL, with GPUDirect Storage "when available". Blocks on disk are "onboarded" back into GPU memory before use; nothing in the design document reads SSD KV inside a decode step, and the page gives no performance numbers [vendor spec, src 16].
- **DeepSeek 3FS.** A disaggregated file system on NVMe SSDs and RDMA; 180 storage nodes × 16 × 14 TiB SSDs and 2×200 Gb/s InfiniBand reached about 6.6 TiB/s aggregate read; its KVCache client reads up to 40 GiB/s per client node (1×400 Gb/s NIC), described as "a cost-effective alternative to DRAM-based caching" [vendor spec, src 17].

**Implication for us.** The industry already treats SSD as the cold tier for KV, but on the prefill/time-to-first-token path, where a few GB/s per node is enough because each byte is read once per turn. The decode path, which reads the whole live KV every step, stays in HBM in all of these systems. Our chassis can copy this pattern (SSD/NAND for idle-session KV) but it gives no evidence that NAND can serve decode-step reads.

### 8. NAND for Mixture-of-Experts expert weights (2025–2026)

- **"SSD Offloading for LLM Mixture-of-Experts Weights Considered Harmful in Energy Efficiency" (Kyung, Yun, Ahn, Seoul National University, arXiv August 2025).** Analytical/simulation study on a DGX H100-like node. Assumes flash array read energy 102.4 pJ/bit (110.8 pJ/bit for the whole SSD path) versus HBM 4.2 pJ/bit. DeepSeek-R1 with experts on SSD costs about 4.9× more energy per token than HBM (4.7–9.8× across batch sizes; Mixtral 3.8–12.5×), and SSD reads become about 80 % of energy per token at batch 1,024. Flash read energy would have to fall about 10× (to about 10 pJ/bit) before SSD-resident experts break even, and then mainly at batch below 3 [paper, src 18]. *This is the single most damaging result for our NAND tier.*
- **FlashMoE (arXiv January 2026).** Edge MoE (OLMoE-1B-7B, Qwen3-30B-A3B) on an RTX 5070 Ti with a 7.4 GB/s PCIe 5 SSD, cold experts on SSD with a learned cache policy; up to 2.6× over existing MoE systems but only 7–22 % faster decode than LRU; one expert load "takes roughly 3 ms" [paper, src 19].
- **FLINT (Huawei Switzerland, Huawei, ETH Zürich, HUST; arXiv August 2026).** Weights in HBF stacks next to a B200-class GPU, KV and activations in HBM. Assumed device: SLC, tR = 2 µs, 4 KB page, 32 planes/die, 16 dies/stack, about 2 GB/s per plane, 1 TB/s and 512 GB per stack, read-disturb threshold 10⁶ page senses per block, 10⁵ P/E cycles, 54.2 ms per block refresh. Adds a burst-buffer controller (2 MB bursts = one 4 KB slice from each of 512 planes), "phantom-plane" refresh that rewrites blocks off the read path, and a read-only FTL. Trace-driven simulation on DeepSeek-V3/V4-Pro, Qwen3-235B, Llama-4 Maverick, Kimi K2 and Llama 3.1-405B at batch 1–64 and up to 128K context: 2.2× decode throughput per GPU over HBM-only multi-GPU sharding, meets a 50 ms TPOT target with 3.1× fewer packages [paper, src 20]. **Lifetime:** "A block that corrupts within 25 seconds without refresh" survives on average 29 days at 10⁵ P/E cycles (7–33 days for MoE, 1.0 year for dense Llama), 0.8 years at 10⁶, 8.0 years at a projected 10⁷ [paper, src 20]. Note the vendors "have not yet published an HBF endurance figure" [paper, src 20].
- **FlashAccel (arXiv July 2026).** HBF integrated with HBM GPUs (six HBF stacks per GPU), layouts for weights and KV; 2.49× throughput per GPU and 1.93× energy efficiency over HBM-only at a 100 ms latency limit [paper, src 21; abstract only]. A search snippet attributes to it SLC endurance of about 100K P/E cycles and up to 50× more with relaxed retention [press/search snippet, src 21; not verified in full text].
- **KVNAND (arXiv December 2025)** and **Synapse (arXiv November 2026)** were found by search only; KVNAND argues weights written once leave P/E margin for read-reclaim while in-flash KV adds both P/E cycles and accumulated reads; Synapse proposes per-wordline read counters that gate reads near the limit [search snippets only, src 22, 23; not read].

**Implication for us.** The best-case studies (FLINT, FlashAccel) all assume SLC NAND with a 1–2 µs read, 4 KB pages, 32 planes per die and a custom wide interface, i.e. HBF, not catalogue NAND. Even then, weight streaming wears out commodity-endurance SLC in about a month because of read-disturb refresh. The energy study says NAND weight reads cost about 25× HBM per bit (102 vs 4.2 pJ/bit).

### 9. "Flash for AI inference" SSD and memory-tier announcements (2025–2026)

- **Kioxia Super High IOPS SSD / GP series, with NVIDIA "Storage-Next".** Kioxia targets 100 million random 512-byte read IOPS per drive for GPU-initiated access (NVIDIA's BaM, Big Accelerator Memory); an emulator exceeded 107 MIOPS versus about 13 MIOPS for a conventional SSD in the same emulator; first GP generation sampling late 2026 on PCIe 6.0, a second around 2027 on PCIe 7.0 [vendor spec, src 24]. GP2 (announced 26 November 2026): XL-FLASH generation 3, over 18 MIOPS at 512 B, up to 28 GB/s sequential read (PCIe 6.0 x4, expected), up to 50 drive writes per day, evaluation samples by end of 2027 [vendor spec, src 25]. Press reports NVIDIA wants about 100 MIOPS per drive and two such drives per GPU [press, src 26].
- **SK hynix AIN family (OCP Global Summit, October 2025).** AIN P (performance; about 50 MIOPS samples on PCIe 6.0, up to 100 MIOPS by 2027), AIN D (dense QLC), AIN B (bandwidth; HBF-based) [press, src 27]. Tom's Hardware notes a PCIe 6.0 x4 link (about 31 GB/s) cannot physically carry 100 M × 512 B ≈ 48–51 GB/s [press, src 27].
- **Samsung Z-NAND revival (August 2025).** Next-generation Z-NAND with GPU-Initiated Direct Storage (GIDS), target "up to 15×" the performance of conventional NAND (DigiTimes via Tom's Hardware); a reported 80 % power saving has no primary source [press, src 28]. TrendForce reported a "zHBM" successor for FMS 2026 [press, src 28]. The original Z-NAND (2018) had tR = 3 µs versus 45–60 µs for Samsung TLC, 2–4 KB pages, and 12–20 µs drive-level random read [press/vendor brochure, src 29].
- **Micron (public material only).** 9550 (PCIe Gen5): 14 GB/s sequential read, 3.3 MIOPS random read, 3.2–30.72 TB [vendor spec, src 30]. 9650 (PCIe Gen6): up to 28 GB/s sequential read, 5.5 MIOPS 4 KB random read, 6.4–30.72 TB, G9 TLC with six planes and 3.6 GB/s I/O per die; Micron lists "key value caches" among target workloads without a performance claim [vendor spec, src 31].

**Implication for us.** The IOPS race is about *small random* reads (512 B–4 KB) for embeddings, vector search and sparse KV fetches by GPUs, not about streaming weights. For weight streaming the relevant number is sequential bandwidth per drive (14 GB/s Gen5, 28 GB/s Gen6), which sets how many drives a NAND tier needs (section 11).

### 10. Device physics: public numbers

| Medium | Read latency tR | Page | Planes/die | Array read per plane (page/tR) | Interface per channel | P/E endurance | Read-disturb limit | Source |
|---|---|---|---|---|---|---|---|---|
| Commodity 3D TLC (2019 reference) | ≈50 µs | 16 KB [estimate: typical, see note] | 4 (Kioxia BiCS10) / 6 (Micron G9) | ≈0.33 GB/s | 3.6 GB/s (Micron G9), 4.8 GB/s (Toggle DDR6.0, BiCS10) | ≈3,000 (some 4,000+) | MLC: 100K reads (first gen) down to 20K (modern MLC); TLC not found, assume lower | [vendor spec] src 32, 33, 34, 35; [press] src 36; [paper] src 37 |
| Kioxia BiCS10 1 Tb TLC (ISSCC 2025) | ≈40 µs [estimate: "4 µs = 10 % improvement"] | n/s | 4 | ≈0.4 GB/s at 16 KB [estimate] | 4.8 Gb/s per pin | n/s | n/s | [vendor spec] src 34 |
| Samsung TLC (2018 table) | 45–60 µs | 16 KB | n/s | ≈0.3 GB/s | n/s | n/s | n/s | [press] src 29 |
| pSLC mode of 3D TLC | n/s (faster than TLC) | as TLC | as TLC | – | as TLC | 30,000 (older) to 100,000 (current) claimed; Kioxia: "up to 10×" TLC; half the density of MLC/TLC base | n/s | [vendor] src 36, 38 |
| SLC (as assumed by FLINT for HBF) | 1–2 µs (2 µs used) | 4 KB | 32 | ≈2 GB/s | custom wide (HBF) | 10⁵ (commodity floor) | 10⁵–10⁶ page senses per block (10⁶ used) | [paper] src 20 |
| Kioxia XL-FLASH gen 1/2 (SLC; gen 2 MLC-capable) | < 5 µs | 4 KB | 16 | ≈0.8 GB/s at 5 µs [estimate] | "standard interface" | n/s | n/s | [vendor spec] src 32, 39 |
| Kioxia XL-FLASH gen 3 (prototype, Nov 2026) | 3 µs average (< 1/10 of BiCS8 TLC) | n/s | n/s | ≈1.4 GB/s if 4 KB [estimate] | n/s | "higher than typical NAND" | n/s | [vendor spec] src 41 |
| Samsung Z-NAND gen 1 (2018) | 3 µs tR; 12–20 µs drive random read | 2–4 KB | n/s | ≈0.7–1.4 GB/s [estimate] | n/s | n/s | n/s | [press/vendor] src 29 |
| HBF gen 1 (target) | "microseconds" | n/s | "many" sub-arrays | – | UCIe; 1.6 TB/s per 16-die stack ⇒ 100 GB/s per die [estimate] | not published | not published | [press] src 3, 4, 20 |
| SSD path energy | – | – | – | – | – | – | – | Flash read 102.4 pJ/bit vs HBM 4.2 pJ/bit [paper] src 18 |

n/s = not stated in the public source I read. Page size for commodity TLC: Cambricon-LLM assumes 16 KB [paper, src 8] and InstInfer says typical SSD pages are 4–16 KB [paper, src 12]; I found no current vendor datasheet stating it, so 16 KB is an [estimate]. Interface: JEDEC JESD230G (November 2024) raised the NAND interface ceiling to 4,800 MT/s and added a separate command/address bus [vendor spec, src 42]; an 8-bit channel at 4.8 GT/s is ≈4.8 GB/s [estimate].

### 11. First-pass arithmetic: what does 1 TB/s from NAND take? [estimate throughout]

**Little's law.** Bytes in flight = bandwidth × latency. To sustain 1 TB/s:
- TLC, tR ≈ 50 µs (plus ≈10–20 µs transfer and ECC, call it 60–70 µs): 1×10¹² B/s × 65×10⁻⁶ s ≈ **65 MB in flight ≈ 4,000 concurrent 16 KB page reads**.
- SLC/XL-FLASH-class, tR ≈ 3 µs (plus ≈3 µs transfer): 1×10¹² × 6×10⁻⁶ ≈ **6 MB in flight ≈ 1,500 concurrent 4 KB reads**.

**Dies needed (array-limited).** Per-die array rate = planes × page / tR.
- TLC, 4 planes × 16 KB / 50 µs = 1.31 GB/s per die → **≈760 dies** for 1 TB/s; 6 planes → 1.97 GB/s → **≈510 dies**.
- XL-FLASH gen 1/2, 16 planes × 4 KB / 5 µs = 13 GB/s per die array rate — but the die's interface (≤4.8 GB/s per channel) becomes the limit, so the count is set by channels.

**Channels needed (interface-limited).** At 4.8 GB/s per 8-bit channel and ≈75 % bus efficiency (protocol, ECC parity, command overhead) ≈3.6 GB/s usable: **≈280 channels** for 1 TB/s. With TLC, 760 dies over 280 channels is ≈3 dies per channel, a normal SSD topology (a 16-channel controller with 2–4 dies per channel).

**In drives.** 1 TB/s ÷ 14 GB/s (Gen5, Micron 9550) ≈ **72 drives**; ÷ 28 GB/s (Gen6, Micron 9650 or Kioxia GP2) ≈ **36 drives** and 36 × 4 = 144 PCIe 6.0 lanes. 36 E1.S/E3.S drives fit in 1–2 rack units, at roughly 25 W each [vendor spec for the 7600 class, src 31] ≈ **0.9 kW**. Energy cross-check: 8×10¹² bit/s × 102.4 pJ/bit ≈ **0.82 kW** for flash reads alone [paper energy figure, src 18] versus 8×10¹² × 4.2 pJ/bit ≈ 34 W for the same bytes from HBM. The two estimates agree: **NAND streaming costs about 0.8–0.9 kW per TB/s**.

**Against the baseline.** An HGX B300 has 8 × 8 TB/s = 64 TB/s of HBM bandwidth and 8 × 288 GB = 2.3 TB of HBM3e [vendor spec / press, src 43, 44]. Matching 64 TB/s with Gen6 SSDs would take ≈2,300 drives and ≈52–58 kW of read power; with bare TLC dies, ≈49,000 dies. **NAND cannot be the main bandwidth tier for decode at B300 scale.** It can only be a capacity tier whose bandwidth share is small. If NAND supplies a fraction f of the bytes read per decode step and the rest comes from DRAM, then to keep time per token unchanged NAND must deliver f × (total bytes per step) in the same step time; at f = 5 % of 64 TB/s that is 3.2 TB/s ≈ 115 Gen6 drives and ≈2.7 kW — already a large share of a chassis.

**Latency is not the binding constraint — the hypothesis survives here.** A 30 ms decode step over ≈60–80 layers leaves ≈0.4–0.5 ms per layer; a 60–70 µs NAND read fits if reads are issued ahead (weights are known in advance). The exception is MoE expert selection, which is known only after the router of that layer runs: one serialized NAND read per MoE layer adds ≈60–100 µs × ≈58–61 MoE layers ≈ **4–6 ms per token** with die-level access, and far more through a full SSD software stack (FlashMoE reports ≈3 ms to load one expert from a consumer SSD [paper, src 19], which over 58 layers would be ≈170 ms). So for MoE the latency hypothesis holds only for raw-die or HBF-class access with deep prefetching, not for NVMe drives behind a file system.

**Read-disturb kills streaming weights from NAND (the decisive constraint).** Each decode step reads every weight page once (dense model, or MoE at server batch — see below). Read-disturb is counted per block, per page sense, regardless of batch. With FLINT's SLC parameters (1,024 pages per block, threshold 10⁶ senses): a block is due for refresh after 10⁶ / 1,024 ≈ 977 steps; at 30 steps/s that is **≈33 s**. Each refresh costs one P/E cycle. With 10⁵ P/E cycles: 10⁵ × 33 s ≈ 3.3×10⁶ s ≈ **38 days of life**. FLINT's own simulation gives **29 days** on average (7–33 days for MoE models) [paper, src 20]. For TLC (P/E ≈3,000; read-disturb threshold at most tens of thousands of reads, the 20K MLC figure being optimistic for TLC): with ≈1,000–2,000 pages per block, refresh every ≈10–20 steps (under 1 s) and a life of **under an hour** [estimate]. Mitigations scale badly: lifetime grows linearly with replicated capacity (R copies serving alternate steps give R× lifetime for R× NAND) or with an unproven 10⁶–10⁷ P/E SLC. The only public data point that avoids this — 10⁷ P/E giving ≈8 years — is a projection, and "vendors have not yet published an HBF endurance figure" [paper, src 20].

**"Cold MoE experts" are not cold at server batch.** DeepSeek-V3/R1 routes each token to 8 of 256 experts per layer. At batch B, the probability an expert receives no token in a step is (1 − 8/256)^B: at B = 64, 13 %; at B = 256, 0.03 % [estimate]. So at the batches a B300 runs, almost every expert is read every step, and the NAND tier sees the full read-disturb rate above. Cold experts exist only at small batch (edge, PowerInfer-2, FlashMoE), which is not our regime — unless expert-level skew in real traffic is extreme; FLINT reports the most-read block refreshes 1.1–7.9× more often than average [paper, src 20], i.e. skew makes wear worse, not better.

**KV cache in NAND.** Writes: a Llama-3-70B-class model with grouped-query attention stores 2 × 80 layers × 8 KV heads × 128 × 2 bytes ≈ 320 KB per token at FP16 [estimate]. At batch 256 × 30 tokens/s ≈ 7,700 tokens/s → ≈2.5 GB/s of appends ≈ 216 TB/day. On 10 TB of TLC at 3,000 P/E (30 PB total writes, ignoring write amplification) that is ≈**140 days**; on 10 TB of SLC at 10⁵ P/E, ≈12 years. Writes are therefore survivable on SLC, but live KV is read in full every step, so it suffers the same read-disturb refresh as weights, and the refresh rewrites add to the write load. Idle-session KV (the CachedAttention/Mooncake/Dynamo G3 use) is read once per turn and is a good fit for NAND.

## Implications and threats for the decode chassis

1. **Latency is not what breaks NAND; bandwidth density, energy and read-disturb are.** The hypothesis that tens-of-microsecond reads are harmless at tens-of-millisecond decode steps is supported for prefetchable weight streams (section 11). It fails for serialized MoE expert fetches through an NVMe stack (milliseconds per layer). It is irrelevant to the three binding limits: (a) ≈0.8–0.9 kW per TB/s of NAND read [estimate, from src 18 and drive power], about 25× HBM per bit; (b) ≈36 Gen6 drives per TB/s, so NAND can supply only a few TB/s per chassis against the B300's 64 TB/s; (c) read-disturb refresh that wears commodity-endurance SLC out in about a month when weights are streamed every step [paper, src 20; estimate].
2. **Recommended placement for the model.** Treat NAND as *capacity-only*: model images and checkpoints, idle-session KV (prefix/turn reuse, as CachedAttention, Mooncake, LMCache, Dynamo G3 and 3FS do), and genuinely cold data read far less often than once per step. Do not count NAND bandwidth toward decode-step bandwidth in the baseline design. Record this as an agent decision with the read-disturb arithmetic as the reason.
3. **If we want a NAND-in-the-loop variant, model it with these parameters:** SLC/XL-FLASH-class tR 3–5 µs, 4 KB pages, 16–32 planes, ≤4.8 GB/s per channel, 0.8–0.9 kW per TB/s, 10⁵ P/E, read-disturb 10⁵–10⁶ senses per block, and a lifetime constraint that bytes streamed per step × steps per second × service life ≤ capacity × P/E × (read-disturb threshold / pages per block) [estimate]. Include it as a sensitivity case, not the main design.
4. **Threat from the GPU side: HBF.** If HBF arrives (samples 2027, volume 2028 per analysts [press, src 7]), a GPU package gains ≈512 GB per stack at 1.6 TB/s for weights, making 4 TB per GPU plausible [press, src 6]. FLINT simulates 2.2× decode throughput per GPU and 3.1× fewer packages with HBF [paper, src 20]. That attacks our main argument (capacity per dollar) directly, though HBF's own endurance problem (29 days at 10⁵ P/E in FLINT's model) applies to it too. Our comparison should state which year's GPU it is against and include an "HBF-equipped GPU" sensitivity in 2028.
5. **Threat from MoE batch statistics.** "Cold experts on flash" is an edge-device idea. At server batch nearly every expert is touched every step (section 11), so expert offload to NAND buys capacity only by giving up batch, which is the GPU's main lever for throughput.
6. **Small reads are expensive on NAND.** Measured consumer-flash bandwidth fell from 6.1 GB/s (dense) to 1.25 GB/s (sparse small reads) [paper, src 9] and from 4 GB/s (512 KB) to 0.45 GB/s (4 KB sequential) [paper, src 11]. Any KV layout in NAND must use large page-aligned runs; sparse attention (InstInfer's SparF) fights this.
7. **Accuracy risk.** Raw TLC bit error rates of 10⁻⁴ (new) to 10⁻² (aged) would destroy model accuracy without strong ECC; LLMs degrade beyond ≈10⁻⁵ unprotected [paper, src 8]. Controllers normally correct this, but any design that computes on raw page buffers (in-flash compute) must budget for it.
8. **Cost lever that does survive.** NAND remains far cheaper per byte than DRAM (prices belong to the pricing cluster and `assets/prices.csv`), so a NAND tier for idle-session KV can raise prefix-cache hit rates and cut prefill cost (up to 70 % end-to-end in CachedAttention [paper, src 13]). This benefits the GPU baseline equally, so it does not differentiate our chassis unless our chassis has a cheaper path from NAND to DRAM than the GPU server's PCIe-to-HBM path.

## Sources

Access date for all: 2026-12-04. "Search summary only" means I saw a search-engine summary of the page, not the page itself; numbers from those should be rechecked before they go on a slide.

1. SanDisk press release, "Sandisk to Collaborate with SK hynix to Drive Standardization of High Bandwidth Flash Memory Technology", August 2025. https://www.nasdaq.com/press-release/sandisk-collaborate-sk-hynix-drive-standardization-high-bandwidth-flash-memory (search summary only)
2. Blocks & Files, "Sandisk and SK hynix working to standardize High Bandwidth Flash", 2025-08-07. https://www.blocksandfiles.com/ai-ml/2025/08/07/sandisk-and-sk-hynix-working-to-standardize-high-bandwidth-flash/1587711
3. T. Mann, "GPUs could explode to multiple TB with new storage-inspired memory tech", The Register, 2026-07-30. https://assets.theregister.com/2026/07/30/202619/
4. StorageReview, "High Bandwidth Flash gets its first open spec: 512GB stacks and up to 3.0TB/s", 2026-08-04. https://www.storagereview.com/news/high-bandwidth-flash-gets-its-first-open-spec-512gb-stacks-and-up-to-3-0tb-s
5. M. S. Smith, "The Memory in Your Thumb Drive Could Fix AI's Big Problem", IEEE Spectrum, 2026-07-14. https://spectrum.ieee.org/high-bandwidth-flash
6. Tom's Hardware, "SanDisk's new HBF memory enables up to 4TB of VRAM on GPUs", February 2025. https://www.tomshardware.com/pc-components/dram/sandisks-new-hbf-memory-enables-up-to-4tb-of-vram-on-gpus-matches-hbm-bandwidth-at-higher-capacity (search summary only)
7. StorageReview, "Sandisk tapes out its first HBF memory die, targets 2027 for inference product samples", and TrendForce, 2026-08-14. https://www.storagereview.com/news/sandisk-tapes-out-its-first-hbf-memory-die-targets-2027-for-inference-product-samples ; https://www.trendforce.com/news/2026/08/14/news-sandisk-reportedly-tapes-out-first-hbf-product-targets-2027-samples-and-2028-production/ (search summary only)
8. Z. Yu et al., "Cambricon-LLM: A Chiplet-Based Hybrid Architecture for On-Device Inference of 70B LLM", MICRO 2024. https://arxiv.org/abs/2409.15654 (full text, HTML v1)
9. K. Alizadeh et al., "LLM in a flash: Efficient Large Language Model Inference with Limited Memory", ACL 2024. https://arxiv.org/abs/2312.11514 (full text, HTML v3)
10. Y. Sheng et al., "FlexGen: High-Throughput Generative Inference of Large Language Models with a Single GPU", ICML 2023. https://arxiv.org/abs/2303.06865 (abstract only)
11. Z. Xue et al., "PowerInfer-2: Fast Large Language Model Inference on a Smartphone", 2024. https://arxiv.org/abs/2406.06282 (full text, HTML v3)
12. X. Pan et al., "InstInfer: In-Storage Attention Offloading for Cost-Effective Long-Context LLM Inference", 2024. https://arxiv.org/abs/2409.04992 (full text, HTML v1, first 100k characters)
13. B. Gao et al., "Cost-Efficient Large Language Model Serving for Multi-turn Conversations with CachedAttention" (formerly AttentionStore), USENIX ATC 2024. https://arxiv.org/abs/2403.19708 (full text, HTML v3)
14. R. Qin et al., "Mooncake: A KVCache-centric Disaggregated Architecture for LLM Serving", FAST 2025. https://arxiv.org/abs/2407.00079 (full text, HTML v4)
15. Y. Cheng et al., "LMCache: An Efficient KV Cache Layer for Enterprise-Scale LLM Inference", 2025. https://arxiv.org/abs/2510.09665 (abstract only)
16. NVIDIA Dynamo documentation, "KVBM Design" (v1.3.0). https://docs.nvidia.com/dynamo/v1.3.0/design-docs/component-design/kvbm-design
17. DeepSeek, 3FS (Fire-Flyer File System) repository README. https://github.com/deepseek-ai/3FS
18. K. Kyung, S. Yun, J. H. Ahn, "SSD Offloading for LLM Mixture-of-Experts Weights Considered Harmful in Energy Efficiency", 2025. https://arxiv.org/abs/2508.06978 (full text, HTML v1)
19. "FlashMoE: Reducing SSD I/O Bottlenecks via ML-Based Cache Replacement for Mixture-of-Experts Inference on Edge Devices", 2026. https://arxiv.org/abs/2601.17063 (full text, HTML v1)
20. G. F. Oliveira et al. (Huawei, ETH Zürich, HUST), "FLINT: Efficiently Leveraging High Bandwidth Flash for Capacity-Scalable LLM Inference Acceleration", 2026. https://arxiv.org/abs/2608.25062 (full text, HTML)
21. X. Wang et al., "FlashAccel: Leveraging High-Bandwidth Flash (HBF) for High-Throughput LLM Inference", 2026. https://arxiv.org/abs/2607.10186 (abstract only; endurance figure from search snippet only)
22. "KVNAND: Efficient On-Device Large Language Model Inference Using DRAM-Free In-Flash Computing", 2025. https://arxiv.org/abs/2512.03608 (search snippet only)
23. "Synapse: An HBM-Coordinated HBF Near-Memory Computing Architecture for Pipelined Agentic AI Execution", 2026. https://arxiv.org/abs/2611.29901 (search snippet only)
24. Kioxia, "Super High IOPS SSD" insight page, April 2026. https://www.kioxia.com/en-jp/insights/super-high-iops-ssd-202604.html
25. Kioxia news, "KIOXIA GP2 Series SSD Delivers New Levels of Performance for GPU Memory Expansion", 2026-11-26. https://www.kioxia.com/en-jp/business/news/2026/20261126-2.html
26. Tom's Hardware, "Nvidia and Kioxia target 100 million IOPS SSD in 2027". https://www.tomshardware.com/tech-industry/nvidia-and-kioxia-target-100-million-iops-ssd-in-2027-33-times-more-than-existing-drives-for-exclusive-use-in-ai-servers (search summary only)
27. Tom's Hardware, "SK hynix unveils AI NAND strategy…", October 2025; SK hynix newsroom. https://www.tomshardware.com/pc-components/ssds/sk-hynix-unveils-ai-nand-strategy-including-gargantuan-petabyte-class-qlc-ssds-ultra-fast-hbf-and-100m-iops-ssds-also-in-the-pipeline ; https://news.skhynix.com/en/sk-hynix-presents-next-generation-nand-storage-product-strategy-at-ocp-2025/ (search summary only)
28. Tom's Hardware, "Samsung's revived Z-NAND targets 15x performance increase…", August 2025; TrendForce on zHBM. https://www.tomshardware.com/pc-components/storage/samsungs-revived-z-nand-targets-15x-performance-increase-over-traditional-nand-once-a-competitor-to-intels-optane-z-nand-makes-a-play-for-ai-datacenters (search summary only)
29. AnandTech, "The Samsung 983 ZET (Z-NAND) SSD Review: What Is Z-NAND?" and Samsung SZ985 brochure. https://www.anandtech.com/show/13951/the-samsung-983-zet-znand-ssd-review/2 ; https://download.semiconductor.samsung.com/resources/brochure/Brochure_Samsung_S-ZZD_SZ985_1804.pdf (search summary only)
30. Micron 9550 NVMe SSD product brief and technical product specification. https://in.micron.com/content/dam/micron/global/public/products/data-sheet/ssd/9550-nvme-ssd-tech-prod-spec.pdf (search summary only)
31. A. Toledo, "Micron G9 NAND-based SSDs set the pace for AI and cloud", Micron blog, 2025-07-29. https://www.micron.com/about/blog/storage/ssd/micron-g9-nand-based-ssds-set-the-pace-for-ai-and-cloud
32. Kioxia (Toshiba Memory) press release, "XL-FLASH" storage class memory, 2019-08-05. https://americas.kioxia.com/en-ca/business/news/2019/memory-20190805-1.html
33. Micron, "G9 QLC NAND" product page. https://www.micron.com/products/storage/nand-flash/qlc-nand/g9-qlc-nand
34. Kioxia R&D topic, "Development of a 1Tb 3b/Cell BiCS FLASH generation 10 product" (ISSCC 2025 paper 30.2, Yanagidaira et al.). https://www.kioxia.com/en-jp/rd/technology/topics/topics-83.html
35. Blocks & Files, "Kioxia and Sandisk sample shipping 332-layer 3D NAND", 2026-07-03. https://www.blocksandfiles.com/flash/2026/07/03/kioxia-and-sandisk-sample-shipping-332-layer-3d-nand/5266362 (search summary only)
36. Swissbit blog, "4 reasons to use industrial 3D TLC NAND flash as pseudo-SLC", 2023. https://www.swissbit.com/en/news/blog/4-reasons-to-use-industrial-3d-tlc-nand-flash-as-pseudo-slc (search summary only)
37. Y. Cai, Y. Luo, S. Ghose, O. Mutlu, "Read Disturb Errors in MLC NAND Flash Memory: Characterization, Mitigation, and Recovery", DSN 2015. https://arxiv.org/abs/1805.03283 (search summary only)
38. Kioxia, "pSLC for IoT Devices" tech brief. https://kioxia.com/content/dam/kioxia/en-us/business/memory/mlc-nand/asset/KIOXIA_pSLC_for_IoT_Devices_Tech_Brief.pdf (search summary only)
39. Kioxia, "XL-FLASH" product page. https://kioxia.com/en-jp/business/memory/xlflash.html
40. (unused)
41. Kioxia news, XL-FLASH generation 3 prototype, 2026-11-25. https://www.kioxia.com/en-jp/business/news/2026/20261125-1.html
42. JEDEC press release, "JEDEC Announces Enhanced NAND Flash Interface Standard With Increased Speeds and Efficiency" (JESD230G), 2024-11-18. https://www.businesswire.com/news/home/20241118637716/en/ (search summary only)
43. NVIDIA, HGX AI Factory reference architecture, components (B300: 288 GB HBM3e per GPU, 2.30 TB per node). https://docs.nvidia.com/reference-architectures/hgx-ai-factory/components (search summary only)
44. The Register, "Nvidia's Blackwell Ultra GPUs will have 288 GB of [HBM]" (8 TB/s), 2025-03-18. https://www.theregister.com/2025/03/18/nvidia_blackwell_ultra/ (search summary only)

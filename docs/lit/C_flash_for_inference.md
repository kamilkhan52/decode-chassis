# Literature cluster C: flash / NAND for LLM inference

Access date for all sources: 2026-12-04. Provenance tags: [paper], [vendor spec], [press], [estimate].
Vendor figures are **claims** unless stated otherwise. Status: IN PROGRESS (file created early; sections appended as sources are read).

## Summary

(pending)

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

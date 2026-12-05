# Literature cluster E: disaggregated prefill/decode serving, and public GPU decode baselines

Access date for all sources: 2026-12-04. Provenance tags: [paper], [vendor spec], [vendor claim], [benchmark], [press], [estimate].
Vendor performance figures are **claims** unless stated otherwise. Numbers in square-bracket references such as (S3) point to the numbered source list at the end.
Machine-readable Pareto points: `data/gpu_pareto_points.csv` (1,038 rows). Raw InferenceX API pulls used for this note: `data/external/inferencex_2026-12-04/` (three JSON files, 4 MB).

## Summary

1. **Disaggregated serving is the production norm for large models, and it has already been demonstrated with non-GPU decode workers.** DeepSeek, Kimi (Mooncake), SGLang, NVIDIA Dynamo and llm-d all split prefill and decode across machines and move the KV cache over RDMA (S1–S8). llm-d's P/D guide lists community-validated decode pools on non-NVIDIA accelerators (Rebellions NPU, Biren, Iluvatar, MetaX, Moore Threads, Hygon) using NIXL or Mooncake transfer (S8) [vendor claim]. A decode-only chassis therefore needs no new serving architecture. It needs a NIXL- or Mooncake-compatible RDMA endpoint and a scheduler plug-in.
2. **KV ingress bandwidth into a decode tier is modest for modern attention.** KV ingress = output tokens/s × (ISL ÷ OSL) × KV bytes per token. DeepSeek-V3 with MLA stores 35,136 B/token in FP8 [estimate; confirmed by the SGLang GB300 post (S11)], and Llama-3.1-70B stores 327,680 B/token in BF16 [estimate]. A chassis that matched a whole HGX B300 decode server on DeepSeek-R1 at 8k/1k and about 50 tok/s/user would ingest about 3–10 GB/s (25–83 Gb/s) [estimate]. Llama-70B with BF16 KV at the same ratio needs about 2.6 GB/s per 1,000 output tok/s [estimate]. One or two 200–400 Gb/s RDMA NICs per chassis cover this.
3. **The harder bandwidth problem is reading the KV cache, not receiving it.** At 50 tok/s/user and 8k context, each Llama-70B stream reads about 134 GB/s of BF16 KV (67 GB/s in FP8). Each DeepSeek-V3 stream reads about 14 GB/s of FP8 KV [estimate]. That is one to three DDR5 channels per user for Llama-70B, before any weight traffic. This is the per-user speed floor the hypothesis must survive.
4. **Per-user speed targets in practice span about 10 to 100+ tok/s/user.** DeepSeek's production average is 20–22 tok/s/user (S1) [vendor claim]. SGLang's 96-H100 deployment ran at an inter-token latency of about 100 ms (S2). Mooncake's real-trace experiment used a 100 ms time-between-tokens limit (S5) [paper], and DistServe's limits were 100–200 ms (S3) [paper]. MLPerf uses P99 TPOT limits of 200/40 ms for Llama-2-70B server/interactive, 80/15 ms for DeepSeek-R1 and 80/20 ms for gpt-oss-120b (S14) [benchmark]. InferenceX plots 20–200 tok/s/user, and SemiAnalysis treats 50–150 tok/s/user as the commercially relevant band (S12, S13).
5. **The GPU baseline is a moving target, and the strongest numbers come from disaggregated wide-expert-parallel deployments with multi-token prediction.** In InferenceX, DeepSeek-R1-0528 FP4 at 8k/1k on HGX B300 with Dynamo plus TensorRT-LLM reaches about 1,400 output tok/s per *decode* GPU at 47 tok/s/user without MTP. With MTP it reaches about 5,100 at 43 tok/s/user and 1,500 at 95 tok/s/user [benchmark]. In the 50–75 tok/s/user band, GB300 NVL72 is about 2.8–2.9× better per decode GPU without MTP, and 0.9–1.4× with MTP [estimate from benchmark data].
6. **MLPerf v6.0/v6.1 per-GPU numbers are high but measured at loose latency floors.** For DeepSeek-R1 Server (P99 TPOT ≤ 80 ms, i.e. ≥ 12.5 tok/s/user), HGX B300 reaches 8,846 tok/s/GPU (v6.1) and GB300 NVL72 8,064–8,517. For DeepSeek-R1 Interactive (≤ 15 ms, ≥ 66.7 tok/s/user), GB300 NVL72 reaches 3,481–3,612 tok/s/GPU (S14–S16) [benchmark]. The only B300 Interactive entry (617 tok/s/GPU, one third-party submitter) is not a credible best-case.
7. **For dense 70B models the GPU per-GPU batch at interactive speed is small.** InferenceX Llama-3.3-70B at 8k/1k and about 50 tok/s/user shows B200 FP4 at about 800 output tok/s/GPU (16 streams per GPU), and H200 FP8 at 200–340 (4–8 streams per GPU) [benchmark, 2025-10-29 software]. MLPerf v6.0 Llama-2-70B Interactive (≥ 25 tok/s/user floor) gives B300 8,841 tok/s/GPU [benchmark]. No InferenceX B300 Llama data exist.
8. **Implication for the comparison.** The fair GPU baseline for a decode-only chassis is *output tokens per second per decode GPU* in a disaggregated deployment, at matched per-user speed and matched ISL/OSL. InferenceX publishes exactly this metric, and it is now archived in our repo. Prefill GPUs are excluded from both sides. Their cost must still appear in a system-level total-cost comparison, together with the RDMA fabric both designs need.

## Part 1: disaggregated serving

### DistServe (OSDI 2024) (S3)
- Splits prefill and decode onto different GPUs so that each phase can meet its own latency target (time to first token, TTFT; time per output token, TPOT). It reports up to 7.4× more requests or 12.6× tighter SLOs than colocated systems [paper].
- **Latency targets used** (Table 1) [paper]. Chatbot: OPT-13B TTFT 0.25 s / TPOT 0.1 s; OPT-66B 2.5 s / 0.15 s; OPT-175B 4.0 s / 0.2 s. Code completion on OPT-66B: 0.125 s / 0.2 s. Summarization on OPT-66B: 15 s / 0.15 s. The authors note that the 0.1 s TPOT "is higher than the normal human read speed". These limits are loose (5–10 tok/s/user) compared with 2025–2026 practice.
- **KV transfer** [paper]: "the KV cache size of a single 512-token request on OPT-66B is approximately 1.13GB". At 10 requests/s this needs "11.3GB data per second—or equivalently 90Gbps". OPT uses full multi-head attention, which the authors chose deliberately to stress transfer. Our arithmetic gives 2.36 MB/token × 512 = 1.21 GB (1.13 GiB) [estimate], which agrees. On a testbed with only 25 Gbps between nodes, DistServe places prefill and decode stages of the same layers on the same node so that transfer uses NVLink. Transfer then accounts for "less than 0.1% of the total latency", and over 95% of requests see under 30 ms of transfer delay [paper].
- Decode batch size is limited by KV capacity. The paper argues that batching decode to near compute-bound is the goal of disaggregation [paper].

### Splitwise (ISCA 2024) (S4)
- Microsoft's characterization on production traces of coding and conversation services. Prompt and token phases run on separate machine pools, and Splitwise transfers KV over InfiniBand layer by layer, overlapped with prompt compute [paper].
- **Batch sizes in production** [paper]: with mixed continuous batching, conversation spends 60–70% of the time running 20 or fewer active tokens. Coding runs with a single token more than 20% of the time. Token-phase throughput keeps rising with batch until about 64, where the machine runs out of memory (Llama-2-70B and BLOOM-176B on DGX-H100).
- **Latency** [paper]: P50 time between tokens (TBT) without batching on Llama-70B was 52 ms on A100 and 31 ms on H100 for coding, and 40 ms and 28 ms for conversation. The SLOs are expressed as slowdowns relative to an uncontended A100: TBT 1.25× (P50), 1.5× (P90) and 5× (P99).
- **KV transfer** [paper]: the optimized per-layer transfer leaves "a constant non-overlapped transfer time of around 8ms". Overall it adds 0.8% to end-to-end latency and 16.5% to the second token's latency, against 64% for a serialized transfer. The testbed has 200 Gbps (A100) and 400 Gbps (H100) InfiniBand per machine. The paper also notes cloud InfiniBand at "25 to 50GBps per GPU pair".
- **Power** [paper]: "token has no performance impact with 50% lower power cap per GPU" (700 W → 350 W). Insight VII is "Token generation can be run on less compute-capable hardware for better Perf/W and Perf/$ efficiencies". This is direct support for the premise of a decode-only tier.
- Headline [paper]: 1.4× throughput at 20% lower cost, or 2.35× throughput at the same cost and power.

### Mooncake (FAST 2025, Kimi) (S5, S6)
- A KV-cache-centric architecture. Prefill and decode pools are separate, and the CPU DRAM and SSD of the GPU servers form a disaggregated KV store connected by (GPUDirect) RDMA [paper].
- **SLOs** [paper]: the real-workload replay (23,000 requests) used a TTFT upper limit of 30 s and a TBT limit of 0.1 s per token. Simulated tests set thresholds at 10× (TTFT) and 5× (TBT) the lightly loaded values. On the real trace, Mooncake [10 prefill + 10 decode] met the TBT limit for about 100% of requests, against 57% for vLLM [20 mixed], and handled about 75% more requests.
- **Workload** [paper]: the Kimi trace averaged 8,590 input tokens and 182 output tokens, so production chat input/output ratios can far exceed 8:1. This raises KV ingress per output token (see the arithmetic below).
- **Transfer** [vendor claim, repository README]: Mooncake Transfer Engine reaches "up to 87 GB/s on 4×200 Gbps and 190 GB/s on 8×400 Gbps RoCE". It supports TCP, RDMA, EFA, NVLink, NVMe-oF and **CXL** transports, and it is a NIXL backend and the default P/D transport in SGLang. Kimi K2 served on 128 H200 with P/D disaggregation reached 224k prefill tok/s and 288k decode tok/s (2025-07-20). The prefill/decode GPU split is not given, so no per-GPU figure is derivable.
- **The future-work section anticipates our hypothesis** [paper]: "considering only bandwidth per dollar or bandwidth per watt, current GDDR and even LPDDR solutions can be an order of magnitude better than flagship accelerators". The paper names process-in-memory and hybrid bonding as ideal for "memory-bound operations in the decoding phase". It also notes that decode attention's arithmetic intensity depends only on the ratio of query heads to KV heads, not on batch size, which supports splitting attention away from the linear layers.

### DeepSeek-V3/R1 inference system (Open Source Week day 6, 2025-03-01) (S1)
- **Topology** [vendor claim]: prefill uses EP32/DP32 across 4 nodes, with each GPU holding 9 routed experts and 1 shared expert. Decode uses EP144/DP144 across 18 nodes, with 2 routed experts and 1 shared expert per GPU and 32 redundant experts. All nodes are 8× H800.
- **Throughput** [vendor claim]: about 73.7k input tok/s per H800 node in prefill (including cache hits) and about 14.8k output tok/s per node in decode, i.e. about 1,850 tok/s per decode GPU.
- **Per-user speed** [vendor claim]: average output speed 20–22 tok/s, i.e. a TPOT of about 45–50 ms. The average KV length per output token was 4,989. Of 608B input tokens per day, 342B (56.3%) hit the on-disk KV cache, and 168B output tokens were served per day. Average occupancy was 226.75 nodes, with a peak of 278.
- **Cost** [vendor claim]: at an assumed $2 per H800-hour, the daily cost is $87,072. The stated theoretical margin is 545%.

### SGLang large-scale expert parallelism on 96 H100 (LMSYS, 2025-05-05) (S2)
- 12 nodes of 8× H100. Prefill was tested on 4 nodes (EP32) and decode on 9 nodes (EP72), in isolation [vendor claim].
- **Decode** [vendor claim]: 22,282 output tok/s per node at 2,000-token inputs (256 sequences, 2,000 KV length), 5.2× over TP16. With simulated MTP at 4,000 KV length (128 sequences per device) it reached 17,373 tok/s per node. TTFT was 2–5 s and inter-token latency about 100 ms. The decode point is therefore a ~10 tok/s/user throughput-oriented operating point [estimate from the stated ITL].
- **Transfer** [vendor claim]: non-blocking RDMA transfers in a background thread (queue pairs, scatter-gather), integrated with Mooncake and NIXL. Cost is about $0.20 per million output tokens.
- **Follow-ups** [vendor claim]: on GB200 NVL72 (2025-09-25), decode reaches 13,386 output tok/s per GPU (FP8 attention, NVFP4 MoE, 48 decode ranks, 2,000-token input, batch 1,408 per GPU) (S9). That is about 9.5 tok/s/user [estimate = 13,386 ÷ 1,408]. On GB300 NVL72 long context (128K/8K, 2026-02-19) (S11), throughput is 226 tok/s/GPU at about 23 tok/s/user without MTP, and about 224 tok/s/GPU at 43 tok/s/user with MTP. The same post states the per-token KV footprint as 35,136 B (FP8) and about 36 resident 136K-token requests per GPU.

### NVIDIA Dynamo and NIXL (2025-03-18 onwards) (S7)
- Dynamo is an open-source distributed serving layer over TensorRT-LLM, vLLM and SGLang. It provides disaggregated serving, a planner that sizes prefill and decode pools (accounting for KV transfer time), KV-aware routing, and KV offload to CPU memory, SSD and networked storage [vendor claim].
- **NIXL** [vendor claim]: a point-to-point asynchronous transfer library over NVLink (C2C/NVSwitch), InfiniBand, RoCE and Ethernet, with GPUDirect Storage, UCX and S3 backends. It moves data among HBM, DRAM, SSD and networked storage, and has a Mooncake plug-in.
- **Claims** [vendor claim]: "up to 30x" more requests served for DeepSeek-R1 on GB200 NVL72 (FP4, ISL/OSL 32K/8K, decode EP64DP3 against an aggregated TEP16PP4DP4 baseline, marked "projected"), and "more than 2x" for Llama-70B on Hopper (vLLM FP8, ISL/OSL 3K/50). The blog states no KV-transfer bandwidth requirement.

### llm-d (Red Hat, Google, IBM and others; 2025–2026) (S8)
- A Kubernetes-native serving stack on vLLM (and SGLang). Its "well-lit paths" include P/D disaggregation, wide-EP and prefix-cache-aware routing [vendor claim].
- **Transfer** [vendor claim]: decode pods *pull* KV from prefill pods through NIXL (UCX over RDMA or TCP), MooncakeConnector or MoRI-IO. The guide says "Disaggregated Serving requires high performance (RDMA) interconnects between nodes … Without RDMA, NIXL falls back to TCP … only … for testing". It supports heterogeneous tensor parallelism across P and D.
- **When P/D pays off** [vendor claim]: medium-large models, long inputs ("10k ISL | 1k OSL, not 200 ISL | 200 OSL") and sparse MoE with wide-EP. One example ratio is 8 TP=1 prefill pods to 2 TP=4 decode pods for 5k/250 on gpt-oss-120b.
- **Heterogeneous decode precedent** [vendor claim]: the platform table lists community P/D pools on Rebellions NPUs ("4 NPUs + 1 RoCE VF per pod"), Biren (NixlConnector over RDMA, `kv_buffer_device=cpu`), Iluvatar, MetaX (NIXL over TCP), Moore Threads and Hygon (Mooncake over RoCE).
- **Throughput** [vendor claim]: vLLM/llm-d wide-EP reports "2.2k tokens/s per H200 GPU" sustained in multi-node deployments on CoreWeave InfiniBand with ConnectX-7 (2025-12-17) (S10). Topology, ISL/OSL and per-user speed are not stated.

### What production and benchmarks use for per-user speed
| Source | Limit or operating point | Equivalent tok/s/user | Tag |
|---|---|---|---|
| DistServe chatbot, OPT-13B / 175B | TPOT 100 / 200 ms (P90 attainment) | 10 / 5 | [paper] |
| Splitwise, Llama-70B on H100, no batching | P50 TBT 28–31 ms (measured) | 32–36 | [paper] |
| Mooncake real trace | TBT limit 100 ms (P90) | 10 | [paper] |
| DeepSeek production, 24 h average | 20–22 tok/s | 20–22 | [vendor claim] |
| SGLang 96×H100 decode | ITL about 100 ms | about 10 | [vendor claim] |
| MLPerf Llama-2-70B Server / Interactive | P99 TPOT 200 / 40 ms | ≥ 5 / ≥ 25 | [benchmark] |
| MLPerf Llama-3.1-405B Server / Interactive | P99 TPOT 175 / 80 ms | ≥ 5.7 / ≥ 12.5 | [benchmark] |
| MLPerf DeepSeek-R1 Server / Interactive | P99 TPOT 80 / 15 ms | ≥ 12.5 / ≥ 66.7 | [benchmark] |
| MLPerf gpt-oss-120b Server / Interactive | P99 TPOT 80 / 20 ms | ≥ 12.5 / ≥ 50 | [benchmark] |
| OpenRouter providers cited by SemiAnalysis | DeepSeek-R1 at 36 (Crusoe) and 167 (Nebius "Fast") tok/s/user | 36–167 | [press] |

Conclusion: a "contemporary interactive" target is 30–50 ms TPOT (20–33 tok/s/user) for chat and 10–20 ms (50–100 tok/s/user) for reasoning and agentic products, where long hidden outputs make speed matter more. The chassis evaluation should report at least 20, 50 and 100 tok/s/user.

## KV-cache size and transfer arithmetic (all [estimate])

**Bytes per token.**
- *Llama-3.1-70B* (also Llama-2-70B and Llama-3.3-70B): grouped-query attention with 80 layers, 8 KV heads and head dimension 128. K and V give 2 × 80 × 8 × 128 = 163,840 elements per token. That is **327,680 B (320 KiB) in BF16** and **163,840 B in FP8**.
- *DeepSeek-V3/R1* with MLA: 61 layers × (512 latent + 64 decoupled-RoPE key) = 35,136 elements per token. That is **70,272 B in BF16** and **35,136 B in FP8**, which matches SGLang's stated "35,136 Bytes per token" (S11). The optional MTP module adds about one more layer's worth if speculative decoding runs on the decode tier.
- The Llama BF16 KV is therefore **9.3×** the DeepSeek FP8 KV per token.

**Per-request KV size** at ISL 1k / 8k / 32k / 128k:
- Llama-70B BF16: 0.34 / 2.7 / 10.7 / 42.9 GB.
- Llama-70B FP8: 0.17 / 1.3 / 5.4 / 21.5 GB.
- DeepSeek-V3 BF16: 0.07 / 0.58 / 2.3 / 9.2 GB.
- DeepSeek-V3 FP8: 0.036 / 0.29 / 1.15 / 4.6 GB.

**KV ingress bandwidth into a decode tier.** In steady state each finished request is replaced by a new one whose prompt KV must arrive. So B_in = (output tok/s) × (ISL ÷ OSL) × (bytes per token). This ignores prefix-cache reuse on the decode side and the small ramp during TTFT. Per 1,000 output tok/s, at ISL:OSL = 1 / 8 / 16 / 32:

| Model, KV precision | 1:1 | 8:1 | 16:1 | 32:1 |
|---|---|---|---|---|
| Llama-70B BF16 | 0.33 GB/s | 2.6 GB/s | 5.2 GB/s | 10.5 GB/s |
| Llama-70B FP8 | 0.16 GB/s | 1.3 GB/s | 2.6 GB/s | 5.2 GB/s |
| DeepSeek-V3 BF16 | 0.07 GB/s | 0.56 GB/s | 1.1 GB/s | 2.2 GB/s |
| DeepSeek-V3 FP8 | 0.035 GB/s | 0.28 GB/s | 0.56 GB/s | 1.1 GB/s |

**Worked cases at GPU-matching output rates** (decode rates from Part 2):
- *DeepSeek-R1, 8k/1k, FP8 KV, matching 8 HGX B300 decode GPUs.* Without MTP at about 47 tok/s/user: 8 × 1,398 = 11.2k tok/s, giving **3.1 GB/s (25 Gb/s)**. With MTP at about 50 tok/s/user: 8 × about 4,600 = 36.7k tok/s, giving **10.3 GB/s (83 Gb/s)**. At 1k/1k with MTP: 63.8k tok/s, giving **2.2 GB/s**.
- *Llama-70B, 8k/1k, matching 8 B200 at about 50 tok/s/user* (833 tok/s/GPU): 6.7k tok/s, giving **17.5 GB/s (140 Gb/s) in BF16** or **8.7 GB/s (70 Gb/s) in FP8**.
- *Kimi-like trace* (8,590 in / 182 out, ratio about 47): KV ingress per output token is about 6× the 8:1 case. A Llama-class GQA model there would need about 15 GB/s per 1,000 output tok/s in BF16.

These ingress rates fit one or two 200–400 Gb/s RDMA NICs per chassis. SemiAnalysis cites 800 Gb/s of InfiniBand XDR per GPU on HGX-class systems (S13), so the GPU prefill side is not the bottleneck.

**KV *read* bandwidth inside the decode tier** (the binding constraint). Every decode step reads each stream's whole KV once (MTP verification reads it once per accepted burst). At 50 tok/s/user, each stream needs:

| Context length | 1k | 8k | 32k | 128k |
|---|---|---|---|---|
| Llama-70B BF16 | 17 GB/s | 134 GB/s | 537 GB/s | 2.1 TB/s |
| Llama-70B FP8 | 8 GB/s | 67 GB/s | 268 GB/s | 1.07 TB/s |
| DeepSeek-V3 FP8 | 1.8 GB/s | 14 GB/s | 58 GB/s | 230 GB/s |

One DDR5-6400 channel peaks at 51.2 GB/s [vendor spec, JEDEC data rate × 8 B]. A Llama-70B user at 8k context and 50 tok/s/user therefore needs the KV bandwidth of about 1.3 (FP8) to 2.6 (BF16) channels on its own. That user's KV must also be striped across the dies that own those channels. This is the per-user speed floor highlighted in AGENTS.md, and it makes MLA/GQA-light models and FP8 KV the natural targets for the chassis.

## Part 2: public GPU decode performance numbers

### Sources and how to read them
- **InferenceX (formerly InferenceMAX), SemiAnalysis** (S12, S13). A continuously re-run open benchmark covering H100, H200, B200, B300, GB200 NVL72, GB300 NVL72, MI300X/MI325X/MI355X and others. It uses random-token prompts with lengths drawn between 0.8× and 1.0× of the nominal ISL/OSL. MTP acceptance uses measured "golden" acceptance-length curves. We pulled the public API on 2026-12-04, which returns the latest snapshot per configuration with run dates from 2025-10-29 to 2026-11-05.
  - *Metric definitions, verified by Little's law on 2,439 of the 2,453 rows (the rest lack the needed fields)* [estimate]. `output_tput_per_gpu` is output tok/s per **decode** GPU for disaggregated runs and per GPU for aggregated runs. `tput_per_gpu` is (input + output) tok/s divided by **all** GPUs. Interactivity is the median of 1/TPOT.
  - *Caveat*: disaggregated sweeps are sparse (6–13 points per curve), so linear interpolation between Pareto points under-estimates the true envelope at mid interactivity. The HGX B300 disaggregated runs are from 2026-01-28 (FP4) and 2026-02-12 (FP8); its aggregated runs are from 2026-10-20. Llama-3.3-70B data date from 2025-10-29 and have no B300.
- **MLPerf Inference v5.1, v6.0, v6.1, closed datacenter** (S14–S16). Per-GPU = submission total ÷ accelerators, which MLPerf notes is not a primary metric. Tokens are generated (output) tokens. The accelerators also do prefill. Server and Interactive impose *P99* TPOT and TTFT limits, so the per-user speed below is a floor and the median user is faster.
- **NVIDIA / TensorRT-LLM blogs** (S17–S20): vendor operating points, usually at the extremes of minimum latency or maximum throughput.

### Table A: InferenceX measured points, DeepSeek-R1-0528, ISL/OSL 8k/1k [benchmark]
"Out/decode GPU" is decode-only throughput. "Total/GPU" counts input + output tokens over all GPUs, prefill included. "Batch/decode GPU" is concurrency ÷ decode GPUs.

| System | Precision, software, MTP | Topology (prefill GPUs + decode GPUs) | tok/s/user | Out tok/s per decode GPU | Total tok/s per GPU | Batch per decode GPU | Run date |
|---|---|---|---|---|---|---|---|
| HGX B300 | FP4, Dynamo-TRT, no MTP | 12 + 8 (decode DEP8) | 33.3 | 3,871 | 13,932 | 137 | 2026-01-28 |
| HGX B300 | FP4, Dynamo-TRT, no MTP | 10 + 16 (DEP8 ×2) | 47.3 | 1,398 | 7,742 | 37 | 2026-01-28 |
| HGX B300 | FP4, Dynamo-TRT, no MTP | 2 + 12 (TP4 ×3) | 59.1 | 434 | 3,348 | 9 | 2026-01-28 |
| HGX B300 | FP4, Dynamo-TRT, no MTP | 2 + 24 (TP8 ×3) | 100.2 | 185 | 1,541 | 2.6 | 2026-01-28 |
| HGX B300 | FP4, Dynamo-TRT, MTP | 18 + 8 | 42.5 | 5,105 | 14,134 | 150 | 2026-01-28 |
| HGX B300 | FP4, Dynamo-TRT, MTP | 6 + 8 | 95.2 | 1,527 | 7,868 | 23 | 2026-01-28 |
| HGX B300 | FP8, Dynamo-TRT, MTP | 8 + 8 | 66.4 | 1,027 | 4,636 | 18 | 2026-02-12 |
| HGX B300 | FP4, SGLang aggregated, no MTP | 4 (TP4) | 50.2 | 380 | 3,401 | 8 | 2026-10-20 |
| HGX B300 | FP4, SGLang aggregated, no MTP | 4 (TP4) | 73.1 | 275 | 2,478 | 4 | 2026-10-20 |
| GB300 NVL72 | FP4, Dynamo-TRT, no MTP | 18 + 16 (DEP16) | 52.6 | 3,108 | 13,160 | 77 | 2026-02-03 |
| GB300 NVL72 | FP4, Dynamo-TRT, no MTP | 14 + 32 (DEP32) | 74.5 | 1,100 | 6,894 | 21 | 2026-02-03 |
| GB300 NVL72 | FP4, Dynamo-TRT, MTP | 26 + 16 | 68.7 | 4,245 | 14,551 | 70 | 2026-02-03 |
| GB300 NVL72 | FP4, Dynamo-TRT, MTP | 20 + 16 | 96.9 | 3,043 | 12,180 | 42 | 2026-02-03 |
| GB200 NVL72 | FP4, Dynamo-TRT, MTP | 28 + 16 | 66.5 | 3,924 | 12,836 | 77 | 2026-03-23 |
| HGX B200 | FP4, Dynamo-TRT, no MTP | 16 + 24 | 47.3 | 1,380 | 7,452 | 35 | 2026-01-29 |
| HGX B200 | FP4, Dynamo-TRT, MTP | 12 + 8 | 54.3 | 3,095 | 11,145 | 69 | 2026-01-29 |
| HGX H200 | FP8, Dynamo-TRT, MTP | 8 + 8 | 52.6 | 331 | 1,491 | 8 | 2026-03-23 |
| HGX H200 | FP8, Dynamo-TRT, MTP | 16 + 8 | 41.9 | 606 | 1,824 | 16 | 2026-03-23 |
| HGX H200 | FP8, SGLang aggregated, no MTP | 8 (TP8) | 50.6 | 95 | 861 | 2 | 2026-10-22 |

### Table B: InferenceX Pareto envelope interpolated at fixed per-user speeds [estimate from benchmark data]
These are output tok/s per **decode** GPU for disaggregated runs. "-" means the target is outside the measured range. The best configuration per row may mix FP4/FP8 and software stacks.

| System, mode | Model, ISL/OSL | 20 | 30 | 50 | 75 | 100 | 150 tok/s/user |
|---|---|---|---|---|---|---|---|
| HGX B300, disaggregated, no MTP | DeepSeek-R1, 8k/1k | - | 4,323 | 1,177 | 337 | 186 | 58 |
| HGX B300, disaggregated, MTP | DeepSeek-R1, 8k/1k | - | 5,915 | 4,593 | 2,896 | 1,398 | 267 |
| HGX B300, aggregated, no MTP | DeepSeek-R1, 8k/1k | - | 530 | 382 | 269 | 194 | 81 |
| GB300 NVL72, disaggregated, no MTP | DeepSeek-R1, 8k/1k | - | 4,968 | 3,430 | 956 | 205 | 52 |
| GB300 NVL72, disaggregated, MTP | DeepSeek-R1, 8k/1k | - | 6,978 | 4,340 | 3,976 | 2,934 | 1,171 |
| HGX H200, disaggregated, MTP | DeepSeek-R1, 8k/1k | - | 945 | 397 | 129 | 75 | 20 |
| HGX B300, disaggregated, no MTP | DeepSeek-R1, 1k/1k | 11,384 | 8,799 | 2,610 | 483 | 249 | 76 |
| HGX B300, disaggregated, MTP | DeepSeek-R1, 1k/1k | 11,536 | 10,518 | 7,981 | 4,416 | 1,785 | 347 |
| GB300 NVL72, disaggregated, MTP | DeepSeek-R1, 1k/1k | - | 12,291 | 10,290 | 7,785 | 5,253 | 1,628 |
| HGX B200, aggregated | gpt-oss-120b, 8k/1k | - | 7,176 | 5,437 | 4,473 | 3,801 | 2,675 |
| GB200 NVL72, disaggregated | gpt-oss-120b, 8k/1k | - | - | - | 11,672 | 9,842 | 5,773 |
| HGX H200, aggregated | gpt-oss-120b, 8k/1k | - | 1,305 | 1,068 | 849 | 706 | 491 |
| HGX B200, aggregated (TRT FP4/FP8) | Llama-3.3-70B, 8k/1k | 1,350 | 1,134 | 833 | 548 | 379 | 95 |
| HGX H200, aggregated (TRT FP8) | Llama-3.3-70B, 8k/1k | 486 | 420 | 314 | 220 | 148 | - |
| HGX B200, aggregated | Llama-3.3-70B, 1k/1k | - | - | 5,096 | 3,112 | 1,847 | 341 |
| HGX H200, aggregated | Llama-3.3-70B, 1k/1k | - | 2,399 | 1,631 | 1,037 | 598 | 134 |

Reading: for DeepSeek-R1 the B300 disaggregated decode throughput collapses between 30 and 75 tok/s/user without MTP. MTP recovers about 4–9× in that band. At about 75 tok/s/user, GB300 NVL72 (NVLink wide-EP) beats HGX B300 by about 1.4× with MTP and about 2.8× without it. The SemiAnalysis article notes that HGX B300 over InfiniBand matches GB300 at the highest interactivity, where decode is latency-bound (S13) [press].

### Table C: MLPerf Inference per-GPU results [benchmark]
Best closed-division result per system class. Per-user speed is the P99 floor implied by the TPOT limit.

| Model, scenario (TPOT limit → tok/s/user floor) | H200 | B200 | HGX/DGX B300 | GB200 NVL72 | GB300 NVL72 | Round |
|---|---|---|---|---|---|---|
| DeepSeek-R1, Offline (none) | - | 7,364 | 9,056 | 7,529 | 9,629 | v6.1 |
| DeepSeek-R1, Server (80 ms → 12.5) | - | 7,015 | 8,846 | 5,928 | 8,517 | v6.1 |
| DeepSeek-R1, Server (80 ms → 12.5) | - | 6,462 | 7,552 | 4,868 | 8,064 | v6.0 |
| DeepSeek-R1, Interactive (15 ms → 66.7) | - | - | 617 (one third-party submitter) | 3,338 | 3,481 | v6.0 |
| DeepSeek-R1, Interactive (15 ms → 66.7) | - | - | - | 3,337 | 3,612 | v6.1 |
| DeepSeek-R1, Server (80 ms → 12.5) | - | 2,324 | - | 2,327 | 2,907 | v5.1 |
| Llama-2-70B, Server (200 ms → 5) | 4,274 (v5.1) | 12,954 | 14,313 | 11,251 | 12,059 | v6.0 |
| Llama-2-70B, Interactive (40 ms → 25) | 2,885 (v5.1) | 7,706 | 8,841 | 10,484 | 11,307 | v6.0 |
| Llama-3.1-405B, Interactive (80 ms → 12.5) | 25 (v5.1) | 96 (v5.1) | 96 | 195 | 255 | v6.0 |
| gpt-oss-120b, Interactive (20 ms → 50) | - | 1,644 | 3,251 | 8,680 | 9,406 | v6.0 |
| gpt-oss-120b, Server (80 ms → 12.5) | 3,013 | 10,931 | 13,832 | 12,489 | 15,233 | v6.0 |

Notes: all Blackwell results use FP4 (NVFP4) weights. The H200 results use FP8 weights, except that the v6.1 H200 Llama-2-70B entries report mixed "fp8, fp4" weight types, so we excluded them from the table (they remain in the CSV). The GB300 Server and Offline per-GPU bests in v6.0/v6.1 come from 8-GPU slices of NVL72 racks. NVIDIA's own figures for GB300 DeepSeek-R1 are 2,907 → 8,064 tok/s/GPU (Server) and 5,842 → 9,821 (Offline) from v5.1 to v6.0. NVIDIA attributes this to Dynamo disaggregation, wide-EP, MTP and kernel work, "up to 2.7x" from software in six months (S17) [vendor claim].

### NVIDIA and TensorRT-LLM operating points [vendor claim]
- DGX B200, DeepSeek-R1 NVFP4, 1k/2k, batch 1, MTP: **274.7 tok/s/user** (34 tok/s/GPU). Max throughput: **5,393 tok/s/GPU** at about 6 tok/s/user (R1-0528 FP4, FP8 KV, concurrency 7,168). H200 FP8: 158.1 tok/s/user minimum latency and 1,436 tok/s/GPU maximum throughput (S18).
- GTC 2025: DGX B200 at "over 250 tokens per second per user" and "over 30,000 tokens per second" system maximum, an about 36× throughput gain since January 2025 (S19).
- InferenceMAX v1 (2025-10-09): B200 gpt-oss-120b "60,000 tokens/s per GPU" and "1,000 tokens/s per user", stated separately and not one operating point. Llama-3.3-70B: "over 10,000 tokens/s" per GPU at 50 tok/s/user (S20). The raw InferenceX data show about 5,100 output tok/s/GPU at 1k/1k and 50 tok/s/user, i.e. about 10,200 total, so the NVIDIA figure is input + output [estimate].
- Vera Rubin NVL72 (MLPerf v6.1 preview): DeepSeek-R1 Server 16,332 tok/s/GPU and Interactive 9,066 tok/s/GPU [benchmark]. This is the next baseline and should appear in the deck as a moving-target warning.

## Implications for the decode chassis and for the GPU baseline

**For the chassis**
1. *Integration path exists.* The chassis should expose its memory as a NIXL or Mooncake Transfer Engine target over RoCE/InfiniBand, so that SGLang, vLLM/llm-d and Dynamo can treat it as a decode pool. llm-d already lists non-GPU decode pools, and NIXL and Mooncake already support CPU-memory and CXL targets (S6, S8). Without RDMA the frameworks fall back to TCP, which llm-d calls testing-only.
2. *Network sizing.* Budget 1–2 × 400 Gb/s RDMA ports per chassis for KV ingress for MLA-class models. For GQA models with BF16 KV and long-prompt traffic (Kimi-like 47:1 ratios), plan about 15 GB/s per 1,000 output tok/s. The NIC count is then driven by the input/output ratio, so use FP8 KV on the wire.
3. *Internal fabric.* KV arrives in whole-request chunks of 0.3–43 GB (above). It must be striped across the dies that will read it, so the chassis needs an internal fabric that can redistribute incoming KV. Expert-parallel MoE decode also needs all-to-all dispatch between dies every layer: DeepSeek uses EP144, SGLang EP72, NVL72 runs EP32–64. Dispatch latency per layer is about 0.17 ms on H100 InfiniBand (S2). Across 61 layers that is about 10 ms of each 20 ms decode step at 50 tok/s/user, for dispatch alone, unless it is overlapped with compute as SGLang's two-batch overlap does [estimate]. This all-to-all, not KV ingress, is the interconnect requirement most likely to break a many-small-chip design.
4. *Per-user speed floor.* KV read bandwidth per stream (134 GB/s for Llama-70B BF16 at 8k and 50 tok/s/user) must come from the channels that hold that stream's KV. Weights read per step are shared across the batch, but KV is not. The chassis model must therefore check per-stream bandwidth, not only aggregate bandwidth. DeepSeek-class MLA with FP8 KV (14 GB/s per stream at 8k) is much friendlier.
5. *Splitwise's power result* (token phase unaffected by a 50% power cap) and *Mooncake's remark* that GDDR/LPDDR give about 10× better bandwidth per dollar support the premise [paper]. Neither shows that DDR5 (lower bandwidth per pin than GDDR or LPDDR) clears the per-user floor. That remains our job.

**For the GPU baseline (decisions to record)**
1. *Metric*: output tok/s per decode GPU in a disaggregated deployment (InferenceX `output_tput_per_gpu` for disaggregated rows), at 20, 50 and 100 tok/s/user, for 1k/1k, 8k/1k and long-context workloads. Report an aggregated-mode number and MLPerf as cross-checks. Never compare against max-throughput points at 6–12 tok/s/user.
2. *Strongest fair HGX B300 configuration*: FP4 weights, FP8 KV, Dynamo + TensorRT-LLM, disaggregated, wide-EP within and across nodes, with MTP. MTP gives the GPU about 4–9× at 50–100 tok/s/user on DeepSeek-R1 8k/1k, so the chassis must either run MTP too (which raises decode compute intensity by about the draft length, moving the roofline knee) or be compared against both curves.
3. *Use matched data vintage.* The B300 disaggregated data are from January–February 2026 software, and GB300 per-GPU MLPerf throughput rose 2.77× in six months. Rerun the InferenceX pull at each milestone and keep the dated snapshots.
4. *Llama-70B baseline gap.* There are no InferenceX B300 Llama points. Use MLPerf v6.0 Llama-2-70B (B300 8,841 tok/s/GPU at ≥ 25 tok/s/user P99; 14,313 at ≥ 5) and InferenceX B200 at 8k/1k scaled by the measured B300/B200 ratio (MLPerf Llama-2-70B Interactive 8,841 / 7,706 = 1.15×) [estimate]. Flag this as the weakest part of the baseline.
5. *Rack level*: GB300 NVL72 with MTP sustains about 3,000–4,000 output tok/s per decode GPU at 70–100 tok/s/user on DeepSeek-R1 8k/1k. That is the rack-level bar, about 1.4–2.1× above HGX B300 with MTP in the 75–100 tok/s/user band, and about 2.8× above it without MTP at 50–75 tok/s/user.

## Sources (accessed 2026-12-04)
1. DeepSeek, "Day 6: One More Thing, DeepSeek-V3/R1 Inference System Overview", 2025-03-01. https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md
2. LMSYS, "Deploying DeepSeek with PD Disaggregation and Large-scale Expert Parallelism on 96 H100 GPUs", 2025-05-05. https://lmsys.org/blog/2025-05-05-large-scale-ep/
3. Zhong et al., "DistServe: Disaggregating Prefill and Decoding for Goodput-optimized LLM Serving", OSDI 2024. https://arxiv.org/abs/2401.09670
4. Patel et al., "Splitwise: Efficient Generative LLM Inference Using Phase Splitting", ISCA 2024. https://arxiv.org/abs/2311.18677
5. Qin et al., "Mooncake: A KVCache-centric Disaggregated Architecture for LLM Serving", arXiv 2407.00079v5 (FAST 2025 version). https://arxiv.org/abs/2407.00079
6. kvcache-ai/Mooncake repository README (Transfer Engine bandwidth, transports, Kimi K2 deployment). https://github.com/kvcache-ai/Mooncake
7. NVIDIA, "Introducing NVIDIA Dynamo", 2025-03-18. https://developer.nvidia.com/blog/introducing-nvidia-dynamo-a-low-latency-distributed-inference-framework-for-scaling-reasoning-ai-models
8. llm-d, P/D disaggregation guide and architecture notes. https://github.com/llm-d/llm-d/tree/main/guides/pd-disaggregation and https://github.com/llm-d/llm-d/blob/main/docs/architecture/disaggregation/pd-disaggregation.md
9. LMSYS, GB200 NVL72 part II, 2025-09-25. https://lmsys.org/blog/2025-09-25-gb200-part-2/
10. vLLM, "Large Scale Serving: DeepSeek @ 2.2k tok/s/H200 with Wide-EP", 2025-12-17. https://vllm.ai/blog/2025-12-17-large-scale-serving
11. LMSYS, "Deploying DeepSeek on GB300 NVL72: Big Wins in Long-Context Inference", 2026-02-19. https://lmsys.org/blog/2026-02-19-gb300-longctx
12. SemiAnalysis InferenceX public API and dashboard: https://inferencex.semianalysis.com/api/v1/benchmarks?model=DeepSeek-R1-0528 (also `gpt-oss-120b` and `Llama-3.3-70B-Instruct-FP8`). Repository: https://github.com/SemiAnalysisAI/InferenceX. Snapshot archived at `data/external/inferencex_2026-12-04/`.
13. SemiAnalysis, "InferenceX v2: NVIDIA Blackwell vs AMD vs Hopper", 2026-02-16. https://newsletter.semianalysis.com/p/inferencex-v2-nvidia-blackwell-vs
14. MLCommons inference rules (TTFT/TPOT limits, P99 tail for Server/Interactive). https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc
15. MLPerf Inference results repositories and summary files: https://github.com/mlcommons/inference_results_v5.1, https://github.com/mlcommons/inference_results_v6.0, https://github.com/mlcommons/inference_results_v6.1
16. NVIDIA, "NVIDIA Blackwell Ultra Sets New Inference Records in MLPerf Debut" (v5.1). https://developer.nvidia.com/blog/nvidia-blackwell-ultra-sets-new-inference-records-in-mlperf-debut
17. NVIDIA, "NVIDIA Platform Delivers Lowest Token Cost Enabled by Extreme Co-Design" (MLPerf v6.0), 2026-04-01. https://developer.nvidia.com/blog/nvidia-extreme-co-design-delivers-new-mlperf-inference-records/
18. TensorRT-LLM, "How to get best performance on DeepSeek-R1 in TensorRT-LLM" (v1.2.1 docs). https://nvidia.github.io/TensorRT-LLM/1.2.1/blogs/Best_perf_practice_on_DeepSeek-R1_in_TensorRT-LLM.html
19. NVIDIA, "NVIDIA Blackwell Delivers World-Record DeepSeek-R1 Inference Performance", 2025-03-18. https://developer.nvidia.com/blog/nvidia-blackwell-delivers-world-record-deepseek-r1-inference-performance
20. NVIDIA, "NVIDIA Blackwell Raises Bar in New InferenceMAX Benchmarks", 2025-10-09. https://blogs.nvidia.com/blog/blackwell-inferencemax-benchmark-results

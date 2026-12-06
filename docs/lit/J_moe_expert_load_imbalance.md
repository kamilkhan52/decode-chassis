# J. Expert-load imbalance in MoE decode: how much slower the busiest device runs

Literature pass, 2026-12-06 (Claude Opus 5.5 subagent). Public sources only. All URLs accessed 2026-12-06.
Two helper agents fetched the arXiv PDFs. I checked every number quoted below against the fetched text,
or against the figure image where the value comes from a plot. Values read off a plot are marked
"(plot)" and are good to about ±0.02 in balancedness.

## Terms

- **Device load**: the number of token-to-expert assignments ("routes") that one device (GPU, or in our
  design one memory chip) receives in one MoE layer of one step.
- **max/mean**: the busiest device's load divided by the mean device load. It is the factor that
  multiplies a compute-bound MoE layer's time. In the sources it appears in three other forms:
  - **Balancedness** (SGLang, vLLM, vExpert) = mean/max, so max/mean = 1/balancedness.
  - **Imbalance ratio** (TensorRT-LLM) and **MaxVio** (DeepSeek) = (max − mean)/mean, so max/mean = 1 + value.
  - **Under-utilisation** 1 − u (EasyBalance), where u = mean/max.
- **Static placement**: each expert sits on exactly one device in a fixed layout, usually contiguous
  expert IDs.
- **EPLB**: DeepSeek's Expert-Parallelism Load Balancer and its SGLang, vLLM and TensorRT-LLM ports. It
  re-places experts, and optionally replicates hot ones into extra "redundant" slots, using load
  statistics from a past window.
- **EP size**: the number of devices the experts are spread over.

## 1. Summary table

The first block is per-device data for DeepSeek-V3/R1. The second is per-device data for Qwen3. The third
is per-device data for closely related models, used as proxies. The last block is per-expert skew, which
bounds what a device holding few experts can see.

| # | Source | Model | Setting | Metric as published | max/mean per device | Quote / location | URL |
|---|---|---|---|---|---|---|---|
| 1 | SGLang/LMSYS blog "Deploying DeepSeek with PD Disaggregation and Large-scale Expert Parallelism" (2025-05-05) | DeepSeek-V3 | **Simulation** from token counts. Phase not stated. EP 8/16/32/64, no EPLB | Balancedness = mean/max GPU compute time, estimated from tokens per GPU | EP8 1.49, EP16 1.63, EP32 1.82, EP64 2.11 (plot: 0.672, 0.613, 0.548, 0.475) | Figure "Effects of Scale and EPLB to Balancedness". Text: "utilization rate decreases when the system scales with the number of nodes" | https://lmsys.org/blog/2025-05-05-large-scale-ep/ |
| 2 | same | DeepSeek-V3 | Same simulation, **with EPLB** (288 slots = 32 redundant) | same | EP8 1.06, EP16 1.11, EP32 1.25, EP72 1.23 (plot: 0.944, 0.902, 0.800, 0.810) | same figure. EPLB statistics were "in-distribution" | same |
| 3 | same | DeepSeek-V3 | **Measured decode**, H100, EP72 (9 nodes), with EPLB. 1800 in / 100 out tokens, batch 256 | Balancedness per decode step. Text calls it "average token count divided by maximum token count across experts", but the axis is per device | 1.10–1.28 across steps 13–88, typically about 1.11–1.15 (plot: 0.78–0.91) | Figure "EPLB Case Study: Throughput vs Balancedness". Throughput tracks balancedness (≈2,490–2,870 tok/s per device, plot) | same |
| 4 | same | DeepSeek-V3 | Measured end to end at large scale, EPLB vs none | Throughput speedup | — (decode throughput ratio 2.54×) | "EPLB delivers a significant speedup of 1.49x (prefill) and 2.54x (decode)" | same |
| 5 | TensorRT-LLM tech blog 4, "Scaling Expert Parallelism in TensorRT-LLM (Part 1)" | DeepSeek-R1 | **Measured**, 32 GB200, EP32, 8 experts per GPU, machine-translation dataset, trtllm-bench throughput run, iterations 100–200, **no EPLB** | Imbalance ratio (max−mean)/mean, averaged over layers and iterations | **2.56** by rank (1.564 + 1). Per layer from the printed sample: 1.46 (layer 5) to 3.46 (layer 58) | Table 1: "on average, the hottest rank receives 1.56 times more routed tokens than the mean" | https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/blogs/tech_blog/blog04_Scaling_Expert_Parallelism_in_TensorRT-LLM.md |
| 6 | same | DeepSeek-R1 | Same run, **offline EPLB fitted on the same data**: 9 slots/GPU at EP32 (32 redundant), or 8 slots/GPU at EP36 | same | **1.11** (EP32), 1.12 (EP36) | Table 1: imbalance ratio 0.109 and 0.115 | same |
| 7 | same | DeepSeek-R1 | Same run, per **expert slot**, no EPLB | same | Per-expert max/mean **11.9** (10.948 + 1). After EPLB, per slot 2.79 | Table 1 "By expert slot" | same |
| 8 | vExpert (arXiv 2611.06057) | DeepSeek-V3.1 | **Measured decode**, SGLang 0.5.1 PD-disaggregated, 8 × 8 H100 (EP64). Mixed ShareGPT/LongBench/LiveCodeBench stream that drifts. MTP 4 drafts. Batch 256 | Balance ratio L = AvgTokensPerGPU / MaxTokensPerGPU | No balancing **2.33** (0.43). Periodic EPLB 2.27 (0.44). EPLB + 1 redundant/GPU 2.04 (0.49). Their method 1.32 (0.76) | §5.2: "the vanilla baseline (B0) suffers from severe imbalance, with balance ratio at 0.43. While B1 and B2 provide marginal improvements (0.44 and 0.49)" | https://arxiv.org/abs/2611.06057 |
| 9 | same | DeepSeek-V3.1 | Same setup, EP32 vs EP64, EPLB + 1 redundant/GPU | same | EP32 **1.75** (0.57), EP64 2.04 (0.49) | §5.3: "When scaling from EP32 to EP64, B2's balance ratio decreases from 0.57 to 0.49, and its throughput drops by 11%" | same |
| 10 | same | DeepSeek-V3.1 | Per-layer view (Fig. 7c), one iteration | Mean balance ratio per layer group | 23 "balanced" layers 1.43 (0.697). 29 layers 2.28 (0.438). 6 layers 2.88 (0.347) | Fig. 7(c) table | same |
| 11 | vLLM blog "Serving DeepSeek-V4.1-Flash at Scale" (2026-10-23) | DeepSeek-V4.1-Flash (384 routed experts, top-6; proxy) | **Measured decode**, GB300 NVL72, coding-agent prompts (~85K mean input), 72 requests/GPU, MTP 5 drafts. EPLB **off** | Balancedness = mean/max rank load per step | DEP16 **2.01** (0.497), DEP32 **2.86** (0.35) | Interactive figure data (`BAL` array). Text: "EPLB raises balancedness from 0.35 to 0.94 for the target" | https://vllm.ai/blog/2026-10-23-deepseek-v41-flash-pd-wide-ep (source: github.com/vllm-project/vllm-project.github.io/_posts/2026-10-23-deepseek-v41-flash-pd-wide-ep.md) |
| 12 | same | same | Same, **online EPLB** rebalanced every 3,000 steps from the previous 1,000 | same | DEP16 **1.05** (0.954), DEP32 **1.07** (0.937). Uniform random routing gives 1.04 at DEP32 (sampling noise) | "uniform routing reaches about 0.96 balancedness for the target". At DEP32 with 128 req/GPU, main-model MoE kernel time fell from 14.65 ms to 7.63 ms (1.92×) and the decode step from 31.7 ms to 24.5 ms | same |
| 13 | TensorRT-LLM tech blog 32, ISER-MoE | DeepSeek-V4-Pro (384 experts, top-6; proxy) | **Prefill** routing replay, 8,192 tokens/rank, mixed trace (91% agentic), no balancing | Rank imbalance R = max/mean per forward pass, mean over 61 layers | EP4 1.20, EP8 1.44, EP16 **1.84**, EP24 2.24 | "R per iteration … averaged 1.20, 1.44, 1.84 and 2.24 at EP4, EP8, EP16 and EP24" | https://github.com/NVIDIA/TensorRT-LLM/blob/main/docs/source/blogs/tech_blog/blog32_ISER-MoE_In-Switch_Expert_Replication_for_Load-Balanced_MoE_Prefill.md |
| 14 | same | same | Static DeepSeek-EPLB plan with 4 extra slots/rank, built from past loads | same | EP8 1.06–1.07 | "left R = 1.06–1.07 at EP8" | same |
| 15 | UltraEP (arXiv 2606.04101) | DeepSeek-V3 (training) | **Training**, EP64, Megatron-LM, no balancing / EPLB | Average rank imbalance (max/mean) | No balancing 1.30. EPLB 1.28 | Fig. 11(c) bar labels | https://arxiv.org/abs/2606.04101 |
| 16 | RankCast (arXiv 2611.33542) | Qwen3-235B-A22B | **Prefill**, EP8 on H800 (16 experts/GPU), chunks of 2K–8K tokens/rank | max/mean tokens across EP ranks | Native 1.66–1.76 (ShareGPT, CodeContests), 1.47–1.66 (LongBench). Online EPLB every 50 passes: 1.06–1.15, but 1.39–1.60 on LongBench | Table 1 | https://arxiv.org/abs/2611.33542 |
| 17 | same | Qwen3-235B-A22B | **Offline replay** of prefill router scores, 16,384-token chunks, EP 8→64 | same | EP8 1.60, **EP16 2.30, EP32 3.45**, EP64 5.30 | Table 11: "native imbalance grows from 1.60 at P = 8 to 5.30 at P = 64 as each rank holds fewer experts" | same |
| 18 | same | Qwen3.5-397B (512 experts, top-10; proxy) | Replay of **decode-shaped captures** merged into 16,384-token batches | same | EP16 2.48, EP32 3.62, EP64 5.53, EP128 9.34 | Table 11 | same |
| 19 | same | Qwen3-235B-A22B | **Decode**, EP8, 96 sequences, 64 steps × 94 layers | M = mean active experts on the busiest rank, out of 16 | Not a token ratio. M = 15.61 (ShareGPT), 14.11 (LiveCodeBench) | "Native routing gives M = 15.61 on ShareGPT and M = 14.11 on LiveCodeBench". Also: decode expert GEMM time "is dominated by loading the weights of active experts" | same |
| 20 | UltraEP (arXiv 2606.04101) | Qwen3-235B-A22B | **Prefill** serving, EP64, SGLang vs EPLB | Average rank imbalance | No balancing 3.68 (STEM), 4.01 (Mixed). EPLB 2.59, 2.56 | Fig. 12 bar labels | https://arxiv.org/abs/2606.04101 |
| 21 | same | Qwen3-235B-A22B | **Training**, EP64 | same | No balancing 2.86. EPLB 1.34 | Fig. 11(b) | same |
| 22 | same | (all) | Decode remark, qualitative | — | — | "For memory-bound decode, we discover that the impact of compute-side imbalance is largely diluted by memory access latency" | same |
| 23 | EasyBalance (arXiv 2608.07964) | Qwen3-30B-A3B | Prefill-like, 16 × 4K tokens/GPU, LongBench 2wikimqa, no balancing | GPU under-utilisation 1 − u, with u = mean/max | EP2 1.11, EP4 1.27, EP8 1.59 (1 − u = 0.10, 0.21, 0.37) | Table 4 | https://arxiv.org/abs/2608.07964 |
| 24 | "Harvesting Expert-Parallel Bubbles for Fine-Tuning" (BubbleTea, arXiv 2611.24496) | Qwen3-30B-A3B | EP2, no balancing, arXiv-summarisation prompts | Most-loaded GPU's routed tokens ÷ mean | Prefill 1.28, **decode 1.75** | "this skew is 1.28× during prefill and 1.75× during decode" | https://arxiv.org/abs/2611.24496 |
| 25 | TEMPO (arXiv 2608.13057) | Qwen3-235B-A22B-FP8 | EP8, ShareGPT | **Per-expert** max/mean per layer | Per expert 2.7–4.1 | "per-layer max/mean expert load 2.7–4.1×" | https://arxiv.org/abs/2608.13057 |
| 26 | Bambhaniya et al., "Scaling Multi-Node MoE Inference Using Expert Activation Patterns" (arXiv 2604.23150) | DeepSeek-V3, Qwen3-235B | vLLM, FP8, logged at batch 1 and aggregated per dataset | Imbalance Factor = max expert load / balanced load (**per expert**) | Per expert: DeepSeek-V3 decode mostly about 3–10, one layer about 22 (plot). Qwen3 "rarely exceeding 6–8×" | "below 10× in DeepSeek V3 and Qwen3" (LMSYS-Chat) | https://arxiv.org/abs/2604.23150 |
| 27 | SGLang blog (row 1) | DeepSeek-V3 | Per-expert token-share heatmap, prefill and decode | Share of tokens | Colour scale tops out at about 0.04 against a uniform 1/256 ≈ 0.0039, so hot experts are about 10× the mean (plot, normalisation assumed) | "Most experts are infrequently used, while a small subset is heavily utilized" | https://lmsys.org/blog/2025-05-05-large-scale-ep/ |
| 28 | MegaScale-Infer (arXiv 2504.02263) | Unnamed 128-expert production model | Decode, one layer | Per-expert token share | Per expert ≳19 (one expert ≥15% of tokens against a uniform 0.78%; plot, axis clipped) | "During the decoding phase, expert load remains relatively stable across batches, whereas in the prefill phase, it fluctuates more significantly" | https://arxiv.org/abs/2504.02263 |
| 29 | DeepSeek-V3 technical report (arXiv 2412.19437) §3.4 | DeepSeek-V3 | Deployment: decode at EP320, 1 expert/GPU, 64 GPUs for redundant and shared experts. Prefill at EP32 with 32 redundant experts, re-chosen "e.g., every 10 minutes" | No imbalance numbers | — | Redundant experts exist because of load imbalance during inference; per-expert decode batch is "usually within 256 tokens" | https://arxiv.org/abs/2412.19437 |
| 30 | DeepSeek open-infra Day 6; profile-data repo | DeepSeek-V3/R1 | Decode EP144, 2 routed experts/GPU, 32 redundant. Profiles at EP128 | No imbalance numbers. Profiles "simulate an absolutely balanced MoE routing strategy" | — (DeepSeek's published timings contain **no** imbalance) | Day 6 overview; profile-data README | https://github.com/deepseek-ai/open-infra-index/blob/main/202502OpenSourceWeek/day_6_one_more_thing_deepseekV3R1_inference_system_overview.md ; https://github.com/deepseek-ai/profile-data |
| 31 | DeepSeek EPLB README | — | Algorithm only; toy example | None | — | Hierarchical policy for prefill, global policy "in decoding stage with a larger expert-parallel size" | https://github.com/deepseek-ai/EPLB |
| 32 | Wang et al., "Auxiliary-Loss-Free Load Balancing" (arXiv 2408.15664) | 1B/3B, 64 experts, top-6 (training) | Validation set, whole-set counting | MaxVio_global per expert | Per expert 1.04 with DeepSeek's bias balancing, 1.52–1.72 with aux loss | Table 2. Per-batch MaxVio is much higher at small batches (Fig. 5) | https://arxiv.org/abs/2408.15664 |
| 33 | Qwen3 report (2505.09388); "Demons in the Detail" (2501.11873) | Qwen3 | Global-batch load-balance loss, which tolerates more per-batch skew than a micro-batch loss | No inference imbalance numbers | — | Qwen3 uses "global-batch load balancing loss". Qwen's 43A6.6B training was 5.8% slower with global-batch balance, which they attribute to local load imbalance | https://arxiv.org/abs/2505.09388 ; https://arxiv.org/abs/2501.11873 |

Sources checked that have nothing quantitative on device imbalance:
- Step-3 (arXiv 2507.19427). It is qualitative only: "EP suffers from the well-known workload imbalanced issue"; DeepSeek-style duplication "incurs additional memory overhead".
- SGLang GB200 parts 1 and 2. Part 2 notes that "EP balancedness across experiments is not identical".
- The vLLM large-scale-serving post (2025-12-17).
- The DeepSeek EPLB README.

Older and smaller-model proxies, for context only:
- arXiv 2303.06182 (NLLB-MoE, 128 experts, top-2). Some experts receive "almost half of the full batch".
- Capacity-Aware Inference (arXiv 2503.05066). OLMoE has an expert at "more than seven times the average".

## 2. Recommended factors for the chassis

The setting: decode, all routed experts of one 8-GPU server's model, 16–32 chips, about 8–16 experts per
chip, and compute-bound chip work so that layer time scales with the busiest chip's routes.

### What the evidence says

**Static placement, DeepSeek-V3/R1** [paper]:
- The only direct, fully reported decode measurement at our scale is TensorRT-LLM's EP32 run with 8 experts per GPU: **2.56**, averaged over layers and iterations (row 5).
- The SGLang simulation gives **1.63 at 16 devices** and **1.82 at 32** (rows 1–2, plot).
- vLLM measured **2.01 at 16** and **2.86 at 32** on DeepSeek-V4.1-Flash, a close architectural relative with 384 experts and top-6 (row 11).
- vExpert measured **2.33 at 64** on a drifting mixed workload (row 8).
- Single-domain traffic is worse than mixed traffic. TensorRT-LLM used one translation dataset and vLLM used coding agents. Mixed chat traffic is milder (Bambhaniya, row 26).

**Static placement, Qwen3-235B** [paper]: there is no per-device decode token-imbalance measurement at EP ≥ 8.
- The nearest data are prefill: 1.66–1.76 at EP8 (row 16), and 2.30 at EP16 and 3.45 at EP32 for 16K-token chunks (row 17).
- The decode-shaped Qwen3.5 replay gives 2.48 at EP16 and 3.62 at EP32 (row 18).
- In training at EP64, Qwen3 is far less balanced than DeepSeek-V3: 2.86 vs 1.30 (rows 15 and 21). This is consistent with Qwen3 having no shared expert and using only a global-batch balance loss, which lets a few experts act as de facto shared experts (Bambhaniya §3.3.2).

**With EPLB-style rebalancing and about 12% redundant slots, statistics in distribution** [paper]:
- TensorRT-LLM: 1.11 at EP32 (row 6).
- SGLang simulation: 1.11 at 16 and 1.25 at 32 (row 2). SGLang measured decode: 1.10–1.28 step to step (row 3).
- vLLM: 1.05 at 16 and 1.07 at 32 (row 12).
- For Qwen3: RankCast prefill at EP8 gives 1.06–1.15 (row 16), and UltraEP training at EP64 gives 1.34 (row 21).

**With rebalancing, but the workload drifts away from the statistics** [paper]:
- vExpert: 1.75 at 32 and 2.04–2.27 at 64 (rows 8–9).
- RankCast on LongBench: 1.39–1.60 at EP8 (row 16).
- UltraEP Qwen3 prefill at EP64: about 2.6 (row 20).

### Small-batch sampling floor [estimate]

Even perfectly uniform routing leaves a floor that depends on how many routes each chip gets per step. I ran
a Monte Carlo of uniform top-8 routing with contiguous equal placement: 200 trials per point (60 at
B = 4096), seed 0, script in the session scratchpad, not committed. It gives the expected per-layer max/mean:

| Global decode batch B (tokens per step) | 16 chips | 32 chips | 64 chips |
|---|---|---|---|
| 64 | 1.32 | 1.55 | 1.92 |
| 256 | 1.15 | 1.26 | 1.43 |
| 1,024 | 1.08 | 1.13 | 1.21 |
| 4,096 | 1.04 | 1.07 | 1.11 |

The values are the same for DeepSeek (256 experts) and Qwen3 (128 experts) at equal chip count to within
0.01, apart from the 32-chip B = 4,096 cell (Qwen3 1.06). The 95th percentiles run about 0.05–0.3 higher.

This floor matches vLLM's reference: uniform routing at DEP32 with about 14K tokens per step gives 1.04.
Real skew compounds with it. With EPLB the measured values already include it. A whole chassis serving one
server's batch at small B therefore cannot get below this floor without replication finer than whole experts.

### Recommended per-chip max/mean factor for decode

Each step's MoE time = (balanced time) × factor.

| Placement | 16 chips (about 16 DeepSeek / 8 Qwen3 experts each) | 32 chips (about 8 DeepSeek / 4 Qwen3 experts each) |
|---|---|---|
| Static, DeepSeek-V3/R1: central | **1.8** | **2.2** |
| Static, DeepSeek-V3/R1: pessimistic | **2.3** | **2.9** |
| Static, Qwen3-235B: central | **2.0** | **2.6** |
| Static, Qwen3-235B: pessimistic | **2.5** | **3.5** |
| Rebalanced (EPLB, about 1/8 extra replica slots, refreshed from recent traffic): central | **1.12** | **1.2** |
| Rebalanced: pessimistic (traffic drifts between refreshes, or small batch) | **1.5** | **1.8** |

All entries in this table are [estimate]. They are anchored on the [paper] values above as follows:

- **Static central, DeepSeek.** Between the SGLang simulation (1.63/1.82) and the measured single-domain runs (vLLM 2.01/2.86, TensorRT-LLM 2.56 at 32). The simulation has no stated workload, and a real mixed workload sits between the two.
- **Static pessimistic, DeepSeek.** The single-domain measurements: vLLM 2.86 and TensorRT-LLM 2.56 at 32, and vLLM 2.01 plus margin at 16.
- **Static, Qwen3.** No decode per-device data exist. I scaled from DeepSeek using:
  - Qwen3's worse balance in the only same-condition comparison (training EP64: 2.86 vs 1.30);
  - the Qwen3 prefill data at EP16/32 (2.30/3.45);
  - the decode-shaped Qwen3.5 replay (2.48/3.62).

  I took values below the prefill numbers because a decode batch mixes many independent sequences, which decorrelates routes. The prefill chunks in RankCast row 17 come from few sequences. This is the least certain row.
- **Rebalanced central.** The measured in-distribution values (1.05–1.11 measured, 1.11–1.25 simulated), plus the sampling floor for a batch of about 1K tokens (1.08/1.13).
- **Rebalanced pessimistic.** The drift results (vExpert 1.75 at EP32; RankCast LongBench 1.4–1.6 at EP8) and the B = 256 sampling floor.

### Caveats on converting these factors to time

**Token imbalance is not time imbalance on GPUs, and may not be on our chips** [paper + estimate].
- On GPUs at decode batch sizes, expert GEMMs are dominated by weight reads, so time tracks the number of active experts per device, not tokens (RankCast row 19; UltraEP row 22).
- vLLM's EPLB cut token imbalance by 2.67× (2.86 → 1.07) but MoE kernel time by only 1.92× [paper, row 12].
- For a chassis chip that streams all its experts' weights every step (every expert is active at these batch sizes, per RankCast's M ≈ 14–15.6 of 16), the weight-streaming part is balanced by construction. Only the compute part sees max/mean.
- If a chip is sized so that compute time at mean load is a fraction h of its weight-streaming time, the step multiplier is about max(1, h × max/mean) [estimate]. At h = 1 (exactly at the roofline knee) it is the full max/mean. With h = 0.5 (2× compute headroom), a static max/mean of 2.0 costs nothing.
- **Compute headroom is therefore a direct substitute for rebalancing.** The chassis model should expose h as a parameter rather than apply the factor blindly.

**Replication cost differs on a memory chassis** [estimate]. On GPUs a redundant expert costs HBM capacity. On a DDR chassis capacity is cheap, but a replica's weights are streamed on a second chip every step, so 32 redundant experts out of 256 add up to about 12.5% weight traffic on the chips holding them. This partly offsets the gain when a chip is bandwidth-bound.

## 3. What is missing or uncertain

1. **No per-device decode token imbalance for Qwen3-235B at EP ≥ 8.** The only Qwen3 decode measurements are:
   - active experts per rank at EP8 (RankCast);
   - per-expert skew (TEMPO, Bambhaniya);
   - a 2-GPU split of the 30B model (BubbleTea).

   The Qwen3 static factors are therefore extrapolations.
2. **DeepSeek has never published production imbalance numbers.** Its profiles assume perfectly balanced routing (row 30). The DeepSeek-V3 report gives no inference MaxVio.
3. **Workload dependence dominates.** Single-domain traffic (translation, coding agents, GSM8K) gives 2.5–2.9 at 32 devices. Mixed traffic and simulations give 1.8–2.3. Our deployment's traffic mix is unknown.
4. **Rebalanced numbers are mostly in-distribution.** SGLang and TensorRT-LLM fitted EPLB on the same data they scored. vLLM refreshed from the previous 1,000 steps, which is close to in-distribution. The only drift-stressed result (vExpert) is much worse (1.75–2.3), and its batch-size definition (per GPU vs global) is not stated.
5. **Several key values are read from plots:** SGLang rows 1–3 and 27, MegaScale-Infer row 28, Bambhaniya row 26. The SGLang simulation does not state whether it used prefill or decode statistics.
6. **Imbalance is per layer and per step,** and the step time sums the per-layer maxima. TensorRT-LLM and vLLM report averages of per-layer, per-step values, which is the right quantity. The SGLang simulation's aggregation is not stated.
7. **Step-to-step fluctuation:**
   - SGLang decode with EPLB: 1.10–1.28 over about 75 steps (plot).
   - TensorRT-LLM and MegaScale-Infer both report decode hot spots that are stable over tens to hundreds of iterations, which is why periodic rebalancing works.
   - No source gives a coefficient of variation or Gini for device load. TensorRT-LLM gives standard deviations: by rank 491.6 tokens on a mean of 1024 without EPLB (CV ≈ 0.48), and 52.0 with EPLB (CV ≈ 0.05) [paper, converted].
8. **The 2026 papers (vExpert, RankCast, UltraEP, EasyBalance, BubbleTea, TEMPO, Bambhaniya) are arXiv preprints,** and the LMSYS, vLLM and TensorRT-LLM sources are engineering blogs. None are peer-reviewed, except Capacity-Aware Inference, which is listed as ICLR 2026.

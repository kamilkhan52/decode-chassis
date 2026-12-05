# I. Hardware features that let MLA decode attention run near peak

Literature pass, 2026-12-05 (Claude Opus 5.5 subagent). Public sources only. Where a page could not be
fetched, this is stated and the claim rests on search snippets. One fetch of the AMLA paper's HTML body
failed, so its architecture details come from the abstract and search snippets.

## Summary

The best MLA decode kernels reach high efficiency only on hardware whose non-matrix units keep pace with
the matrix unit. On Hopper (H800), FlashMLA reaches 660 TFLOPS, which is 67% of nominal BF16 peak and
about 76% of the clock-throttled peak. Huawei's AMLA kernel reaches 86.8% of peak on Ascend 910, and
FlashMLA's Ascend 950 decode kernels reach 83–86%. On Blackwell (B200), the same class of kernel gets
only about 30–46% of BF16 peak. The tensor cores doubled, but the exponential units and shared-memory
bandwidth did not. FlashAttention-4 (March 2026) names this "asymmetric hardware scaling", and NVIDIA
doubled the exponential (SFU) rate in Blackwell Ultra in response.

Weight-absorbed MLA is one fixed matrix shape, a 64-head × 576 query tile against shared 576-wide
latent rows. A small dataflow chip can therefore be designed around it. The requirements are:

- a matrix array fed directly from local SRAM by DMA engines;
- an accumulator store of about 128 KB per core for the 64 × 512 FP32 output;
- about one exponential per 500–1,000 matrix FLOPs;
- FP8 decode into the matrix datapath, without a pass through the vector cores;
- a cheap way to rescale the output.

Getting from 0.3 to 0.75 of peak took 6–14 months on every platform with a published kernel. A new
chip would therefore need simulation evidence of the inner loop before launch to justify assuming 0.6–0.75.

## 1. How the fastest kernels get their speed

**FlashMLA on Hopper.** DeepSeek open-sourced FlashMLA in February 2025 and released a rewritten kernel
on 2025-04-22. Its README gives "up to 3000 GB/s in memory-bound configuration and 660 TFLOPS in
computation-bound configuration on H800 SXM5" [vendor spec, i.e. developer-reported]. The April 2025
deep dive describes how it gets there:

- **Work split.** Each SM owns a 64-row query tile (64 heads) and streams 64 × 576 K blocks. Each block
  is loaded as "9 TMA copies of 64 × 64", and "GEMM operations begin as soon as each TMA copy completes".
- **Register limit.** WGMMA keeps the 64 × 512 FP32 output in registers, which takes 32,768 registers.
  "With only 65,536 32-bit registers per SM, we can store only one output matrix per SM." FlashAttention-3's
  ping-pong schedule therefore does not fit.
- **"Seesaw" schedule.** DeepSeek's replacement splits the output into two 64 × 256 halves, one per
  warpgroup. This lets the kernel "overlap CUDA Core and Tensor Core operations by interleaving the two
  warpgroups".
- **Other measures.** EVICT_FIRST cache hints, a tile scheduler, and programmatic dependent launch to
  overlap the split-KV kernel with the combine kernel.

The deep dive reports up to 80% tensor-core utilisation of the throttled peak, which is about 865 TFLOPS
at about 1,600 MHz. 660 TFLOPS is 67% of the 990 TFLOPS nominal peak [paper/vendor; percentage is our
arithmetic].

**FlashMLA FP8 sparse kernel (2025-09-29).** On H800 the kernel is "dequantization-bound". It needs
about 50 cycles per token to convert FP8 to BF16 on CUDA cores, against about 34 cycles of MMA, because
"the H800 cannot directly cast float8_e4m3 to bfloat16". The fix pairs CTAs in a cluster so each one
dequantises half the KV. The result is 410 TFLOPS [vendor spec].

**FlashMLA on Blackwell.** On B200 the README reports 670 TFLOPS for decoding, later 950 TFLOPS for the
fused kernel, and up to 1,024 TFLOPS for sparse decoding (CUDA 13.3) [vendor spec]. Against a B200 dense
BF16 peak of about 2.25 PFLOPS, that is 30–46% [estimate].

**TensorRT-LLM on Blackwell.** The DeepSeek-R1 throughput blog (updated through 2026) lists the
techniques: "2CTA Group variant of the Tensor Core 5th MMA instructions", "overlapping MLA with softmax
using interleaved tiles", and FP8 Q and FP8 KV in "FP8 Multi-Query Attention". Together they give a 20%
end-to-end gain, and the FP8 KV cache alone gives 6% [vendor spec]. The blog reports no kernel TFLOPS.

**FlashAttention-4** (Zadouri, Dao et al., arXiv 2603.05451, March 2026) is general attention, not MLA.
It reaches 1,613 TFLOPS on B200, which is 71% utilisation [paper]. To get there it needs:

- software-emulated exponentials;
- "conditional softmax rescaling";
- tensor memory (TMEM) and 2-CTA MMA.

**FlashInfer.** The first MLA decode kernel was PR #551, merged 2024-11-02. It ran on CUDA cores and fell
to about 4.6% of memory bandwidth at 128 heads on an RTX 4090 [measured by others]. A later two-warpgroup
version (PR #804) reached about 2.0–2.1 TB/s of 3.35 TB/s on H100 [measured by others].

**SGLang FP8 KV bug.** SGLang issue #35291 (2026-08-18) found that the fa3 and flashinfer_mla backends
dequantise the entire FP8 KV pool every layer. That copy took 43.7% of a decode step on 8× H200, and
switching to FlashMLA made decode 1.78× faster [measured by others]. This matches our finding that
portable paths lag the best kernels by large factors, often for reasons outside the inner loop.

**ThunderMLA** (Hazy Research, 2025-03-04) claims 20–35% gains over FlashMLA on ragged batches. It gets
them from a roughly 250-line megakernel with static scheduling, which removes launch and tail overheads
[measured by others].

## 2. Compute-bound or memory-bound, and what limits the kernel

The deep dive gives the ratio of compute to memory traffic as about 2·h_q·s_q. The kernel is compute-bound
on H800 when h_q·s_q is at least about 128, and DeepSeek runs decode without tensor parallelism, so
h_q = 128 [paper].

Per KV token per head, the absorbed form costs 2 × 576 FLOPs for QK and 2 × 512 FLOPs for PV, a total of
2,176 FLOPs. At 128 heads that is about 242 FLOP per byte with a BF16 KV of 1,152 bytes per token, and
about 430 FLOP per byte with an FP8 KV of about 656 bytes per token [estimate].

- **On GPUs:** both sit at or above the H800 ridge point, 296 BF16 FLOP per byte.
- **On our chip:** both are well above the ridge point of about 200 FP8 FLOP per byte, so the attention
  efficiency we assume sets the attention time directly.
- **Under tensor parallelism:** splitting heads drops the intensity. An AITER issue estimates about
  60 FLOP per byte for Kimi-K3 at TP8, which is memory-bound [measured by others].

**Limits besides the tensor cores:**

- **Exponentials.** Blackwell's MUFU rate is "unchanged from the prior generation (16 ops/clock)" (FA4,
  via snippet). One exponential per 2,176 FLOPs then costs about 12% of MMA time on H800 but about 23% on
  B200 [estimate]. NVIDIA's Blackwell Ultra blog (2026-02-25) measures exp2 at 10,024 Gop/s on GB300
  against 4,943 on GB200. It says the slow SFUs "force the Tensor Cores to idle" between the two matrix
  multiplies, and reports that doubling the SFU rate gives about 35% more FP8 attention throughput
  [vendor spec].
- **Register and accumulator capacity.** See the seesaw schedule above. On Blackwell, TMEM holds the
  accumulator.
- **Shared-memory bandwidth.** FA4 names it alongside the exponential units as a unit that "scale[s]
  more slowly or remain[s] unchanged".
- **FP8 dequantisation** on vector or CUDA cores.
- **Rope and scale handling.** The 64-wide rope part is kept in BF16 by FlashMLA and by SnapMLA
  (arXiv 2602.10718, 2026), which cites "scale misalignment" in the FP8 PV product.
- **Output rescaling.** Repeated rescaling of the 64 × 512 output is the target of AMLA.

## 3. Evidence from hardware other than NVIDIA

**Huawei Ascend: the strongest evidence.** AMLA (arXiv 2509.25224, 2025-09-24) reaches 614 TFLOPS,
"86.8% of the theoretical maximum FLOPS", on Ascend 910 [paper]. Two ideas get it there:

- replacing the floating-point multiply in output rescaling with an integer add on the FP32 exponent bits;
- a "Preload Pipeline" that keeps the Cube (matrix) unit saturated while the Vector unit does softmax.

FlashMLA's own Ascend 950 kernels (2026-09-30 and 2026-11-26) reach 360–372 TFLOPS on decode, which
is 83–86% of peak [vendor spec]. The README of the 2026-09-30 release says it dropped Hopper support.

Ascend's separate Cube and Vector units, DMA-fed buffers, and fixed tile shapes look much like the
simple dataflow chip we have in mind. The lag was about 8 months after R1 for the paper, and about
20 months for 950-class kernels.

**AMD.** AITER's `mla_decode_fwd` was in use by early-to-mid 2025. The ROCm blog of 2025-08-25 reports
only speedups (up to 2× over non-AITER) and gives no TFLOPS. FP8 persistent MI355X kernels were still
being added and fixed in 2026: PR #6455 added them, and issue #7007 reports nondeterministic output. No
percentage of peak is published.

**Google TPU.** The Ragged Paged Attention paper (arXiv 2604.15464, April 2026) reports 86% of memory
bandwidth in decode for GQA, not MLA [paper]. The vLLM TorchTPU post (2026-10-20) lists "Dense and
sparse Multi-head Latent Attention (MLA)" Pallas kernels without numbers.

**Tenstorrent.** Tenstorrent claims 300–350 tokens per second per user on DeepSeek-R1 with 16 Galaxy
Blackhole servers (April 2026) [press report]. It has published no attention efficiency.

**SambaNova.** SambaNova, which builds dataflow chips, served the full R1 671B at 198 tokens per second
on 2025-02-13, about 3.5 weeks after R1 was released [press report]. Its kernel efficiency is unknown.

**Groq and Cerebras** served only distilled R1 models in 2025 (search snippets).

**Intel Gaudi and AWS Trainium.** We found no public MLA kernel or efficiency figures. Gaudi runs
DeepSeek through a vLLM fork. For Trainium, no NKI MLA kernel was found.

## 4. Hardware features that matter, and whether a simple decode chip could have them

| Feature | Why it matters | Plausible on a simple dataflow chip? |
|---|---|---|
| Matrix unit fed straight from local SRAM by asynchronous DMA, with fine-grained arrival signals | FlashMLA's per-64×64 TMA overlap; Ascend's MTE preload | Yes. This is the native dataflow style. |
| Accumulator store of about 128 KB per core for a 64×512 FP32 output, plus a 64×576 query tile (36 KB in FP8) and a double-buffered KV tile (about 72 KB in FP8) | The register limit forced the seesaw schedule on Hopper; TMEM fixes it on Blackwell | Yes. About 250 KB of SRAM per core [estimate]. |
| About 1 exponential per 500–1,000 matrix FLOPs, or a cheap exp2 in the vector unit | Blackwell's MUFU bottleneck; the doubled SFU rate in Blackwell Ultra | Yes. Exp2 is small logic. The ratio must be chosen deliberately. |
| FP8 (and FP4) KV decoded in the matrix datapath, FP8×FP8 with FP32 accumulation, BF16 rope lane | The dequantisation-bound H800 kernel | Yes. A fixed-function converter. |
| Cheap output rescale, by exponent-add (AMLA) or a deferred or conditional rescale | Rescaling the 64×512 output per KV block | Yes. An integer adder on exponent bits. |
| Static scheduler for split-KV and ragged batches | ThunderMLA's tail and launch losses | Yes. Compiler-scheduled. |

**What would justify assuming 0.6–0.75 of peak at launch:**

- a cycle-level simulation or RTL model of the 64-head × 576 inner loop in which the matrix array is the
  critical resource (exponential, rescale, dequantisation and DMA each below about 50% of MMA time and
  overlapped), checked against the FlashMLA H800 point of about 76% of throttled peak;
- a vendor's MLA kernel shown at tape-out with measured TFLOPS;
- precedent of a design with separate matrix and vector units: Ascend reached 87%, but only after
  dedicated research.

Without such evidence, the history in this note supports assuming about 0.3–0.5 of peak in the first
year.

## Sources

- FlashMLA README: https://github.com/deepseek-ai/FlashMLA (accessed 2026-12-05). Older version at
  https://raw.githubusercontent.com/deepseek-ai/FlashMLA/07a1089/README.md
- FlashMLA deep dive (2025-04-22): https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20250422-new-kernel-deep-dive.md
- FlashMLA FP8 sparse deep dive (2025-09-29): https://github.com/deepseek-ai/FlashMLA/blob/main/docs/20250929-hopper-fp8-sparse-deep-dive.md
- TensorRT-LLM blog 3: https://nvidia.github.io/TensorRT-LLM/blogs/tech_blog/blog03_Optimizing_DeepSeek_R1_Throughput_on_NVIDIA_Blackwell_GPUs.html
- FlashAttention-4, arXiv 2603.05451 (2026-03-05): https://arxiv.org/abs/2603.05451
- NVIDIA Blackwell Ultra softmax blog (2026-02-25): https://developer.nvidia.com/blog/making-softmax-more-efficient-with-nvidia-blackwell-ultra
- AMLA, arXiv 2509.25224 (2025-09-24): https://arxiv.org/abs/2509.25224
- ThunderMLA (2025-03-04): https://hazyresearch.stanford.edu/blog/2025-03-04-thundermla
- FlashInfer PR #551: https://github.com/flashinfer-ai/flashinfer/pull/551
- SGLang issue #35291: https://github.com/sgl-project/sglang/issues/35291
- SnapMLA, arXiv 2602.10718: https://arxiv.org/abs/2602.10718
- AMD AITER MLA blog (2025-08-25): https://rocm.blogs.amd.com/software-tools-optimization/aiter-mla/README.html
- AITER PR #6455 and issues #7007 and #4541 (search snippets only): https://github.com/ROCm/aiter
- Ragged Paged Attention, arXiv 2604.15464: https://arxiv.org/abs/2604.15464
- vLLM TorchTPU (2026-10-20): https://vllm.ai/blog/2026-10-20-vllm-torchtpu
- Tenstorrent R1 claims (search snippets): https://theregister.com/2026/04/28/tenstorrent_galaxy_blackhole_ai_servers_ga
- SambaNova R1 (2025-02-13, search snippets): https://businesswire.com/news/home/20250213759244/en/SambaNova-Launches-the-Fastest-DeepSeek-R1-671B-with-the-Highest-Efficiency
- Geens and Verhelst, hardware-centric MLA analysis, arXiv 2506.02523: https://arxiv.org/abs/2506.02523

# Measured speculative decoding on Blackwell: Llama-3.x-70B and Qwen3-235B-A22B (spec vs no-spec pairs)

Search date: 2026-12-12 (about 15 minutes, public web only). Written by a Claude Opus 5.5 subagent.

**Bottom line.** No public source found gives a Blackwell **throughput-versus-per-user-speed curve with and without
speculation** for Llama-3.1/3.3-70B or Qwen3-235B-A22B. The only usable same-hardware pair is NVIDIA's SPEED-Bench
paper: Llama 3.3 70B on one B200 at a fixed batch of 16 (and 32). It reports per-step latencies with and without EAGLE-3,
from which per-user speed and per-GPU throughput can be derived. For Qwen3-235B there is only a speed-up ratio (about 1.0×
at batch 32 in SGLang), with no absolute numbers. InferenceX (SemiAnalysis) has iso-interactivity MTP-vs-off pages on
B200/B300/GB200/GB300, but only for other models (Qwen 3.5 397B-A17B, DeepSeek R1, GLM 5, MiniMax M3, Kimi K3,
DeepSeek V4). Those are listed below as proxies.

Tag legend: **[paper]** = number printed in a paper; **[measured by vendor]** = a vendor or benchmark operator's own
measurement as shown on its page; **(read)** = copied from the page; **(derived)** = computed here from read numbers, with
the formula given.

## 1. Usable pairs: target models on Blackwell

### 1a. SPEED-Bench (NVIDIA), Table 10: Llama 3.3 70B, 1× B200, batch 16, EAGLE-3, draft length 3

- Source: https://arxiv.org/abs/2604.09557 (v1 10 Feb 2026, v2 28 May 2026; all authors NVIDIA), Appendix H.3, Table 10.
- GPU: "All experiments used a single NVIDIA B200 GPU, except for DeepSeek and Qwen models" (read). Table 11 gives Llama 3.3 70B TP=1.
- Engine: Table 13 lists TensorRT-LLM 1.2.0rc1 / 1.2.0rc7, SGLang v0.5.7 and vLLM v0.13.0. The paper does **not** say which engine ran Llama 70B. Precision and OSL are not stated. A single B200 (about 180 GB) fits BF16 70B weights, so BF16 is possible, but this is unconfirmed.
- The paper gives the autoregressive step time t_ar and the speculative step time t_sd in ms, AL (mean accepted tokens per step, including the bonus token), the measured ("Actual") speed-up, and the speed-up "Projected" as AL × t_ar / t_sd.
- Derived per-user speed: no-spec = 1000 / t_ar; spec = 1000 × AL / t_sd (tok/s/user). Derived throughput per GPU = 16 × per-user speed. Both assume pure decode steps with no prefill interference.

| Data | ISL | t_ar ms (read) | t_sd ms (read) | AL (read) | Measured speed-up (read) | No-spec tok/s/user (derived) | Spec tok/s/user (derived) | No-spec tok/s/GPU (derived) | Spec tok/s/GPU (derived) |
|---|---|---|---|---|---|---|---|---|---|
| High-entropy prompts | 1k | 19.6 | 25.9 | 2.12 | 1.63× | 51.0 | 81.9 | 816 | 1,310 |
| Low-entropy prompts | 1k | 19.6 | 25.9 | 2.93 | 2.23× | 51.0 | 113.1 | 816 | 1,810 |
| High-entropy prompts | 2k | 20.4 | 27.5 | 1.86 | 1.39× | 49.0 | 67.6 | 784 | 1,082 |
| Low-entropy prompts | 2k | 20.4 | 27.5 | 2.59 | 1.91× | 49.0 | 94.2 | 784 | 1,507 |
| High-entropy prompts | 8k | 25.2 | 34.1 | 1.17 | 0.85× | 39.7 | 34.3 | 635 | 549 |
| Low-entropy prompts | 8k | 25.2 | 34.1 | 1.19 | 0.87× | 39.7 | 34.9 | 635 | 558 |

All of these are [paper]. (The same table also gives a "Vanilla" small-draft-model row: Llama-3.2-1B draft, AL 2.47–3.21, 1.09–1.74×.)

Caveats:
- This is an **iso-batch** pair, not an iso-per-user-speed pair. At batch 16, speculation raises per-user speed and per-GPU throughput by the same factor.
- The no-spec baseline runs at about 40–51 tok/s/user, which is the band of interest. The spec run at the same batch is faster per user (68–113 tok/s/user). So at an iso-speed of about 50 tok/s/user, the throughput gain is **at least** the iso-batch gain, because speculation could run a larger batch. The paper gives no curve to say how much more.
- At 8k ISL, the EAGLE-3 acceptance length collapses (1.17–1.19, which the paper attributes to the draft's training context length), and speculation loses (0.85–0.87×).
- Batch 16 on a single B200 is far below the throughput-optimal batch. Speed-up generally shrinks as batch grows (Meta, below).

### 1b. SPEED-Bench Table 1 (Qualitative split, batch 32, draft length 3): speed-up ratios only

| Model | GPUs | Engine | Temp | Method | Mean AL (read) | Mean speed-up (read) |
|---|---|---|---|---|---|---|
| Llama 3.3 70B | 1× B200 | not stated (TRT-LLM / vLLM / SGLang) | 0 | EAGLE-3 | 2.44 | 1.90× [paper] |
| Llama 3.3 70B | 1× B200 | not stated | 1 | EAGLE-3 | 2.37 | 1.75× [paper] |
| Qwen3 235B (A22B) | 8 GPUs, TP8/EP8; B200 implied by the setup sentence, not stated explicitly for Qwen | SGLang (marked *) | 0 | EAGLE-3 | 2.36 | 1.06× [paper] |
| Qwen3 235B (A22B) | same | SGLang | 1 | EAGLE-3 | 2.26 | 1.03× [paper] |

No absolute tok/s, TPOT or ISL/OSL are printed for these rows. The Qwen3-235B result is notable: at batch 32 on 8 GPUs,
EAGLE-3 is roughly break-even (1.03–1.06×) despite an AL of about 2.3. Table 9 gives Qwen3-235B tree-draft ALs (top-k 8,
DL 7: 3.65) but no speed.

## 2. Partial or near misses (checked, not usable as pairs)

| Source | What it has | Why it is not usable |
|---|---|---|
| nvidia/Qwen3-235B-A22B-Eagle3 model card, https://huggingface.co/nvidia/Qwen3-235B-A22B-Eagle3 (6 Aug 2025) | B200, TRT-LLM 1.1.0rc1, TP8, max_batch 32, max_draft_len 3. MT-Bench acceptance length (read): writing 2.21, roleplay 2.07, reasoning 2.32, math 2.67, coding 2.19, extraction 2.45, stem 2.24, humanities 2.10 [measured by vendor] | No throughput and no no-spec baseline |
| SGLang Qwen3 cookbook, https://docs.sglang.io/cookbook/autoregressive/Qwen/Qwen3 | 8× B200, TP8, SGLang 0.5.6, Qwen3-235B-A22B-Instruct-2507, ShareGPT. **No-spec only** (read): conc. 1 → 96.65 tok/s output, TPOT 10.12 ms; conc. 16 → 832 tok/s, mean TPOT 16.36 ms; conc. 100 → 2,739 tok/s total, mean TPOT 32.94 ms (precision not stated, so probably BF16) [measured by vendor] | Benchmark launch commands have no EAGLE-3. Recommends EAGLE-3 (steps 3, topk 1, 4 draft tokens) but gives no spec numbers. Useful as a **no-spec B200 Qwen3-235B anchor**: about 30 tok/s/user at about 342 tok/s/GPU (derived: 2,739 / 8) |
| lmsys/Qwen3-235B-A22B-EAGLE3 HF card | 224 tok/s (GSM8K, AL 3.54), 241.5 tok/s (MT-Bench, AL 3.02) [measured by vendor] | GPU, batch and baseline are not stated |
| SpecBundle / SpecForge v0.2 blog, https://lmsys.org/blog/2025-12-23-spec-bundle-phase-1 ; SpecForge paper arXiv 2603.18567 | "up to 4×" / "up to 4.48×" end-to-end; "up to 4.79×" on Llama-3.3-70B | Headline maxima only (probably batch 1). The Qwen-235B chart is an image. The dashboard was not reachable |
| Meta, "Efficient Speculative Decoding for Llama at Scale", arXiv 2508.08192 | Llama 3.3 70B EAGLE AL 2.94 at spec length 3; production speed-up 1.4–2.0× at large batch; vLLM EAGLE speed-up falls from 1.3× (batch 2) to 0.7× (batch 48) | **H100**, not Blackwell. Absolute numbers are only in figures |
| Red Hat vLLM EAGLE-3 post (Jul 2025) | Llama 3.3 70B, up to 1.6× lower latency at low request rate | **4× A100**; numbers are only in figures |
| NVIDIA blog "Boost Llama 3.3 70B throughput 3×" | Draft-target (not EAGLE-3), batch 1 | **H200** |
| NVIDIA "Blackwell breaks 1,000 TPS/user" | EAGLE-3 on DGX B200 | Llama 4 Maverick, not the target models |
| NVIDIA TRT-LLM GPT-OSS-120B EAGLE-3 on GB200/B200 blog; NVIDIA DFlash blog | Blackwell EAGLE-3 vs autoregressive | gpt-oss-120b / Llama 3.1 8B only |
| AWS P-EAGLE blog | B200 | GPT-OSS 20B, and compared against EAGLE-3 rather than no-spec |
| InferenceX Llama 3.3 70B pages | B200 no-spec curves (e.g. about 6,500 tok/s/chip at about 38 tok/s/user, per search snippet, not verified here) | No spec-decode comparison exists for Llama 70B or Qwen3-235B (the /compare-spec-decode index lists 70 pages across 8 other models) |
| MLPerf Inference v5.x | Llama-2-70B, Llama-3.1-405B | Not checked in depth. Closed-division rules do not allow a draft model, so there are no paired spec results |

## 3. Proxy: iso-per-user-speed MTP-vs-off pairs on Blackwell for other models (InferenceX)

The pages say the values are "Interpolated from real benchmark data". The engine, date and acceptance rate are not
stated. The deployment footer says it is an unofficial copy whose data "may be modified or out of date". Speed-up
(derived) = MTP ÷ Off at the same tok/s/user. All per-chip numbers are [measured by vendor] (InferenceX), read.

| URL (inferencex.semianalysis.com/compare-spec-decode/…) | Model, GPU, precision, ISL/OSL | tok/s/user | MTP tok/s/chip | Off tok/s/chip | Speed-up (derived) | Concurrency MTP / Off |
|---|---|---|---|---|---|---|
| qwen-3-5-b300-fp8-mtp-vs-none | Qwen 3.5 397B-A17B, B300, FP8, 1k/1k | 67 | 2,963 | 1,169 | 2.53× | ~90 / ~36 |
| same | same | 94 | 1,913 | 731 | 2.62× | ~42 / ~16 |
| same | same | 120 | 1,299 | 484 | 2.68× | ~23 / ~8 |
| qwen-3-5-b200-fp8-mtp-vs-none | Qwen 3.5 397B-A17B, B200, FP8, 8k/1k | 74 | 8,147 | 4,542 | 1.79× | ~52 / ~29 |
| same | same | 124 | 5,867 | 2,631 | 2.23× | ~23 / ~10 |
| same | same | 175 | 4,342 | 1,338 | 3.25× | ~12 / ~4 |
| deepseek-r1-gb200-fp4-mtp-vs-none | DeepSeek R1, GB200 NVL72, FP4, 1k/1k | 57 | 11,333 | 6,442 | 1.76× | n/a |
| same | same | 97 | 7,092 | 549 | 12.9× | n/a |
| glm-5-1-b200-fp4-mtp-vs-none | GLM 5/5.1, B200, FP4 | ~40 | ~1,269 | ~1,089 | ~1.17× | n/a (from a search snippet, not fetched) |

Notes:
- None of the fetched pages has a point in the 35–50 tok/s/user band for Qwen 3.5. Its lowest points are 67 (B300) and 74 (B200).
- The B200 8k/1k per-chip values are higher than the B300 1k/1k values, which is implausible for a like-for-like setup. Per-chip normalisation or the serving setup (disaggregation, which GPUs are counted) probably differs. Treat the ratios, not the absolute values, as the usable part.
- The trend matters for our model. The gain from MTP grows with per-user speed. At the lowest per-user speeds (about 40–60 tok/s/user) it is about 1.2–1.8× (GLM 5 B200 about 1.17×, R1 GB200 1.76×, Qwen 3.5 B200 1.79× at 74).

## Searched and found nothing usable

NVIDIA developer blog (EAGLE-3 + Llama 3.3 70B / Qwen3-235B on Blackwell), TensorRT-LLM perf overview (no spec rows seen in
the snippets), lmsys.org blog (SpecBundle, Vertex EAGLE-3 = Llama 4 Scout), vLLM blog (InferenceMAX post, no Llama spec),
InferenceX compare-spec-decode index (full list read), HF cards (nvidia Qwen3-235B Eagle3, lmsys Qwen3-235B EAGLE3,
lmsys SGLang-EAGLE3-Llama-3.3-70B: no throughput results on the card).

## Summary
1. Is there a public Blackwell Llama-70B or Qwen3-235B spec-vs-no-spec pair at the **same per-user speed**? **No.** The only same-hardware pair is at the same *batch* (SPEED-Bench, NVIDIA, arXiv 2604.09557, Table 10/Table 1).
2. Best candidate: SPEED-Bench Table 10, Llama 3.3 70B on 1× B200, batch 16, EAGLE-3 with draft length 3. The no-spec baseline runs at about 49–51 tok/s/user (derived from t_ar 19.6–20.4 ms). For Qwen3-235B, the same paper gives only 1.03–1.06× (SGLang, batch 32, 8 GPUs).
3. Speed-up at about 50 tok/s/user (no-spec baseline speed, iso-batch): 1.63× (high-entropy) to 2.23× (low-entropy) at 1k ISL; 1.39–1.91× at 2k ISL; 0.85–0.87× at 8k ISL [paper]. The iso-speed throughput gain would be at least as large, but it is not measured.

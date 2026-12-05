# Literature cluster D: LLM decode on CPU / DDR5 servers and hybrid CPU+GPU MoE serving

Access date for all sources: 2026-12-04. Provenance tags: [paper], [vendor spec], [press], [community benchmark], [estimate].
Vendor and community figures are **claims** unless stated otherwise. Status: IN PROGRESS (file created early; sections appended as sources are read).

## Summary

(pending)

## Per-system notes

### Working notes (raw, to be rewritten)

- llama.cpp discussion #11733 (fairydreaming, Feb 2025): likwid-bench load BW and tg128 for 1x 9374F (12ch DDR5-4800), 2x 9175F (8ch/socket DDR5-6400), 2x 9654 (12ch/socket DDR5-4800). Turin ~92% of theoretical, Genoa ~74-80%. DeepSeek R1 Q4_K_S tg128: 9.08 (1x9175F) -> 9.79 dual; 8.48 (1x9654) -> 8.67 dual. Llama 70B F16: 2.35 -> 4.30 (P1).
- KTransformers SOSP'25: 2x Xeon 8452Y, MLC 220 GB/s per socket local, 125 GB/s cross-socket. NUMA-aware TP up to 1.63x decode. AMX peak measured 21.3 TFLOPS per socket (of 73.7 theoretical in their framing); AVX-512 better in decode. Decode absolute numbers only in bar chart (Fig 12): DS-3 BF16 under ~25 tok/s axis, Int4 under ~40 tok/s axis.
- KTransformers tutorial: 2x Gold 6454S, DDR5-4800 8ch/socket, 4090D; DS-V3 Q4_K_M decode 8.73 (1 socket, 8 experts), 12.208 (2 sockets, 8 experts), 13.69 (6 experts), llama.cpp 4.51.
- SGLang Intel blog (lmsys 2025-07-14): 2x 6980P, 24x64GB MRDIMM-8800, SNC on (6 NUMA), TP=6, conc 1, 1024/1024. TPOT ms: R1 INT8 67.99 (llama.cpp Q8 172.01); R1 FP8 77.72; Qwen3-235B INT8 51.84 (llama.cpp 214.9); R1-Distill-Llama-70B INT8 76.53 (llama.cpp 194.97); Llama-3.2-3B BF16 1 socket 16.98. Claims 85% BW efficiency = 1.45 TB/s for INT8 MoE (method not stated). Comm ~3% of e2e.
- heise: 2x6980P MRDIMM-8800 MLC triad-like 1.21 TB/s, all-read ~1.51 TB/s, theoretical 1.69 TB/s; Epyc 9654 pair 704/745 GB/s; Epyc 9005 pair (DDR5-6000) just under 900 GB/s triad-like.
- llama.cpp #12088 (ubergarm): 2x6980P, 24x64GB DDR5-6400; MLC triad-like 939.6 GB/s (SNC on) / 919.0 (SNC off); all-reads 1126/1108 GB/s; cross-node idle latency 449 ns vs local 131 ns. DeepSeek R1 1 socket SNC off: ik Q4_K_M TG 10.02, ik Q8_0 TG 7.52, llama.cpp Q4_K_M 7.82, Q8_0 6.15. Dual socket llama.cpp Q4_K_M best 5.34 (worse than 1 socket).
- STH: 2x EPYC 9965 Ollama DeepSeek-R1 FP16 ~1.4 -> 2.0-2.1 tok/s after tuning.
- Intel HPC/AI deck: MRDIMM-8800 vs DDR5-6400 STREAM Triad gain ~1.31-1.33x (theory 1.375).
- OSDI'26 (arXiv 2606.10493, Wang et al.): 2x EPYC 9355, 24x DDR5-6400 48GB, 1228 GB/s theoretical; 2x RTX 5090. FP8 GEMV kernel 947.1 GB/s (77%), post-scaling 815; AOCL FP32 GEMV 992.7 GB/s. FP8 DS-R1 21.5 tok/s single stream; Kimi-K2 FP8 22.4; Q4_K_M R1 28 tok/s (1K-8K), 19 at 128K; KTransformers 22, ik_llama ~14 on same box. CPU MoE ~60% of decode time; MoE ~450 us/layer. Batch scaling: 1.56x (b2), 1.58x (b4), 1.61x (b6). KT per-request 22.7 -> 13.6 at b2. Cites KTransformers effective BW ~221 GB/s (~50% of nominal).
- Na et al. (Georgia Tech, "Understanding Performance Implications of LLM Inference on CPUs"): SPR Max 9468 DDR5 233.8 GB/s + HBM 588 GB/s per socket config; 96 cores (2 sockets) worse than 48 cores due to UPI; SNC mode degraded; decode BW bound, batch pushes towards compute-bound with AMX.
- Grace: NVIDIA guide STREAM triad min 800 GB/s for Grace CPU Superchip (144 thr), example 806.8 GB/s; GH200 (dnhkng) Grace local triad 348 GB/s best, cross-socket 112-119 GB/s.
- AMD vLLM blog (2025-11-05): 1P EPYC 9555 (12x128GB DDR5-6400), Llama-3.1-8B BF16 vLLM+ZenDNN, TPOT<=100 ms: 680.58 tok/s @76 prompts (128/256), 586.18 @68 (256/512), 378.03 @43 (1024/1024). 1P Xeon 6767P (8x64GB MRDIMM @8000): 385.62-435.98 / 387.9-419.63 / 249.53-266.91.
- ZenDNN 6.0 (2026-07-10): 1P 9755 single vLLM instance 96 cores, DDR5 at 6000, Llama 8B BF16 TPOT p95<=400ms: 168.63 native / 202.64 zentorch / 252.9 DA8W8. 2P 7 instances: 223.83 / 306.12 / 629.76.
- Apple llama.cpp #4167 (Metal GPU, not CPU): M2 Ultra 800 GB/s, 7B F16 41.02, Q8_0 66.64, Q4_0 94.27; M4 Max 546 GB/s: 31.64 / 54.05 / 83.06.
- Kimi-K2.5 Q4_K_S (~522 GB) on 1x EPYC 9175F 12ch DDR5-6400 llama.cpp CPU-only: 12.94 tok/s decode at 8K (16 thr), 9.34 at 128K.

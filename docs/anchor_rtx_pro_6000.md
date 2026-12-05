# Anchor: an off-the-shelf GDDR7 box (RTX PRO 6000) against HGX B300, measured

Written 2026-12-04 (session 3). Data: SemiAnalysis InferenceX API, model Qwen3.5-397B-A17B, FP4, SGLang,
8,192 input + 1,024 output tokens, aggregated serving (prefill and decode on the same GPUs), no multi-token
prediction. Raw file `data/external/inferencex_2026-12-04/bench_Qwen3.5-397B-A17B.json`; extract
`results/anchors/qwen35_rtx6000pro_vs_b300.csv` `[benchmark]`.

The RTX PRO 6000 Blackwell is the nearest thing on the market to a "GDDR7 decode chip": a GB202 die with a 512-bit
GDDR7 bus, 96 GB, about 1.6–1.8 TB/s, 600 W, and no NVLink (PCIe 5.0 only) `[vendor spec]`.

| System | Layout | Concurrency | tok/s per user | Output tok/s per GPU |
|---|---|---|---|---|
| RTX PRO 6000 | TP4 | 16 | 28.8 | 108 |
| RTX PRO 6000 | TP4 | 4 | 53.4 | 50 |
| HGX B300 | TP2 EP2 | 128 | 27.7 | 1,685 |
| HGX B300 | TP2 EP2 | 64 | 43.2 | 1,313 |
| HGX B300 | TP4 | 64 | 55.1 | 828 |

At about 28 tok/s per user the B300 delivers **about 16× the RTX PRO 6000's output per GPU**, for about 4.5–5× the
memory bandwidth. At about 54 tok/s per user the ratio is about 23× (B300 interpolated between its 43 and 64 tok/s Pareto points, about 1,130 per GPU).

**Per dollar** `[estimate]`: RTX PRO 6000 Server Edition $12–14k per card in retail listings (Newegg $11,989; CDW
$13,825; the workstation edition $9,050), plus about $2–4k per card of server share, so $14–18k per GPU slot.
HGX B300 server $420–650k (mid $500k) is $52–81k per GPU (mid $62.5k). Tokens/s per $1,000 at about 28 tok/s per user:
RTX PRO 6000 ≈ 108 / 16 = **6.8**; B300 ≈ 1,685 / 62.5 = **27**. **B300 is about 4× better per dollar**, and about
6× better at 54 tok/s per user.

**Why this matters for the chassis.** This is a real, contemporary GDDR7 part with mature software, and it loses
to B300 per dollar by about 4×, not because GDDR7 bandwidth is expensive (the card's memory costs a few thousand
dollars) but because (1) its chips talk over PCIe, so tensor-parallel decode pays slow all-reduces, (2) aggregated
serving puts the 8k-token prefill on the same weak-ish compute (time to first token 1.8 s at 16 users against
0.4 s on B300), and (3) its per-chip capacity (96 GB) limits the batch. It is also NVIDIA's own product line priced
at workstation margins.

**Caveats.** Aggregated serving is not our setting (we assume prefill elsewhere), and SGLang support for the
RTX PRO 6000's architecture (SM120) was younger than for B300 in July 2026. Only 8 RTX PRO rows exist (one
TP4 configuration, four concurrencies). Qwen3.5 uses linear-attention layers (added to our workload set below), and
this anchor is a measured sanity check on EXP02, not part of the fit.

**Next step:** add Qwen3.5-397B-A17B to `data/workloads.yaml` (Gated DeltaNet layers have a fixed state instead of a
growing KV cache), model the RTX PRO 6000 as a device in `model/gpu_step.py`, and check that the step model
reproduces this 16× gap. If it does, the chassis model's interconnect and capacity penalties are credible; if the
model says the gap should be about 5×, the model is missing something that hurts small chips.

## Model check (done the same session)
Qwen3.5-397B-A17B was added to `data/workloads.yaml` (60 layers; 15 full-attention layers with a growing KV cache,
45 Gated DeltaNet layers with a fixed float32 state of about 4.2 MB per layer per sequence, read and written every
step). Our parameter count is 396.3 B against the published 397 B. Every Qwen3.5 row is held out of the EXP01 fit.

* On NVIDIA datacenter GPUs, which the model has never seen with this architecture, the median error is 10 % (B300),
  13 % (B200), 15 % (GB200), 15–22 % (H100, H200) and 27 % (GB300 disaggregated) `[model]`.
* On the RTX PRO 6000 the model is **too optimistic by about 1.5×** (median error 52 %, predicted TPOT 34 % below
  measured). Fitting two device-specific parameters to its 8 rows gives a median error of 7 % with
  **attained memory efficiency 0.49** (the HBM GPUs reach 0.76) and **PCIe all-reduce latency 43 µs** (NVLink 14 µs).
  This uses two free parameters on one configuration (tensor-parallel 4, four concurrencies), so it is tentative. It
  could be the hardware (GDDR7 efficiency, PCIe) or the younger software for this architecture; the data cannot
  separate the two.

**Consequence.** EXP02 gains a post-hoc sensitivity, "as measured on RTX PRO 6000": chassis memory efficiency 0.49,
collective latency 3× NVLink and the GPU's 53 µs per-layer overhead. That is the outcome to expect from a chassis
of small GDDR7 chips on a PCIe-class fabric with today's software.

# EXP72: the CPU-less CXL near-memory box as a KV and attention tier beside an HGX B300 (Kamil's direction 1, variant c)

Date: 2026-12-15 03:20 PT (preregistered before any run) · Claude Opus 5.5 (research lane) · Status: preregistered.

## Question
Experiment 21 (6 Dec) put an attention-only chassis beside one HGX B300: the GPU keeps the weights, the chassis keeps the KV
cache and runs decode attention, and two network crossings per layer carry each token's query and attention output. It was
conditional: only DeepSeek-V3.2 at 128k cleared 1.10× per four-year dollar (1.29×), and every case fell below 1.0× once the
network ran at the GPU's own collective efficiency. Experiment 71 (13 Dec) found two prices that change a memory box a lot:
sharing one front-end server among four boxes instead of a host per box, and CXL switch lanes at about a fifth of an
Ethernet-class switch's price per GB/s. Does the split become worthwhile when the box is CPU-less with a CXL switch inside,
and when the GPU reaches the box over PCIe 6 / CXL instead of 800G RDMA NICs?

## Method
`tools/exp72_cxl_kv_tier.py` reuses `tools/run_exp21.py` and `model/split_decode.py` unchanged in logic (one new `Setting`
field, `lane_bps`, default 12.5 GB/s, so every EXP21 number is reproduced when it is not set). Designs: the v3 grid of
`model/chassis.py` (LPDDR5X, GDDR7, SOCAMM2; Pareto-pruned as in EXP21) under each arm's inputs. One B300 plus N ∈ {1, 2,
3, 4, 6, 8, 12, 16} boxes; tokens per four-year $ and per kW ÷ B300 alone; 35 tok/s per user; workloads as EXP21 (DeepSeek-R1
8k, V3.2 32k and 128k, Qwen3-235B 8k, Llama-3.1-70B 8k; MTP drafts for DeepSeek on both sides as in EXP21).

| Arm | Box host and in-box fabric | GPU ↔ box link |
|---|---|---|
| A0 `exp21_now` (control) | EXP21: host $20k / 1.2 kW, 112G switch lanes $139 / 1.5 W per 12.5 GB/s | 8 × 800G RDMA (ConnectX-8), $4,501 and 60 W per link, 10 µs per crossing |
| A1 `cpuless_cxl_box` | EXP71 arm C: BMC + NIC + ¼ front-end server $7.5k / 360 W (low $4.7k / 185 W, high $26.3k / 1,360 W); CXL 3.x switch lanes 7.56 GB/s, $17 / 0.375 W (low $9 / 0.19 W, high $33 / 0.625 W) | as A0 |
| A2 `cxl_attach` | as A1 | each GPU's PCIe 6 x16 into the box's CXL switch: 8 × 16 × 7.56 = 968 GB/s per direction, 2 µs per crossing (favourable 1 µs, adversarial 5 µs), one extra x16 switch port each end at the arm's lane price ($544; $288 / $1,056) and 12 W ($6 / $20) per link |

Settings as EXP21: central, favourable, adversarial (B300 attention efficiency raised to match the measured R1 frontier, no
ping-pong, 53 µs per layer, high link price), and central_neteq (network at the GPU's own fitted collective efficiency
0.176 instead of 0.8: a crossing to the box is not cheaper per byte than one inside the B300). Arm A2 is an upper bound in
one respect: an HGX B300 does not expose its GPUs' PCIe 6 lanes for external cabling today (they run to the ConnectX-8's
built-in switch), and a GPU is not a CXL host, so the box would be reached by PCIe peer-to-peer DMA into device memory that
the CXL devices expose (note M finding 7). Rerun the adversarial calibration on today's code (EXP21's was 6 Dec).

## Expected (before any run)
A0 should be within ±10 % of EXP21 (the GPU model changed since 6 Dec: EXP56's expert-parallel layouts for Qwen3). A1 lifts
the box side by +10–30 % on each case (box price falls; the GPU's $425k + power dominates the four-year cost, so the lift of
the *ratio* is smaller, +3–10 %). A2 removes most of the network's price and latency: +5–20 % over A1 centrally and larger
under central_neteq if latency, not bandwidth, was binding. I expect V3.2 128k to stay the only case above 1.10 centrally,
LPDDR5X to close on GDDR7 for capacity-limited cases, and central_neteq to stay below 1.0 everywhere, because bandwidth per
crossing (not price or latency) sets its time and PCIe 6 x16 has about the same bandwidth as an 800G NIC.

**Supports "a CXL near-memory box as a KV tier beside a B300 is worth pursuing"** if, in arm A1 or A2, some workload is
≥ 1.10× centrally *and* ≥ 1.0× under central_neteq. **Refutes** for these workloads if no workload is ≥ 1.0× under
central_neteq in either arm. In between otherwise (then the deciding question is the attained network efficiency, which
calls for a measurement, not a model). Speed: 35 tok/s only (20 and 50 only if a case qualifies).
Budget ≤ 10 CPU-h on the Mac (≤ 3 workers, niced), 0 GPU. Not covered: speculation on Qwen3 and Llama (the split model
has DeepSeek's MTP only), and the expert-offload split (EXP22 failed its rule on serial timing; LPDDR5X's cost per TB/s is
worse than GDDR7's, which that split needs).

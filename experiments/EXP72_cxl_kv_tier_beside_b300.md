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

## Result (2026-12-15 03:25 PT) [model; `results/EXP72/analysis.json`, cases in `results/EXP72/<arm>/cases/`]
Ran 03:05–03:21 PT (60 preregistered cases + 20 post-hoc; well under 1 CPU-h). Arm A0 reproduces EXP21 to three decimals in
all 20 cases (e.g. R1 0.958, V3.2 128k 1.294, Llama 1.023 central). (B300 + boxes) ÷ B300 alone, tokens per four-year $,
35 tok/s per user; **central / network at the GPU's collective efficiency** (best box of any memory; LPDDR5X best in brackets):

| Workload | A0 EXP21 box, 800G | A1 CPU-less CXL box, 800G | A2 CPU-less box over PCIe 6 | A3 = A2 at the EXP71 review's inputs (post hoc) |
|---|---|---|---|---|
| DeepSeek-R1 8k | 0.96 / 0.39 | 1.07 / 0.42 | 1.22 / 0.53 (LP 1.04 / 0.48) | 1.11 / 0.50 |
| DeepSeek-V3.2 32k | 0.77 / 0.29 | 0.85 / 0.30 | 0.92 / 0.39 | 0.88 / 0.38 |
| DeepSeek-V3.2 128k | 1.29 / 0.58 | 1.44 / 0.62 | **1.63 / 0.78** (LP 1.63 / 0.67) | 1.52 / 0.75 |
| Qwen3-235B 8k | 0.64 / 0.60 | 0.67 / 0.63 | 0.79 / 0.69 | 0.70 / 0.67 |
| Llama-3.1-70B 8k | 1.02 / 0.84 | 1.10 / 0.93 | **1.21 / 1.09** (LP 0.96 / 0.83) | **1.14 / 1.06** |

A3 (added after the EXP71 review, before any review of this note): box host = a real PCIe root (BlueField-3 class) + ¼
front-end server, $11.3k / 460 W; PCIe 6 switch $22.5 + $6 cable + one retimer ($10, 0.69 W) per lane; 70 % link attainment;
GPU-link latency ×2 (4 µs). Adversarial: A2 / A3 Llama 0.82 / 0.69, V3.2 128k 0.59 / 0.53, all others ≤ 0.49.

**Against the preregistered rule: supports, on one workload.** Llama-3.1-70B in arm A2 is ≥ 1.10 centrally (1.21) and ≥ 1.0
with the network at the GPU's own efficiency (1.09); it holds at the review's inputs (1.14 / 1.06). No other workload clears
the network check (V3.2 128k 0.75–0.78, the rest ≤ 0.69). What the result rests on, and how far it goes:
1. **The PCIe attach, not the box price, carries it.** Over the 800G network (A1) Llama is 1.10 / 0.93: below the rule.
   PCIe 6 into the box's switch cuts each crossing from 10 to 2–4 µs (160 per step: 1.6 ms → 0.3–0.6 ms at 80 layers) and
   adds 21 % bandwidth (968 against 800 GB/s), at about a tenth of the link price. An HGX B300 does not expose its GPUs'
   PCIe 6 lanes for external cabling today (they end at the ConnectX-8's built-in switch), and a GPU is not a CXL host: A2
   needs a server variant and PCIe peer-to-peer DMA into the box's device memory. It is a product-dependent upper bound.
2. **The winning box is GDDR7, not the CXL near-memory device class.** Llama's best is 48–64 GDDR7 chips at 60 FLOP/byte
   ($70–117k, 6–10 kW, one box per B300); LPDDR5X boxes reach 0.93–0.96 centrally and 0.81–0.83 on the network check. LPDDR5X
   ties GDDR7 only at V3.2 128k (1.63 in A2), where capacity counts and the network check fails.
3. **Mechanism (Llama, A3 central):** the B300 alone runs 16.5k tok/s (TP2, batch 118 per pair, not KV-limited); with the
   KV and attention on one box it serves 648 sequences at 1.41× the tokens (GPU 15.5 ms + network 3.3 ms ping-ponged
   against box attention 22.8 ms per step) for 1.24× the four-year cost. Per kW it is below the B300 (0.84–0.96).
4. **Not on the current basis.** The split model has no draft tokens for Llama or Qwen3 (DeepSeek has MTP on both sides);
   the deck's Llama answer uses speculation on both sides. Drafts verify 2–4 tokens per step, which multiplies the bytes per
   crossing and the attention work on the box while the GPU's weight reads are shared, so the split's advantage could shrink
   or grow; not known. The B300 here is our model without the measured software factor on either side.
5. **Known optimism kept from EXP21:** sequences spread evenly over box chips (no imbalance); no port-count check in the box's
   switch (EXP71 review). **Known pessimism:** box charged at full provisioned power; ping-pong pays fixed costs twice.
6. Expectations: A0 within ±10 % of EXP21 held (identical); A1 +3–10 % held at the low end and was exceeded on three workloads (+5–12 %); A2 +5–20 % over A1 held (+9–18 %);
   "V3.2 128k the only case ≥ 1.10 centrally" failed (R1 and Llama also); "central_neteq < 1.0 everywhere" failed for Llama.
**Next:** before this enters the answer, (i) a fresh adversarial review; (ii) harden like EXP22 (imbalance, serial timing,
port count, B300 with a lean host); (iii) drafts in the split model for Llama at α 0.708.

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

## After the fresh review (2026-12-15 03:30 PT; fresh Fable 5.2, `results/EXP72/review_2026-12-15.md`): does not stand as "supports"
The arithmetic stands (the reviewer reproduces 1.214 / 1.089 exactly) and the rule is met literally on the preregistered
basis, but the deciding leg (network at the GPU's own efficiency) fails under every realistic correction. **Verdict, replacing
"supports": rule met literally on the no-draft basis; refuted on the project's current basis (drafts on both sides); in between
overall, decided by attained link efficiency and overlap, on a server that does not exist.** Reviewer checks [model]:
1. **Drafts on both sides (EAGLE-style head, α 0.708, the deck's Llama basis), which the split model already supports
   (EXP53's switch):** the B300 alone rises to 36.0k tok/s (TP1, depth 3, KV-limited); the split gives A2 1.38 / **0.65**,
   A3 1.30 / 0.62, A1 1.26 / 0.52. Each verified token adds its own query and output to every crossing, while the B300 alone
   reads its KV once per step for 2–2.6 accepted tokens. "Not known" in item 4 is withdrawn. Own rerun: `tools/exp72_drafts.py`
   → `results/EXP72/drafts/summary.json` (see below).
2. **Timing:** the central leg survives serial timing (A2 1.20, A3 1.07, with 3–4 boxes); the network leg rests on perfect
   ping-pong: serial 0.61 (A2) / 0.57 (A3), half the overlap saving 0.71. EXP22's failure mode. Each crossing is about 0.8 MB
   per GPU (6–8 µs at line rate), a start-up-dominated burst for which the GPU's own fitted 0.176 is the realistic centre.
3. **Fixed costs:** A2 assumes 2 µs per crossing and 15 µs per box layer against the GPU's own fitted 15.4 µs per collective
   and 57 µs per layer. Crossing at 15.4 µs: 1.16 / 0.99; box layer at 57 µs: 1.11 / 0.92; both 1.07 / 0.72 (A3 1.04 / 0.69).
4. **FP4 on both sides:** reference +26 % (20.8k tok/s, TP1); A2 2.29 / 1.01, A3 2.00 / 0.95, A1 1.83 / 0.77.
5. **Item 1 reworded:** latency, bandwidth and link price stack; reverting any one keeps the network leg at 1.04–1.07, none
   alone carries it. Box price A2 $61–107k (the "$70–117k" above is A3's). Per kW 1.01 / 0.96 centrally, 0.83–0.85 on the
   network leg (the pair draws 20–24 kW).
6. **Feasibility:** each GPU has one PCIe x16, which also carries host control and the ConnectX-8 path; A2 assumes all 16
   lanes go to the box. No public GPU-initiated DMA into a third device's memory exists, so the box would act as a bus master
   (a NIC-like device with a NIC's per-message cost, not a $544 switch port) [estimate, not re-verified].
7. **Port count:** the central box needs 320 lanes and 56 ports, the network-leg box 384 lanes and 72, against a 256-lane,
   32-port switch: a second layer, unpriced. Not breaking: box imbalance ×1.15 / ×1.30 (1.16 / 1.07, 1.16 / 1.03), a lean-host
   B300 (1.20 / 1.07), the FP8 reference itself (as stated). The sequence grid steps 5.4 %, so 3–9 % margins are one step.
8. **Answer to the question asked:** the LPDDR5X CXL near-memory box never passes (0.93–0.96 / 0.81–0.83; with drafts
   1.00–1.08 / 0.47–0.49). The GDDR7 box's Llama result is a separate finding about attention offload, not about CXL devices.
**Quote:** "Moving the KV cache and attention from a B300 to a box over a hypothetical PCIe 6 attach gives 1.1–1.4× tokens per
four-year $ only if short per-layer messages reach 70–80 % of line rate and two half-batches overlap perfectly; at the GPU's
own collective efficiency it is 1.09× without drafts and 0.62–0.65× with them; the LPDDR5X CXL box never passes." [model]
Own rerun of the drafts check (`tools/exp72_drafts.py`, 03:33 PT; `results/EXP72/drafts/summary.json`): Llama, α 0.708, central /
network leg: A0 1.11 / 0.47, A1 1.26 / 0.52 (central ties the reviewer's 1.26), A2 **1.38 / 0.65**, A3 1.30 / 0.62; LPDDR5X boxes
0.85–1.08 / 0.37–0.49. Reproduces the review.

## Addendum: switch port count and the second switch layer (preregistered 2026-12-15 04:29 PT, before computing)
**Question.** Both reviews (EXP71, EXP72) flagged that the box's CXL switch is bought by lanes and never checked for ports.
The only cell where EXP72's rule is met is the reviewed PCIe 6 attach (A2) on Llama-70B 8k **without drafts**: 1.14 central /
1.06 network leg. Its boxes have 48 devices × x4 + 8 GPU × x16 = 320 lanes, 56 ports (network leg: 64 devices, 384 lanes, 72
ports), against a 256-lane, 32-port switch chip (XC50256 class). Does pricing the second layer remove that cell?
**Method (arithmetic on the stored cases, `results/EXP72/cxl_attach_review/cases/llama31_70b_8k_35_*.json`;
`tools/exp72_switch_layer.py`).** Extra paid lanes over what the model already pays (one switch lane per endpoint lane):
(T) traffic-aware tapered fabric, favourable: devices on leaves, GPU ports on a spine, uplinks sized to the GPU side (128
lanes), so +2 × 128 = +256 lanes, priced per lane, no whole-chip rounding; (C) non-blocking leaf-spine of whole 32-port,
256-lane chips: leaves = ceil(ports / 16), spines = ceil(16 × leaves / 32), extra = 256 × chips − endpoint lanes. Price per lane
$27 / $38.5 / $55 (the arm's switch + cable + retimer), × (1 + 0.13 OEM margin), power 0.88 / 1.065 / 1.4 W per lane at the
project's $6,297 per kW over four years, plus $0.30 / 0.45 / 0.70 per W of PSU and cooling (`chassis_inputs_v3.yaml`). The extra hop's
latency is not modelled (favourable to the box). Applied also to the 4 other workloads' central cells for completeness.
**Rule.** The "rule met without drafts" reading survives if the cell stays ≥ 1.10 central and ≥ 1.00 network leg under (C) at
mid prices; if it holds only under (T), report "survives only with a traffic-aware tapered fabric"; if it fails under (T),
withdraw it. Either way EXP72's answer (refuted with drafts on both sides) is unchanged; this only tests the one positive cell.
**Result (04:31 PT; `results/EXP72/switch_layer.json`; arithmetic, < 0.01 CPU-h).** Reproduces the stored 1.138 / 1.060. Llama-70B
8k, A2 reviewed, without drafts, per four-year $ vs B300 (central / network leg), low / mid / high switch prices:
(T) tapered, +256 lanes per box: **1.106–1.122 / 1.033–1.047** (mid 1.115 / 1.041); (C) whole-chip leaf-spine, 6 chips (56 ports)
/ 8 chips (72 ports): **1.000–1.064 / 0.906–0.977** (mid 1.037 / 0.947). DeepSeek-V3.2 128k central 1.52 → 1.47 (T) / 1.33 (C)
(its network leg 0.745 already fails); boxes of ≤ 24 devices fit one 32-port chip and do not move.
**Reading (per the preregistered rule): the "rule met without drafts" cell survives only with a traffic-aware tapered fabric**
(devices on leaves, uplinks sized to the GPU side); with a non-blocking leaf-spine of whole chips it fails (network leg < 1.00).
Two caveats in opposite directions: the designs were not re-optimised under the port rule (a box of ≤ 24 x4 devices, or
fewer x8 devices, fits one chip and might recover part of the loss: favourable to the box, not run); the extra hop's latency
and the tapered fabric's contention are not modelled (unfavourable to the box). EXP72's answer is unchanged: refuted with
drafts on both sides; the one positive cell is now conditional on the tapered layout.
**Step 2: re-optimised under the port rule (04:32 PT; `tools/exp72_switch_layer_reopt.py` → `results/EXP72/ports_{T,C}/`,
log `results/EXP72/run_ports.log`; same grid and pruning with the second layer priced into every box; ~1 CPU-min).** (T)
reproduces step 1 exactly (Llama 1.115 / 1.041: the 48- and 64-device boxes stay best). (C) moves Llama to one-chip boxes of 24
devices: **1.101 central / 0.973 network leg** (favourable 1.152, adversarial 0.623). Every other workload is unchanged or
falls (DeepSeek-V3.2 128k 1.52 → 1.49, already ≤ 24 devices in the re-optimum). **Final reading: the one positive cell survives
only with a traffic-aware tapered fabric; with whole-chip non-blocking switching the network leg is 0.97, below the rule.**
The verdict of the arm (rule met only without drafts) becomes "met only without drafts and only with a tapered in-box fabric".
**Step 3: the tapered fabric's contention and extra hop (preregistered 2026-12-15 04:39 PT, before computing).** Question: does
the one positive cell (Llama-70B 8k, A2 reviewed, no drafts, (T) tapered: 1.115 / 1.041) survive once the tapered layout's two
costs are charged? Method: `tools/exp72_switch_layer_contention.py` re-runs step 2's (T) arm on Llama-70B 8k (the only cell in
question) with, in every box that needs the second layer, (a) one extra switch traversal per GPU↔box crossing, δ = 0.25 µs
[estimate: PCIe 5/6 switch cut-through 0.1–0.25 µs per chip, taken at the top], added to the per-crossing latency, and (b) leaf
uplink contention as a factor f on the network leg's bandwidth time (net bandwidth ÷ f): uplinks total the GPU side's 128 lanes,
so the balanced load fits, and f stands for per-step imbalance across leaves (≈ 650 sequences on 3–4 leaves: a random
placement gives ~8 % spread, a length-skewed one more). Central f = 1.25 [estimate], swept 1.10 / 1.25 / 1.50 / 2.0, designs
re-optimised (one-chip boxes of ≤ 24 devices carry neither cost). **Rule:** the cell survives if at f = 1.25 it stays ≥ 1.10
central and ≥ 1.00 network leg; otherwise report the f at which it fails and withdraw "met without drafts" to "met only with
a balanced tapered fabric (f ≤ x)".
**Step 3 result (04:40 PT; `results/EXP72/ports_TX_f*/cases`, log `results/EXP72/run_contention.log`; ~1 CPU-min).** Llama-70B 8k
per four-year $ vs B300, central / network leg, δ = 0.25 µs, re-optimised: f = 1.00: 1.112 / 1.041 (the hop alone costs 0.3 %);
1.10: 1.108 / 1.020; 1.15: 1.108 / 1.020; 1.20: 1.108 / 1.013; **1.25: 1.108 / 0.983**; 1.50 and 2.0: 1.108 / 0.973 (the network
leg then moves to the one-chip 24-device box, step 2's (C) value). The central leg barely moves (its link runs at 70 % with
4 µs crossings, so the box's attention binds); the network leg (link at the GPU's own 17.6 % efficiency) carries the loss.
**Reading (per the preregistered rule): fails at f = 1.25** (network leg 0.983 < 1.00). The cell holds only if the leaf uplinks
stay within about 22 % of balanced (break-even f ≈ 1.22 by interpolation). EXP72's positive cell becomes "met only without
drafts, only with a tapered in-box fabric, and only if its leaf load stays within ~20 % of balanced" [model; contention as a
single factor is an estimate, not a fabric simulation]. No other answer moves; EXP72 stays refuted with drafts on both sides.

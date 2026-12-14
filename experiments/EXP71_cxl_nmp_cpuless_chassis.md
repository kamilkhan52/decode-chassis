# EXP71: a CPU-less chassis of CXL near-memory-processing devices (Kamil's direction of 13 Dec, item 1): first sweep

Date: 2026-12-13 23:22 PT (preregistered before the sweep) · Claude Fable 5.2 (research lane) · Status: preregistered.
Sources for every input: `docs/lit/M_cxl_nmp_cpuless.md` (literature and public-spec pass of this session; section 7 inputs).

## Question
Does a box of CXL memory devices, each with its own processing engine beside the controller and no host CPU in the box, come
closer to the HGX B300 on decode tokens per four-year dollar than the chassis families already studied? Which of its three
differences matters: (1) no host CPUs in the box, (2) CXL switch or direct links instead of an Ethernet-class fabric,
(3) LPDDR5X behind a commodity controller with small compute?

## How this differs from what was refuted
Experiment 23 put *memory* behind a serial link to a compute chip, so every weight and KV byte crossed the link: refuted.
Here compute sits beside the memory inside each device; only activations and routed tokens cross the CXL links. In our model
this is the per-chip-memory chassis with LPDDR5X (already a family, `lpddr5x`, up to 64 x16 channels = 1.23 TB/s per chip at
9,600 MT/s, which is exactly the KARAT / CXL-PNM device class [paper, note M findings 2–3]). So the device physics needs no new
model; the new parts are the box and the fabric.

## Method (plain grid, stage 0; an OpenEvolve stage follows only if a design reaches 0.6× the B300, as the plan says)
`tools/exp71_cxl_nmp.py` → `results/EXP71/grid_<arm>.jsonl`, `analysis.json`. Evaluator v5.7 score (DeepSeek-R1, Qwen3-235B,
Llama-3.1-70B at 8k / 1k, DeepSeek-V3.2 at 128k; 35 tok/s per user; chassis ÷ B300 per four-year $; reference setting) and the
v5.8 score (drafts on both sides). Inputs are overridden per arm by patching `model.chassis.load_inputs` (nothing in
`search/evaluator.py` or the input files changes):

| Arm | Host in the box | Fabric | Basis |
|---|---|---|---|
| A `as_is` | $20k, 1.2 kW (v3 inputs) | 112G switch, $139 and 1.5 W per 12.5 GB/s lane | the `lpddr5x` family as every search saw it |
| B `cpuless` | BMC + 2 × 200G NIC $2.5k, 60 W, plus 1/4 of a shared front-end server ($5k, 300 W) = **$7.5k, 360 W** (low $2.2k + 1/8 → $4.7k, 185 W; high BlueField-3 + BMC $6.3k, 160 W + 1/1 → $26.3k, 1,360 W) | as A | note M sections 3–4, 7 [vendor spec, estimate]; the front end tokenises, schedules and receives KV from prefill, so it is shared, not removed |
| C `cpuless_cxl` | as B | CXL 3.x switch with port-based routing: PCIe 6 lanes of **7.56 GB/s**, **$17 per lane** ($9 / $33 low / high: switch $5 / $11 / $22.5 from $80 / $180 / $360 per x16 port, plus cable share $4 / $6 / $10), **0.375 W per lane** (0.19 / 0.625) | note M section 7 [paper: XC50256 $5,800 sample price; estimate for PCIe 6 parts]; collectives timed as the reference setting (switch latency 250–1,500 ns per access is within the direct-hop range already modelled) |
| D `cpuless_direct` | as B | torus or full-mesh groups over direct PCIe 6 links (7.56 GB/s lanes, v3 copper price and hop time) | needs a small routing switch inside each controller: custom silicon, no product (note M finding 9) |

Devices must present as Type-2 accelerators on a port-based-routing switch to exchange data without a host (note M finding 7);
arm C assumes such parts exist at sample-class prices (they are sampling, not shipping).
Grid per arm: LPDDR5X at 9.6 Gb/s per pin; x16 channels per device 16, 32, 48, 64; GB per channel 2, 4, 8, 16; compute per byte
10, 15, 30, 60, 120, 200, 300, 500 FLOP/byte (10–15 = today's silicon class, 200 = KARAT); lanes 4, 8, 16, 32; devices 4, 8, 12,
16, 24, 32, 48, 64; fabric as the arm. LPDDR5X at the evaluator's $13 / 17 / 21 per GB so that families compare on one price
basis; note M's December 2026 range ($10 / 20 / 27) as a sensitivity on each arm's best design.
Also: arm B's host applied to the HBM3E torus (330 FLOP/byte) and the GDDR7 leader, to price "no host CPU" on its own; tokens
per kW and tokens per 10U box for each arm's best; a rack at 45 kW air (boxes by provisioned power).
Not in this note: the hybrid (CXL box as a KV or attention tier beside a B300, revisiting experiment 21) and the packaging model
(direction 2): separate preregistrations.

## Expected (written before the sweep; one probe point was scored first: 16 devices × 64 channels × 8 GB, 200 FLOP/byte, arm A = 0.076, 0.094 with drafts)
LPDDR5X costs $885 per TB/s at its leanest (2 GB per 19.2 GB/s channel at $17/GB) and $7,100 per TB/s at 16 GB per channel,
against $352–375 for HBM3E and GDDR7, and one device has 1.2 TB/s where the HBM chips have 8. I expect: best arm A ≤ 0.35;
CPU-less host worth +5–12 % on LPDDR5X designs and +8–15 % on the HBM3E torus; CXL switch pricing worth a further +5–15 %;
best of any arm < 0.5; the 512 GB class (8 GB per channel) < 0.15 everywhere except possibly V3.2 at 128k.
**Supports "worth pursuing as a B300 alternative"** if any arm's best reaches ≥ 0.6 (then AISim replay and an OpenEvolve stage);
**refutes** it for these workloads if every arm stays < 0.5; in between otherwise. The no-host result is reported separately
because it applies to every family.
Budget: ≤ 20 CPU-h on the Mac (4 workers, niced), 0 GPU.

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

## Result (2026-12-13 23:48 PT) [model; `results/EXP71/grid_<arm>.jsonl`, `analysis.json`, `edge_check.json`, `extras.json`]
Ran 23:22–23:45 PT: 20,480 designs (4,096 per switched arm, 8,192 direct), about 1.5 CPU-h. Scores are chassis ÷ HGX B300 tokens
per four-year $ over the four search workloads; "with drafts" = speculation on both sides (v5.8).

| Arm | Best, no drafts | Best, with drafts | Best design (with drafts) | Per workload with drafts: R1 / Qwen3 / Llama / V3.2 128k | Tokens per box, with drafts (R1 / Qwen3 / Llama) | 512 GB devices (CXL-PNM / KARAT class), no drafts / with |
|---|---|---|---|---|---|---|
| A as the searches saw it (host in box, 112G switch) | 0.234 | 0.341 | 32 devices × 64 channels × 2 GB, 500 FLOP/byte, 16 lanes; $225k, 11.6 kW provisioned | 0.26 / 0.29 / 0.36 / 0.50 | 0.15 / 0.17 / 0.21 | 0.131 / 0.199 |
| B CPU-less (BMC + NIC + ¼ front-end server) | 0.247 | 0.360 | same design; $210k | 0.28 / 0.30 / 0.38 / 0.52 | 0.15 / 0.17 / 0.21 | 0.135 / 0.204 |
| C CPU-less + CXL 3.x switch prices | **0.363** | **0.484** | 32 devices × 64 × 2 GB, 500 FLOP/byte, 32 lanes; $157k, 10.9 kW | 0.37 / 0.42 / 0.52 / 0.69 | 0.16 / 0.18 / 0.23 | 0.163 / 0.237 |
| D CPU-less + direct links (torus best; full-mesh groups lower) | 0.236 | 0.307 | 48 devices × 64 × 2 GB, 300 FLOP/byte, torus; $222k | 0.22 / 0.24 / 0.39 / 0.44 | 0.13 / 0.14 / 0.22 | 0.107 / 0.139 |

**Against the preregistered rule: every arm is below 0.5 at central inputs, so "a CPU-less CXL near-memory chassis as a B300
alternative" is refuted for these workloads** (narrowly for arm C with drafts: 0.484, 0.488 just beyond the grid edge at
750 FLOP/byte; `edge_check.json`). Per box the best designs deliver 0.13–0.23× a B300's tokens (0.32 for Llama in arm C without
drafts), per provisioned kW 0.16–0.33×. No design qualifies for an AISim replay or an OpenEvolve stage (rule: ≥ 0.6).

What each difference is worth:
1. **No host CPU in the box: +5.5 %** on the LPDDR5X designs (0.234 → 0.247; 0.341 → 0.360), as expected (+5–12 %).
   **On the HBM3E torus (330 FLOP/byte) the same host change lifts 0.930 to 0.997** (+7 %; $150.6k → $136.0k) under the arm as
   preregistered, where provisioned power still counts the high-case host (1,360 W), and to **1.027** (+10 %) if the 360 W host
   also sets provisioned power; low case (⅛ front end, $4.7k) 1.049; high case (BlueField-3 and a whole front-end server per
   box, $26.3k) 0.906, worse than today's host. GDDR7 via chiplets: 0.764 → 0.80–0.84. So the gain comes from **sharing one
   front-end server among four or more boxes**, not from CXL, and it applies to every family. It is the first setting in which
   an HBM3E design reaches the B300 on the four-workload score [model; not yet replayed; a B300 cannot shed its own host].
2. **CXL switch prices instead of an Ethernet-class fabric: +35 % to +47 %** (0.247 → 0.363; 0.360 → 0.484), far above the
   expected +5–15 %: with 32–64 small devices the fabric was $36–71k of the box, and a CXL switch port carries a GB/s for about
   a fifth of the price ($17 against $139 per lane, 7.56 against 12.5 GB/s). This rests on one sample price (XConn XC50256,
   $5,800, CXL 2.0) scaled to parts that are only sampling; at $33 per lane the best falls to 0.447, at $68 to 0.384, at $9 it
   is 0.512.
3. **Direct links are worse than the CXL switch here** (0.236 / 0.307): 32–64 devices on a torus pay hop latency and per-device
   ports, and need custom routing silicon.
4. **LPDDR5X behind a controller is the binding weakness.** Capacity per channel: 2 GB 0.484, 4 GB 0.359, 8 GB (the 512 GB
   device of CXL-PNM and KARAT) 0.237, 16 GB 0.141 (arm C, drafts). Compute per byte: today's silicon class (10–15 FLOP/byte) scores
   0.05–0.09; the optimum is 200–500 (KARAT's 203 is in range). LPDDR5X price ($10 / 20 / 27 per GB, December 2026): arm C with
   drafts 0.566 / 0.456 / 0.402. Why: a TB/s of LPDDR5X costs $1,770 at 2 GB per channel and $7,080 at 8 GB (at $17/GB; the preregistration's "$885" and "$7,100 at 16 GB" were arithmetic slips: 16 GB is $14,170) against $352–375 for
   HBM3E and GDDR7; one device has 1.23 TB/s where an HBM3E chip has 8, so the box needs 32–64 devices and pays the
   many-small-chips penalty of experiment 42; and 64 channel interfaces make the controller die pad-limited at 583–660 mm².
   No best design passes the unfavourable-inputs check.
5. Expectations: best arm A ≤ 0.35 held (0.341); "best of any arm < 0.5" held narrowly; the 512 GB class < 0.15 held without
   drafts except arm C (0.163) and not with drafts (0.14–0.24); the CXL-switch gain was underestimated threefold.

Deviations: (a) an edge check beyond the grid (30 designs at 500–1,000 FLOP/byte, 32–64 lanes; 8 feasible) and a switch-price
sensitivity were added after the grid because the best sat on the grid's edge; (b) the 45 kW rack figures are not reported:
the boxes are modelled as 10U chassis and their real height is the packaging model's job (direction 2); per-box and per-kW
ratios are given instead; (c) the helper for per-box ratios does not reproduce the evaluator's 128k case, so V3.2 has per-dollar
ratios only.
Not covered: the CXL box as a KV or attention tier beside a B300 (variant c), where capacity per dollar rather than bandwidth
per dollar is what counts: next preregistration.

## After the fresh review (2026-12-15 03:15 PT; fresh Opus 5.5, `results/EXP71/review_2026-12-15.md`): stands with changes
The refutation stands and gets stronger; two side claims are cut. Applied (numbers marked "reviewer check" are the reviewer's
short serial re-scores with patched inputs, re-optimised over lanes, devices and FLOP/byte; not a full grid rerun) [model]:
1. **The CXL switch gain is about +7 % to +19 %, not +35–47 %.** The mid lane price ($17) is the XC50256 PCIe 5 / CXL 2.0
   *sample* price unscaled ("scaled to PCIe 6 parts" above is wrong), and the arm priced no retimers, no Gen6 cable over the
   box's reach, and assumed the FLIT rate is attained. With a PCIe 6 switch at $22.5 per lane + $6 cable + one retimer per
   link ($10, 0.69 W per lane): 0.427; plus 90 % protocol efficiency 0.411; two retimers 0.386; collective latency ×2 0.378
   (arm C, drafts; reviewer check). At 70 % link attainment alone 0.420.
2. **Port count is not modelled.** The tray rule buys whole 256-lane switch chips as parallel planes and never checks the
   32 ports per chip; the 64-device best without drafts needs a second switch layer it does not pay for, and striping 32
   lanes over 4–8 planes needs several CXL ports per device (port bundling arrives only with CXL 4.0). Known optimism.
3. **"Narrowly refuted" carries the stacked favourable case:** low switch price and LPDDR5X at $10/GB give **0.596**. The
   switch-price sensitivities (0.447 / 0.384 / 0.512) belong to the 750 FLOP/byte edge design, not the 500 FLOP/byte one.
4. **No host CPU: the floor is a real PCIe root, not a BMC.** A BMC has no root complex for the NIC to write KV into device
   memory; the cheapest credible root is a self-hosted BlueField-3 class card ($6.3k, 160 W), and Llama-70B ingest needs
   2 × 400G (about 290 Gb/s). With that root plus ¼ front-end server ($11.3k, 460 W) the HBM3E torus scores **1.003**
   (reviewer check); 0.9969 is the preregistered arm (high-case host power provisioned), 1.027 all-mid. A decode-only B300
   buyer can also take a leaner host (one socket, 0.5 TB DDR5: $20–37k less), which takes the torus to **about 0.93–0.99**.
   Wording: the HBM3E torus is at **about parity (0.93–1.03)** with no host in the box; it does not "reach the B300". "A B300
   cannot shed its own host" is replaced by "a B300 keeps an x86 host but can be bought with a leaner one; not yet priced".
5. **Lead with the box:** the best designs give 0.16–0.23× a B300's tokens per 10U box (4–6 boxes, 40–60U, to match one
   B300), and every best design fails the unfavourable-inputs check. The best device is a 660 mm², pad-limited accelerator
   with a 1,024-bit LPDDR5X bus on a board, not a cheap controller; today's near-memory class (10–15 FLOP/byte) scores 0.05–0.09.
**Quote:** a CPU-less box of CXL near-memory devices reaches at most 0.48× the B300's tokens per four-year dollar (about 0.4
once PCIe 6 switch, retimer and protocol costs are priced; 0.60 with every favourable price stacked) and 0.16–0.23× its tokens
per box: not a B300 alternative. Sharing one front-end server among boxes puts the HBM3E torus at about parity (0.93–1.03).

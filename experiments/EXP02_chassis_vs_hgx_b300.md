# EXP02: first answer — best decode chassis against HGX B300 at matched per-user speed

Preregistered 2026-12-04 (Claude Opus 5.5, session 3), before the chassis generator produced any number.

## Question
Within the space and power of one HGX B300 server (10 rack units, 14 kW), can a chassis built from contemporary
parts (many compute dies, each with LPDDR5X, GDDR7, SOCAMM2 or DDR5 memory, joined by a commodity scale-up fabric)
deliver at least the B300's decode tokens/s at the same per-user speed, for less money?

## Workloads and operating points
* Models: DeepSeek-R1 FP4 (main; MLA mixture of experts), Llama-3.3-70B FP8 (dense), gpt-oss-120b MXFP4 and
  Qwen3-235B FP8 (grouped-query mixture of experts), Kimi K2 (1T mixture of experts, FP8 or INT4).
* Context: 8,192 input + 1,024 output tokens (matches InferenceX); 32k-token sensitivity.
* Per-user speeds: 20, 35 and 50 output tok/s per user (the "relaxed" to "interactive" classes in data/workloads.yaml).
* Decode only; prefill on GPUs elsewhere (decision 2026-12-04). KV ingest from prefill is costed as network ports.

## Method
* GPU side: the better of the measured InferenceX decode frontier and the calibrated model (EXP01) at each speed;
  cost = HGX B300 server price (assets/prices.csv, low/mid/high).
* Chassis side: `model/chassis.py` enumerates designs (memory type, channels per chip, capacity per channel, chips,
  compute per chip, fabric) under the 10U / 14 kW / board-area limits, prices them bottom-up (die area → wafer cost
  and yield, package, memory, board, fabric, chassis, power, cooling) and times them with the *same* step model as
  the GPU (model/gpu_step.py), using the EXP01 efficiencies and overheads.
* Overheads are the crux, so they are a stated sensitivity: per-layer overhead 5 / 20 / 53 µs (53 = the fitted GPU
  value) and collective latencies 0.5× / 1× / 2× the fitted NVLink values for the chassis fabric.
* Figure of merit: decode tokens/s per dollar of capital at each speed (ratio chassis ÷ GPU), plus tokens/s per
  chassis and per kW. Four-year cost per token with energy as a secondary metric.

## What would support or refute the hypothesis
* **Supports:** for DeepSeek-R1 at 35 tok/s per user, with GPU-equal overheads (53 µs per layer, 1× collectives),
  the best chassis reaches ≥ 1.5× the GPU's tokens/s per dollar and ≥ 0.5× its tokens/s per chassis.
* **Refutes:** the best chassis is below 1.0× the GPU's tokens/s per dollar for DeepSeek-R1 at 35 tok/s per user
  even with the optimistic overheads (5 µs per layer, 0.5× collectives).
* **Conditional:** anything in between; then the result is the condition (e.g. "only if a decode ASIC cuts
  per-layer overhead below X µs", or "only for grouped-query models").
* Also report, regardless of the verdict: which memory type wins; the per-user speed above which the chassis
  cannot follow the GPU at all; and the three largest cost items of the winning design.

## Cost
CPU only, minutes on the Mac. No GPU time.

---

## Results (2026-12-04, session 3) `[model]` model/chassis.py, model/gpu_step.py; GPU `[benchmark]` + `[model]`

Run 2 (after independent review 1, `results/EXP02/review_1.md`): 6 models × 3 speeds × 9 settings = 162 cases, about
6,000–9,000 feasible designs each. Files: `results/EXP02/analysis.csv` (headline columns), `summary.csv`, `cases/*.json`.
Run 1 (before the review) is kept in `results/EXP02/run1_before_review/`.

**Changes made after review 1** (recorded in Decode_Chassis_Decisions): a pipeline-parallel KV-capacity bug fixed
(it overstated capacity by the number of stages; it did not affect DeepSeek); busiest-chip expert load uses ceil(E/ep);
GPU price mid $425k (volume new price) instead of $500k; the measured B300 frontier interpolated linearly (higher than
log-linear); headline ratio is the **GPU-favourable** one (model-only GPU cases multiplied by DeepSeek's measured ÷
model factor, 1.27 / 1.65 / 1.94 at 20 / 35 / 50 tok/s per user); added four-year cost (energy at $0.08/kWh, PUE
1.2, facility $11k/kW over 15 years: $6.3k per kW over 4 years `[estimate]`) and a design/NRE line ($250M
`[estimate]` spread over 2,000 or 10,000 chassis); added two sober settings ("reference": 53 µs per layer, memory
efficiency 0.62; "sober": the same with 1.5× collective latency). The "symmetric" ratio was dropped as unjustified.

### Primary case: DeepSeek-R1 FP4, 35 tok/s per user (capital ratio chassis ÷ B300, tokens/s per dollar)

| Optimistic overheads | Design case (20 µs) | GPU-equal (53 µs) | Reference | Sober | Slow fabric | Cheap parts | Dear parts | As measured on RTX PRO 6000 |
|---|---|---|---|---|---|---|---|---|
| 1.39 | 0.88 | **0.72** | 0.55 | 0.33 | 0.43 | 2.03 | 0.32 | 0.22 |

Design case: 64 chips × 12 GDDR7 devices of 2 GB (1.5 TB, 98 TB/s), 291 mm² dies, about $171k and 12.5 kW, giving 11,150 tok/s against the B300's 31,600. Its
throughput is **0.35× the B300 box** and its tokens/s per kW **0.39×**. Four-year cost ratio 0.73; with $250M NRE over
10,000 chassis 0.66, over 2,000 chassis 0.48.

**Verdict against the preregistered criteria: conditional, leaning refute for DeepSeek-R1.** Support needed ≥ 1.5× at
GPU-equal overheads and ≥ 0.5× throughput: 0.72× and 0.35×, so not supported. Refutation needed < 1.0× even with
optimistic overheads: 1.39×, so not refuted. The surviving condition is narrow: per-layer overhead well below
NVIDIA's (5 µs), collective latency at half of NVLink's on an Ethernet fabric, GDDR7 at HBM-like efficiency, high
volume, and capital (not power or space) as the binding constraint. Every realistic correction (GPU-equal overheads,
GDDR7 efficiency as measured, energy and facility cost, NRE) pushes it below 1.

### Other models (GPU-favourable capital ratio, design case → reference → as measured on RTX PRO 6000; 35 tok/s per user)

| Model | Design case | Reference | RTX-measured | Throughput ÷ B300 | Notes |
|---|---|---|---|---|---|
| Kimi K2 (INT4) | 1.07 | 0.62 | 0.24 | 0.94 | MLA, like DeepSeek |
| Qwen3-235B (FP8) | 1.69 | 0.79 | 0.21 | 1.33 | grouped-query MoE |
| Qwen3.5-397B (FP4) | 2.32 | 1.61 | 0.46 | 1.82 | hybrid linear attention |
| gpt-oss-120b (MXFP4) | 2.01 | 1.64 | 0.85 | 1.00 | small active size |
| Llama-3.3-70B (FP8) | 1.24 | 0.79 | 0.42 | 0.97 | dense |

The GPU side of these five is model-only (no measured decode-only B300 run), multiplied by DeepSeek's correction.
They are **unverified**: the advantage is mostly aggregate memory bandwidth per dollar (about 98–130 TB/s of GDDR7 for
$130–230k against 64 TB/s of HBM for $425k), and it scales with the attained GDDR7 efficiency, which the only measured
GDDR7 part puts at 0.49.

### Other answers the preregistration asked for
* **Memory type:** GDDR7 wins every case. For DeepSeek at 35 tok/s per user the best LPDDR5X design reaches 0.41× the GPU (GDDR7: 0.88×), SOCAMM2 0.13×, DDR5 RDIMM 0.05×; across run 1 the best LPDDR5X design reached 0.5–0.85× of the best GDDR7 design's ratio
  (run 1); SOCAMM2 and DDR5 RDIMM designs stayed far below GDDR7 in every case. DDR5 RDIMMs are out as a bandwidth tier.
* **Largest cost items** of the winning designs: the scale-up fabric (switch ports and cables, $36–107k), the chips
  ($21–42k at a 50 % merchant margin), and GDDR7 ($23–31k). The fabric, not the memory, is the biggest single item.
* **Speed ceiling:** not yet computed (only 20, 35, 50 tok/s per user were run). Next run adds 75 and 100.

### Not yet done (from review 1)
* Speculative decoding (multi-token prediction): measured B300 runs with it reach about 48k tok/s at 35 tok/s per user
  (1.6× the non-MTP frontier). The reviewer's rough model of MTP on both sides moves DeepSeek at 35 from 1.08 to about 1.4
  (run 1 numbers) but helps the GPU more at 50. Needs a proper `step_time` extension.
* One fixed chassis design evaluated across all models (per-case optimisation flatters by up to 29 %, median ~9 %).
* Checking the grouped-query models against measured decode-only runs (InferenceX has GB200 disaggregated gpt-oss).
* All measured B300 DeepSeek runs are dated 2026-01-28 (older software).

### Addendum (same session): the model's GPU-frontier error is model-specific (start of Plan 3.2)
`results/EXP02/frontier_factors.csv` compares the measured decode-only frontier with the model's best layout for
every disaggregated InferenceX case. Measured ÷ model throughput at 20 / 35 / 50 tok/s per user, 8k/1k:
* DeepSeek-R1 FP4: B300 1.27 / 1.65 / 1.94; GB300 1.11 / 1.37 / 1.49; GB200 1.15 / 1.30 / 1.37; B200 1.03 / 0.80 / 1.87.
* DeepSeek-R1 FP8: 0.55–1.18 (the model is *optimistic* for FP8 on Blackwell).
* **Qwen3.5-397B: GB300 FP4 2.03 / 2.83 / 3.77; GB300 FP8 1.17 / 2.02 / 2.91; GB200 FP8 1.35 / 2.03 / 2.41.**
* **gpt-oss-120b: GB200 FP4 0.55 / 0.59 / 0.66.**

So the transferred DeepSeek factor is not a safe GPU-favourable bound. For Qwen3.5 the model under-rates GPUs by about
2–4×, and with Qwen3.5's own GB300 factor its chassis advantage at 35 tok/s per user drops from 2.32× to about
**1.35×** (design case) and from 1.61× to about **0.94×** (reference). For gpt-oss the model over-rates GPUs, so the
2.01× may understate the chassis, *if* the error does not apply equally to the chassis (it may: the same step model
times both). Until the cause is known (candidates: the Gated DeltaNet state traffic, which the model reads and writes
in float32 every step; gpt-oss sliding-window and attention-sink handling), **the grouped-query/hybrid results carry a
±2× model uncertainty**, and only DeepSeek-R1 FP4 has a measured same-hardware GPU baseline.

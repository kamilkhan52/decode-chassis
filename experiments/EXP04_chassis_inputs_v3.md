# EXP04: the EXP03 headline cases on chassis inputs v3 (checked against the sourced technology envelope)

Preregistered 2026-12-04 23:22 PT (Claude Opus 5.5, session 5), before any v3 case ran. Plan item 3.5.

## Why
EXP03's chassis inputs (data/chassis_inputs.yaml, v2) were set before the sourced technology envelope
(data/tech_envelope.yaml, 139 parameters) existed. The envelope flags conflicts, all but one in the chassis's favour:
FP8 compute energy 0.10/0.15/0.22 pJ per FLOP against a sourced 0.18/0.23/0.30; GDDR7 at 32 Gb/s, which is only sampling
(30 ships); a SerDes energy low of 4.0 pJ/bit, below every measured long-reach total (4.5); and an LPDDR5X shoreline
of 0.8/1.0/1.3 mm against 0.8/1.2/1.8. One conflict goes the other way: SerDes shoreline per lane is 0.17/0.33/0.6 mm in
the envelope against our 0.4/0.5/0.6. docs/lit/F_chassis_overheads.md also moved the per-layer overhead range from
5/20/53 µs to 8/20/50 µs. EXP03's winners sat at the top of the FLOP-per-byte grid (500), so the grid may have capped them.
A post-hoc sensitivity (EXP03 note) already showed compute energy alone moves the headline from 0.97× to 0.82–0.95×.

## Question
With every chassis input inside the sourced envelope, what is the best chassis's tokens/s per dollar ÷ HGX B300 for
DeepSeek-R1 FP4 at 20–100 tok/s per user (MTP on both sides), and which input change moves it most?

## Method
* Inputs v3: data/chassis_inputs_v3.yaml. Changes from v2: compute energy 0.18/0.23/0.30 pJ per FLOP; GDDR7 at 30 Gb/s
  (120 GB/s per device); SerDes 4.5/5.0/6.5 pJ/bit and 0.17/0.33/0.6 mm of die edge per lane; LPDDR5X 0.8/1.2/1.8 mm per
  x16; FLOP-per-byte grid {60, 120, 250, 500, 750, 1000}; the scenario keys of compute density and board area reordered
  so that "low" is the favourable end (only the cheap-parts and dear-parts settings read them); compute density
  favourable end capped at 5.3 TFLOPS/mm² (MI355X's N3P figure is 5.39).
* Everything else as EXP03: same step model (MTP draft depth 0–3, α = 0.71, hidden^0.56 overhead scaling), same GPU
  side (better of the measured B300 MTP frontier and the calibrated model; GPU-favourable factors for model-only cases),
  same generator, context 8k in / 1k out, GPU price $425k mid.
* Settings (cost scenario, per-layer overhead, collective factor, memory efficiency):
  base (mid, 20 µs, 1.0), gpu_equal_overheads (mid, 53 µs, 1.0), **optimistic_overheads (mid, 8 µs, 0.5; was 5 µs)**,
  reference (mid, 53 µs, 1.0, 0.62), sober (mid, 53 µs, 1.5, 0.62), as_measured_rtx_pro (mid, 53 µs, 3.0, 0.49),
  reference_alpha_low / _high (α 0.62 / 0.79 on both sides).
* Cases: DeepSeek-R1 FP4 × 5 speeds × these 8 settings (40); DeepSeek-R1 at 35 tok/s per user under cheap_parts and
  dear_parts (2); the other five models at 35 tok/s per user under base, gpu_equal_overheads and reference (15).
* Attribution: DeepSeek-R1, 35 tok/s per user, gpu_equal_overheads, starting from v2 and applying one v3 change at a time
  (compute energy, GDDR7 rate, SerDes energy and shoreline, LPDDR5X shoreline, FLOP-per-byte grid).
* The one-design phase of EXP03 is not repeated here.

## What would support or refute the hypothesis
Unchanged from EXP02/EXP03, for DeepSeek-R1 FP4 at 35 tok/s per user:
* **Supports:** ≥ 1.5× tokens/s per dollar at GPU-equal overheads and ≥ 0.5× throughput per box.
* **Refutes:** < 1.0× even with optimistic overheads (now 8 µs, the low end of the sourced range).
* **Conditional:** otherwise.

My prior: the GPU-equal headline falls from 0.97× to 0.85–0.92× (compute energy −2 to −15 %, GDDR7 rate −3 to −6 %,
SerDes shoreline +1 to +3 %, grid extension 0 to +5 % because higher FLOP per byte now costs more power). The optimistic
case falls from 1.18× to 1.00–1.10×, which puts the verdict at the refutation boundary.

## Cost
CPU only, on the Mac (4 niced workers, about 45 min). No GPU time.

---

## Results (2026-12-05, session 5) `[model]` tools/run_exp04.py, tools/exp04_analyze.py → results/EXP04/
63 cases on 4 Mac cores in about 50 min. The v2 control case reproduces EXP03 exactly (0.966×, throughput 0.268×), so
switching inputs works.

**DeepSeek-R1 FP4 at 35 tok/s per user, MTP on both sides, chassis ÷ HGX B300 (B300 = measured MTP frontier, 48,190 tok/s):**

| Setting | Tokens/s per $ (EXP03) | Throughput | Tokens/s per kW | 4-year cost |
|---|---|---|---|---|
| Optimistic overheads (8 µs; EXP03 used 5 µs) | 1.16 (1.18) | 0.37 | 0.40 | 0.88 |
| Design case (20 µs) | 1.03 (1.02) | 0.33 | 0.35 | 0.78 |
| **GPU-equal overheads (53 µs)** | **0.96 (0.97)** | **0.31** | 0.33 | **0.73** |
| Reference (53 µs, memory efficiency 0.62) | 0.84 (0.88) | 0.27 | 0.29 | 0.63 |
| Sober | 0.74 (0.80) | 0.28 | 0.29 | 0.59 |
| Reference, α 0.62 / 0.79 | 0.69 / 1.03 | 0.26 / 0.33 | 0.27 / 0.36 | |
| Cheap parts / dear parts (20 µs) | 2.13 / 0.40 | 0.47 / 0.20 | 0.51 / 0.21 | |
| As measured on RTX PRO 6000 | 0.41 (0.44) | 0.15 | 0.16 | 0.32 |

The best design changes: **24 chips × 16 GDDR7 devices of 3 GB, 750 FLOP per byte, 16 SerDes lanes** (1.15 TB, 46 TB/s,
$136k, 13.0 kW), against EXP03's 32 chips × 16 × 2 GB at 500 FLOP per byte with 8 lanes. Per step: attention 17 ms,
communication 16 ms (21 ms in EXP03), fixed 11 ms, experts 11 ms. Other speeds at GPU-equal overheads: 1.32 / 0.96 / 0.79 /
0.67 / 0.66 at 20 / 35 / 50 / 75 / 100 tok/s per user (EXP03: 1.29 / 0.97 / 0.85 / 0.74 / 0.73). Every case is feasible;
the chassis can still follow to 100 tok/s per user.

**Attribution** (35 tok/s per user, GPU-equal, each v3 change alone on v2 inputs; results/EXP04/attribution.csv):

| Change | Tokens/s per $ ÷ B300 | Throughput |
|---|---|---|
| v2 (EXP03) | 0.966 | 0.268 |
| Sourced compute energy | 0.954 | 0.268 |
| GDDR7 at 30 Gb/s | 0.918 | 0.254 |
| Sourced SerDes energy and die edge | 0.976 | 0.268 |
| LPDDR5X die edge | 0.966 | 0.268 |
| FLOP-per-byte grid to 1,000 | **1.195** | **0.484** |
| All together (v3) | 0.963 | 0.309 |

The grid extension alone is worth +24 %: a 750-FLOP-per-byte die is faster on MLA attention, which the step model makes
compute-bound. Combined with sourced compute energy, that die costs power, the 14 kW cap allows only 24 chips, and the
gain disappears. So the chassis optimum sits on a compute-energy × attention-efficiency ridge, and the attention term
is the one the EXP03 independent review found the model gets wrong on the GPU (results/EXP03/review_independent.md).

**Other models at 35 tok/s per user (GPU side model-only, GPU-favourable rule):** GPU-equal / reference: Kimi K2 0.71 / 0.57,
Qwen3-235B 1.38 / 1.04, gpt-oss-120b 1.83 / 1.57, Llama-3.3-70B 0.89 / 0.75, Qwen3.5-397B 1.33 / 1.07. All are 4–13 % below EXP03,
mostly from GDDR7 at 30 Gb/s.

**Verdict against the preregistered criteria: conditional, unchanged.** It is 0.96× at GPU-equal overheads (support needs
≥ 1.5× and ≥ 0.5× throughput) and 1.16× with optimistic overheads at the sourced 8 µs (refutation needs < 1.0×).
**My prior was wrong:** I expected 0.85–0.92× at GPU-equal overheads. The penalties (−5 %) came in as expected, but I did
not foresee that extending the grid would offset them almost exactly.

**Deviations:** EXP04 ran with the GDDR7 PHY area of v2 (4/6/9 mm²). The envelope verification that finished during the run
corrected it to 6.4/7.7/9; that raises the winning design's price by 1 % ($1.4k of $136k) and is applied from EXP06.
**Caveat that outranks this experiment:** the independent review of EXP03, which arrived during this run, shows that the
shared step model is 1.6× pessimistic on the measured B300 in this regime, and only the GPU side is corrected. EXP04
inherits that. EXP06 addresses it.

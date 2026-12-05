# EXP04: the EXP03 headline cases on chassis inputs v3 (checked against the sourced technology envelope)

Preregistered 2026-12-04 23:45 PT (Claude Opus 5.5, session 5), before any v3 case ran. Plan item 3.5.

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

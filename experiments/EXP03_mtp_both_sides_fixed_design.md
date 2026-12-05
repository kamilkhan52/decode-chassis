# EXP03: speculative decoding (multi-token prediction) on both sides, one fixed chassis design, speeds up to 100 tok/s per user

Preregistered 2026-12-04 21:55 PT (Claude Opus 5.5, session 4), before the multi-token-prediction (MTP) extension of the
step model was fitted and before any EXP03 case ran. Plan items 3.1 and 3.3.

## Why
EXP02 compared the chassis with HGX B300 without speculative decoding. The strongest public B300 DeepSeek-R1
deployments use DeepSeek's MTP head (InferenceX, TensorRT-LLM via Dynamo), and those runs reach roughly 1.6× the non-MTP
throughput at 35 tok/s per user. Review 1 asked for MTP on both sides. A chassis built for bandwidth with spare compute
may gain as much as the GPU from MTP, or more, or less; which way it goes is not obvious, because MTP turns spare
compute into tokens and the chassis designs that won EXP02 had 120–500 FLOP per byte of memory bandwidth.
Review 1 also found that optimising the chassis separately for every case flatters it (up to 29 %), and EXP02 never
found the per-user speed above which the chassis cannot follow the GPU at all.

## Question
1. With MTP on both sides, what is the best chassis's tokens/s per dollar ÷ HGX B300 for DeepSeek-R1 FP4 at 20, 35,
   50, 75 and 100 tok/s per user?
2. When one fixed chassis design (chosen once, see Method) serves all six models at all five speeds, how much of the
   per-case advantage survives?
3. Above which per-user speed is the chassis infeasible (no layout meets the speed)?

## Method
**MTP step model** (`model/gpu_step.py`, new argument `draft`):
* A step with draft depth d verifies d+1 tokens per sequence: GEMM and attention FLOPs, expert touch (with B·(d+1)
  tokens) and collective message sizes scale with B·(d+1); the KV cache is read once per sequence; the weight bytes
  are unchanged.
* Drafting runs the MTP module d times in sequence on B tokens. Each pass costs one MoE layer's share of the step
  (non-expert, expert, attention, collectives, fixed overheads) plus the LM head.
* Accepted tokens per step a(d) = (1 − α^(d+1)) / (1 − α), one free parameter α (chain acceptance per draft position;
  α is a property of the model, its MTP head and the data, not of the hardware). TPOT = step time ÷ a(d).
* The serving layout picks the best d ∈ {0, 1, 2, 3} for every layout and batch, as an operator would.
* **Fit:** α only, with the EXP01 efficiencies and overheads frozen, by least squares on log TPOT over the measured
  HGX B300 DeepSeek-R1 FP4 disaggregated MTP runs (1k/1k and 8k/1k). **Held out:** GB300, GB200 and B200
  disaggregated FP4 MTP runs. Acceptable if the held-out median error is within 1.5× of the EXP01 non-MTP held-out
  error on the same hardware. If not, α is refitted per hardware and the spread is reported as an uncertainty.
* α applies to the chassis unchanged (same model, same MTP head).

**GPU side:** the better, at each speed, of (a) the measured B300 decode-only frontier including MTP runs,
interpolated as in EXP02, and (b) the calibrated model with MTP. For models without a measured B300 decode-only run,
EXP02's GPU-favourable rule (model × DeepSeek's measured ÷ model factor) is kept, with the factor recomputed against
the MTP frontier.

**Chassis side:** EXP02's generator and settings, with MTP (d ∈ {0..3}) for DeepSeek-R1 and Kimi K2 (same
architecture; Kimi K2 ships no MTP head, so for Kimi K2 the chassis and GPU both run d = 0). Other models run d = 0 on both
sides in this experiment (their speculative decoding uses separate draft models; out of scope).
Settings: base (design case, 20 µs per layer), gpu_equal_overheads (53 µs), optimistic_overheads (5 µs, 0.5×
collectives), reference (53 µs, memory efficiency 0.62), sober (reference with 1.5× collectives), as_measured_rtx_pro.
Speeds: 20, 35, 50, 75, 100 tok/s per user. Context 8k in / 1k out.

**Fixed design (Plan 3.3):** the best DeepSeek-R1 design at 35 tok/s per user in the *reference* setting, with MTP,
chosen before evaluating it elsewhere. It is then evaluated (layout still free) on all six models, five speeds and
all settings, and compared with the per-case best.

## What would support or refute the hypothesis
Same thresholds as EXP02, now with MTP on both sides, for DeepSeek-R1 FP4 at 35 tok/s per user:
* **Supports:** ≥ 1.5× the GPU's tokens/s per dollar at GPU-equal overheads and ≥ 0.5× its throughput per box.
* **Refutes:** < 1.0× even with optimistic overheads.
* **Conditional:** otherwise.
* For the fixed design: if the fixed design keeps ≥ 0.8× of the per-case-best ratio on the median case, per-case
  optimisation was not what carried EXP02.

My prior before running: MTP helps both sides by a similar factor at 20–35 tok/s per user, so the DeepSeek ratio moves
by less than ±20 % from EXP02 (0.72× at GPU-equal overheads); at 75–100 tok/s per user the chassis becomes infeasible
or far worse, because fixed per-layer and collective overheads alone take most of a 10–13 ms step.

## Cost
CPU only, on the Mac (4 niced workers, about 1 h). No GPU time.

---

## Calibration results and deviations (2026-12-04, before any EXP03 case finished)

### MTP acceptance fit `[model]` tools/fit_mtp.py → results/EXP03/mtp_fit.json, mtp_points.csv
* α = **0.71** on 18 HGX B300 DeepSeek-R1 FP4 disaggregated MTP runs. Accepted tokens per step: 1.71 (d = 1),
  2.21 (d = 2), 2.57 (d = 3). Training median |error| 6.7 %, bias −1 %.
* Held out: GB300 13.0 % (n = 24), GB200 11.7 % (n = 25), B200 12.2 % (n = 44). The same hardware without MTP:
  10.5 %, 7.1 %, 6.8 %. **The hold-out criterion (within 1.5×) passes on GB300 and fails on GB200 (1.66×) and B200
  (1.8×).** As preregistered, α was refitted per hardware: B200 0.62, B300 0.71, GB200 0.77, GB300 0.79. The spread is
  carried as two settings, `reference_alpha_low` (0.62) and `reference_alpha_high` (0.79), for DeepSeek-R1 on both sides.
* MTP in the model raises B300's modelled throughput at 35 tok/s per user by 1.53×. The measured frontier rises by
  1.52× (31.6k → 48.2k tok/s per server). The measured MTP frontier is the GPU baseline wherever it exists.

### Plan 3.2: why the GPU model missed Qwen3.5 and gpt-oss `[model]` tools/diag_model_error.py, tools/fit_tau_scaling.py, tools/frontier_factors.py
1. **Fixed overheads grow with layer width.** Refitting only the three fixed overheads per model on its decode-only
   runs gives a per-layer overhead of 58 µs (DeepSeek-R1, hidden 7,168), 37 µs (Qwen3.5, hidden 4,096) and 28 µs (gpt-oss,
   hidden 2,880), which is about hidden^0.8. Per-point error then falls from 37 % to 4 % (gpt-oss) and from 23 % to 10 % (Qwen3.5).
   **Deviation (post hoc, before EXP03's cases ran):** the step model now scales all fixed overheads by
   (hidden / 7,168)^γ. γ is fitted on all decode-only runs except GB300: **γ = 0.56**. Decode-only median error:
   gpt-oss on GB200 37 % → 5 %; Qwen3.5 on GB300 27 % → 11 %; Qwen3.5 on GB200 15 % → 10 %; DeepSeek unchanged (γ has no
   effect at hidden 7,168). A fit that also uses aggregated runs gives γ ≈ 0. Those runs carry a prefill-interference term
   that is biased the other way for these models (H200 gpt-oss −19 %), and our comparison is decode-only, so that fit was not
   adopted. Qwen3.5 and gpt-oss decode-only runs are now training data for γ, so they no longer count as a hold-out for it.
   The same scaling applies to the chassis (same step model), so its "53 µs" settings mean 53 µs *for DeepSeek's width*.
2. **The gpt-oss "model is optimistic" factor (0.55–0.66) is a coverage artefact.** The measured GB200 frontier is flat at
   13.0k tok/s per GPU from 20 to 50 tok/s per user. InferenceX ran no concurrency high enough to reach the knee. With γ, the
   per-point error is 5 %, so the model is not optimistic. The factor stays below 1 only because the measurements stop early.
3. **Qwen3.5's 2–3× factor is not the float32 recurrent state.** With BF16 state, large-batch points move from +8 % to −7 %
   bias, but the frontier factor on GB300 FP4 is still 2.0× at 35 tok/s per user (2.6× with float32). The residual sits in TensorRT-LLM's
   FP4 runs on GB300. The model's step time there is about 1.3–1.5× too slow at batch 250–7,500. Near the throughput knee,
   that error becomes 2.5–3× in throughput. SGLang runs and FP8 fit better. Conclusion: for Qwen3.5 the measured frontier
   is the only trustworthy GPU number. EXP03's analysis therefore raises Qwen3.5's model-only B300 throughput by Qwen3.5's own
   GB300 factor (1.93 / 2.59 / 3.25 / 3.24 at 20 / 35 / 50 / 75 tok/s per user), not by DeepSeek's. A "GPU-strongest" column
   applies the larger of the two factors to every model-only case.
   The state stays float32, as the checkpoint config says (`mamba_ssm_dtype`).

---

## Results (2026-12-04, session 4) `[model]` tools/run_exp03.py, tools/exp03_analyze.py; GPU `[benchmark]` + `[model]`
190 cases (6 models × 5 speeds × 6 settings, plus 10 acceptance-sensitivity cases), about 48 min on 4 Mac cores, and the
fixed-design phase (180 cases). Files: results/EXP03/analysis.csv, fixed_vs_best.csv, cases/, fixed/.

### Primary case: DeepSeek-R1 FP4 at 35 tok/s per user, MTP on both sides (chassis ÷ HGX B300)
The B300 side is the measured MTP frontier: 48,190 tok/s per server (31,640 without MTP in EXP02).

| Setting | Tokens/s per $ | Throughput per box | Tokens/s per kW | 4-year cost | 4-year + NRE (10k / 2k chassis) | EXP02 (no MTP) per $ |
|---|---|---|---|---|---|---|
| Optimistic overheads (5 µs, 0.5× collectives) | 1.18 | 0.33 | 0.42 | 0.90 | 0.79 / 0.54 | 1.39 |
| Design case (20 µs) | 1.02 | 0.28 | 0.37 | 0.78 | 0.69 / 0.47 | 0.88 |
| **GPU-equal overheads (53 µs)** | **0.97** | **0.27** | 0.35 | 0.74 | 0.65 / 0.44 | 0.72 |
| Reference (53 µs, memory efficiency 0.62) | 0.88 | 0.29 | 0.33 | 0.68 | 0.61 / 0.43 | 0.55 |
| Sober (reference, 1.5× collectives) | 0.80 | 0.30 | 0.37 | 0.67 | 0.60 / 0.43 | 0.33 |
| As measured on RTX PRO 6000 | 0.44 | 0.17 | 0.21 | 0.37 | 0.33 / 0.24 | 0.22 |
| Reference, α = 0.62 (B200 fit) | 0.74 | 0.28 | 0.35 | 0.62 | | |
| Reference, α = 0.79 (GB300 fit) | 1.03 | 0.29 | 0.37 | 0.79 | | |

Best design at GPU-equal overheads: 32 chips × 16 GDDR7 devices of 2 GB (1 TB, 65.5 TB/s), 500 FLOP per byte (the top
of the grid), 8 SerDes lanes, about $118k and 10.8 kW; draft depth 2 (2.21 tokens per step). Per step: scale-up
communication 21 ms, attention 16 ms, fixed overheads 11 ms, experts 7 ms, non-expert weights 5 ms, drafting 2 ms;
63 ms per step and 28.6 ms per token. The largest cost items are the fabric ($36k), the chips ($21k) and the host ($20k).

**Verdict against the preregistered criteria: conditional.** Support needed ≥ 1.5× at GPU-equal overheads and
≥ 0.5× throughput: 0.97× and 0.27×, so not supported. Refutation needed < 1.0× even with optimistic overheads: 1.18×, so
not refuted. However, the optimistic setting's 5 µs per layer lies below the sourced range (8 µs is the lowest seen
outside all-on-chip-SRAM systems, docs/lit/F_chassis_overheads.md). The only shipping many-small-chip Ethernet system
(Tenstorrent Galaxy) behaves like our GPU-equal setting (docs/anchor_tenstorrent_galaxy.md). At the defensible setting the
chassis reaches **parity in capital per token, at about a quarter of the B300's throughput per box and a third of its
throughput per kW**. It loses on four-year cost (0.74×) and clearly once design cost is spread over realistic volumes.

**My prior was wrong.** I expected MTP to move the ratio by less than ±20 %. It moved +35 % at GPU-equal overheads
(0.72 → 0.97) and +60 % in the reference setting, but −15 % with optimistic overheads. The mechanism: the chassis's best
designs carry spare compute (500 FLOP per byte) and a step dominated by per-step costs (fixed overheads, collective
latency, KV reads), which MTP spreads over 2.2 tokens. The GPU at 35 tok/s per user gains 1.52×. With optimistic
overheads there is less per-step cost to spread, so the GPU gains more.

**Speed ceiling:** with MTP, DeepSeek-R1 has a feasible chassis at every speed up to 100 tok/s per user, in every setting.
GPU-equal ratio: 1.29 / 0.97 / 0.85 / 0.74 / 0.73 at 20 / 35 / 50 / 75 / 100 tok/s per user. Infeasible cases appear
only in the RTX-measured setting (Llama-3.3-70B at 75 and 100, Qwen3-235B at 100).

### Other models at 35 tok/s per user (GPU side model-only, no MTP for either side)
| Model | Design case | GPU-equal | Reference | GPU-strongest (design case) | Throughput ÷ B300 (design case) |
|---|---|---|---|---|---|
| Kimi K2 (INT4) | 1.07 | 0.81 | 0.62 | 0.68 | 0.57 |
| Qwen3-235B (FP8) | 1.71 | 1.46 | 1.13 | 1.09 | 0.82 |
| gpt-oss-120b (MXFP4) | 1.96 | 1.91 | 1.66 | 1.25 | 0.59 |
| Llama-3.3-70B (FP8) | 1.25 | 0.98 | 0.79 | 0.80 | 0.60 |
| Qwen3.5-397B (FP4), own GPU factor | 1.53 | 1.40 | 1.14 | 1.53 | 0.73 |

These remain unverified: their GPU side is modelled, and the "GPU-strongest" column (the larger of DeepSeek's and
Qwen3.5's measured ÷ model factors) cuts them by about 35 %. At 75 tok/s per user, several model-only cases rise
(Kimi K2 2.6×, Qwen3-235B 1.4×) because the modelled GPU throughput falls faster than the chassis's there. Those are the
least trustworthy numbers in the table.

### Fixed design (Plan 3.3)
The fixed design is the best DeepSeek-R1 design at 35 tok/s per user in the reference setting: 48 chips × 12 GDDR7 of 2 GB,
500 FLOP per byte, 8 lanes, 1.15 TB, 74 TB/s, $139k, 12.5 kW. Across all models, speeds and settings it is feasible in
176 of 180 cases and keeps a **median 0.71** (minimum 0.37) of the per-case best tokens per dollar. **That fails the
preregistered 0.8 test: per-case optimisation carried about 30 % of the per-case advantage.** Reference setting,
35 tok/s per user, fixed design ÷ B300: DeepSeek 0.88, gpt-oss 1.44, Qwen3.5 0.82, Qwen3-235B 0.70, Llama 0.65,
Kimi K2 0.26. Kimi K2's 1T parameters crowd the KV cache out of 1.15 TB.

### Not yet done / threats
* The chassis inputs conflict with the new sourced envelope (data/tech_envelope.yaml): FP8 compute energy (ours
  0.10–0.22 W per TFLOPS; sourced 0.18–0.30), GDDR7 at 32 Gb/s (only sampling; 30 Gb/s ships), and the SerDes energy low.
  The winning designs sit at 500 FLOP per byte, so compute power matters. Sensitivity below.
* The GPU's measured MTP runs are dated 2026-01-28. Newer software would raise the GPU further.
* MTP acceptance on InferenceX's data may not match production traffic. It is the same for both sides here.

### Sensitivity (post hoc): FP8 compute energy at the sourced envelope `[model]` tools/exp03_sens_compute_energy.py
The chassis inputs used 0.10 / 0.15 / 0.22 W per TFLOPS (= pJ per FLOP). The sourced envelope (data/tech_envelope.yaml,
derived from B300 and MI355X board power less HBM, PHY and SerDes) gives 0.18–0.30, typical 0.23. DeepSeek-R1 FP4, chassis ÷ B300
tokens per dollar (throughput ratio in brackets):

| Setting | Inputs as run (0.15) | 0.23 pJ/FLOP | 0.30 pJ/FLOP |
|---|---|---|---|
| 35 tok/s, optimistic overheads | 1.18 (0.33) | 1.16 (0.33) | **1.00** (0.32) |
| 35 tok/s, design case | 1.02 (0.28) | 1.01 (0.28) | 0.87 (0.21) |
| 35 tok/s, GPU-equal overheads | **0.97** (0.27) | **0.95** (0.27) | **0.82** (0.26) |
| 35 tok/s, reference | 0.88 (0.29) | 0.87 (0.24) | 0.72 (0.23) |
| 75 tok/s, GPU-equal overheads | 0.74 (0.28) | 0.66 (0.18) | 0.52 (0.16) |

At 0.30 the 500-FLOP-per-byte designs no longer fit 32 chips in 14 kW and drop to 24 chips. **With sourced compute
energy the headline is 0.82–0.95× at GPU-equal overheads, and at the high end even the optimistic case only reaches
parity (1.00×), the refutation boundary.** The verdict is still conditional by the letter of the preregistration, now
leaning refute again. Plan 3.5 folds the envelope into the chassis inputs.

---

## Independent review (2026-12-05) and correction of the summary
A fresh-agent adversarial review (results/EXP03/review_independent.md; its scripts are in results/EXP03/review_scripts/)
confirmed the MTP mechanics, the fixed-design test and the verdict logic as run. It found one blocker. The shared step
model is 40–44 % too slow at the measured B300 8k/1k points that bracket 35 tok/s per user, and its B300 frontier there
is 1.65× below the measurement. The GPU is rescued by its measurement and the chassis is not. Refitting only the
attention efficiency on those B300 runs (0.32 → 0.72) closes the gap and moves the headline to 1.24–1.51×. The review
also found smaller issues: Little's-law batch (+3–4 % for the chassis), context mismatch (+3–7 %), flat GPU extrapolation
at 20 tok/s (−6–11 %), the pipeline drafting bottleneck (5 off-headline cases), possibly stale GPU software (−10–20 %,
unverified), and GDDR7 grade (−4–6 %, run in EXP04).

**Correction.** The summary "leaning refute, 0.82–0.97×" used only the post-hoc sensitivity that hurts the chassis. The
evidence that the model is pessimistic in this regime was on file and not used. The corrected statement is
**conditional; between about 0.8× and 1.5× tokens per dollar at GPU-equal overheads and 0.27–0.6× throughput, with the
direction set by an attention or overlap term that the model gets wrong on the GPU.** EXP06 (preregistered) tests
whether a refit of the whole model removes the gap and retimes both sides.

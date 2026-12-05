# EXP03 independent adversarial review

Reviewer: fresh Claude Opus 5.5 agent, 2026-12-04/05. Object: experiments/EXP03_mtp_both_sides_fixed_design.md and the
code and results it cites. No repository file was edited apart from this one. Scratch scripts live in /tmp/exp03rev/
(fit_attn.py, run_attn.py, run_serial.py, run_serial2.py, refit_alpha.py, ctx_check.py), and every number below
marked "recomputed" comes from them.

Headline under review: DeepSeek-R1 FP4 at 35 tok/s per user, chassis ÷ HGX B300 tokens/s per dollar 0.97× at GPU-equal
overheads (0.82–0.95× with sourced compute energy), throughput 0.27×. Verdict: "conditional, leaning refute".

## Summary table

| # | Severity | Finding | Direction on headline | Rough size |
|---|---|---|---|---|
| 1 | Blocker | The step model under-predicts the measured B300 by 1.65× in the headline regime. The GPU side is replaced by the measurement, but the chassis keeps the pessimistic model. One parameter closes the gap, and the headline then moves to 1.2–1.5× | Against the chassis | 0.97 → 1.24–1.51; throughput 0.27 → 0.37–0.61 |
| 2 | Major | The headline-relevant training points have +40 % and +44 % error, hidden by a 6.7 % median. α is entangled with that error | Mixed | α 0.71 → 0.68 after the fix |
| 3 | Major (process) | Post-hoc sensitivities were folded into the verdict in one direction only | Verdict wording | "leaning refute" not supported |
| 4 | Minor | The measured GPU throughput is inflated by the Little's-law batch (median TTFT, osl 1024 instead of the actual 922) | Against the chassis | about +3–4 % to the ratio |
| 5 | Minor | Context mismatch: InferenceX runs average 0.90× the nominal lengths, but the chassis is evaluated at the full 8,192/1,024 | Against the chassis | about +3–7 % to the ratio |
| 6 | Minor | 20 tok/s per user: the GPU frontier is extrapolated flat below 26 tok/s | For the chassis | 1.29 → about 1.16–1.21 |
| 7 | Minor | Pipeline-parallel layouts with MTP: drafting runs on the last stage and becomes the pipeline bottleneck, which the model ignores | For the chassis | 5 off-headline cases; TPOT understated by about 18 % in the reference case at 100 tok/s |
| 8 | Suspicion | The GPU baseline may not be the strongest: January 2026 software only, and a thin frontier at 50–100 tok/s | For the chassis | perhaps 10–20 % at 35; more at 75–100 |
| 9 | Minor | GDDR7 runs at 32 Gb/s (a sampling grade), above the 30 Gb/s that ships; disclosed but not quantified | For the chassis | about −4–6 % |
| 10 | Minor | Repository hygiene: the instructed `pytest -q` fails at collection, and one envelope test fails | None | – |

The following checks passed. They are listed so that later sessions do not re-review them.
* **MTP structure (model/gpu_step.py:212–243, 260–310).** The verify pass scales GEMM FLOPs, attention FLOPs,
  expert touch and all-to-all/all-reduce messages with T = B·(d+1). KV and weights are read once. Each draft pass charges
  one layer's share of non-expert weights, one MoE layer's expert touch, attention (including that layer's KV read),
  collectives and fixed overheads, plus the LM head and the 2h→h projection. That is physically right for both sides.
* **Communication time.** I recomputed the headline chassis's communication time by hand and got 21.4 ms (14.6 ms all-to-all,
  6.9 ms attention all-reduce, at eta_link 0.176 on 8 × 12.5 GB/s), matching the file.
* **MTP module weights and KV.** They are omitted from capacity (arch.py excludes the module; max_batch ignores it). This has no
  effect at the headline, because the batch is not KV-limited (368.8 < max).
* **Fixed-design test.** It was run as preregistered (FIXED_FROM = DeepSeek, 35, reference; 180 cases; median 0.71 kept, so
  the 0.8 test fails). At the headline, the fixed design gives 0.94 against the per-case 0.97.
* **Verdict logic.** As run, the verdict follows the preregistered thresholds (support needs ≥ 1.5 and ≥ 0.5; refute needs < 1.0 with
  optimistic overheads, which gave 1.18).
* **Compute-energy sensitivity.** It is implemented correctly (the in-place mutation of the INPUTS dict reaches build()'s default argument).

---

## 1. Blocker: the GPU is credited with the measurement and the chassis with a model that is 1.65× too pessimistic in the same regime

**What.** tools/run_exp03.py:50 sets the GPU side to max(model, measured). At the headline the model gives 29,293 tok/s
per server and the measurement 48,193: `model_correction` = 1.645 (results/EXP03/cases/deepseek_v3_fp4_35_*.json).
The chassis is timed by the same step model with the same fitted efficiencies (model/chassis.py:132 `fitted_params()`), and
nothing corrects it. EXP02 dropped a "symmetric" ratio as "unjustified" (EXP02 note, line 57), but it had no mechanism.
EXP03 supplies one.

**Where the error sits (recomputed).** I decomposed the model's B300 step at the two measured MTP points that bracket
35 tok/s per user (tp8 ep8 data-parallel attention, 8k/1k).

| Batch, draft depth | Measured TPOT | Model TPOT | Model attention part of step | Bound |
|---|---|---|---|---|
| 2,053, d = 1 | 38.5 ms | 55.5 ms (+44 %) | 53.0 of 94.8 ms | compute |
| 1,034, d = 1 | 23.6 ms | 32.9 ms (+40 %) | 26.7 of 56.3 ms | compute |
| 1,929, d = 0 | 42.7 ms | 52.7 ms (+23 %) | 24.9 of 52.7 ms | compute |

The error grows with batch × (d+1) × context. That is the MLA attention FLOP term (gpu_step.py:285–290), which is compute-bound at
the fitted eta_attn = 0.318 of the FP8 peak. With MTP its FLOPs double, so the error is larger with MTP than without.

**One-parameter test (recomputed, /tmp/exp03rev/fit_attn.py).** I refitted only eta_attn on the 13 B300 DeepSeek-R1 FP4
8k/1k decode-only runs (MTP and non-MTP), with everything else frozen.
* The fit gives eta_attn = 0.724. Median |error| falls to 4.1 %, and the model's B300 frontier at 35 tok/s per user becomes **47,677 tok/s per server,
  against 48,193 measured**. The 1.65× gap disappears.
* As a control, refitting eta_link alone instead (bounded at 1.0) leaves the model at 35,287 tok/s. Collective bandwidth alone does not
  explain the gap.
* With eta_attn = 0.724, a refit of α on B300 gives 0.676 (median error 3.0 %, previously 6.7 %). The held-out GB300 median error
  falls from 13.0 % to **6.6 %** (GB200 8.9 %, B200 10.5 %). The corrected model is better on data it was not fitted to.

**Effect on the chassis (full design-space search re-run, serially).** DeepSeek-R1 FP4, chassis ÷ B300 against the unchanged
measured GPU:

| Case | Tokens/s per $ | Throughput |
|---|---|---|
| As run, GPU-equal overheads, 35 tok/s | 0.97 | 0.27 |
| eta_attn 0.724, GPU-equal, 35 | **1.51** | **0.61** |
| eta_attn 0.724 and α 0.676, GPU-equal, 35 | 1.41 | 0.56 |
| eta_attn 0.724 and α 0.676, GPU-equal, compute energy 0.23 pJ/FLOP | 1.24 | 0.37 |
| eta_attn 0.724, GPU-equal, compute energy 0.23 / 0.30 | 1.33 / 1.31 | 0.40 / 0.42 |
| eta_attn 0.724, reference (memory efficiency 0.62), 35 | 1.28 | 0.51 |
| eta_attn 0.724 and α 0.676, reference, 35 | 1.19 | 0.48 |
| eta_attn 0.724, optimistic / design case, 35 | 1.80 / 1.61 | 0.72 / 0.64 |
| eta_attn 0.724, GPU-equal, 75 tok/s | 1.00 (was 0.74) | 0.38 (was 0.28) |

The winning design stays 32 chips × 16 GDDR7 × 2 GB at 500 FLOP per byte, mostly with 16 lanes instead of 8. With sourced
compute energy it is power-limited at 13.4 kW.

**Caveats, so that this is not over-read.**
* The mechanism is not uniquely identified. 0.72 of the FP8 dense peak in MLA decode is high, though the Hopper fit
  already uses 0.60 of BF16. Part of the gap is finding 5: calibration uses ctx = isl + osl/2 at nominal lengths, which
  overstates the real mean context by about 11 % and so forces a lower eta_attn. Overlap of attention with communication in TensorRT-LLM
  would produce the same symptom.
* Whatever the cause, it lives in a term the chassis shares, and it dominates both steps. The chassis's GPU-equal step
  is 15.7 ms attention and 21.4 ms communication out of 63 ms.
* If the argument is instead that a new chip would *not* attain NVIDIA-grade MLA kernels, then the setting should not be
  called "GPU-equal". That would be a separate, explicit penalty.

**Direction and size.** This biases the headline against the chassis by roughly 1.3–1.55×. Under the preregistered thresholds, the
eta_attn-only correction meets both "supports" criteria (1.51 ≥ 1.5 and 0.61 ≥ 0.5). With α refitted as well it falls just short
(1.41 and 0.56). With sourced compute energy as well, the result is 1.24 and 0.37.

**Fix.** Make the symmetric treatment explicit and preregistered.
* Either (a) recalibrate the step model on the 8k/1k large-batch decode-only runs (with true mean lengths, finding 5) and
  time both sides with it, or (b) report the chassis with the same measured ÷ model factor the GPU gets, as a co-headline.
* Identify the mechanism with one more check. For example, fit eta_attn on GB300 8k/1k alone and see whether it agrees, or use the
  GPU-time calibration budget to time FlashMLA/TRT-LLM MLA generation kernels at B·(d+1) = 2–4k tokens and 8k context.

## 2. Major: the α fit and its hold-out hide a regime-specific error

* **Training errors.** results/EXP03/mtp_points.csv: of 18 B300 training points, the two that bracket the headline (8k/1k, B ≈ 1–2k) have
  +40 % and +44 % TPOT error. Most of the remaining 16 are small-batch or 1k/1k points. The reported "median 6.7 %" hides this.
* **Held-out tails.** The held-out p90 errors are 34–52 % (mtp_fit.json).
* **The fallback.** Per-hardware α, as the preregistration requires, was applied honestly. But α absorbs step-model error (the model has no other free
  parameter for MTP). The per-hardware spread (0.62–0.79) is therefore partly model error, not acceptance.
* **Effect of the corrected model.** With finding 1's correction, B300 α drops to 0.676 (a(2) 2.13 instead of 2.21). The chassis headline then moves −7 %
  relative to the eta-only case (1.51 → 1.41).
* **Fix.** Fit α jointly with the attention term on the 8k/1k points. Report errors by regime (batch × context), not only the median.
  Note also that the constant-α chain may misstate per-depth acceptance with a reused single MTP head. Public acceptance for DeepSeek's
  second token is 85–90 %, against 71 % here. This under-credits d = 1 on the chassis (the GPU uses the measurement), which is small and
  works in the chassis's disfavour.

## 3. Major (process): post-hoc sensitivities move the verdict in one direction only

* **Against the chassis.** The compute-energy sensitivity was added after the run and changed the wording to "leaning refute"
  (0.82–0.95×).
* **For the chassis.** The model-pessimism evidence was already on file: EXP02 found a factor of 1.65 at 35 tok/s, and the EXP03 calibration shows +40–44 %
  at the bracketing points. It was not carried into the verdict.
* **Assessment.** Both sensitivities are legitimate. Using only the one that hurts the chassis biases the summary. The defensible statement
  is a range: about 0.8–1.0× with the model as fitted, and 1.2–1.5× with the model corrected to the measured GPU, with the direction
  undetermined.

## 4. Minor: the measured GPU throughput is inflated by the Little's-law batch

* **Where.** tools/calibrate_gpu.py:56–61 estimates the decode batch as conc × decode/(decode + TTFT), using the **median** TTFT and **osl = 1024**.
* **Actual output length.** The latencies give the true mean output length: (mean_e2el − mean_ttft)/mean_tpot + 1 = 920–927 tokens on every B300/GB300
  8k/1k run, which is 0.90 × 1024. InferenceX evidently draws lengths in [0.8, 1.0] × nominal.
* **Recomputed check.** Little's law with e2el (conc × n_out / mean_e2el) gives 6,380 and 5,308 tok/s per GPU at the two bracketing points. The project uses 6,670 and 5,490
  (+4.5 % and +3.4 %). InferenceX's own output_tput_per_gpu is 6,176 and 5,105 (8 % below). Interpolated at 35 tok/s per user, the GPU
  baseline is 48,193 as used, 46,366 by e2el-based Little's law, and 44,738 as reported.
* **Effect.** The ratio is about 3–4 % higher by the steady-state estimate (0.97 → about 1.00), and 8 % higher with the reported figure.
* **Fix.** Use conc × n_out / mean_e2el per decode GPU.

## 5. Minor: context mismatch between the GPU measurements and the chassis evaluation

* **What.** The InferenceX runs average about 7,373 input and 922 output tokens. The chassis is evaluated at ISL 8,192 and OSL 1,024 (ctx 8,704,
  capacity sized for 9,216).
* **Recomputed (ctx_check.py).** At the actual mean lengths the B300 model rises 7.4 % (EXP01 params) or 5.2 % (eta_attn 0.724).
  The headline chassis design rises 4.4–5.6 %.
* **Effect.** Comparing a short-context GPU measurement with a full-context chassis favours the GPU by about 3–7 %. The same
  overstatement of ctx in calibration (calibrate_gpu.py:63) depresses the fitted attention efficiency (finding 1).
* **Fix.** Evaluate the chassis at the same length distribution, or de-rate the measurement with the model.

## 6. Minor: 20 tok/s per user is credited a flat GPU frontier

* **Where.** tools/run_exp02.py:65 returns the first frontier point (26.0 tok/s, 53,364 tok/s per server) for any u ≤ 26.
* **Recomputed.** Linear extrapolation of the same layout's line gives 56.8k at 20 tok/s. Scaling by the model's own 20/35 shape (36,126/29,293) gives
  59.4k.
* **Effect.** The reported 1.29× at 20 tok/s per user is overstated by 6–11% (about 1.16–1.21).
* **Fix.** Extrapolate along the same layout's line, or mark 20 tok/s as outside the measured range.

## 7. Minor: pipeline parallelism with MTP drafting ignores the last-stage bottleneck

* **What.** model/chassis.py:166–180 uses TPOT = (t_step + hops)/accept, where t_step includes the d draft passes. In a pipeline of pp stages with pp
  microbatches, drafting runs on the last stage, so that stage takes t_main/pp + t_draft and the cycle is
  t_main + pp·t_draft, not t_main + t_draft.
* **Recomputed.** The DeepSeek reference case at 100 tok/s (pp 6, d 2, t_draft 0.79 ms, accept 2.21) has its step understated by 3.95 ms. TPOT becomes
  about 11.8 ms against the 10 ms target.
* **Scope.** It affects 5 cases (DeepSeek at 100: reference, reference α-low, sober, RTX-measured; 75 RTX-measured), all off-headline. The
  error favours the chassis there.
* **Fix.** Add (pp − 1)·t_draft to the cycle when pp > 1.

## 8. Suspicion: the GPU baseline may not be the strongest available

* **Software age.** All B300 DeepSeek disaggregated runs use the 2026-01-28 TensorRT-LLM runtime 0.8.1.post1. On the same Blackwell Ultra GPU within an
  8-GPU group, GB300 (Feb 2026, runtime 0.8.1.post2) reaches 7,057 tok/s per GPU at 29.8 tok/s per user, against B300's 6,176 at 26.0. Part
  of that is GB300's higher power and FP4 rate, but it suggests a current-software B300 is roughly 10–20 % above the
  baseline used.
* **Thin frontier at higher speeds.** Between 42.5 and 95 tok/s per user there is a single B300 MTP configuration (conc 181). The linear chord
  at 75 tok/s (24.7k) may understate a better-sampled or differently laid-out GPU. GB300 with 16-GPU expert parallelism does
  3,043 tok/s per GPU at 97 tok/s against about 1,550 for B300 interpolated (1,527 reported at 95 tok/s). HGX cannot do 16-wide NVLink expert parallelism, but
  cross-node wide expert parallelism over ConnectX-8 is not in the layout search either (gpu_baseline.py caps tp at 8).
* **Status.** Unverified. The direction is for the chassis, perhaps 10–20 % at 35 tok/s and more at 75–100.

## 9. Minor: GDDR7 at 32 Gb/s, and other credits the chassis may not get

* **GDDR7 grade.** The unit is 128 GB/s (32 Gb/s), a sampling grade. 30 Gb/s ships (data/tech_envelope.yaml line 581). That is −6 % bandwidth, or roughly
  −4–6 % on the ratio, and it is disclosed but not run.
* **Already disclosed or bounded.** Collective latency equal to NVLink on an Ethernet fabric (the "sober" setting brackets it), eta_mem 0.76 for GDDR7 at
  GPU-equal (the reference setting brackets it), and NRE excluded from the headline (reported separately).
* **Other items checked.** Silicon cost ($656 for a 500 mm² pad-limited N4 die, 50 % margin) and fabric ($139 per lane) reproduce from
  chassis_inputs.yaml and are not out of line with the envelope.

## 10. Minor: repository hygiene

* **Collection failure.** `cd ~/decode-chassis && python3 -m pytest -q` fails at collection (103 errors from ext/openevolve/tests).
* **Project tests.** `pytest -q tests` gives 73 passed and 1 failed: test_inputs_envelope::test_v3_input_inside_envelope[gddr7_phy_area_mm2_per_x32].
  This concerns the v3 inputs (EXP04), not EXP03.
* **Fix.** Add `testpaths = tests` to the pytest config.

---

## Overall judgement

The MTP mechanics are physically sound, and the fixed-design phase was run as preregistered. As run, "conditional" follows
from the preregistered thresholds.

The quantitative summary does not stand as stated. "Leaning refute; about 0.82–0.97× tokens per dollar and 0.27× throughput
at GPU-equal overheads" rests on a step model that is 40–44 % too slow at exactly the measured B300 points that bracket
the headline, and 1.65× low on the B300 frontier. The GPU is rescued by its measurement and the chassis is not. A
single-parameter correction makes the model match the B300 frontier (47.7k against 48.2k) and improves the GB300 hold-out (13 % → 6.6 %).
With it, the headline becomes 1.2–1.5× tokens per dollar and 0.37–0.61× throughput, depending on α and compute energy. The
eta-only case meets both "supports" thresholds.

Smaller corrections push the same way: Little's-law batch +3–4 % and context mismatch +3–7 %. A partial offset comes from possibly
stale GPU software (−10–20 %, unverified), GDDR7 grade (−4–6 %) and, at 20 tok/s, flat extrapolation (−6–11 %).

The honest statement today is **"conditional; between about 0.8× and 1.5× tokens per dollar at GPU-equal overheads and 0.27–0.6×
throughput, with the direction set by an unresolved attention/overlap term that the model gets wrong on the GPU"**. That is
not "leaning refute". Resolving finding 1 is the most valuable next step. Use the allowed GPU calibration time to measure
MLA decode attention at B·(d+1) of 1–4k tokens and 8k context, then retime both sides with one model.

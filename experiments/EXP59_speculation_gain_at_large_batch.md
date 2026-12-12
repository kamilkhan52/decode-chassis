# EXP59: why measured speculative decoding gains less at large batch than our draft model, and who shares the shortfall

Written 2026-12-12 03:43 PT (Claude Fable 5.2, research session). **Exploratory, not a clean preregistration:** before this note
the session had already binned every disaggregated plain / MTP group by batch per GPU at α 0.708 (step 1 below; the table is the
first result). Step 2 (the mechanism test) and the reading rule in step 3 were fixed here before step 2 was computed.

## Question
EXP57 / EXP58: measured MTP speed-up falls short of `model/gpu_step.py`'s draft path at large batch. The Qwen3 verdict uses that
path on both sides: the B300 side is then multiplied by a factor measured on speculative runs (1.33), so the GPU side already
contains the shortfall; the chassis side does not. Whether the chassis should share it depends on the cause:
- **software cause** (per-verified-token cost in the serving stack: sampling, accept / reject bookkeeping, scheduling) would hit
  any hardware, the chassis included;
- **hardware-model cause** (the GPU's measured uplift over our model sits in the part of the step that drafts amortise, i.e. the
  batch-independent memory reads are really faster than modelled, so there is less to amortise) is specific to the GPU model; the
  chassis is modelled at its bandwidth with no uplift, so it would not share it.

## Method
1. **Where the shortfall is.** Disaggregated InferenceX groups with ≥ 3 plain and ≥ 3 MTP runs (8k/1k and 1k/1k), measured
   lengths, each run predicted at its own batch and layout, MTP at α 0.708 and the best depth 1–3. Per bin of batch per GPU
   (< 2, 2–20, 20–80, ≥ 80): median predicted ÷ measured time per token for plain and MTP, and their ratio = model gain ÷ measured
   gain (> 1 = shortfall). Pooled by framework (Dynamo + TensorRT-LLM, Dynamo + SGLang) and model family (DeepSeek, Qwen3.5).
2. **Mechanism test (fixed before computing).** For each Blackwell group with plain and MTP runs at batch per GPU ≥ 20 (8k/1k):
   refit one parameter on the **plain** large-batch runs only so that their median error is zero, three ways: (M) memory
   efficiency `eta_mem` (speeds up every memory-bound read), (C) compute efficiency `eta_gemm`, (A) attention efficiency (`eta_attn` and its Ultra / TensorRT-LLM variants together), (F) the fixed times (`tau_layer`, `tau_coll`, `tau_a2a` together).
   Then predict the group's **MTP** large-batch runs with that parameter, α unchanged at 0.708, best depth. The variant whose MTP
   error is closest to zero names where the plain uplift sits. If none gets within ±10 %, the residual is attributed to the
   draft path itself (software or acceptance), reported as the factor still missing.
3. **Reading rule (fixed now).**
   - If (M) closes the Qwen3.5 groups within ±10 %: hardware-model cause; the chassis does not share it; Qwen3 numbers stand.
   - If a residual shortfall r > 1.10 remains under the best variant in the Qwen3.5 TensorRT-LLM group (the best public
     software; SGLang's larger shortfall is a weaker-software effect and is not charged), the chassis side is charged the same r
     as a **new bound**: "chassis shares the speculation shortfall" = primary ÷ r, shown beside the primary. The primary does
     not move in this experiment (frozen rules, Decisions 03:13); a fresh review decides whether it should.
   - DeepSeek-R1: reported; R1 is refuted either way.
4. A fresh adversarial review reads the note and results before any headline changes; the deck gets the diagnostic figure.

Budget < 0.1 CPU-h, 0 GPU. Runner `tools/exp59_spec_gain.py` → `results/EXP59/`.

## Result (2026-12-12 03:45 PT; fresh review pending)
[model against measured; `results/EXP59/spec_gain.json`, `applied_bound.json`; runner `tools/exp59_spec_gain.py`; figure
`deck_figs/exp59_spec_shortfall.py`.]
- **Step 1, where the shortfall is (Blackwell parts, 8k/1k, model gain ÷ measured gain by batch per GPU < 2 / 2–20 / 20–80 / ≥ 80;
  median over groups):** DeepSeek on Dynamo + TensorRT-LLM 1.07 / 1.02 / 0.98 / 0.89 (5–8 groups): **no shortfall; at the largest
  batch the measured gain is larger than modelled**. DeepSeek on Dynamo + SGLang 1.12 / 1.14 / 1.14 / 1.06 (2 groups).
  **Qwen3.5 on TensorRT-LLM 0.99 / 1.03 / 1.24 / 1.26 (1 group, GB300 FP4: the group behind the 1.33 factor); Qwen3.5 on SGLang
  1.07 / 1.22 / 1.58 / 1.47 (2 groups).** The shortfall is a Qwen3.5 effect (larger in SGLang), not a general property of
  speculation at large batch.
- **Step 2, mechanism test on the Qwen3.5 GB300 TensorRT-LLM FP4 group (batch per GPU ≥ 20):** plain runs are predicted 36 % slow,
  speculative runs 9 % slow. Refit on the plain runs: (M) memory efficiency × 1.91 → speculative runs predicted ÷ measured **0.846**;
  (F) fixed times need ÷ 20 (implausible) → 0.835; (C) compute and (A) attention efficiency cannot bring the plain error to
  zero. **No variant closes it within ±10 %: residual r = 1.18** (1.25 with no refit). With the draft depth forced to 1 the (M)
  refit predicts the speculative runs within 2 % (0.985; depth 2: 0.865, depth 3: 0.846), and the acceptance that would explain
  the large-batch runs is 0.52 against 0.73 at small batch. SGLang's Qwen3.5 groups keep 0.72 / 0.67 after the refit (0.84 /
  0.83 at depth 1). DeepSeek TensorRT-LLM groups after an (M) or (F) refit: 1.01–1.21 (the model is, if anything, slow).
- **Step 3, by the rule fixed above:** r > 1.10 → a new bound, "the chassis shares the shortfall" = primary ÷ 1.18, beside the
  primary (which does not move here):

  | Qwen3-235B, chat / coding | Primary (EXP57) | Chassis shares the shortfall (÷ 1.18) | B300 with R1's uplift (existing bound) |
  |---|---|---|---|
  | HBM4 per chip | 0.97 / 1.08 | **0.82 / 0.91** | 0.83 / 0.92 |
  | HBM3E per chip | 0.89 / 1.11 | **0.76 / 0.94** | 0.77 / 0.95 |
  | GDDR7 via chiplets | 0.70 / 0.86 | **0.59 / 0.73** | 0.60 / 0.74 |

- **Reading [estimate, reasoning].** The 1.33 factor = the Qwen family's plain uplift (1.60, like R1's 1.55) × this shortfall.
  Three candidate causes remain and the data cannot separate them: (a) the public Qwen3.5 runs used a shallow draft depth at
  high concurrency (the depth-1 fit); (b) Qwen3.5's recurrent linear-attention layers (three of every four) make each extra
  verified token costly, which Qwen3-235B (ordinary attention) would not share; (c) a serving-software cost per verified token,
  which a chassis would share. Under (a) and (b) a tuned B300 on Qwen3-235B gains in full, as DeepSeek's does on the same
  software, so the fair reference is the R1-uplift bound; under (c) the chassis pays r too. **Each of the three puts the Qwen3
  comparison at 0.82–0.92 for HBM4, not 0.97–1.08.** The primary would be the right number only if the shortfall were a property
  of the GPU hardware that the chassis lacks (uplift sitting in the memory reads), and that variant (M) failed its test.
- DeepSeek-R1: the draft path is right to within about 10 % on the best public software; R1's result (refuted) is unchanged.
  Llama-70B with speculation (EXP53) uses the same path on both sides with a plain-calibrated B300, so it corresponds to the
  "gains in full" reading already.

## Step 2b, added after step 2 (post hoc, 03:47 PT): tokens per streamed chunk
[measured; `results/EXP59/tokens_per_chunk.json`, `tools/exp59_tokens_per_chunk.py`.] InferenceX reports the inter-token
latency (time between streamed chunks) beside the time per output token. Their ratio, divided by the same ratio of the group's
plain runs (one token per chunk), reads the tokens delivered per chunk, which for TensorRT-LLM runs behaves as accepted tokens
per step: DeepSeek 2.3–2.6 (the model's depth-3 value at α 0.708 is 2.56), falling to 1.77 at the highest concurrency of the FP4
groups (the model's depth-1 value is 1.71, and the model also picks depth 1 there). **Qwen3.5 on GB300 TensorRT-LLM: 2.65 in
eight runs and 2.34 at the slowest run (concurrency 4,301, the run behind the 1.33 factor).** Qwen3.5 on SGLang: 2.27 throughout.
- **Cause (a), a shallow draft depth at high concurrency, is ruled out for Qwen3.5:** the runs keep 2.3–2.7 tokens per step, as
  many as the model assumes. The equivalent "acceptance 0.52" and the depth-1 fit above are therefore descriptions of the time,
  not of what was run. The shortfall is a **cost**: each speculative step on Qwen3.5 takes about 18 % longer than our draft path
  says once the plain step is matched. That leaves (b) Qwen3.5's recurrent layers and (c) serving-software cost per verified
  token; the conclusion (0.82–0.92 for HBM4 under either) is unchanged.
- Caveat: a chunk is not always a step (one SGLang DeepSeek FP4 group reads 3.9–4.3 tokens per chunk, above any depth-3
  acceptance), so this reading is used for the TensorRT-LLM groups only.

## Review and step 2c (2026-12-12 03:49 PT; `results/EXP59/review_2026-12-12.md`, fresh Opus 5.5 agent: "stands with changes")
The review reproduced steps 1 and 2 byte for byte and raised four majors; step 2b above was not yet written when it ran.
- **Major 1, accepted: the memory-efficiency refit is not physical** (× 1.91 is 145 % of GB300's peak bandwidth). Step 2's
  variants therefore show a structural model error on Qwen3.5, not where a real uplift sits. The reading rule's "(M) failed"
  stands as a failed test but proves less than the result section says.
- **Major 2, accepted and tested (step 2c): Qwen3.5's recurrent state explains the shortfall.** Qwen3.5 has three
  linear-attention (recurrent) layers for each full-attention layer; our model holds 189 MB of state per sequence and reads
  and writes it once per step, also when a step verifies d + 1 tokens. A recurrent layer must advance its state token by token.
  `Params.state_per_token` (new, off by default, unit-tested; 250 tests pass) charges the state once per verified token. At
  the fitted parameters, no refit, batch per GPU ≥ 20, α 0.708 (α 0.6 in brackets), model gain ÷ measured gain:
  GB300 SGLang 1.42 → **1.05** (1.22 → 0.96); GB200 SGLang 1.48 → **1.10** (1.26 → 0.98); GB300 TensorRT-LLM 1.25 → **0.86**
  (1.09 → 0.79), i.e. TensorRT-LLM pays less than the full per-token charge and more than none
  [model against measured, `results/EXP59/state_per_token.json`, `recurrent_state_test.json`]. Post hoc (the hypothesis was
  named before this test, in the result section, but after the data were seen); one switch, no fitted parameter.
- **Major 3 (draft depth unknown), answered by step 2b:** the TensorRT-LLM Qwen3.5 runs deliver 2.3–2.7 tokens per chunk at
  every concurrency, so they did not run depth 1. The acceptance figures (0.52 / 0.73) were the α at which the speculative
  runs' error equals the plain runs' error in the same batch range; they describe time, not acceptance, and are withdrawn.
- **Major 4 and the "fourth cause", accepted: the "chassis shares the shortfall" bound is withdrawn as a reading.** With the
  cause located in Qwen3.5's recurrent state, a chassis serving Qwen3-235B (ordinary attention, no state) does not pay it, and
  neither does a B300. The ÷ 1.18 table above is kept for the record only. The review's point that claim 3 omitted a cause is
  right: the plain-run error on Qwen3.5 (model 36 % slow on TensorRT-LLM) may itself come from how we charge that state.
- **What this means for the Qwen3 reference.** The Qwen-family factor exists to carry a kernel uplift from Qwen3.5 to
  Qwen3-235B. Its same-layout value at 50 tok/s per user moves from 1.33 to **2.04 with the per-token state charge** (1.87–2.25
  over α 0.5–0.7), and the plain error on the same group is 1.36: **the factor measures how we model Qwen3.5's state, a feature
  Qwen3-235B does not have, so it does not transfer in either direction.** The evidence that does transfer: (i) on models
  without a state the draft path is right within about 10 % on the best public software (DeepSeek, 5–8 groups); (ii) R1's
  factor 1.546 is measured on the B300 itself; (iii) NVIDIA's published Qwen3 ÷ R1 throughput is 0.96 of our model's (EXP45
  check). All three support the R1-factor reading, which the frozen rules already show beside every primary:
  **Qwen3 HBM4 0.83 chat / 0.92 coding, HBM3E 0.77 / 0.95, chiplets 0.60 / 0.74; rack HBM4 ÷ NVL72 0.86 / 0.96.**
- **Decision (Decisions 12 Dec, this session):** the numbers do not change in this experiment and frozen rule 3 (no reference
  change without new public runs) is kept; the deck and Status now say that the R1-uplift numbers are the better supported
  ones and why. EXP60 (preregistered next) decides the formal switch with a rule fixed before computing.

## State size checked against the model card (03:54 PT)
[vendor spec] Hugging Face `Qwen/Qwen3.5-397B-A17B` config.json (fetched this session): `linear_num_value_heads` 64,
`linear_key_head_dim` 128, `linear_value_head_dim` 128, `mamba_ssm_dtype` float32, 45 `linear_attention` layers of 60
(`full_attention_interval` 4), `dtype` bfloat16 → 64 × 128 × 128 × 4 bytes × 45 = 189 MB per sequence, as in
`data/workloads.yaml`. Whether TensorRT-LLM keeps the state in FP32 is not public; a 16-bit state would halve the term, which
is in the direction of both its plain-run error (model 36 % slow) and its over-correction (0.86).

## Side result: acceptance read directly from the streaming data (03:54 PT)
[measured, `results/EXP59/alpha_from_chunks.json`] If the TensorRT-LLM runs draft three tokens per step (depth not published),
the tokens per step above imply an acceptance per position of **0.65–0.71 for DeepSeek-R1** (eight groups; the timing fit of
EXP03 gave 0.708 and EXP53's run-by-run check 0.68–0.72) and **0.73 for Qwen3.5** (one group; the Qwen3 comparison assumes
0.6). This is the first acceptance estimate in the project that does not come from fitting step times. A deeper draft would
mean a lower acceptance for the same tokens per step.

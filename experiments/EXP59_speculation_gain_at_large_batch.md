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

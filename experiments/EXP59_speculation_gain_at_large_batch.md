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

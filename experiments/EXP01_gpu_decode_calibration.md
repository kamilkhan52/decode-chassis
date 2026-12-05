# EXP01: calibrate the decode step-time model against public GPU measurements

Preregistered 2026-12-04 (Claude Opus 5.5, session 3), before any fit was run.

## Question
Can one analytical step-time model, with a handful of shared efficiency and overhead parameters, reproduce the
measured time per output token (TPOT) of NVIDIA GPUs on InferenceX across hardware (H100, H200, B200, B300,
GB200, GB300), models (DeepSeek-R1-0528, Llama-3.3-70B, gpt-oss-120b), precisions (FP8, FP4) and batch sizes?
If it can, the same model with the same parameter meanings can be applied to the chassis designs, and the
GPU baseline in EXP02 rests on a validated model rather than on the memory-only roofline, which over-predicts
throughput by about 3–7×.

## Data
`data/external/inferencex_2026-12-04/bench_*.json` (SemiAnalysis InferenceX API snapshot, 2026-12-04).
Rows used: NVIDIA hardware, `spec_method = none` (no multi-token prediction), all frameworks.
Target metric: `median_tpot`. Disaggregated rows give clean decode-only steps; aggregated rows include
prefill interference, which the model adds explicitly.

## Model (`model/gpu_step.py`)
Per decode step of one worker (tp GPUs, ep expert-parallel, optional data-parallel attention):
* Each component (non-expert GEMMs, expert GEMMs, attention) costs max(bytes / (HBM bandwidth × η_mem),
  FLOPs / (peak × η_compute)); components add, because they run as separate kernels.
* Collectives: tensor-parallel all-reduces (2 per layer) or expert-parallel dispatch/combine (2 per MoE layer),
  each costing bytes / (NVLink × η_link) plus a fixed latency τ_coll.
* A fixed per-layer overhead τ_layer (kernel launches, synchronisation, small ops).
* Aggregated serving adds batch × (prefill time of one request) / output length to each token.
* The running batch is capped by KV capacity in HBM.
Free parameters: η_mem, η_gemm, η_attn, η_prefill, η_link, τ_layer, τ_coll. Fitted by least squares on log TPOT.

## Split
Train on everything except the held-out set; hold out (a) all GB300 rows and (b) all gpt-oss-120b rows.
Report median and 90th-percentile absolute log error (as a percentage) on train and on each held-out set.

## What would support or refute
* **Supports a usable model:** held-out median absolute error ≤ 25 % and fitted parameters physically
  plausible (η values in 0.3–1.0, τ_layer of a few to tens of µs).
* **Refutes:** held-out median error > 40 %, or parameters that only fit at implausible values (η > 1,
  negative overheads). Then the model needs a structural change before EXP02, and that is the result.
* Secondary: report which term dominates at the operating point that matters (about 20–50 tok/s per user).
  If the fixed overheads dominate GPU TPOT there, the chassis model must carry the same overheads; it cannot
  assume a pure bandwidth roofline.

## Cost
CPU only, minutes on the Mac. No GPU time.

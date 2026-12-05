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

---

## Results (2026-12-04, session 3) `[model]` model/gpu_step.py, tools/calibrate_gpu.py; data `[benchmark]` InferenceX snapshot 2026-12-04

1,220 rows (NVIDIA, no multi-token prediction, latest run per configuration): 861 fitted, 83 GB300 held out,
276 gpt-oss-120b held out.

| Fit | Free parameters | Fitted rows, median abs. error | GB300 held out | gpt-oss held out |
|---|---|---|---|---|
| As preregistered (7 parameters, unweighted) | η_mem 0.74, η_gemm 0.57, η_attn 0.19, η_prefill 0.46, η_link 0.15, τ_layer 55 µs, τ_coll 10 µs | 11 % (90th pct 34 %) | 14 % (29 %) | 18 % (49 %) |
| **Final** (9 parameters, equal weight per hardware/model/mode group, prefill tied to GEMM) | η_mem 0.76, η_gemm = η_prefill 0.45, η_attn (Blackwell, FP8) 0.32, η_attn (Hopper, BF16) 0.61, η_link 0.18, τ_layer 53 µs, τ_allreduce 14 µs, τ_all-to-all 50 µs | 12 % (31 %) | **7 % (18 %)** | 18 % (49 %) |

Deviations from the preregistration, decided after seeing the first fit (recorded honestly):
1. Blackwell attention runs at FP8 rate when the KV cache is FP8 (the first fit put η_attn at 0.19 of the BF16 rate,
   which would be implausible).
2. Workers wider than one NVLink domain (H100 tensor-parallel 16) use the scale-out NIC bandwidth.
3. Separate latency for expert-parallel all-to-all and for all-reduce, and a separate Hopper attention efficiency.
   This removed a batch-dependent bias (−20 % at small batch, +15 % at large batch for data-parallel attention).
4. Prefill efficiency tied to GEMM efficiency (it was unidentified: η_gemm ran to its bound of 1.0).
5. Equal weight per (hardware, model, serving mode) group, so the 400+ aggregated Llama rows do not dominate.
The preregistered 7-parameter fit already met the accuracy criterion; the changes mainly make the parameters physical.

**Verdict against the preregistered criteria.** Accuracy: met (held-out medians 7 % and 18 %, both ≤ 25 %).
Plausibility: partly met. η_link = 0.18 is below the 0.3 floor that was set: the all-to-all term is a lumped proxy
that also absorbs expert load imbalance and synchronisation, not a physical NVLink efficiency. η_attn (Hopper) 0.61
matches FlashMLA's published ~660 TFLOPS on H800 (≈ 67 % of BF16 peak) `[paper]`.

**What dominates the GPU step.** The fixed overheads: 53 µs per layer plus 50 µs per expert-parallel all-to-all.
For DeepSeek-R1 with data-parallel attention on 8 GPUs that is about **9 ms of fixed cost per step** (61 layers,
116 all-to-alls), against a 20 ms step at 50 tok/s per user. Setting the overheads to 10 µs per layer and 5 µs per collective raises the
fitted-row error from 12 % to 46 %, so they are real, not a fitting artefact. At the measured HGX B300 point of 47 tok/s per
user (21.1 ms measured, 23.8 ms modelled), the model splits the step into: expert weights 7.5 ms, replicated
non-expert weights 2.8 ms, attention 3.3 ms, all-to-all data 1.0 ms, fixed overheads 9.1 ms. Memory sweeps are
only about 57 % of the step. This is why the memory-only roofline over-predicted GPU throughput by 3–7×.

**Frontier check** (results/EXP01/frontier.csv, frontier.svg). Near the knee of the throughput–speed curve a
10–20 % step-time error becomes a 30–50 % throughput error, because throughput rises steeply with batch there. At
25–55 tok/s per user the model gives HGX B300 and B200 **0.5–0.8× the measured decode throughput** (pessimistic for
the GPU), and at >100 tok/s per user it gives 1.2–3× (optimistic; the measured frontier there is sparse).

**Consequence for EXP02 (decision recorded).** The GPU baseline is the *better* of the measured InferenceX
frontier and the model at each per-user speed, so a model error can never weaken the GPU. The model is used alone
only where no measurement exists (other models, contexts), and the chassis model carries the same overhead terms
with link latencies appropriate to its interconnect.

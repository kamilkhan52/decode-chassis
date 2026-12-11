# EXP41 · Rack-level comparison against GB300 NVL72

Preregistered 2026-12-11 02:05 PT, Claude research, Plan Phase 7 (rack-level comparison, part of Kamil's fixed
research question of 2026-12-04). Written before any NVL72 throughput or ratio was computed. The repo already held
the inputs listed below; none had been combined into an NVL72 reference.

## Question

Kamil's question has two baselines: the HGX B300 server (same space and power as one chassis) and a GB300 NVL72
rack. Every chassis result so far is against B300. **At rack level, does a rack of chassis match a GB300 NVL72 rack's
decode throughput at lower four-year cost, and how does it compare per rack of floor space and per kW?**

## Method

**GPU side (GPU-favourable throughout, as for B300).**
- Throughput: the measured InferenceX GB300 NVL72 disaggregated decode frontier (Dynamo + TensorRT-LLM/SGLang,
  DeepSeek-R1-0528 FP4, 8k in / 1k out, with and without MTP; pull of 2026-12-04, `data/external/`), converted
  with the same Little's-law batch rule and per-decode-GPU accounting the B300 reference uses
  (`tools/calibrate_gpu.load_points`, measured lengths), interpolated linearly at 35 tok/s per user, × 72 GPUs (all
  72 run decode; prefill is excluded on both sides, as for B300). Other workloads: the calibrated step model for
  `gb300` (`model/gpu_baseline.best_at_target`, NVLink domain 72, MTP) raised by GB300's own DeepSeek-R1 measured ÷
  model factor; the better of model and measurement wins. Long context (V3.2 128k): model only, same factor.
- Price (`assets/prices.csv`, rack only, no CDU, no scale-out network, matching B300's server-only basis): low
  $3.70M (Loop Capital, 2026-08), **mid $4.00M** (BofA ASP and Morgan Stanley hyperscaler cost, 2026-05/07), high
  $4.97M (Data Gravity, Aug 2026 purchase orders). Mid is the volume price, as B300's $425k mid is.
- Power for the four-year cost: **135 kW** (Lenovo typical; GPU-favourable), sensitivity 142 kW (NVIDIA "up to").
  Four-year cost = price + kW × $6,297/kW (the evaluator's electricity + facility charge, `PER_KW_4YR`).
- Space: one 48U rack.

**Chassis side.** The two current leaders: GDDR7 32 × 16 switched (EXP35/EXP37 design, evaluator v5.5) and the custom
1×2 split 40 × 16 on a 2D torus (EXP40 c). Per-workload chassis ÷ B300 ratios from `search.evaluator.score`, then
the family's AISim real-traffic correction (hook ÷ steady search score: GDDR7 0.5322 / 0.4575, custom torus
0.4893 / 0.4430) applied to the chassis side only (the NVL72 frontier is already measured serving).
chassis ÷ NVL72 per four-year $ = (chassis ÷ B300) × (B300 per four-year $ ÷ NVL72 per four-year $), per workload,
geometric mean over the four search workloads (R1 35, Qwen3-235B 35, Llama-3.1-70B 35, V3.2 128k 35).

**Rack packing.** A chassis is 10U and provisioned at 14 kW. In one 48U rack: 4 chassis (40U) leaving 8U for a
top-of-rack switch and power distribution [estimate]; 56 kW, well under the NVL72 rack's 135 kW. Equal-power view:
floor(135 / 14) = 9 chassis in 2.25 racks. Reported: tokens/s per rack (chassis rack ÷ NVL72 rack), tokens/s per
provisioned kW, and racks needed for equal throughput.

## Metrics and predictions

Primary: chassis ÷ NVL72 tokens/s per four-year $ (search geometric mean, AISim-corrected), mid prices.
- **Supports** the hypothesis at rack level if ≥ 1.0 at mid for either leader.
- **Refutes** it at rack level if < 0.9 at mid and < 1.0 even at the NVL72 high price ($4.97M, 142 kW).
- In between: not separated.
Secondary: tokens/s per rack and per kW (no pass/fail; density facts for the risk list).

Prior (written now): GB300 NVL72 is 0.9–1.4× B300 per decode GPU with MTP at 50–75 tok/s per user
(`docs/lit/E`), at a similar price per GPU ($55.6k vs $53.1k) and higher power per GPU (1.88 vs 1.75 kW). I expect
NVL72 ÷ B300 per four-year $ of 1.0–1.3 at 35 tok/s, so chassis ÷ NVL72 of about 0.40–0.53 (refuted), and the
chassis rack at about 0.2–0.4× the NVL72 rack's tokens per rack.

## Risks to the comparison

- Per-decode-GPU × 72 assumes the whole rack decodes at the measured instance's efficiency; wider EP across 72 may
  be better (favours the chassis here) or the measured 32–48 GPU instances may not tile 72 (favours NVL72).
- InferenceX GB300 runs and B300 runs have different software dates; NVIDIA's MLPerf GB300 per-GPU rose 2.77× in
  six months. The GPU side is a moving target; record the run dates.
- The chassis-side AISim correction comes from R1 traffic and is applied to the search geometric mean (as in
  EXP35/EXP40).

Budget: CPU < 1 hour on the Mac, no GPU, no Cashew.

# EXP41 · Rack-level comparison against GB300 NVL72

Preregistered 2026-12-11 01:40 PT, Claude research, Plan Phase 7 (rack-level comparison, part of Kamil's fixed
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

## Result (2026-12-11 01:45 PT)

Run: `python3 -B tools/exp41_rack.py` → `results/EXP41/analysis.json` (3 s; uses the evaluator's cached B300
reference). Figure: `deck_figs/exp41_rack.py` → `slides_deck/figs/exp41_rack.png`.

**GPU side.** Measured GB300 NVL72 at 35 tok/s per user on DeepSeek-R1 8k/1k: 5,932 output tok/s per decode GPU
(interpolated between 29.8 tok/s/user, 7,093 with MTP, and 39.9 tok/s/user, 4,845 without; InferenceX runs of
2026-02-03), against B300's 5,660 (runs of 2026-01-28, same vintage) [measured, InferenceX]. One rack: 427k tok/s.
Per four-year dollar NVL72 and B300 are nearly equal: B300 ÷ NVL72 = 1.002 on R1, 0.99 Qwen3-235B, 1.15
Llama-3.1-70B, 0.86 V3.2 at 128k (mid price $4.0M, 135 kW) [model + measured]. NVL72's large NVLink domain helps
most on Kimi K2 (held out; B300 ÷ NVL72 = 0.55). NVL72's advantage over B300 is density, not cost per token.

**Primary metric (chassis ÷ NVL72 tokens/s per four-year $, search geometric mean, simulator-corrected).**

| Leader | mid price, 135 kW | full band (price low–high, 135–142 kW) | held out (mid) | with B300-rate floor (post hoc) |
|---|---|---|---|---|
| GDDR7 32 × 16 switched (v5.5) | **0.529** | 0.496–0.640 | 0.454 | 0.517 |
| Custom 1×2 40 × 16 torus | **0.486** | 0.456–0.588 | 0.482 | 0.475 |

Per workload (GDDR7, mid): R1 0.447, Qwen3-235B 0.454, Llama-3.1-70B 0.681, V3.2 128k 0.567.
Parity would need the GDDR7 leader to raise its tokens per four-year dollar 1.89× (custom 2.06×).

**Verdict (preregistered rule): refuted at rack level.** Best mid 0.529 < 0.9 and best at the GPU-unfavourable
price and power 0.640 < 1.0. The prior (0.40–0.53) held.

**Rack density and energy (no gate).** Geometric means over the four search workloads [model, measured]:

| | GB300 NVL72 | HGX B300 (4 × 8U) | GDDR7 chassis (4 × 10U) | custom chassis (4 × 10U) |
|---|---|---|---|---|
| tokens/s per $1M of four-year cost | 60.0k (50.0–64.0k) | 59.6k (52.0–62.7k) | 31.7k | 29.2k |
| tokens/s per 48U rack | 291k | 122k | 30.8k | 31.1k |
| joules per token (mid power) | 0.46 | 0.46 | 1.37 | 1.23 |

A rack of four chassis gives 0.08–0.17× an NVL72 rack's tokens (6–12.6 chassis racks to match one NVL72 rack) and
draws 42–56 kW of the NVL72's 135. Even packed to equal power (9 chassis, 2.25 racks) the chassis spends 2.3–3.6× the
energy per token (per-kW ratio 0.29–0.59 at mid chassis power).

**Why (fact, not decomposed here).** The GDDR7 chassis has about B300's memory bandwidth (61.4 vs 64 TB/s) at 41% of
its price ($176k vs $425k) and 75% of its power (10.6 vs 14 kW), but at 35 tok/s per user it serves 133 tokens/s per
TB/s of bandwidth (155 after the simulator correction) against B300's 708 on R1: 4.6–5.3× fewer [model]. This
conversion gap, not memory cost, is what loses to both GPU systems. Which terms of the step model set it (per-layer
overhead, collective latency, memory efficiency 0.62 vs 0.76, MTP acceptance, attention compute) has not been
decomposed; that is the next question.

**The hand-designed headline chassis.** At R1 the B300 ÷ NVL72 conversion is 0.998 per purchase $ and 1.002 per
four-year $, so its B300 ratios carry over unchanged: 0.86–1.11× NVL72 per purchase $ on real traffic, 0.77× per
four-year $ (steady), and it still fails the 14 kW provisioning rule.

**Deviations.** (1) Post hoc, GPU-favourable: an NVL72 GPU floored at the evaluator's B300 per-GPU rate (same GPU, can
run as 8-GPU groups); it lowers chassis ÷ NVL72 by about 2% and cannot change the verdict. (2) The B300 rack is four
8U servers at about 60 kW (Supermicro SuperCluster datasheet), added for the density panel. (3) The Qwen3.5 held-out
case uses the evaluator's GB300-derived factor on B300; GB300's own model gave less, so the floor covers it.
CPU < 0.01 h, no GPU.

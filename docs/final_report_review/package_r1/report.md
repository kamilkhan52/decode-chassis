# Can a decode-only chassis beat the GPU server? Final report

Draft 1, 2026-12-12 23:54 PT (Claude Opus 5.5, research session; Plan Phase 8). Not yet reviewed. Every number carries a
provenance tag and the file it comes from. The tags are `[vendor spec]`, `[paper]`, `[measured]` (public benchmark runs or our own GPU runs),
`[sim]` (NVIDIA AI Simulate, "AISim", driven by our timing tables), `[model]` (our analytical model, `model/`, `search/evaluator.py`
v5.7) and `[estimate]` (reasoning given). `[model × sim]` marks a steady-model ratio multiplied by a replay adjustment. Paths
are relative to the repository `~/decode-chassis`. Where an earlier note gives a different number, the number here, taken from
the latest section of `experiments/PHASE7_synthesis.md` or the experiment named, is the one that stands.

## 1. The question and the answer

Kamil asked on 2026-12-04 whether a chassis-level, decode-only inference system built from contemporary parts could
match the decode performance of the GPU server that occupies the same space, at lower cost. The idea was to spend the chassis
on memory: many inexpensive compute chips, each attached to commodity memory (DDR5 RDIMMs, memory over CXL, LPDDR, GDDR7), with
compute sized only to the knee of the decode roofline, and higher-latency media such as SLC NAND where capacity matters more
than bandwidth. The main baseline is an HGX B300 eight-GPU server in the same 14 kW; the older HGX H200 served as calibration
data, and a GB300 NVL72 rack is the rack-level baseline.

The answer depends on the attention design of the model being served. The measure is decode tokens per four-year dollar
(purchase price plus four years of electricity and facility cost at provisioned power), for the chassis divided by the same
figure for the HGX B300, at 35 tokens/s per user, with speculative decoding on both sides and the chassis's compute chips and
memory sold at a seller's margin of 0.5 (price twice build cost).

| Model class (model served) | Best chassis ÷ HGX B300 on replayed public traffic | Verdict |
|---|---|---|
| Latent attention, mixture of experts (DeepSeek-R1) | 0.66 (HBM3E per chip); 0.59 (HBM4), 0.55 (GDDR7 behind chiplets), 0.47 (GDDR7 on the chip, the original idea) | **Refuted**, at server and rack level, at every memory price and margin tested |
| Grouped-query attention, mixture of experts (Qwen3-235B) | HBM4 per chip 0.83–0.97 chat, 0.92–1.08 coding, 0.99–1.16 long conversation; HBM3E per chip 0.77–0.89, 0.95–1.11, 0.94–1.10 | **About even**: the ranges straddle 1.0 |
| Dense grouped-query (Llama-3.1-70B) | 1.0–1.65 against a B300 calibrated on public Llama runs; 0.55–1.01 if the B300 has DeepSeek-R1's measured advantage over our model | **Open**: one unmeasured GPU property decides it |

Sources: R1 [sim, AISim replay of the EXP44 seeds, `results/EXP44/hook/hook.jsonl`, column `corrected_r1`]; Qwen3 [model × sim,
`results/EXP53/qwen3_spec.json` × `results/EXP57/applied.json`; long conversation `results/EXP66/applied.json`]; Llama
[model × sim, `results/EXP52/central.json`, `results/EXP63/llama50_spec.json`]. The Qwen3 ranges run over the GPU's measured
advantage over our model of it (Section 3.3); neither end is preferred (Decisions, 2026-12-12 03:58, EXP60).

Four conclusions follow, and the rest of this report gives the evidence for each.

1. **The original idea does not work.** Many small chips on commodity memory reach at most about half of the B300 per four-year
   dollar on real DeepSeek-R1 traffic (GDDR7 on the chip 0.47) and lose on the other models too. The chassis can match the B300's
   bandwidth (61 against 64 TB/s in the EXP41 design) but turns each TB/s into about 5.3× fewer tokens. A NAND tier, serial CXL
   attach and custom DRAM dies each made it worse (Section 5).
2. **What comes closest is a GPU-like shape.** About nine large compute chips, each with 7–8 HBM stacks on an interposer and two
   logic dies, joined by a 2-D torus of direct SerDes links. Hyperscaler accelerators already ship this shape (AWS Trainium2,
   Google Ironwood, Microsoft Maia 200), so the searches rediscovered it rather than found a new kind of system (Section 6).
3. **That shape is about even with the B300 on grouped-query models and loses on latent-attention models.** It wins only under
   conditions the comparison does not grant by default: a seller's margin below about 0.3–0.55, HBM4 at its 2H26 contract price
   rather than the 2027 forecast, or lower draft acceptance than the public figures (Section 7).
4. **Against the GB300 NVL72 rack** the result is the same in kind: refuted on R1 (0.62–0.79), about even on Qwen3 per four-year
   dollar, and behind per rack unit (about 0.35× the rack's tokens in the same floor space) (Section 4.4).

## 2. What was compared

### 2.1 The GPU baselines

- **HGX B300** (8 × B300, 2,304 GB HBM3E, 64 TB/s; 14 kW used for energy and facility cost) [vendor spec, `data/specs.yaml`].
  Price $425k mid, $400k low, $500k high [estimate from public quotes, `assets/prices.csv`; `tools/run_exp02.py`]. Four-year cost at
  mid inputs $513k: $425k plus 14 kW × $6,297 per kW over four years (electricity $3,364 plus facility $2,933 [estimate],
  `search/evaluator.py` line 63).
- Its decode throughput is the **better of its measured frontier and our model** (EXP03 rule). On DeepSeek-R1 FP4, 8k in / 1k
  out, 35 tokens/s per user with multi-token prediction: 45,281 tokens/s per server, the public InferenceX frontier
  [measured, EXP06 correction]. For models with no measured B300 run (Qwen3-235B, Llama-3.1-70B) it is our step model times a
  measured ÷ model factor taken from the nearest model that has runs (Section 3.3).
- **GB300 NVL72** rack: 5,932 tokens/s per decode GPU at 35 tokens/s per user on R1 [measured, InferenceX], rack price $3.70M /
  $4.00M / $4.97M, 135 kW [estimate, `results/EXP41/analysis.json`]. Per four-year dollar the B300 and the NVL72 are within
  0.94–1.20× of each other on R1 (B300 ÷ NVL72), so the server-level ratios carry over to rack level almost unchanged.
- **HGX H200** entered as calibration data only (EXP01, held-out check in EXP52). A ratio against it was not carried: the B300
  is the stronger and cheaper baseline per token, so the H200 comparison could only flatter the chassis.
- **HGX Rubin NVL8** (modelled from public specifications, analyst-based price $584k–969k) was added as a sensitivity (EXP48).

The B300 baseline is meant to be the strongest public version: FP4 where the model allows it, its best measured software
(TensorRT-LLM or SGLang, January 2026 builds), its best tensor- and expert-parallel layout per case, speculative decoding, and
the measured frontier wherever one exists.

### 2.2 The chassis

A chassis is one 10U enclosure under the same 14 kW provisioning limit, checked at unfavourable energy inputs. Its design
language (`search/evaluator.py`) covers the number and size of compute chips, compute per byte (FLOP per byte of memory
bandwidth), memory type and attach (DDR5 RDIMM, MRDIMM, LPDDR5X, GDDR7 on the chip or behind memory-interface chiplets, custom
DRAM dies on an organic package, HBM3E and HBM4 on an interposer, memory over CXL, a NAND tier), split logic dies, fabric
(switched, torus, mesh, full mesh) and link rates. Every device parameter sits inside a technology envelope with sourced low,
mid and high bounds (`data/tech_envelope.yaml`, `data/chassis_inputs_v3.yaml`), and the design must pass hard rules: die size
and reticle, package reach and perimeter (HBM stacks and SerDes lanes share the logic perimeter), substrate and interposer
area, board slots, power per device and per chassis.

The three designs that matter at the end, as scored by evaluator v5.7 at mid inputs [model, `search/seeds/v57/`]:

| Design | Chips × memory per chip | Capacity | Bandwidth | Compute per byte | Purchase price | Provisioned power | Four-year cost |
|---|---|---|---|---|---|---|---|
| HBM3E per chip | 9 × 8 stacks × 24 GB, two logic dies, 64-lane 2-D torus | 1.73 TB | 74 TB/s | 300 FLOP/byte | $148k | 12.2 kW | $225k |
| HBM4 per chip | 9 × 7 stacks × 24 GB, two logic dies, 64-lane torus | 1.51 TB | 129 TB/s | 150 FLOP/byte | $205k | 13.6 kW | $291k |
| GDDR7 behind memory-interface chiplets | 9 × 64 devices × 3 GB, two logic dies, torus | 1.73 TB | 65 TB/s | 300 FLOP/byte | $157k | 13.5 kW | $242k |

The GDDR7 chiplet design is feasible at mid inputs only; its robust variant (fewer devices) scores lower (EXP43).

### 2.3 The workloads

DeepSeek-R1 (671B mixture of experts, latent attention, FP4), Qwen3-235B (mixture of experts, grouped-query attention, FP8) and
Llama-3.1-70B (dense, FP8) carry the answer; Kimi K2, Qwen3.5-397B, gpt-oss-120b and DeepSeek-V3.2 (sparse attention, 64k–128k)
are held out of the search (`data/workloads.yaml`). Steady scoring uses 8k in / 1k out. Real traffic is replayed from public
traces: Mooncake conversation and tool-use windows, Alibaba Bailian chat (Trace A, mean 2.2k in) and coding (Coder, 5.8k in),
and the full Mooncake conversation trace (12,020 requests, mean 12.4k in, 6.9 % at or above 32k) (EXP13, EXP15, EXP45, EXP66).

## 3. Method, and how far to trust it

### 3.1 Three layers

1. **A step-time model** for one decode step on any machine (`model/decode_step.py`, `model/gpu_step.py`): bytes read (active
   weights, KV cache), FLOPs, expected experts touched at batch B, tensor / expert / data-parallel layouts, collectives, and a
   fixed per-layer time. Calibrated on 1,220 public InferenceX GPU runs (EXP01): held-out median error 7 % on GB300, 18 % on
   gpt-oss, 10–22 % on Qwen3.5 [model against measured]. About 9 ms of a 20 ms DeepSeek step is fixed per-layer and collective
   time, fitted to measured GPUs and applied to both sides ("GPU-equal overheads").
2. **An evaluator** that builds a chassis from the design language, checks the hard rules, times every workload with the step
   model and scores tokens per four-year dollar against the B300 (`search/evaluator.py`, versions v1 to v5.7; each version
   change is a tested rule with a regression check). Held-out scoring re-runs each design on models, speeds and prices the
   search never saw.
3. **Serving replays** in AISim with the chassis supplied as a timing table (`docs/aisim_chassis_provider.md`; reproduces the
   step model within 0.5 %, EXP13 part A). Each replay finds the highest request rate at which the machine still meets the
   per-user speed (p90 time per output token) and a first-token limit (steady-window p99 ≤ 2 s, EXP49 and EXP51; p90 on the
   long-context trace, EXP66 amendment A). The ratio of goodput to steady throughput is the machine's traffic factor; the
   published number is the steady ratio at the trace's own lengths times chassis factor ÷ B300 factor.

### 3.2 Checks against measurements and other tools

- AISim reproduces 13 measured B300 SGLang runs with 5.6 % median error (ours 12 %); both run 27–30 % slow against TensorRT-LLM
  at large batch (EXP12) [sim, measured].
- Our frozen model failed a whole-model check on one H100 NVL with vLLM (Qwen3-8B and Qwen3-30B-A3B, 53 % and 46 % median
  error against a 15 % limit; effective bandwidth 23–32 % of specification at batch 1–16) [measured, `results/EXP16/analysis.json`].
  Small-batch software efficiency on a stack we ran ourselves is not what the model captures, which is one reason the B300 side
  uses measured frontiers.
- A plain Triton MLA decode kernel reached 0.25× the best public kernel on H100 and 0.51× on L40S (EXP07) [measured]: on
  DeepSeek-R1 a new chip with launch-day attention would reach 0.45–0.78× of its modelled rate.
- Sub-models were checked against public tools and rejected where they failed: CACTI 7 DRAM die area (46–64 % high, not
  admitted, EXP25), LLMCompass compute-die area (B300 −33 %, not admitted, EXP26), Ramulator DDR5 bandwidth (1.5–1.6 % read-only,
  15.3 % mixed on EPYC, EXP24), Chiplet Actuary (within 8 % of AMD's EPYC ratio, admitted for relative cost, EXP27), and an
  open-source channel tool (PyChOpMarg) corrected to within 0.3 dB of published 802.3ck COM before the fabric routes were checked
  (EXP40).

### 3.3 The largest single uncertainty: the GPU's measured advantage over our model

On DeepSeek-R1 the measured B300 is 1.55× faster than our model of it at the operating point (EXP06, EXP42). The residual belongs
to TensorRT-LLM attention at large batch on every Blackwell GPU (SGLang runs fit the model; EXP06 and EXP12), so it is real software
the chassis would not have on day one. The chassis is credited with none of it. For Qwen3-235B and Llama-70B, which have no B300
runs, the reference borrows a factor:

- **Qwen3-235B:** R1's 1.546 against the Qwen family's own same-layout factor 1.33 (Qwen3.5 on GB300, one speculative run, EXP57).
  A later check found that Qwen3.5's recurrent layers, which Qwen3 lacks, depress that run's speculation gain (EXP59), and an R1
  factor over-credits Llama by 1.35–1.49× (EXP52). A fresh reviewer ruled that neither end is preferred (EXP60). Every Qwen3 number
  is therefore a range: the low end with R1's factor, the high end ×1.166.
- **Llama-3.1-70B:** refitting the step model on 132 public B200 Llama-70B FP8 runs (EXP52) shows no R1-like advantage; the
  calibrated model is within 0.935 (median) of measured step time at 35–50 tokens/s per user (EXP65) and a SPEED-Bench pair at
  batch 16 agrees (EXP64). The R1-factor B300 would sit 13–38 % above the Llama model's zero-overhead ceiling. The central Llama
  reference is therefore the calibrated model alone, with R1's factor kept as a labelled GPU-favourable bound.

### 3.4 Speculative decoding on both sides

DeepSeek-R1 always ran with multi-token prediction on both sides, with acceptance 0.71 fitted to measured B300 runs (EXP03).
Qwen3 and Llama ran without drafts until EXP53, which added an EAGLE-style draft head on both sides (acceptance α 0.6 for the
Qwen family from a run-by-run check against InferenceX runs, 0.708 for Llama [estimate]). Speculation nearly doubles the B300's
tokens on Qwen3 (×1.9–2.8 by context) while the HBM4 design, short of compute and of KV capacity per unit of bandwidth, gains
0.56–0.74× of that (`results/PHASE7/spec_context.json`). It moved Qwen3 HBM4 on coding traffic from 1.52 to 0.92–1.08 and is now the
basis for every model. Public EAGLE-3 heads for Qwen3-235B report acceptance 0.62–0.72 on chat-like benchmarks and 0.74–0.84 on
code (model cards; `results/EXP57/public_acceptance.json`), not applied. Our draft path over-credits EAGLE-3 by 1.17–1.26× on one
measured B200 Llama pair (EXP64), on both sides.

### 3.5 Searches

Every design-space search used OpenEvolve (pinned, unedited), with proposals from Claude Opus 5.5 through `claude -p` with tools
disabled, islands seeded from different known designs, MAP-Elites niches and a preregistered budget (EXP05, EXP10, EXP14, EXP19,
EXP35, EXP44). Grids complemented them (EXP43: 54,336 designs; Pareto re-score on v5.7: 32,585 feasible designs). Three times the
leading designs exploited a missing physical limit (per-die column bandwidth, EXP10; package reach and die size, EXP29; the joint
HBM and SerDes perimeter, EXP43 review); each became an evaluator rule, and the earlier leaders were withdrawn.

### 3.6 Review record

Each headline went through a fresh-agent adversarial review before it reached the deck, by Claude Opus 5.5 or Fable 5.2, from code and
results only; 22 review files sit under `results/*/` (for example `results/EXP03/review_independent.md`,
`results/EXP43/adversarial_review_2026-12-11.md`, `results/EXP45/review_hbm4_fable_2026-12-12.md`, `results/EXP66/review_2026-12-12.md`).
Reviews changed the answer several times: EXP03's review found the shared model 1.65× pessimistic on the B300 (leading to EXP06);
EXP43's review replaced a four-model traffic blend with R1-only values and charged energy at provisioned power; EXP45's review
length-matched the Qwen3 ratios; EXP50's review withdrew a speed result built on a weaker-than-available B300; EXP52's review moved the
Llama reference; EXP66's review narrowed the long-context claim. Experiments were preregistered before running, except a few
labelled exploratory ones (EXP59–EXP65 and the Phase 7 sensitivity grids), whose notes say so.

### 3.7 What the method cannot do

- No measured B300 run exists for Qwen3-235B or Llama-70B in FP4; their references borrow factors (Section 3.3).
- Nothing about the chassis is measured. Its compute efficiency, collectives and kernels are modelled at GPU-equal overheads, which
  is optimistic for a new chip (EXP07: launch-day attention 0.45–0.78× on R1).
- AISim replays only single-stage layouts; pipelined chassis layouts were timed in the steady model only (EXP36, EXP62).
- Replays cover three Qwen3 traces, two Llama windows and the R1 windows; other contexts rest on the steady model.
- The traffic factors were measured without drafts and are assumed independent of speculation (EXP66 review).

## 4. Evidence by model

### 4.1 DeepSeek-R1 (latent attention): refuted

On real R1 traffic, at seller's margin 0.5: HBM3E per chip 0.661, HBM4 per chip 0.586, GDDR7 behind memory-interface chiplets 0.550,
GDDR7 on the chip 0.469 × B300 per four-year dollar [sim, `results/EXP44/hook/hook.jsonl`, `corrected_r1`]; length-matched to the
traces' own lengths 0.65 / 0.59 / 0.54 (`results/EXP45/length_rescore.json`). Steady at 128k context the best is 0.86 (HBM3E). No
memory price reaches 1.0: HBM4 would need memory at 7 % of its evaluator price, and no seller's margin at or above zero suffices for the
others (`results/PHASE7/spec_price.json`). The hand-designed R1 chassis of EXP06 (24 chips × 16 GDDR7) reached 1.01× per purchase
dollar in the steady model, but 0.88× with the switch tray it needs, 0.71× per four-year dollar, and 17.1 kW at unfavourable inputs
against the 14 kW limit; on traffic its best replayable layout gives 0.86–1.1× per purchase dollar, not settled (EXP36,
`results/PHASE7/hand_design_v57.json`).

Why it loses (EXP42, Shapley decomposition of the 5.30× gap in tokens per TB/s against the B300, closure within 2.4 %) [model,
`results/EXP42/analysis.json`]: the B300's measured advantage over our model 1.55×; 32 small chips instead of 8 large 1.53× (the
largest hardware term on every workload, 1.53–1.83×: a model too big for one small chip spreads each attention group and each
expert collective over chips); compute per byte 1.50× (latent attention needs more FLOPs per byte than a bandwidth-sized chip has);
the busiest attention group on real traffic 1.22×; fabric 1.12×; memory efficiency 1.09×. The memory-per-chip designs remove most
of the small-chip term but not the compute-per-byte term: on the Pareto front no design is at least 0.75 on R1 and 1.0 on Qwen3 at the same
time (`results/PHASE7/pareto_v57.json`).

### 4.2 Qwen3-235B (grouped-query mixture of experts): about even

Chassis ÷ B300 per four-year dollar, speculation on both sides, α 0.6, range over the B300 factor (R1's .. Qwen's) [model × sim]:

| Trace | HBM4 per chip | HBM3E per chip | GDDR7 via chiplets | Source |
|---|---|---|---|---|
| Bailian chat (2.2k in) | 0.83–0.97 | 0.77–0.89 | 0.60–0.70 | `results/EXP53/qwen3_spec.json` × `results/EXP57/applied.json` |
| Bailian coding (5.8k in) | 0.92–1.08 | 0.95–1.11 | 0.74–0.86 | same |
| Mooncake conversation (12.4k in) | 0.99–1.16 | 0.94–1.10 | 0.78–0.90 | `results/EXP66/applied.json` |

Without drafts the HBM4 design led clearly (1.52 coding, 1.11 chat, EXP47); speculation removed most of that lead, because the B300
has the compute and capacity to turn accepted drafts into tokens and the HBM4 design does not. HBM4 and HBM3E stay within 3–8 % of
each other on every trace and change order with acceptance (near α 0.67 on the conversation trace) and with the trace (HBM4 ahead on
chat and conversation, HBM3E on coding): neither is the clear choice. GDDR7 behind chiplets is refuted on every trace. Re-optimising
the designs for speculation did not help: none of 10,516 known designs reaches 1.0 on both Bailian windows (best 0.91 / 0.94, EXP54
part A); two re-sized HBM4 designs match the B300 at the Qwen end of the range only (1.02–1.08; 0.88–0.93 at the R1 end; EXP54 part B).

### 4.3 Llama-3.1-70B (dense): open

At 35 tokens/s per user with drafts on both sides, against the Llama-calibrated B300: HBM3E per chip about 1.65 on chat and coding,
HBM4 1.24 chat / 1.00 coding, GDDR7 via chiplets 1.28 / 1.31 [estimate on model × sim, `results/EXP52/central.json`, EXP53].
Against a B300 with R1's advantage (the bound): HBM3E 1.01 / 0.93, HBM4 0.75 / 0.60, chiplets 0.73 / 0.75 (deck slide `qwen_hbm`,
`results/EXP63/llama50_spec.json`). At 50 tokens/s per user: HBM4 1.27 / 1.09 against 0.72 / 0.62, HBM3E 1.64 / 1.63 against
0.81 / 0.75 (EXP63). The public Llama data favour the calibrated reference (EXP64, EXP65), but they are B200, FP8 and aggregated
serving, not a B300 in FP4 at the operating point; the verdict stays open until such a run exists.

### 4.4 Rack level (GB300 NVL72)

R1: the four designs reach 0.62–0.79 (HBM3E), 0.55–0.70, 0.52–0.66 and 0.44–0.56 of an NVL72 rack per four-year dollar over the
rack's low to high price (`results/PHASE7/rack_carryover.json`) [model, measured]. Qwen3 with speculation, carried over through
NVIDIA's B300 ÷ GB300 Qwen3 ratio: HBM4 per chip 1.00 chat (0.94–1.20) and 1.12 coding (1.05–1.34) at the Qwen-factor end, 0.86 and
0.96 at the R1-factor end (`results/PHASE7/rack_qwen3_spec.json`) [model × sim, carry-over, assumes the NVL72 gains from drafts as the
B300 does]. Per unit of floor space the chassis loses: four 10U HBM4 chassis in a 48U rack give about 0.35× an NVL72 rack's Qwen3
tokens [estimate, EXP41].

### 4.5 Other workloads

Steady scores only. DeepSeek-V3.2 at 128k (sparse attention, the case where capacity beyond bandwidth × step time pays): HBM3E 0.96,
HBM4 0.73 [model, v5.7 seeds]; the GDDR7 hand design reached 1.03 per four-year dollar (EXP08). Kimi K2 (latent attention) loses like
R1. gpt-oss-120b and Qwen3.5-397B are held out; the HBM designs score above 1 on them in the model, but their B300 references carry
the same borrowed-factor problem (EXP56, EXP61) and were never replayed.

## 5. What happened to the original hypothesis

The hypothesis had four parts; each was tested.

1. **"Aggregate commodity memory bandwidth over many inexpensive chips."** Bandwidth was never the binding problem: the GDDR7
   chassis of EXP41 had 61 TB/s against the B300's 64. Converting it into tokens was. Small chips split every attention group and
   expert collective across chips (1.53–1.83×, EXP42); 32 chips need a switched fabric whose parts cost $53k (a torus is cheap but
   loses 0.58 → 0.45 with that many chips, EXP37); compute sized to the roofline knee is too little for latent attention and for
   drafts. Among commodity memories GDDR7 always won (cheapest per GB/s at chip level, $0.61–1.11 per GB/s against DDR5 RDIMM $16,
   `tools/cost_per_bw_chip_level.py`); DDR5 RDIMM, MRDIMM and LPDDR5X never came close.
2. **"Latency does not matter at decode timescales."** Largely true for DRAM: a decode step of 20–30 ms hides access latency. It
   fails for NAND for a different reason: endurance and random read rate. At 35 steps/s a five-year SLC tier may read at most 2–36 %
   of itself per step (`docs/nand_lifetime.md`), so weights and live KV cannot live there, and a NAND tier for DeepSeek-V3.2's
   sparsely read latent KV gives 0.42–0.63× of the DRAM-only chassis at 128k because the per-command read overhead, not tR, limits a
   channel (EXP09) [model].
3. **"Memory over CXL for capacity."** Serial attach buys die edge but at equal capacity Gen6 CXL gives 2.61 against 3.05 TB/s per
   chassis and keeps 0.77–0.78× tokens per four-year dollar (EXP23) [model].
4. **"Split decode across GPUs and chassis."** An attention-only chassis beside a B300 was refuted once the network ran at the
   B300's own collective efficiency (EXP21); expert offload failed its preregistered rule (serial timing 0.84–0.98×, EXP22) [model].

Custom DRAM dies on an organic package (the searches' leader through EXP30, 0.61–0.65 steady) fell behind GDDR7 on real traffic
(0.475 against 0.582, EXP33) and failed reach or the 14 kW limit when widened (EXP38).

## 6. What the searches found

From the hand design to the final shapes, the best design moved through four shapes (`docs/S4_explain_winners.md`): 24 GDDR7 chips
(hand design), 16 chips on custom DRAM dies (EXP10–EXP30), 32 commodity GDDR7 chips (EXP35), and finally nine chips with HBM or
fan-out GDDR7 per chip (EXP43–EXP44). The searches added little once a shape was seeded (EXP35 best +0.29 %, EXP44 at most +2.7 % over
its seeds); the jumps came from changing the design language, each time prompted by an explanation of why the previous shape lost.
The final shape fits decode for a simple reason: when each compute chip holds enough bandwidth (7–14 TB/s) and capacity
(144–192 GB) to be its own attention group, attention needs no tensor parallelism, only the experts are spread, and nine chips can
use a cheap torus. Score rises with memory per compute chip (EXP43). Compute per byte then trades model classes against each other
(300 FLOP/byte: R1 0.72, Qwen3 0.93; 150: 0.57, 1.41; steady, before speculation), and speculation favours the higher setting.

The one element not in shipping products, GDDR7 behind memory-interface chiplets, needs a chiplet edge of 1.6 mm per device (1.9×
Navi 31's escape density) and GDDR7 board reach above 32 devices per chip, both estimates, and loses on real traffic anyway (0.55 on R1,
0.60–0.90 on Qwen3). The searches therefore did not find a new kind of memory or architecture that beats the B300 for decode.

## 7. Sensitivities

All on the speculation basis unless stated, from `results/PHASE7/spec_price.json` and `spec_context.json` [model × sim].

- **Memory price and seller's margin.** The evaluator prices HBM4 at $32/GB, the press-reported 2027 level; at its 2H26 level ($16/GB)
  every Qwen3 HBM4 case clears the B300 (1.07–1.24 chat, 1.19–1.39 coding). At the evaluator price HBM4 on Qwen3 breaks even with
  memory 8–39 % cheaper (chat) or within ±17 % (coding), or at a seller's margin of 0.27–0.56. HBM3E is priced at today's contract level
  ($15/GB) and breaks even on Qwen3 coding between 15 % cheaper and 35 % dearer memory. NVIDIA's own implied margin is near 0.85, so
  the comparison already grants the chassis a large price advantage. No price rescues R1.
- **Context.** In the steady model the chassis gains with context (from 32k every design is at or above the B300 on Qwen3 at α 0.6),
  but on the replayed long-conversation trace the gain is small (HBM4 0.99–1.16) because most requests in a long-context trace are
  still short (median 7.4k).
- **Per-user speed.** Without drafts, HBM4 on Qwen3 was flat from 35 to 75 tokens/s per user against the strongest simulated B300 at
  each speed (coding 1.52 / 1.40 / 1.49, EXP50 amendment C); with the shared fixed per-layer time ±20 %, coding at 50 spans
  1.00–1.49, so only 35 is robust. On Llama the speed matters less than the B300 factor (EXP63).
- **Draft acceptance.** α 0.5 → 0.7 moves HBM4 on Qwen3 by about ±0.1–0.17 and decides the HBM4 / HBM3E order.
- **Prefill on GPUs.** Adding the prefill GPUs both sides need pulls every ratio toward 1 (without drafts: HBM4 Qwen3 coding 1.52 →
  1.16–1.27, R1 0.92–0.97), because the decode machine becomes a smaller share of the bill (`results/PHASE7/whole_request.json`) [model,
  estimate].
- **Newer GPUs.** Against a modelled HGX Rubin NVL8, the HBM4 chassis on Qwen3 coding is 0.97 (0.64–1.31) without drafts, 0.69 on
  chat, 0.36 on R1 (EXP48) [model, estimate]. A chassis built from contemporary parts competes with the B300 generation at best.

## 8. Risks, ranked by how far each can move the answer

1. The B300's measured advantage over our model on Qwen3 and Llama (×1.166 on Qwen3; decides Llama outright). Only a measured B300
   run of Qwen3-235B, or of Llama-70B in FP4, can close it.
2. Draft acceptance and draft cost: the B300 gains 1.9–2.8× from drafts, HBM4 0.56–0.74× of that; our draft path over-credits EAGLE-3
   by 1.17–1.26× on one measured pair, applied to both sides but not proven to cancel.
3. Memory price year and seller's margin (Section 7).
4. Real-traffic factors: measured without drafts, on layouts chosen at 8k, resolved to about ±2–3 %; replay-rule changes have moved
   Qwen3 numbers by 5–10 % (EXP47, EXP49, EXP51, EXP66).
5. Shared fixed per-layer time (53 µs per layer, fitted to GPUs) dominates both steps; ±20 % leaves 35 tokens/s robust only.
6. Model class: everything "about even" holds only for grouped-query and dense models.
7. Density, thermals and newer GPUs: per rack unit the chassis loses; HBM thermals at 7–8 stacks per chip are covered only by the
   perimeter rule; Rubin ties at best.
8. Commodity-memory estimates (chiplet edge, board reach) are no longer decisive.
9. Fabric and links pass link-level checks on the longest routes (COM ≥ 3 dB, EXP40); not binding.

The one risk that cuts the other way is software: the chassis is modelled at GPU-equal overheads with mature kernels, which a new
chip would not have at launch (EXP07); every ratio above is the chassis's best case on that axis.

## 9. If one were built anyway

1. **Grouped-query MoE models at chat lengths and long conversations:** HBM4 per chip (9 × 7 stacks, 150 FLOP/byte, $205k),
   or its re-sized 9 × 6 variant (EXP54 part B / EXP62: Qwen3 1.02–1.08 at the Qwen end, Llama 0.92–1.13, R1 0.57), the
   general-purpose HBM4 option. It needs HBM4 at its 2H26 price or merchant margins below 0.5 to clear the B300.
2. **Coding traffic and today's memory prices:** HBM3E per chip (9 × 8 stacks, 300 FLOP/byte, $148k), the cheaper box.
3. **Latent-attention models (DeepSeek-R1, Kimi K2):** none.
4. **Not recommended:** GDDR7 on the chip, a NAND KV tier, serial CXL attach, custom flat DRAM, GDDR7 behind chiplets.

Both recommended designs are variants of shipping accelerators. Building one would test a margin and pricing argument, not a new
architecture.

## 10. What would settle the open points

- A measured HGX B300 run of Qwen3-235B and of Llama-3.1-70B in FP4 at 35–50 tokens/s per user, with and without speculative
  decoding. This one measurement narrows the Qwen3 range by up to 17 % and decides Llama.
- Draft acceptance for Qwen3-235B measured on the replayed traces rather than on benchmarks.
- A replay engine that supports pipelined layouts, to settle the hand design (EXP36) and the 6 × 6 HBM4 design (EXP62).

## Files

Synthesis: `experiments/PHASE7_synthesis.md` (latest sections from "After EXP53"), `docs/S4_explain_winners.md`. Experiments:
`experiments/EXP01`–`EXP66` notes and `results/EXP*/`. Evaluator: `search/evaluator.py` (v5.7), seeds `search/seeds/v57/`.
Decisions, plan, log and registry: vault folder `20_Research/Decode_Chassis/`. Deck: https://claude.ai/artifact/GW1Hjvk5RQJesNuvdqcetg.

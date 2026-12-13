# Phase 7 synthesis: the answer as it stands (draft 1, 2026-12-11 04:30 PT)

Not an experiment: this note gathers results that already exist (EXP36–EXP44) into the project's answer, the recommended
configurations, the rack-level comparison for the new designs and a ranked risk list. Every number keeps its source tag.
Still to add (next session): the Pareto frontier on evaluator v5.7 and sensitivity to DRAM price, model, context and
the per-user speed target.

## The question and the short answer

Kamil's question: can a chassis-level, decode-only system built from contemporary parts match the decode performance of the
GPU server in the same space (HGX B300), at lower cost?

**No design reaches the B300 on real DeepSeek-R1 traffic.** *(Update 04:38: EXP45 replayed the same designs on Qwen3-235B traffic: HBM3E per
chip 1.03–1.14× B300 on the traces that reach steady state, chiplets 0.82–0.87×; unreviewed. If it survives review the
answer becomes model-dependent; see `experiments/EXP45_qwen3_hbm_replay.md`.)* Measured as tokens per four-year dollar (purchase price plus
four years of energy at provisioned power), divided by the same figure for an HGX B300 server:

| Design (evaluator v5.7) | Steady state, four models | DeepSeek-R1 alone, steady | **DeepSeek-R1 on real traffic** |
|---|---|---|---|
| HBM3E per chip: 9 chips × 8 stacks × 24 GB, two logic dies, 64-lane torus | 0.909 | 0.72 | **0.661** |
| HBM4 per chip: 9 chips × 7 stacks × 24 GB, two logic dies | 0.984 (search 0.992) | — | 0.586 |
| GDDR7 behind memory-interface chiplets: 9 chips × 64 devices | 0.724 (search 0.744) | — | 0.550 |
| GDDR7 on the chip (the original idea): 32 chips × 16 devices (replayed seed f4d2bf39; the 33-chip search best could not be replayed) | 0.420 | — | 0.469 |

Sources: steady scores [model, `search/evaluator.py` v5.7, `results/EXP44/analysis.json`]; real traffic [sim, AISim replay
hook in v5.7 mode on the EXP44 seeds, `results/EXP44/hook/hook.jsonl`, column `corrected_r1`]. The four-model blend on
traffic (HBM4 0.901, HBM3E 0.756) ranks the HBM pair the other way because it extrapolates Qwen3 and Llama, which were never
replayed; for claims about DeepSeek-R1, the R1 column is the one to quote.

What the results support:
1. **The original idea is refuted.** Many inexpensive chips, each with commodity memory (DDR5 RDIMM, LPDDR, GDDR7), reach at
   most about half the B300 per four-year dollar on real traffic (GDDR7 0.47; DDR5 and NAND tiers far lower, EXP09–EXP28).
   The bandwidth is reachable (61 vs 64 TB/s, EXP42) but the chassis converts it into about 5× fewer tokens: 32 small
   chips instead of 8 large ones costs 1.5–1.8× by itself (collectives and fixed per-layer time), latent attention needs
   1.5× more compute per byte than a bandwidth-sized chip has [model, `results/EXP42/analysis.json`].
2. **What comes closest is a GPU-like shape:** about nine large chips with HBM on an interposer and a cheap torus. That shape
   already ships (AWS Trainium2, Google Ironwood, Microsoft Maia 200; EXP43 novelty check), so it is not a new kind of
   system; it reaches 0.66× on R1 traffic and parity only at a seller's margin ≤ 0.5 in steady state.
3. **The one possibly new element** is GDDR7 behind memory-interface chiplets (0.55× on R1 traffic; 0.80× steady before the
   v5.7 corrections). It needs a chiplet edge 1.6 mm wide and GDDR7 board reach above 32 devices per chip, both estimates.
4. **The searches are exhausted at this level:** five OpenEvolve runs (EXP10–EXP44), the last gaining ≤ +2.7% over its seeds.

## Rack level with the new designs (against GB300 NVL72)

EXP41 measured how B300 and an NVL72 rack compare per four-year dollar on DeepSeek-R1 at 35 tok/s per user (InferenceX
frontier, rack prices low $3.70M / mid $4.00M / high $4.97M): B300 ÷ NVL72 = 0.940 / 1.002 / 1.203 [model, measured,
`results/EXP41/analysis.json`, key `b300_over_nvl72_per_4yr_usd`, typical power]. The B300's four-year cost is unchanged by
evaluator v5.7 (its energy basis was already the 14 kW provisioned figure), so the factor carries over:

| Design | ÷ B300 on R1 traffic | ÷ NVL72, rack price low / mid / high |
|---|---|---|
| HBM3E per chip | 0.661 | 0.62 / **0.66** / 0.79 |
| HBM4 per chip | 0.586 | 0.55 / **0.59** / 0.70 |
| GDDR7 via chiplets | 0.550 | 0.52 / **0.55** / 0.66 |
| GDDR7 on the chip | 0.469 | 0.44 / **0.47** / 0.56 |

[model, product of the two columns above; EXP41's own leaders were 0.529 (GDDR7 switched) and 0.486 (custom torus) on v5.5].
Rack-level verdict unchanged: **refuted**. Rack density is not counted here (EXP41: four 10U chassis give 0.08–0.17× an NVL72
rack's tokens), so the per-dollar figure is the chassis's best case.

## Recommended configurations (if one were built anyway)

1. **For the best ratio:** HBM3E, 9 chips × 8 stacks × 24 GB, two logic dies per chip, 64 SerDes lanes per chip in a 2-D
   torus, ~300 FLOP per byte, layout 9-way expert parallel with 3 attention groups on R1 [model, sim]. Purchase price about
   $148k [model, v5.7 refine]. It is a variant of shipping accelerators.
2. **For commodity memory:** GDDR7 behind two memory-interface chiplets per chip, 9 chips × 64 devices × 3–4 GB, torus.
3. **Not recommended:** a NAND tier for the KV cache (does not pay, EXP09), serial CXL memory attach (less bandwidth per
   chassis at equal capacity, EXP23) and custom flat DRAM dies with more bank groups or a wider datapath (fail reach or the
   14 kW limit, EXP38).

## Ranked risk list (largest effect on the answer first)

1. **GPU's measured advantage over our model of it (1.55×, EXP42).** If the chassis software matched the GPU's measured
   uplift, the GDDR7 leader would reach 0.82× (EXP42). This is the single largest unknown, and it cuts in the GPU's favour
   only because the GPU is measured and the chassis is modelled.
2. **Seller's margin on HBM designs.** Parity in steady state needs margin ≤ 0.5; at 0.65 the HBM3E design drops to 0.81×
   steady (EXP43).
3. **Real-traffic factor.** AISim replays only DeepSeek-R1 traces; other models are extrapolated (EXP43 review finding 1).
4. **Chiplet edge and GDDR7 board reach** (estimates): the chiplet design falls to 0.53× steady at Navi 31's as-built
   chiplet edge (EXP43).
5. **Fabric:** the 64-lane torus wrap link (0.66 m) sits within EXP40's COM-checked 0.62–0.88 m runs; the switch spoke failed
   COM at EXP39's screen inputs (EXP40). Not binding for the ranking.
6. **DRAM prices in 2026** move every memory design together; the ranking within the chassis is stable but the ratio to B300
   moves with HBM's price share (sensitivity still to be run).
7. **Power and thermals:** all designs sit under the 14 kW provisioned limit by construction; HBM thermals at 8 stacks per
   chip were not modelled beyond the perimeter rule.

## Sensitivity of the four designs (steady model, evaluator v5.7; 2026-12-11 04:25)

`tools/phase7_sensitivity.py` → `results/PHASE7/sensitivity.json` [model]. A grid over fixed designs, not a search;
nothing is re-optimised. Tokens per four-year $ ÷ HGX B300 (search score = geometric mean of four workloads):

| Design | Search score | Memory $/GB × 0.5 / 0.75 / 1.5 / 2 | All prices low / high | Memory without chip maker's margin |
|---|---|---|---|---|
| HBM3E per chip | 0.909 | 1.078 / 0.987 / 0.786 / 0.692 | 1.118 / 0.755 | 1.078 |
| HBM4 per chip | 0.984 | 1.265 / 1.107 / 0.805 / 0.681 | 1.435 / 0.813 | 1.265 |
| GDDR7 via chiplets (3 GB devices) | 0.716 | 0.763 / 0.739 / 0.675 / 0.638 | 0.961 / 0.494 | 0.716 |
| GDDR7 on the chip | 0.420 | 0.450 / 0.434 / 0.394 / 0.371 | 0.547 / 0.280 | 0.420 |

Per workload (steady; only DeepSeek-R1 has a real-traffic replay):

| Design | R1 35 tok/s | R1 20 / 75 tok/s | R1 128k | V3.2 64k / 128k | Qwen3-235B | Llama-3.1-70B | Kimi K2 | Qwen3.5-397B | gpt-oss-120b |
|---|---|---|---|---|---|---|---|---|---|
| HBM3E | 0.719 | 0.898 / 0.785 | 0.861 | 0.957 / 0.956 | 0.929 | 1.069 | 0.541 | 0.896 | 1.188 |
| HBM4 | 0.574 | 0.670 / 0.703 | 0.695 | 0.705 / 0.734 | 1.411 | 1.577 | 1.042 | 1.189 | 1.346 |
| chiplets | 0.530 | 0.691 / 0.608 | 0.674 | 0.798 / 0.800 | 0.699 | 0.887 | 0.290 | 0.709 | 0.981 |
| GDDR7 | 0.352 | 0.486 / 0.181 | 0.577 | 0.531 / 0.523 | 0.363 | 0.466 | 0.154 | 0.367 | 0.722 |

What it says:
1. **Memory price is the lever for the HBM designs.** HBM3E reaches 1.0 at about 0.71× today's memory $/GB, HBM4 at about
   0.97× (linear interpolation between grid points); "memory without the chip maker's margin" is the same as halving its price (margin 0.5). With every
   cost input at its low value HBM4 scores 1.43 and HBM3E 1.12; at high values 0.81 and 0.76. Commodity designs barely
   move with memory price (memory is a small share of their cost); their loss is compute and chip count (EXP42).
2. **The model decides more than the memory.** In the steady model the HBM designs beat the B300 on dense or small-expert
   models (Llama-3.1-70B 1.07–1.58, gpt-oss-120b 1.19–1.35, Qwen3-235B HBM4 1.41) and lose on DeepSeek-R1 (0.57–0.72) and
   Kimi K2 (HBM3E 0.54). These are unreplayed: on R1 the real-traffic factor was 0.92 for HBM3E (0.661 ÷ 0.719) and 1.02
   for HBM4 (0.586 ÷ 0.574), and the other models have no traces. A replay of a dense model is the most valuable next
   check, because it is where a "yes" could still come from.
3. **Per-user speed:** the GDDR7 design collapses at 75 tok/s per user (0.18) while HBM holds (0.70–0.79); at 20 tok/s
   every design gains. Long context (R1 at 128k, V3.2) helps every chassis design relative to R1 at 8k.

## EXP45 review outcome (2026-12-11 04:43, Fable 5.2, partial)

The answer as it stands: **no for DeepSeek-R1-class models (best 0.66× B300); about parity, not lower cost, for Qwen3-235B
with HBM3E per chip (1.03–1.14× B300 per four-year $ on real traffic) and only if memory is sold at a margin ≤ 0.5 (0.86–0.95 at 0.65, 0.70–0.78 at 0.75; break-even margin 0.52–0.61).** Open checks: a public measured B300 Qwen3 number, the 8k-input capacity limit under traffic, HBM4 (never qualifies). Details: `experiments/EXP45_qwen3_hbm_replay.md`, "Adversarial review".

## Hand-designed headline chassis on the search's rules (2026-12-11 23:12, deck-lane request rounds 22–23)
`tools/hand_design_v57.py` → `results/PHASE7/hand_design_v57.json`. The EXP06 chassis (24 chips × 16 GDDR7 × 3 GB, 750 FLOP/B,
16 lanes, $137,548) has the same 384 fabric lanes as the search leaders; evaluator v5.5's switch-tray rule adds **$20,670**
(v5.7 prices). Its headline then becomes **0.88× HGX B300 per purchase $** (was 1.015) and **0.71× per four-year $** (was
0.768), DeepSeek-R1 at 35 tok/s per user, GPU-equal setting [model]. On the search's own rules (v5.7, reference setting, tray
rule on) it scores 0.26 on the four-workload score (R1 0.45, Llama-3.1-70B 0.40, V3.2 at 128k 0.20, Qwen3 0.13), and it stays
infeasible: 17.1 kW provisioned at unfavourable energy inputs against the 14 kW cap (scored with that one rule lifted). The
"1.8× the tokens of the 32-chip search leader" on the deck is mostly the setting: the same design gets 1.57× more R1 tokens
per four-year $ on the GPU-equal setting (which credits the chassis with the GPU's measured overheads) than on the reference
setting the search uses. The deck's 1.01× should be read as 0.88× with the tray, and as a design that does not meet the power rule.

## Qwen3-235B on real traffic, both levels (2026-12-11 23:25, EXP45 arm C; under fresh adversarial review)
24,000-request Bailian windows, every family qualifying (EXP45 "Result, arm C"). Chassis ÷ HGX B300 per four-year $ at a
seller's margin of 0.5: **HBM4 per chip 1.74**, HBM3E 1.11, GDDR7 via chiplets 0.84 (DeepSeek-R1 traffic: 0.59, 0.66, 0.55).
At a 0.75 margin HBM4 keeps 1.10–1.14 [model × sim]. Rack level (`tools/phase7_rack_qwen.py` → `results/PHASE7/rack_qwen3.json`):
EXP41's measured B300 ÷ NVL72 on R1 rescaled by NVIDIA's own B300 ÷ GB300 per-GPU ratio on Qwen3 against R1 (×1.037 at 8k/1k,
×1.060 at 1k/8k) gives B300 ÷ NVL72 on Qwen3 0.975 / 1.039 / 1.247 (low / mid / high rack price); so per four-year $ **HBM4
1.69 / 1.81 / 2.17× NVL72**, HBM3E 1.09 / 1.16 / 1.39×, chiplets 0.82 / 0.87 / 1.05× [model × sim × vendor spec]. Density is
another matter: one HBM4 chassis gives ~24,500 tok/s on Qwen3 in the steady model against an NVL72 rack's ~280,000 [estimate:
72 GPUs × ~3,900], so four chassis in a 48U rack give ~0.35× the rack's tokens.
**Answer if the review lets it stand: model-dependent. No for DeepSeek-R1-class models (latent attention: best 0.66× B300).
Yes for Qwen3-class (grouped-query attention, ~22B active) models with HBM4 per chip: 1.74× B300 per four-year $, above 1 at
every seller's margin up to 0.75 and against an NVL72 rack per four-year $.** The held-out models agree in the steady model
(Kimi K2 1.04, Qwen3.5-397B 1.19, gpt-oss-120b 1.35) but have no replay.

## After the fresh review (2026-12-11 23:33): length-matched answer
The 23:25 section above quoted 8k-basis numbers (1.74 / 1.11 / 0.84); the review (EXP45 note, "Fresh adversarial review")
showed the steady ratio must be taken at each trace's own lengths. Length-matched, margin 0.5, chassis ÷ HGX B300 per
four-year $: **HBM4 per chip 1.62 on Bailian coding (5.8k in), 1.11 on Bailian chat (2.2k)**; HBM3E 1.14 / 0.94; chiplets
0.87 / 0.74. NVL72 carry-over scales the same way (× 0.975 / 1.039 / 1.247): HBM4 1.58–2.02 on coding, 1.08–1.38 on chat.
DeepSeek-R1 unchanged (HBM3E 0.65, HBM4 0.59). **Project answer: model- and context-dependent. No on DeepSeek-R1-class
(latent-attention) models at any length. On Qwen3-class grouped-query models, an HBM4-per-chip chassis sized for decode
(150 FLOP/byte) beats the B300 per four-year $ at long contexts and is about even on short chat, if sold at a merchant
margin (0.5; break-even ~0.75); decode share only (~1.2× for the whole request); not tested against Rubin. Nothing here
supports the original commodity-memory thesis: commodity GDDR7 stays at 0.47–0.87× on every model.**

## After EXP47 (2026-12-11 23:48): the numbers that stand
Qwen3-235B on real traffic, length-matched, B300 traffic factor by the asymmetric rule (EXP47): **HBM4 per chip 1.52× B300 per
four-year $ on coding traffic (5.8k in), 1.11× on chat (2.2k)**; HBM3E 1.07 / 0.94; chiplets 0.81 / 0.74 (margin 0.5).
NVL72 (× 0.975 / 1.039 / 1.247): HBM4 1.48–1.90 on coding. Llama-3.1-70B: HBM3E 1.18 / 1.11 (AISim B300 factor).
DeepSeek-R1: 0.54–0.65. The answer of the 23:45 section stands with 1.52 in place of 1.62.

## Pareto frontier on evaluator v5.7 (2026-12-11 23:50)
`tools/phase7_pareto.py` re-scored every design feasible in the EXP43 grids (33,063 designs, 32,585 feasible on v5.7; v5.7 is
only stricter) [model, steady, serving term on, margin 0.5; `results/PHASE7/pareto_v57.json`].
- **Best overall: the HBM4 seed itself** (9 chips × 7 HBM4 × 24 GB, 150 FLOP/byte, 64-lane torus, two dies), 0.984 on the
  four-workload score; the replayed designs are on the frontier, so no better grid design was missed.
- **Capacity costs score**: best at ≥ 1.5 TB 0.984 (HBM4), ≥ 2 TB 0.881 (12 × 8 HBM3E), ≥ 3 TB 0.717 (HBM3E 36 GB stacks),
  ≥ 4 TB 0.567 (GDDR7 via chiplets, 12 × 56 × 6 GB). Long-context or many-model serving that needs > 2 TB per box loses the
  HBM advantage.
- **Model frontier (R1 against Qwen3, steady)**: compute per byte trades one model against the other: HBM3E at 300 FLOP/byte
  R1 0.72 / Qwen3 0.93; at 250 0.64 / 0.98; HBM4 at 175 0.63 / 1.38, at 150 0.57 / 1.41, at 125 0.50 / 1.43. No design is
  ≥ 0.75 on R1 and ≥ 1.0 on Qwen3: a box sized for grouped-query models is a poor DeepSeek box and vice versa.
- Price frontier: below ~$60k only GDDR7 designs exist and they score ≤ 0.27.

## Against Rubin (2026-12-11 23:55, EXP48)
Against an HGX Rubin NVL8 (modelled; public specs; price scaled from analyst rack estimates) the HBM4 chassis is **about even
on Qwen3 coding traffic (0.97×, band 0.64–1.31)**, below on chat (0.69×) and far below on DeepSeek-R1 (0.36×). The Qwen3
result is a win against the B300 only; against the HBM4-generation GPU it is at best a tie, and only if Rubin is priced high.
**Answer (final wording for now): no on DeepSeek-R1-class models; on long-context grouped-query models an HBM4 chassis sized
for decode beats the B300 by ~1.5× per four-year $ at a merchant margin, and ties a modelled Rubin server.**

## Whole-request cost with prefill on GPUs (2026-12-11 23:57; EXP45 review finding 6)
`tools/phase7_whole_request.py` → `results/PHASE7/whole_request.json`. Both sides prefill on B300s (the chassis cannot
prefill); x = B300 prefill GPU-time ÷ decode GPU-time per output token, from the model shape and an effective prefill rate of
1.3–3.0 PFLOP/s per GPU [estimate; 1.3 fitted to NVIDIA's aggregated max-load page]; whole-request ratio = (1 + x) ÷ (1/R + x).
Qwen3 coding (x 0.6–1.5): HBM4 1.52 → **1.16–1.27**; chat (x 0.7–1.7): 1.11 → 1.04–1.06; Llama-70B (x 1.5–5.6): HBM3E
1.11–1.18 → 1.02–1.05; DeepSeek-R1 Mooncake (x 6.6–15, short outputs): 0.59–0.65 → 0.92–0.97 [model, estimate]. A decode box
changes the whole serving bill by at most ~20–25 % either way; the R1 traffic is prefill-dominated, so its decode loss costs
little in total. (The research question is decode-only; this is the buyer's view.)
Update 00:00: Llama coding after EXP47 amendment A: HBM3E 1.06 (was 1.11), chiplets 0.79; chat unchanged (1.18, 0.86).

## Llama after EXP49 (2026-12-12 00:21): capacity-bound goodput and extended tables
TTFT-limited goodput (p90 ≤ 2 s; reproduces all 47 earlier TPOT-bound cells) and replay tables whose batch rows reach the
KV capacity (AISim clamped step time at the old 1.3× edge). Llama-3.1-70B per four-year $ ÷ B300, margin 0.5:
**HBM4 per chip 0.94 chat / 1.25 coding (0.97–1.32, queue-limited)** (was "not steady"; EXP46 rule not settled), **HBM3E 1.14 / 1.06** (chat cut from 1.18
by the like-for-like B300 table, 0.881 vs AISim 0.852), chiplets 0.84 / 0.79. Whole request with GPU prefill: HBM3E 1.02–1.04 /
1.01–1.02; HBM4 0.98–0.99 / 1.05–1.09 [model × sim, `results/EXP49/applied_p90_2000.json`, `results/PHASE7/whole_request.json`].
R1 numbers unaffected (audit in the EXP49 note).

## Per-user speed and context on the length-matched basis (2026-12-12 00:22)
`tools/phase7_speed_context.py` → `results/PHASE7/speed_context.json`. Steady ratio at each Bailian window's own lengths and
u = 20 / 35 / 50 / 75 tok/s per user, times the window's traffic adjustment **measured at 35 only** (held) [model × sim;
an approximation]. Per four-year $ ÷ B300, margin 0.5:

| design, window | 20 | 35 | 50 | 75 tok/s per user |
|---|---|---|---|---|
| HBM4, Qwen3 chat / coding | 1.16 / 1.32 | 1.11 / 1.52 | 1.63 / 1.77 | 1.40 / 1.55 |
| HBM4, Llama chat / coding | 1.04 / 1.04 | 0.94 / 1.25 | 1.43 / 1.66 | 1.14 / 0.96 |
| HBM3E, Qwen3 chat / coding | 1.00 / 1.28 | 0.94 / 1.07 | 0.84 / 0.91 | 0.60 / 0.71 |
| HBM3E, Llama chat / coding | 1.29 / 1.27 | 1.14 / 1.06 | 0.78 / 0.94 | 0.77 / 0.87 |
| GDDR7 via chiplets, Qwen3 chat / coding | 0.83 / 1.03 | 0.74 / 0.81 | 0.66 / 0.70 | 0.39 / 0.50 |

Why the designs split: the B300 is a large-batch machine; from 20 to 75 tok/s per user its Qwen3 coding throughput falls
55k → 8.7k tok/s per server, while the HBM4 chassis (one nine-chip replica, 14.3 TB/s raw per chip) falls 37.8k → 7.3k, so its
ratio rises with speed up to ~50 tok/s, where its layout changes (expert parallel 9 → 1 at 75). HBM3E and the chiplet design
have less bandwidth per chip and need more batch for the same speed, so they lose ground as speed rises. The B300 side also
moves with R1's measured ÷ model factor at each speed (reference ÷ 8 × model: 1.37 at 20 → 1.63 at 75; the evaluator rule). Context (steady only,
35 tok/s, 1k out): HBM4 Qwen3 1.06 at 2k → 1.58 at 8k → 1.85 at 32–64k → 1.72 at 128k; HBM3E 1.02–1.17 flat; chiplets
0.82–0.94; on Llama HBM4 0.93 at 2k, 1.58–1.64 from 8k [model]. Reading: the HBM4 advantage is a long-context,
high-per-user-speed advantage; at short chat contexts and low speeds it is near parity. Traffic adjustments at speeds other
than 35 tok/s are not measured.

## Traffic replayed at each speed (2026-12-12 01:07, EXP50)
The table above held the 35 tok/s traffic adjustment. Measured at each speed (Qwen3, coding / chat, × B300 per four-year $):
HBM4 per chip 1.22 (not steady) / 1.13 at 20, 1.52 / 1.11 at 35, **1.73 / 1.61 at 50, 1.76 / 1.52 at 75**; HBM3E 1.32 (not
steady) / 1.06, 1.07 / 0.94, 1.13 / 1.03, 0.90 / 0.76; GDDR7 via chiplets 1.09 / 0.90, 0.81 / 0.74, 0.90 / 0.83, 0.65 / 0.50
[model × sim, `results/EXP50/`]. The B300 loses more of its goodput to real traffic at 50–75 tok/s (0.69–0.80) than at 35;
at 75 tok/s AISim's own B300 cannot run (step floor ~18 ms) and the B300 factor is our table's alone. The HBM4 answer on
Qwen3 is therefore "ahead at every speed from 20 to 75 tok/s per user, most at 50–75"; HBM3E is near parity up to 50 and
behind at 75. **Withdrawn after the fresh review (01:12):** at 50 tok/s these ratios were taken against a weaker B300 than
our own like-for-like table (its mean-length goodput 1.24–1.41× the reference), and at 75 the B300 factor came from a table in
the wrong layout. Against the stronger B300, HBM4 at 50 is 1.37 coding / 1.19 chat and HBM3E 0.90 / 0.76; 75 is not
established. Being redone with a B300 table in the reference's own layout at each speed (EXP50 amendment C).

## Speed after the review (2026-12-12 01:22, EXP50 amendment C) — the numbers that stand
Against the strongest simulated B300 at each speed (AISim's, EXP47's table, a table in the reference's own layout):
Qwen3 coding / chat, HBM4 per chip **1.52 / 1.11 at 35, 1.40 / 1.20 at 50, 1.49 / 1.35 at 75 tok/s per user**; HBM3E
1.07 / 0.94, 0.91 / 0.77, 0.76 / 0.67; GDDR7 via chiplets 0.81 / 0.74, 0.72 / 0.62, 0.55 / 0.44 [model × sim,
`results/EXP50/applied_review.json`]. Reading: HBM4 per chip leads the B300 at 35 tok/s per user robustly (1.48–1.54 coding over ±20 % of the shared fixed
per-layer time); at 50–75 tok/s the lead depends on that fixed time (HBM4 coding 1.00–1.49 at 50, chat 0.85–1.20; sensitivity
D, `results/EXP50/fixed_time.json`). Context length is what moves its lead most (1.06× at 2k → 1.6–1.9× from 8k, steady model).
HBM3E per chip is at parity only at 35 tok/s and loses above it. Open: a measured B300 Qwen3 point above 35 tok/s.

## Llama after EXP51 (2026-12-12 01:48): steady-window p99 first-token rule
The MLPerf-form limit (p99 TTFT ≤ 2 s over the steady window) replaces EXP49's whole-run p90. It changes nothing on Qwen3 or
R1-derived numbers and no TPOT-bound cell; **Llama HBM4 per chip becomes 0.93 chat / 1.06 coding** (was 0.94 / 1.25), HBM3E
1.14 / 1.06 and chiplets 0.84 / 0.79 unchanged. Whole request with GPU prefill: HBM4 Llama 0.98–0.99 / 1.01–1.02
[sim × model, `results/EXP51/`, `results/PHASE7/whole_request.json`]. On dense Llama-70B no design is clearly ahead of the B300:
HBM3E per chip leads on chat (1.14), HBM4 and HBM3E are at about parity on coding (1.06).

## Llama at 50 tok/s per user (2026-12-12 02:06, EXP50 amendment B)
Against the strongest simulated B300, EXP51 rule: **HBM4 per chip 1.44 chat / 1.42 coding** (fixed-time ±20 %: 1.40–1.55 /
1.42–1.43), HBM3E 0.78 / 0.88, chiplets 0.61 / 0.68 [model × sim, `results/EXP50/llama_u50_v2.json`]. **Withdrawn as a headline after a
fresh review (02:13):** the gain is all in the steady model, where the B300's fixed and collective overheads (fitted on
DeepSeek-R1) exceed what public InferenceX B200 Llama-70B runs imply at 1–8 GPUs; refitted, HBM4 is ~1.20 / 1.14 at 50 and
~0.93 / 0.97 at 35. Our Llama B300 reference has no measured Llama point; it is to be calibrated (EXP52) before any Llama
number is headlined. Reported meanwhile: HBM4 Llama at 50 tok/s 1.14–1.44 depending on the overhead fit.

## Llama after EXP52 (2026-12-12 02:25): B300 reference calibrated on public Llama-70B runs
The Llama B300 reference had no Llama measurement (step model with R1-fitted overheads × R1's measured ÷ model factor).
Refitting the per-layer and per-collective overheads on 132 InferenceX B200 Llama-70B FP8 points (TRT-only refit 35.6 µs /
7.0 µs against 52.9 / 14.3; held-out H200 1.04×) and keeping R1's factor on top (GPU-favourable) raises the reference by
6 % (chat) and 15 % (coding) at 35 tok/s per user, 28–31 % at 50, 17 % at 8k/1k. Llama-3.1-70B per four-year $ ÷ B300, margin
0.5, chassis unchanged (symmetric overhead refit in brackets): **HBM4 0.88 chat / 0.92 coding (0.93 / 0.98), HBM3E 1.08 / 0.92
(1.14 / 1.06), chiplets 0.79 / 0.69 (0.90 / 0.78)** at 35 tok/s; HBM4 1.12 / 1.14 (1.23 / 1.26) and HBM3E 0.60 / 0.71 at 50.
Whole request with GPU prefill: HBM3E 1.01–1.02 chat, 0.97–0.98 coding; HBM4 0.96–0.98 [model × sim, `results/EXP52/`,
`results/PHASE7/whole_request.json`]. Every Llama steady number on the 8k basis (table above) is ×0.85. **On dense Llama-70B no
chassis design is clearly ahead of the B300.** The Llama-calibrated model without R1's factor is 26 % lower than the old
reference; using it would lift every Llama ratio ×1.55, so the Llama comparison now rests on a GPU-favourable borrowed uplift.

**Update 02:30 (after the fresh review of EXP52, `results/EXP52/review_2026-12-12.md`): the paragraph above is superseded.**
The "R1 factor on top" reference exceeds the Llama model's zero-overhead ceiling by 13–38 % and the Llama data show no uplift,
so the central Llama reference is the Llama-calibrated model alone, chassis at overhead parity. Llama-3.1-70B at 35 tok/s,
chat / coding: **HBM4 1.44 / 1.52, HBM3E 1.77 / 1.64, chiplets 1.39 / 1.20**; with R1's uplift borrowed (GPU-favourable bound)
0.88 / 0.92, 1.08 / 0.92, 0.79 / 0.69 [model × sim, `results/EXP52/central.json`]. The Llama answer therefore turns on one
assumption, the B300's uplift over a calibrated model; the evidence we have favours "none". Speculative decoding on both
sides (EXP53, preliminary, under review) lowers HBM4 most (Llama 1.24 / 1.02; Qwen3 HBM4 1.11 / 1.52 → 1.01 / 1.31 with each
side's gain capped at measured Blackwell MTP gains, 0.73 / 0.87 uncapped), because HBM4 per chip is capacity-bound.

## After EXP53 (2026-12-12 02:36, Fable-reviewed): speculative decoding on both sides changes the Qwen3 answer
R1 always had MTP on both sides; Qwen3 and Llama had none. With an EAGLE-style draft head on both sides (acceptance α 0.6 for
the Qwen family from a run-by-run check against InferenceX MTP runs, `tools/exp53_alpha_check.py`; Llama α 0.708 [estimate]),
the B300 gains ×1.9–2.1 on Qwen3 while HBM4 per chip, short of compute and capacity per unit of bandwidth, gains less.
**Qwen3-235B: HBM4 per chip 0.83 chat / 0.92 coding (α 0.5–0.7: 0.74–1.00 / 0.88–1.03), HBM3E 0.77 / 0.95, chiplets 0.60 / 0.74;
Llama-70B against a Llama-calibrated B300: HBM3E ~1.65, HBM4 1.24 / 1.00, chiplets 1.28 / 1.31 [estimate]** [model × sim,
`results/EXP53/`, `results/EXP52/central.json`]. **Answer now:** with speculative decoding on both sides the chassis designs as
they stand do not beat an HGX B300 on DeepSeek-R1 (0.54–0.65) or Qwen3-235B (0.60–0.95); only on dense Llama-70B, and only if the
B300 gets no more than what public Llama runs show, do they lead (1.0–1.65). The designs were sized without speculation
(review M2), so a search with drafts enabled is the fair next test.

**Checks after EXP53 (02:57, both reviewed).** EXP54 part A: none of 10,516 known designs reaches the B300 on both Qwen3 windows
with speculation (best HBM4 0.91 / 0.94; more compute per byte does not help) [model × sim proxy, `results/EXP54/`]. EXP55: the
Qwen family's own measured ÷ model factor, where Qwen3.5 has data (45–50 tok/s), is within 4–11 % of R1's, so the Qwen3
reference stands; the Qwen-family factor would put HBM4 at 0.89 / 0.99 [model against measured, `results/EXP55/`].

## Amendment (2026-12-12 03:30 PT): Qwen3 with speculation at rack level (carry-over)
[model × sim, carry-over; `tools/phase7_rack_qwen_spec.py` → `results/PHASE7/rack_qwen3_spec.json`] EXP57's Qwen3 ratios with
speculative decoding on both sides × B300 ÷ NVL72 on Qwen3 (0.975 / 1.039 / 1.247 at low / mid / high rack price; NVIDIA's
TensorRT-LLM perf page scaled from EXP41's measured R1 frontiers), assuming the NVL72 gains from speculation in the B300's
proportion. HBM4 per chip ÷ GB300 NVL72 per four-year $: **chat 1.00 (0.94–1.20), coding 1.12 (1.05–1.34)** at the primary
reference; 0.86 (0.81–1.03) / 0.96 (0.90–1.15) at the R1-factor bound. HBM3E 0.93 / 1.15 (bound 0.80 / 0.99). Replayed EXP54
part B designs: 9 × 6 HBM4 1.06 / 1.12, 6 × 6 HBM4 1.13 / 1.12 (bound 0.91–0.97). Rack level on Qwen3: about even, as at
server level; per rack unit the chassis still loses (about 0.35×).

## Sensitivity with speculative decoding on both sides (2026-12-12 23:01–23:18 PT; fresh review applied)
The memory-price and context sensitivities above (and slides 66, 76) were computed without drafts on Qwen3 and Llama. Redone
on the speculation basis from existing results, no new replays [model × sim; exploratory, not preregistered (a sensitivity
grid on fixed designs)]. A fresh Opus 5.5 review (`results/PHASE7/review_spec_sensitivity_2026-12-12.md`, "stands with
changes") found the Llama bound at other contexts on a superseded B300 reference (fixed: 6–17 % lower), two over-broad claims
(narrowed below) and that the HBM4 price basis is already the 2027 forecast (reframed). All seven findings are applied here.

**Memory price and seller's margin** (`tools/phase7_spec_price.py` → `results/PHASE7/spec_price.json`). Each standing ratio
with drafts on both sides (Qwen3: EXP60 range, R1-uplift bound .. Qwen same-layout primary; Llama-70B at 35 tok/s: EXP63,
R1-uplift bound .. Llama-calibrated, α 0.6–0.8; DeepSeek-R1: EXP44 hook) × the chassis's four-year cost at the evaluator's
prices ÷ its four-year cost with every memory $/GB × x (or at seller's margin m). Check: `price_shock` and the margin change
cost only; every per-case steady ratio moves by the same factor within 0.013 % (reproduced by the review). B300 held at
$425k; a variant with the B300's 2,304 GB of HBM3E following the price change at cost ($15/GB mid) moves the Qwen3
break-evens by 0.01–0.15 and the Llama ones by up to 0.19 or off the grid (`*_b300_hbm_follows` keys).
Price basis (`data/chassis_inputs_v3.yaml`): HBM3E $15/GB mid is the current contract (LTA) level; **HBM4 $32/GB mid is the
press-reported 2027 level (4 USD/Gb); its 2H26 level, $16/GB (2 USD/Gb), is × 0.5 on the HBM4 rows.**

| design | workload | standing (margin 0.5, evaluator prices) | break-even memory $/GB × | break-even margin | at memory × 0.5 / × 1.5 |
|---|---|---|---|---|---|
| HBM4 per chip | Qwen3 chat | 0.83–0.97 | 0.61–0.92 | 0.27–0.47 | 1.07–1.24 / 0.68–0.79 |
| HBM4 per chip | Qwen3 coding | 0.92–1.08 | 0.83–1.17 | 0.42–0.56 | 1.19–1.39 / 0.76–0.88 |
| HBM3E per chip | Qwen3 chat | 0.77–0.89 | 0.25–0.66 | none at the lower end; 0.35 at the upper | 0.91–1.06 / 0.66–0.77 |
| HBM3E per chip | Qwen3 coding | 0.95–1.11 | 0.85–1.35 | 0.44–0.60 | 1.13–1.32 / 0.82–0.96 |
| HBM4 per chip | Llama chat / coding, 35 tok/s | 0.74–1.33 / 0.57–1.06 | 0.42–1.74 / 0.04–1.14 | 0.05–0.69 / none – 0.55 | — / 0.61–1.09, 0.47–0.87 |
| HBM3E per chip | Llama chat / coding, 35 tok/s | 0.99–1.65 / 0.91–1.73 | 0.96–3.1 / 0.71–3.3 | 0.49–0.79 / 0.38– > 0.8 | — / 0.85–1.43, 0.79–1.49 |
| GDDR7 via chiplets | Qwen3 coding | 0.74–0.86 | none in 0.02–4 | ≤ 0.15 (upper end only) | 0.79–0.92 / 0.69–0.81 |
| all three | DeepSeek-R1 traffic | 0.55–0.66 | HBM4 0.07; others none | none ≥ 0 | 0.59–0.78 / 0.48–0.57 |

Reading: without speculation HBM4 on Qwen3 broke even at about 0.97× the evaluator's memory price (four-workload steady score)
and at a margin near 0.74 on coding traffic (slide 66). With drafts on both sides **HBM4 on Qwen3 needs memory 8–39 % below its
2027 forecast price on chat and between 17 % below and 17 % above it on coding, or a seller's margin of 0.27–0.56** (below the
project's 0.5 at the GPU-favourable end). At the 2H26 HBM4 contract price (× 0.5) every Qwen3 HBM4 case clears the B300
(chat 1.07–1.24, coding 1.19–1.39): the answer for HBM4 turns on which year's HBM4 price the buyer pays. HBM3E's price is
today's contract level; HBM prices are reported to rise in 2027 (`data/tech_envelope.yaml`, DRAM price entry), and HBM3E on
Qwen3 coding needs memory at most 15 % cheaper (lower end) to 35 % dearer (upper end). Memory price cannot rescue DeepSeek-R1
(HBM4 would need memory at 7 % of the evaluator's price). The commodity GDDR7 design barely moves with memory price.

**Context** (`tools/phase7_spec_context.py` → `results/PHASE7/spec_context.json`; steady model, 35 tok/s per user, 1k out,
serving term off: the basis of `speed_context.json`, whose no-draft values it reproduces exactly). Qwen3-235B, α 0.6 (fitted),
range = R1-uplift bound .. Qwen primary (× 1.166); chassis ÷ B300 per four-year $:

| design | 2k | 8k | 32k | 64k | 128k in | without drafts 2k → 128k |
|---|---|---|---|---|---|---|
| HBM4 per chip | 0.79–0.92 | 0.89–1.04 | 1.03–1.20 | 1.06–1.24 | 1.07–1.25 | 1.06 → 1.72 (peak 1.85 at 32k) |
| HBM3E per chip | 0.84–0.98 | 1.01–1.18 | 1.19–1.39 | 1.22–1.42 | 1.24–1.44 | 1.02 → 1.17 |
| GDDR7 via chiplets | 0.67–0.78 | 0.82–0.95 | 1.01–1.18 | 1.04–1.22 | 1.05–1.23 | 0.82 → 0.94 |

Acceptance: α 0.5 / 0.7 move HBM4 by +0.05 to +0.17 / −0.04 to −0.10 (largest at 2k; at α 0.5 and 2k HBM4 0.95 leads HBM3E
0.89), HBM3E and chiplets by ≤ 0.09; at α 0.7 HBM4 at 32k is 0.99, at α 0.5 chiplets at 32k 0.995. The B300 gains 1.9× from
drafts at 2k and 2.6–2.8× from 32k. HBM3E and the chiplet design gain less than the B300 at 2k (0.82× and 0.81× of its gain)
and more from 32k (1.03–1.24×); HBM4 gains less at every context (0.56–0.74×). Mechanism (review finding 4): from 32k both
sides are KV-capacity-limited with drafts and run above 35 tok/s per user (HBM4 on Qwen3 at 128k: 58), so capacity per dollar
sets the result, not the speed target. HBM4 has the faster step; HBM3E wins by holding more KV per box (1.73 vs 1.51 TB)
at a lower four-year cost ($225k vs $291k): at 32k 0.89 (throughput) × 1.29 (cost) ≈ 1.15.
Llama-3.1-70B, α 0.708, range = EXP63's bound (EXP52's GPU-favourable reference, max of the R1-fitted and Llama-refit models ×
R1's factor) .. Llama-calibrated: **HBM4 0.75–1.23 at 2k, 0.86–1.44 at 8k, 1.02–2.09 from 32k; HBM3E 0.97–1.59 at 2k, 0.97–1.91
from 8k; chiplets 0.68–1.24 at 2k, 0.77–1.61 from 8k** (α moves these by ≤ 0.15, central HBM4 at 8k most; from 32k α cancels:
both sides KV-limited at three drafts). From 32k HBM4 leads HBM3E on Llama at both ends (bound 1.02–1.20 vs 0.97–1.06).
DeepSeek-R1 at 128k (MTP on both sides all along, `sensitivity.json`): HBM3E 0.86, HBM4 0.70, chiplets 0.67 steady.

Reading: with speculation the context effect changes shape. On Qwen3, HBM4's long-context lead over the B300 shrinks from
1.7–1.85× to 1.03–1.25×, while HBM3E's grows (1.02–1.17 → 1.19–1.44 from 32k): **for Qwen3-class models in the steady model
from 8k, HBM3E per chip is the better design; on real Qwen3 chat traffic (2.2k) HBM4 still leads (0.83–0.97 vs 0.77–0.89), and
on dense Llama from 32k HBM4 leads.** From 32k every design including GDDR7 behind chiplets is at or above the B300 at both ends
of the Qwen3 range at α 0.6, by margins (1–3 % at the lower end for HBM4 and chiplets) well inside the measured traffic
adjustment. Caveats: steady model only; traffic adjustments were measured only on the 2.2k / 5.8k Bailian windows (0.90–1.08
at 35 tok/s, `speed_context.json` adjustment_at_35); the B300 reference has no measured Qwen3 or Llama run at any of these
contexts (step model × R1's 8k factor, the evaluator rule); the Qwen same-layout factor behind the × 1.166 upper end was
measured only on the 2.2k / 5.8k windows and is assumed independent of context; nothing above 32k was replayed.

## Recommended configurations, refreshed on the speculation basis (2026-12-12 23:18 PT; review applied)
Supersedes the list near the top of this note (written before EXP45–EXP65). Ratios are chassis ÷ HGX B300 per four-year $,
seller's margin 0.5, speculative decoding on both sides; Qwen3 and Llama as ranges over the B300 uplift (neither end
preferred, EXP60 / EXP63).
1. **Grouped-query MoE (Qwen3-class), coding or long contexts: HBM3E per chip** (9 chips × 8 stacks × 24 GB, two logic dies,
   300 FLOP/byte, 64-lane torus; $148k purchase, 12.2 kW provisioned). Qwen3 coding traffic 0.95–1.11, steady from 8k
   1.01–1.18 and from 32k 1.19–1.39. Conditions: margin ≤ 0.44–0.60 on coding; memory at most 15 % cheaper (lower end) to 35 %
   dearer (upper end) than today's HBM3E contract price. A variant of shipping accelerators, not a new kind of system.
2. **Short chat contexts and dense models at long context: HBM4 per chip** (9 × 7 stacks, 150 FLOP/byte; $205k). Qwen3 chat
   traffic 0.83–0.97 (HBM3E 0.77–0.89); Llama-70B 0.74–1.33 chat, from 32k 1.02–2.09. It gains least from drafts and its
   evaluator price is the 2027 HBM4 forecast; at the 2H26 HBM4 price it reaches 1.07–1.39 on Qwen3. The re-sized 9 × 6 HBM4
   design (EXP54 part B / EXP62: Qwen3 1.02–1.08, Llama 0.92–1.13, R1 0.57) is the general-purpose HBM4 option.
3. **DeepSeek-R1-class (latent attention) models: none.** Best 0.66 on real traffic; no memory price or margin reaches 1.0.
4. **Commodity memory: GDDR7 behind memory-interface chiplets** remains the only commodity design worth listing (Qwen3 coding
   0.74–0.86, ≥ 1.0 only from 32k in the steady model at α 0.6; R1 0.55). Not recommended: NAND KV tier (EXP09), serial CXL
   attach (EXP23), custom flat DRAM (EXP38), GDDR7 on the chip (≤ 0.47 on R1 traffic).
Answer unchanged in kind: no on R1-class models; on Qwen3-class models about even at the evaluator's prices and a merchant
margin, ahead at long contexts or with cheaper memory; on dense Llama-70B open (it turns on the B300's uplift, EXP63–65), with
upper ends of 1.65–2.09 against a Llama-calibrated B300.

## After EXP66 (2026-12-12 23:40 PT): long-context conversation traffic; recommendations amended
EXP66 replayed Qwen3-235B on the full public Mooncake conversation trace (12,020 requests, mean 12.4k in / 342 out, 6.9 % ≥ 32k)
with speculative decoding on both sides and EXP47's like-for-like B300 rule; fresh review "stands with changes", applied
(`experiments/EXP66_qwen3_long_conversation_replay.md`, `results/EXP66/applied.json`). Chassis ÷ HGX B300 per four-year $,
α 0.6: **HBM4 per chip 0.99–1.16 (open), HBM3E per chip 0.94–1.10 (open), GDDR7 via chiplets 0.78–0.90 (refuted)**; at the
public chat-like acceptance 0.62–0.72, HBM4 about 0.88–1.16 and HBM3E 0.90–1.10 [model × sim].
The steady-model lead of HBM3E from 8k (section above) does not survive real long-context traffic: HBM4 loses less to it than
the B300 does (adjustment 1.08), HBM3E more (0.96), so the two are tied within replay resolution (±2–3 %), HBM4 ahead at
α ≤ 0.65 and HBM3E at α 0.7. **Recommendations 1 and 2 above are amended:** on every replayed Qwen3 trace HBM3E per chip
(300 FLOP/byte, $148k) and HBM4 per chip (150 FLOP/byte, $205k) are within 3–8 % of each other at α 0.6 (chat: HBM4 ahead;
coding and the steady sweep from 8k: HBM3E ahead; long conversation: HBM4 ahead); neither is the clear choice. HBM3E is the
cheaper box with today's contract memory price; HBM4 depends on which year's HBM4 price applies. Long context helps less on
real traffic than in the steady sweep, because most requests in a long-context trace are still short (median 7.4k).

## Ranked risk list, speculation basis (2026-12-12 23:46 PT; supersedes the list near the top)
Ranked by how far each can move the standing answer (no on DeepSeek-R1-class models; about even on Qwen3-class; open on
Llama-70B). Each item names its evidence; nothing here is newly computed.
1. **The B300's measured uplift over our model of it.** Qwen3: R1's measured ÷ model factor (1.546) against the Qwen family's
   own (1.33) spans the range ends by × 1.166 (EXP55, EXP57, EXP59, EXP60). Llama-70B: R1's uplift against none (the Llama
   data show none, EXP64–65) decides the verdict outright (1.0–1.65 vs 0.55–1.01, EXP63). Only a measured B300 run of the
   model in question (Qwen3-235B, or Llama-70B in FP4) can close it.
2. **Draft acceptance and draft cost.** The B300 gains 1.9–2.8× from drafts, HBM4 per chip 0.56–0.74× of that (compute-short
   at 150 FLOP/byte). Acceptance 0.5 → 0.7 moves HBM4 on Qwen3 by about ±0.1–0.17 and flips the HBM3E / HBM4 order near 0.67
   on long-conversation traffic (EXP66); public chat-like acceptance for Qwen3-235B drafts is 0.62–0.72 (model cards,
   `results/EXP57/public_acceptance.json`). Our draft path over-credits EAGLE-3 by 1.17–1.26× on a measured B200 Llama pair
   (EXP64), applied to both sides but not proven to cancel.
3. **Memory price year and seller's margin.** HBM4's evaluator price is the press-reported 2027 level; at the 2H26 level (half)
   HBM4 clears the B300 on Qwen3 (1.07–1.39); at today's level it needs margin ≤ 0.27–0.56 (`results/PHASE7/spec_price.json`).
   The project assumes merchant silicon at 0.5; NVIDIA's implied margin is near 0.85.
4. **Real-traffic factor.** Measured without drafts on layouts chosen at 8k and assumed independent of speculation (EXP66
   review); resolved to about ±2–3 % by the concurrency bisection; replayed for Qwen3 on three windows only (Bailian chat 2.2k
   and coding 5.8k, Mooncake conversation 12.4k). Replay-rule changes have moved Qwen3 numbers by 5–10 % (EXP47 like-for-like
   B300, EXP49 / EXP51 first-token rule, EXP66 amendment A).
5. **Shared fixed per-layer time.** Both machines spend most of a ~20 ms step on fixed per-layer and collective time fitted to
   measured GPUs (53 µs per layer); ± 20 % leaves 35 tok/s robust but spans HBM4 Qwen3 coding 1.00–1.49 at 50 tok/s (EXP50 D).
6. **Model class.** Latent-attention models (DeepSeek-R1, Kimi K2) are refuted at every price, margin and context tested; the
   "about even" answer holds only for grouped-query MoE and dense models.
7. **Density, power, newer GPUs.** Per rack unit the chassis loses (about 0.35× an NVL72 rack's Qwen3 tokens, EXP41 /
   rack_qwen3.json); HBM thermals at 7–8 stacks per chip are modelled only through the perimeter rule; against a modelled HGX
   Rubin the HBM4 chassis ties at best (EXP48, before speculation).
8. **Commodity-memory estimates** (chiplet edge 1.6 mm, GDDR7 board reach above 32 devices; EXP43): no longer decisive, since
   GDDR7 via chiplets is refuted on Qwen3 conversation traffic (0.78–0.90, EXP66) and on R1.
9. **Fabric and links:** COM-checked to ≥ 3 dB on the longest routes (EXP40); not binding.

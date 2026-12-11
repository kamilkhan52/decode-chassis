# Phase 7 synthesis: the answer as it stands (draft 1, 2026-12-11 04:30 PT)

Not an experiment: this note gathers results that already exist (EXP36–EXP44) into the project's answer, the recommended
configurations, the rack-level comparison for the new designs and a ranked risk list. Every number keeps its source tag.
Still to add (next session): the Pareto frontier on evaluator v5.7 and sensitivity to DRAM price, model, context and
the per-user speed target.

## The question and the short answer

Kamil's question: can a chassis-level, decode-only system built from contemporary parts match the decode performance of the
GPU server in the same space (HGX B300), at lower cost?

**No design reaches the B300 on real DeepSeek-R1 traffic.** Measured as tokens per four-year dollar (purchase price plus
four years of energy at provisioned power), divided by the same figure for an HGX B300 server:

| Design (evaluator v5.7) | Steady state, four models | DeepSeek-R1 alone, steady | **DeepSeek-R1 on real traffic** |
|---|---|---|---|
| HBM3E per chip: 9 chips × 8 stacks × 24 GB, two logic dies, 64-lane torus | 0.909 | 0.72 | **0.661** |
| HBM4 per chip: 9 chips × 7 stacks × 24 GB, two logic dies | 0.984 (search 0.992) | — | 0.586 |
| GDDR7 behind memory-interface chiplets: 9 chips × 64 devices | 0.724 (search 0.744) | — | 0.550 |
| GDDR7 on the chip (the original idea): 33 chips × 16 devices | 0.420 | — | 0.469 |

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

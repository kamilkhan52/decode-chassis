# S4: what the searches found, why it fits decode, and what silicon would need

Draft 1, 2026-12-12 23:50 PT (Claude Opus 5.5, research session). Plan item "S4 Explain the winners". No new computation:
every number below is from an existing result file or experiment note, tagged as there. Ratios are chassis ÷ HGX B300
tokens per four-year dollar (purchase price plus four years of energy at provisioned power), seller's margin 0.5.

## 1. What the searches found

Five OpenEvolve runs (EXP10 to EXP44) and the grids around them (EXP43: 54,336 designs;
Pareto on evaluator v5.7: 32,585 feasible designs) moved the best design through four shapes:

| stage | best design | steady | DeepSeek-R1 on real traffic | source |
|---|---|---|---|---|
| hand design (EXP06) | 24 chips × 16 GDDR7 × 3 GB | 1.01 per purchase $; 0.88 with the switch tray; 0.26 on the search's rules; fails 14 kW | 0.86–1.1 (not settled) | `results/PHASE7/hand_design_v57.json`, EXP36 |
| custom DRAM dies (EXP10–EXP30) | 40 custom dies × 16 chips, 1×2 split logic | 0.61 | 0.475 | EXP33 |
| commodity GDDR7, many chips (EXP35) | 32 chips × 16 GDDR7, switched | 0.42 (v5.7) | 0.47 (replayed seed) | EXP35, EXP44 hook |
| memory per compute chip (EXP43/44) | 9 chips × 7–8 HBM stacks on an interposer, two logic dies, 64-lane torus | 0.91–0.98 | 0.59–0.66 | `results/EXP44/hook/hook.jsonl`, `results/PHASE7/pareto_v57.json` |
| commodity variant of the same | 9 chips × 64 GDDR7 behind memory-interface chiplets | 0.72 | 0.55 | same |

[model; sim, AISim] The searches themselves added little once a shape was seeded (EXP35 best +0.29 %, EXP44 ≤ +2.7 % over
its seeds); the jumps came from changing the design language (memory per chip, direct fabrics), each prompted by an
explanation of why the previous shape lost (EXP42).

With speculative decoding on both sides (the basis since EXP53), the final shapes on real Qwen3-235B traffic are about even
with the B300: HBM4 per chip 0.83–0.97 (chat), 0.92–1.08 (coding), 0.99–1.16 (long conversation, EXP66); HBM3E 0.77–0.89,
0.95–1.11, 0.94–1.10; GDDR7 via chiplets 0.60–0.70, 0.74–0.86, 0.78–0.90 [model × sim]. On DeepSeek-R1 every shape loses.

## 2. What hand design missed

1. **Chip count, not memory price, was the lever.** The hand design and Kamil's original idea spread commodity memory over
   many small chips. EXP42's Shapley split of the 5.3× gap in tokens per TB/s against the B300 on R1 puts "32 small chips
   instead of 8 large" at 1.53× on its own, the largest hardware term on every workload (1.53–1.83×): a model too big for one
   small chip has to spread each attention group and each expert collective across chips, paying collective and fixed
   per-layer time per hop [model, `results/EXP42/analysis.json`]. The searches found the way out: give each compute chip
   enough memory bandwidth (7–14 TB/s) and capacity (144–192 GB) that each chip is its own attention group, so attention
   needs no tensor parallelism and only the experts are spread, over 9–12 chips.
2. **Compute per byte has to match the model class.** Latent attention (DeepSeek-R1) needs about 1.5× more FLOP per byte
   than a bandwidth-sized chip has (EXP42). On the Pareto front, compute per byte trades one model class against the other:
   HBM3E at 300 FLOP/byte gives R1 0.72 / Qwen3 0.93, HBM4 at 150 gives 0.57 / 1.41 (steady, before speculation); no design
   is ≥ 0.75 on R1 and ≥ 1.0 on Qwen3 [model, `results/PHASE7/pareto_v57.json`]. Speculative decoding then favours the
   higher-compute design, because draft verification spends compute (HBM4 at 150 FLOP/byte gains 0.56–0.74× what the B300 gains from drafts, `results/PHASE7/spec_context.json`).
3. **Nine to twelve chips need no switch.** A 2-D torus of direct SerDes links costs a fraction of a switched fabric (GDDR7
   fabric parts $53k → $6k, EXP37) and passes channel checks on its longest routes (COM ≥ 3 dB, EXP40); with few large chips
   the torus loses little, with 32 small chips it loses a lot (EXP37: 0.58 → 0.45 on real traffic).
4. **Capacity per box matters on real traffic.** Steady models undervalue KV room; on traffic, designs with less memory per
   chip lose more (EXP62: 6 × 6 HBM4 stacks becomes a Qwen3 specialist, 0.60–0.75 on Llama), and HBM3E's steady lead at long
   context disappears on a real long-context trace (EXP66).
5. **The searches also found rules we had not written.** Three times the top designs exploited a missing physical limit
   (per-die column bandwidth, EXP10; package reach and die size, EXP29; joint HBM and SerDes perimeter, EXP43 review). Each
   became an evaluator rule; it is the main reason the final shapes are conservative.

## 3. Why the shape fits decode

Decode reads every active weight once per step and every sequence's KV cache once per token. At a fixed per-user speed
(35 tok/s means a step every 28.6 ms), throughput per server is the batch the memory system can serve within that step.
A chip that owns its attention group serves that group's sequences from its own memory with no collective, so the step
time is set by local bandwidth plus one expert all-to-all over the torus. Large per-chip bandwidth lets each group hold a
large batch within the step, which amortises the weight reads; large per-chip capacity holds the KV for that batch. This is
why the score rises with memory per compute chip (EXP43's quantitative finding) and why the result converges on the shape of
shipping hyperscaler accelerators (AWS Trainium2 on a 2-D torus, Google Ironwood, Microsoft Maia 200; EXP43 novelty check).

## 4. What would have to be true in silicon

For the HBM shapes to beat the B300 per four-year dollar on grouped-query models:
- **Merchant pricing.** Chip and in-package memory sold at a seller's margin ≤ 0.27–0.56 at the HBM4 price used (break-even,
  `results/PHASE7/spec_price.json`); the B300 carries NVIDIA's margin (about 0.85 implied). Equivalently, HBM4 at its 2H26
  contract price rather than the 2027 forecast.
- **Draft acceptance at or below about 0.65 relative to the B300's**, or drafts that cost the chassis less compute than
  modelled (the order of the two HBM designs flips near 0.67, EXP66).
- **Two reticle-sized logic dies per package with 7–8 HBM stacks and 64 SerDes lanes on the joint perimeter** (v5.7 rule:
  stacks × 11 mm + lanes × 0.33 mm ≤ 0.85 × logic perimeter), on an interposer of about 2,000 mm² (not binding).
- **A B300-class thermal envelope per package** and 12–14 kW per chassis at unfavourable energy inputs (provisioning rule).
- For the commodity variant only: a memory-interface chiplet edge of 1.6 mm per GDDR7 device (1.9× Navi 31's escape density)
  and a dedicated x32 channel per device for 40–64 devices on two board sides. Both are estimates; at the as-built edge the
  design falls to 0.53 steady (EXP43). It is refuted on real traffic anyway (EXP66: 0.78–0.90).

## 5. Verdict

What the search discovered is not a new kind of memory or system: it rediscovered, from first principles and a sourced
technology envelope, the shape that hyperscaler inference accelerators already ship, and it quantified why (memory per
compute chip removes cross-chip attention). The one element not in shipping products, GDDR7 behind memory-interface chiplets,
is about 0.78–0.90× the B300 on real Qwen3 traffic and 0.55× on R1. Against the B300 the best shapes are about even on
grouped-query models and lose on latent-attention models; the original commodity-memory chassis thesis is not supported.

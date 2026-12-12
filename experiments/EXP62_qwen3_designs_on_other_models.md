# EXP62: are the two Qwen3-matching HBM4 designs Qwen3 specialists? (DeepSeek-R1 and Llama-70B)

Preregistered 2026-12-12 04:08 PT (Claude Opus 5.5, research session), before any R1 or Llama number for these designs is
computed.

## Question
EXP54 part B found two HBM4 designs that match the HGX B300 on Qwen3-235B at one end of the reference range (9 chips × 6
stacks, 175 FLOP/byte, torus, $180k; 6 chips × 6 stacks, 200 FLOP/byte, 8 lanes, $132k). The HBM4 seed (9 chips × 7 stacks,
150 FLOP/byte) gets 0.59 on DeepSeek-R1 real traffic and 1.00–1.24 on Llama-70B (speculation on both sides). Do the two
redesigns keep, lose or gain on those models, i.e. is "matching on Qwen3" bought by giving up the other models?

## Method (fixed now)
Stage 1 (this session, model only): steady-state ratio ÷ HGX B300 from `search/evaluator.py` `score()` for the seed and both
designs, per model, under one setting per model, then **design estimate = seed's applied real-traffic number × (design
steady ÷ seed steady)**. The ratio of steadies cancels the reference, which is the same for all three designs.
- R1: `("deepseek_v3", "fp4", 35)` at the evaluator's default lengths (R1 drafts on both sides as in every R1 number); seed
  applied value 0.59 (slide 65, HBM4 per chip, R1 real traffic).
- Llama-70B: `("llama31_70b", "fp8", 35)` with drafts on both sides at α 0.6 (`GB.MTP_MODELS` + llama, as in
  `tools/exp53_llama_spec.py`); seed applied values 1.24 chat / 1.00 coding (slide 65).
- `E.SERVING_TERM = False` as in EXP54. A design that does not fit a model (capacity) scores 0 and is reported as such.
Stage 2 (a later session): AISim replay on R1 and Llama traffic of any design whose stage-1 estimate is within 10 % of the
seed's value or above it.

## Reading
- Specialist: both designs ≥ 10 % below the seed on R1 or on Llama.
- General: both within 10 % of the seed (or above) on both models.
- Exploratory; no deck headline changes from stage 1 alone.

Budget < 0.1 CPU-h, 0 GPU. Runner `tools/exp62_other_models.py` → `results/EXP62/stage1.json`.

## Result, stage 1 (2026-12-12 04:08 PT; model only, exploratory)
[model, `search/evaluator.py` steady ratios; `results/EXP62/stage1_r1.json`, `stage1_llama.json`; runner
`tools/exp62_other_models.py`; estimates scale the seed's real-traffic values on slide 65 by design ÷ seed steady.]

| Design | Memory | R1 steady ÷ seed | R1 estimate (seed 0.59) | Llama steady ÷ seed | Llama estimate chat / coding (seed 1.24 / 1.00) |
|---|---|---|---|---|---|
| HBM4, 9 chips × 6 stacks, 175 FLOP/byte, torus ($180k) | 1.30 TB | 1.10 | **0.65** | 1.01 | **1.25 / 1.01** |
| HBM4, 6 chips × 6 stacks, 200 FLOP/byte, 8 lanes ($132k) | 0.86 TB | 0.62 | **0.37** | 1.02 | **1.26 / 1.02** |

- **Reading, per design (the rule was written for both together; the two split):** the 9-chip design is general: it keeps
  the seed's Llama numbers and gains about 10 % on R1 (still far below 1). The 6-chip design is an R1 loser (−38 %); on
  Llama it matches the seed. The likely cause is capacity: 0.86 TB against the seed's 1.51 TB leaves little room for R1's
  KV cache next to its weights [estimate, not checked against the evaluator's batch].
- No design reaches the B300 on R1; on Llama both stay at the seed's 1.0–1.25 against the Llama-calibrated B300.
- **Stage 2 (next):** the 9-chip design qualifies for AISim replays on R1 and Llama traffic (within 10 % of the seed or above
  on both); the 6-chip design qualifies on Llama only.

## Stage 2 method, Llama-70B part (fixed 2026-12-12 04:10 PT, before any replay of these designs)
Llama first (fits this session); the R1 replay of the 9-chip design (EXP44 hook path) follows in a later session.
- Each design's plain Llama table built as the seed's EXP49 extended table: `make_table(d, "llama31_70b", "fp8", 8192, 1024,
  35, batch_cap = KV capacity per replica ÷ 1,024)`, after a first build reads the KV capacity.
- Cells as EXP51 (steady-window p99 TTFT ≤ 2 s, EXP45 arm C 24k Bailian windows, chat `bltraceA` and coding `blcoder`,
  start concurrency `P51.ch(table)`, crash or refusal counted as failure), trace and mean-length (synthetic) per trace.
- **Applied = stage-1 Llama estimate × (design trace ÷ synthetic factor) ÷ (seed's factor, EXP51 `L_hbm4`).** This is
  EXP54 part B's rule moved to Llama. A cell with window share < 0.5 makes that trace's number unqualified.
- Reading: a design stays "general on Llama" if its applied number is within 10 % of the seed's (1.24 chat / 1.00 coding)
  or above it on both traces; otherwise it is a Llama loser on real traffic.
Runner `tools/exp62_stage2_llama.py` → `results/EXP62/stage2_llama.json`. Budget < 0.5 CPU-h, 0 GPU. Not under nice.

## Result, stage 2 Llama part (2026-12-12 04:15 PT; AISim replay × model, exploratory, no review)
[sim × model, `results/EXP62/stage2_llama.json`, runner `tools/exp62_stage2_llama.py`; logs `stage2_llama*.log`]

| Design | Traffic factor chat / coding (seed 0.902 / 0.688) | Applied Llama chat / coding (seed 1.24 / 1.00) | Reading |
|---|---|---|---|
| 9 chips × 6 stacks, 175, torus ($180k) | 0.816 / 0.625 (× 0.90 / 0.91 of seed) | **1.13 / 0.92** | −9 % / −8 %: inside the 10 % line, just |
| 6 chips × 6 stacks, 200, 8 lanes ($132k), replayed single-stage layout | 0.784 / 0.587 (× 0.87 / 0.85) | **0.75 / 0.60** | −39 % / −40 %: Llama loser |
| same, model's best layout (6 pipeline stages), not replayable | same factor assumed | 1.10 / 0.87 | −12 % / −13 %: still outside the line |

All cells qualified (window share 0.71–0.85); synthetic cells' median time per token 21–28 ms (≤ 28.6 ms).

- **Deviation (04:14, after the first run):** the 6-chip design's best Llama layout pipelines the layers over all six chips
  (pp = 6, batch 77 per stage, not KV-limited), which AISim's table cannot replay. Added `single_stage` to
  `tools/chassis_timing_table.make_table` (default off, earlier tables unchanged) and replayed the best single-stage layout
  (one chip per replica, KV-limited at 39 sequences, 0.69 of the pipelined layout's steady tokens/s). Two readings are
  given; the pipelined one assumes the single-stage traffic factor carries over, which nothing here checks.
- **Why the factors drop:** both redesigns have less memory per chip than the seed (144 GB against 168 GB; Llama-70B FP8 takes
  70 GB of each), so less room for the KV cache; real traffic's long requests hit the cap earlier and the p99 first-token
  limit binds at lower concurrency (chat trace concurrency 642 and 462 against the seed's 946) [sim].
- **Reading against the rule:** 9 × 6 stays general on Llama, at the edge (−8 to −9 %); with stage 1's R1 +10 % (model only)
  it is the one Qwen3-matching design that does not give up the other models. 6 × 6 is a Qwen3 specialist: −38 % on R1
  (model), −12 % to −40 % on Llama (replay). No design reaches the B300 on R1; on Llama coding neither redesign reaches 1.
- Not done: the R1 replay of the 9-chip design (EXP44 hook path), next.
- Compute < 0.2 CPU-h (two designs × 4 cells, about 6 min), 0 GPU.

## Stage 2 method, R1 part (fixed 2026-12-12 04:20 PT, before the replay)
- EXP44 hook path (`tools/g5_hook_watch.hook`, v5.7 evaluator mode as `tools/exp44_analyze.py`) on the 9-chip design and,
  in the same process, on the seed (`search/seeds/v57/b_hbm4.py`), so both factors come from one code state.
- **Applied R1 = stage-1 estimate (0.65) × (design best_factor ÷ seed best_factor).** `corrected` (four-model blend) and
  `corrected_r1` reported beside it (memory: the hook's corrected is a blend). If the hook anchors on a single-stage layout
  (pipelined best), its `anchor_scale` is already in `corrected`; the applied rule uses best_factor only and states the scale.
- Reading: general on R1 if applied ≥ 0.59 × 0.9 = 0.53; otherwise an R1 loser on real traffic.
Runner `tools/exp62_stage2_r1.py` → `results/EXP62/stage2_r1.json`. Budget < 0.3 CPU-h, 0 GPU. Not under nice.

## Result, stage 2 R1 part (2026-12-12 04:23 PT; AISim replay × model, exploratory, no review)
[sim × model, `results/EXP62/stage2_r1.json`, runner `tools/exp62_stage2_r1.py`, log `stage2_r1.log`]

| Design | Best layout on R1 traffic | Traffic factor (seed 0.850, `w9_ep1_tp9`) | Applied R1 (seed 0.59) | corrected_r1 (seed 0.586) |
|---|---|---|---|---|
| HBM4, 9 chips × 6 stacks, 175, torus ($180k) | `w9_ep9_dp1` (9-way expert parallel) | 0.744 (× 0.876 of seed) | **0.57** | 0.564 |

- **Both hook results came from the fidelity cache (0.3 s).** The 9 × 6 design is exactly the design EXP43 picked on the
  HBM4 route (memory, stacks, chips, 175 FLOP/byte, torus, 64 lanes); its AISim R1 replays were run on 11 Dec 02:58
  (`results/fidelity/cache/62ec46f3202530dc`, commit a6a99149) and are the same tables under the v5.7 hash. Nothing new was
  simulated; this run reads the existing replays against the seed's in one code state. Compute ≈ 0.
- **Reading:** 0.57 is −4 % against the seed's 0.59, inside the 10 % line (≥ 0.53): **general on R1**, and still far
  below 1 (refuted on R1, as before). Stage 1's steady +10 % disappears on traffic: the seed's best traffic layout is
  tensor-parallel over 9 chips (factor 0.85), while the 9 × 6 design's tensor-parallel layout keeps only 0.73 (less memory
  per chip, 144 GB against 168 GB, the same cause as on Llama).
- **EXP62 conclusion (both stages):** the 9-chip Qwen3-matching design (1.02–1.08 on Qwen3, EXP54 part B) costs little on
  the other models: R1 0.57 (seed 0.59), Llama 1.13 / 0.92 (seed 1.24 / 1.00). It is the general design; the 6-chip design
  is a Qwen3 specialist. Neither changes the R1 refutation or the Llama "open" reading.

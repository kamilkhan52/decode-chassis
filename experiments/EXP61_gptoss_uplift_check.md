# EXP61: does a stateless grouped-query MoE model share DeepSeek-R1's measured ÷ model uplift? (gpt-oss-120b)

Preregistered 2026-12-12 04:00 PT (committed 3ea45d84) (Claude Opus 5.5, research session), before any gpt-oss factor is computed. Known before
writing: the repo's InferenceX snapshot (`data/external/inferencex_2026-12-04/bench_gpt-oss-120b.json`) has 21 disaggregated
plain (no speculation) GB200 FP4 runs of gpt-oss-120b at 1k/1k, 30.7–527 tok/s per user, layouts TP2/EP1, TP2/EP2, TP4/EP1,
TP4/EP4; and 20 DeepSeek-R1 GB200 FP4 disaggregated plain runs (18–175 tok/s per user). No B300 gpt-oss runs exist. Llama-70B
has no disaggregated 1k/1k runs.

## Question
EXP60 left the Qwen3-235B B300 reference as a range: the high end uses R1's measured ÷ model uplift (1.546 on HGX B300), the
low end × 1.33 stands for "R1's uplift over-credits a grouped-query-attention model as it did on Llama-70B (EXP52)". Llama is
dense. gpt-oss-120b is a grouped-query-attention mixture-of-experts model without recurrent state: closer to Qwen3-235B than
either. On the same hardware and software (GB200, FP4, Dynamo + TensorRT-LLM, disaggregated, no speculation), is gpt-oss's
measured ÷ model factor near R1's, or lower by about as much as Llama's?

## Method (fixed now)
1. For R1 (`deepseek_v3`) and gpt-oss (`gpt_oss_120b`): measured frontier (Pareto over disaggregated plain GB200 FP4 1k/1k runs,
   tokens/s per GPU × 8 vs tokens/s per user, `exp55_qwen_factor.frontier` with spec "none" only) interpolated at 35, 50 and
   75 tok/s per user (strict: inside the measured range), divided by our model's best layout at that speed (`best_at_target`,
   `fitted_params()`, mtp=False, measured lengths). Secondary: the model restricted to the layout of the measured frontier run
   nearest each speed (same-layout factor, the basis of R1's 1.546).
2. g(u) = f_gptoss(u) ÷ f_R1(u), both on GB200. Implied uplift for a gpt-oss-like model on B300 = 1.546 × g.
3. **Reading rule.** g ≥ 0.93 at two of three speeds: gpt-oss sides with R1 (evidence for the B300-high end of the Qwen3 range).
   g ≤ 0.86 (= 1.33 ÷ 1.546) at two of three speeds: gpt-oss sides with Llama (evidence for the low end). Otherwise
   indeterminate. Best-layout g is primary; if best-layout and same-layout readings disagree, the result is indeterminate.
4. Consequence: exploratory evidence only. Frozen rules (Decisions 12 Dec 03:13, 03:58) hold: a change to the Qwen3 range
   or its wording needs a fresh adversarial review of this note first (not run in this session). A decisive reading goes to
   Decisions and RESUME HERE as the trigger for that review.

## What would refute what
- Refutes "R1's uplift over-credits stateless grouped-query MoE models" if g ≥ 0.93.
- Supports it (and the chassis-favourable end) if g ≤ 0.86.
- Caveats fixed in advance: gpt-oss is small (5.1B active, ~63 GB weights at FP4) and its fast runs sit at very large batch
  per GPU, where kernel overheads and KV capacity differ from R1's; GB200 is not B300; alternating sliding-window attention
  is modelled as in `model/gpu_step.py`.

Budget < 0.05 CPU-h, 0 GPU. Runner `tools/exp61_gptoss_factor.py` → `results/EXP61/factors.json`.

## Result (2026-12-12 04:02 PT; exploratory; no review run): indeterminate, the Qwen3 range is unchanged
[model against measured; runner `tools/exp61_gptoss_factor.py` (`--1k` = the preregistered 1k/1k basis); outputs
`results/EXP61/factors_1k1k.json`, `factors_8k1k.json`, `same_point_tpot_1k1k.txt`.]
- **Deviation, stated once:** the runner's first pass read the frontier at 8k/1k (the import it reused carries the project's
  8k/1k basis, which is also the basis of R1's 1.546). The preregistered 1k/1k basis was then run as written. At 8k/1k gpt-oss
  has no frontier point below 68 tok/s per user, so only 75 is covered: indeterminate there.
- **Letter of the rule (1k/1k):** g = gpt-oss factor ÷ R1 factor on GB200 FP4 disaggregated plain runs = 0.66 / 0.61 at 50
  tok/s (best / same layout), 0.20 / 0.03 at 75; none at 35 (gpt-oss's slowest frontier point is 40.7). Two of three speeds
  ≤ 0.86 → "Llama-like (low end)".
- **Why that reading is not applied (both inputs are artefacts):**
  1. At 75 tok/s our R1 model barely reaches the speed with large-batch layouts (same layout TP32 / EP32: 698 tok/s per 8 GPUs
     against 17,435 measured; best layout 5,643, a TP16 non-expert-parallel layout at batch 150). The R1 factor there (3.1–25)
     measures a model cliff, not an uplift.
  2. At 50 tok/s gpt-oss's factor (0.60) is set by an engine ceiling. Same-point check (each measured run against our model
     at its own layout, batch and length): every gpt-oss run below ~15k output tokens/s per GPU matches within 0.88–1.00
     (measured ÷ model time per token), as R1's runs do (0.85–1.09 at every point, all below 11k tokens/s per GPU). From
     ~18k tokens/s per GPU upward the gpt-oss runs fall behind 1.07–1.68× (TP4 runs sooner than TP2 runs) and measured
     throughput plateaus at 37–39k tokens/s per GPU
     (conc 2,048–2,560 gives less than 1,024 does). That looks like a per-token serving cost (scheduling, sampling) that our
     bandwidth-and-FLOP model does not have.
  3. Qwen3-235B on an HGX B300 at 35 tok/s per user runs at ~90 sequences and 3–5k tokens/s per GPU [model, × 1.33–1.546],
     far inside the regime where both gpt-oss and R1 match the model per point (gpt-oss's slowest
     runs inside that regime are at ~118 tok/s per user, so no gpt-oss frontier factor exists there at 35–50). gpt-oss's ceiling therefore says nothing
     about the B300 uplift for Qwen3-235B.
- **Reading:** indeterminate. The range stays as EXP60 set it (Qwen3 HBM4 0.83–0.97× chat, 0.92–1.08× coding, neither end
  preferred). Not applying the rule's "low end" is the conservative direction: that reading would have favoured the chassis.
- **Learned:** a frontier factor mixes three things: per-point model error, layout choice and the regime the runs sit in. For a
  small model the measured frontier at low speed sits in a regime (tens of thousands of tokens/s per GPU) that a large model
  never reaches. Compare factors only after a same-point check in the regime that matters. Of the public data in the repo,
  only Blackwell runs of a large stateless grouped-query MoE model at ≤ 50 tok/s per user (none yet) can narrow the range.

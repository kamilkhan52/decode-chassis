# EXP61: does a stateless grouped-query MoE model share DeepSeek-R1's measured ÷ model uplift? (gpt-oss-120b)

Preregistered 2026-12-12 04:01 PT (Claude Opus 5.5, research session), before any gpt-oss factor is computed. Known before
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

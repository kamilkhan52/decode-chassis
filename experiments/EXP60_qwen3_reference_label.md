# EXP60: ruling on the Qwen3-235B B300 reference label after EXP59

Written 2026-12-12 03:53 PT (Claude Fable 5.2, research session). This is a ruling by a fresh adversarial reviewer on existing results, not a
new measurement; nothing is computed that is not already in `results/EXP57/` and `results/EXP59/`.

## Question
Since 03:13 the Qwen3-235B numbers lead with a B300 raised by the Qwen family's own measured ÷ model factor (1.33, from Qwen3.5
speculative runs on GB300, same layout), with DeepSeek-R1's factor (1.546, measured on the B300 itself) as the GPU-favourable
bound. EXP59 found that the gap between the two comes from Qwen3.5's recurrent-layer state, which Qwen3-235B does not have.
Should the primary return to R1's factor, with 1.33 kept as a labelled chassis-favourable bound?

## Evidence the reviewer is given
- `experiments/EXP59_speculation_gain_at_large_batch.md`, `results/EXP59/*.json`, `results/EXP59/review_2026-12-12.md`.
- Same-layout Qwen3.5 factor at 50 tok/s: 1.33 with the state charged once per step, 2.04 once per verified token (α 0.6);
  plain-run factor 1.60 at 35 (EXP57); the plain-run error of 36 % on TensorRT-LLM may itself come from the state term.
- DeepSeek draft path within about 10 % of measured on TensorRT-LLM (EXP59 step 1); R1's factor 1.546 measured on HGX B300.
- NVIDIA's published Qwen3-235B ÷ DeepSeek-R1 throughput is 0.96 of our model's ratio (EXP45 review check (b)).
- Frozen rules: Decisions 12 Dec 03:13 (rule 3: no reference change without new public runs), 03:37, and this session's entry.

## Rule (fixed before the reviewer runs)
- "Return to R1's factor" is adopted only if the reviewer finds (i) no evidence that survives EXP59 for a Qwen3-235B-specific
  B300 uplift below R1's, and (ii) no reason the R1 factor over-credits the B300 on Qwen3-235B by more than 10 %. Then:
  primary = R1's 1.546 (HBM4 0.83 chat / 0.92 coding), 1.33 = labelled chassis-favourable bound, and frozen rule 3 is recorded
  as overridden once, in the GPU-favourable direction, for a stated reason.
- If the reviewer finds either, the labels stay and the deck keeps both numbers side by side as now.
- Either way the ruling and its reasons go to Decisions; the deck relabel (if any) is one pass under the edit lock.

## Ruling
(pending)

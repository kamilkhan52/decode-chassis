# Public draft acceptance for Qwen3-235B and Llama-3.3-70B EAGLE-3 heads (2026-12-12)

Collected 2026-12-12 03:10 PT (Claude Opus 5.5; model cards fetched and read by a web-fetch subagent; all values are
self-reported by the card owners [vendor spec]). Acceptance length τ = mean tokens accepted per verification step,
including the bonus token. Per-position acceptance α by the geometric chain τ = (1 − α^(K+1)) / (1 − α), K = 6 or 7
(the Nebius cards train with K = 6 and print K = 7 in their tables). Real acceptance falls with draft position, so a
constant α fitted to a K = 6–7 τ understates the first three positions, the only ones our model uses (up to 3 drafts):
these α are lower bounds for our use.

| Target | Draft head (temperature 1) | Benchmark | τ | α (K 6 / 7) |
|---|---|---|---|---|
| Qwen3-235B-A22B-Instruct-2507 | nebius LK | MT-bench | 3.18 | 0.716 / 0.705 |
| | nebius LK | HumanEval | 4.42 | 0.841 / 0.820 |
| | nebius LK | GSM8K | 4.65 | 0.859 / 0.837 |
| | zhuyksir FP8 | MT-bench / HumanEval | 2.64 / 4.03 | 0.637 / 0.631; 0.807 / 0.789 |
| | RedHatAI speculator | MT-bench / HumanEval | 2.56 / 3.52 | 0.624 / 0.618; 0.756 / 0.742 |
| Llama-3.3-70B-Instruct | nebius LK | MT-bench / HumanEval / GSM8K | 3.89 / 5.08 / 5.01 | 0.79 / 0.78; 0.89 / 0.87; 0.89 / 0.86 |
| | RedHatAI speculator | MT-bench / HumanEval | 2.88 / 3.62 | 0.675 / 0.666; 0.767 / 0.752 |

Also: lmsys/Qwen3-235B-A22B-EAGLE3 (base model) τ 3.019 MT-bench, 3.538 GSM8K, settings of the benchmark not stated (its
usage example is a tree: 5 steps, top-k 8, 32 draft tokens), so no α is derived. The lmsys SpecForge cards for both targets
show their results only as images (not read).

Sources: https://huggingface.co/nebius/EAGLE3-Qwen3-235B-A22B-Instruct-2507 ·
https://huggingface.co/nebius/EAGLE3-Llama-3.3-70B-Instruct · https://huggingface.co/lmsys/Qwen3-235B-A22B-EAGLE3 ·
https://huggingface.co/lmsys/SGLang-EAGLE3-Llama-3.3-70B-Instruct-SpecForge ·
https://huggingface.co/lmsys/SGLang-EAGLE3-Qwen3-235B-A22B-Instruct-2507-SpecForge-Meituan. Values: results/EXP57/public_acceptance.json.

## What it means for our numbers
- Qwen3-235B: chat-like prompts (MT-bench) α 0.62–0.72; code (HumanEval) 0.74–0.84. Our central 0.6 (band 0.5–0.7) fits
  chat at its low end; coding traffic should use a higher α (~0.8), which favours the B300 more than the chassis on HBM4
  (capacity-bound) and changes HBM3E little.
- Llama-3.3-70B: 0.67–0.79 chat, 0.75–0.89 code, above our borrowed 0.708 for the best public heads.
- Ratios at these α (EXP53 grid, interpolated; α above 0.8 held at 0.8), chat (α 0.62 / 0.67 / 0.72) and coding (0.74 / 0.79 /
  0.84), `results/EXP57/public_alpha_ratios.json` [model × sim]: with R1's factor HBM4 0.81 / 0.76 / 0.72 chat and 0.85 / 0.82 /
  0.82 coding; HBM3E 0.77 chat, 1.00 coding. With the Qwen-family factor (EXP57) multiply by 1.30: HBM4 1.05 / 0.99 / 0.94 and
  1.11 / 1.07 / 1.06; HBM3E 1.00 and 1.30.
- Caveat: our α is also a model-calibration parameter (fitted run by run so the step model reproduces measured MTP gains,
  Qwen3.5 native head 0.52–0.63 on InferenceX). Card benchmarks are not the Bailian traces, and τ at temperature 1 differs
  from greedy. Using a card α in the model mixes two bases; a run-by-run check on a measured EAGLE-3 Qwen3 or Llama
  frontier is needed before replacing 0.6 / 0.708.

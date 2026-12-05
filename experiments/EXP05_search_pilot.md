# EXP05: first OpenEvolve search (pilot of S2) on the v1 evaluator

Preregistered 2026-12-04 (Claude Opus 5.5, session 5), before the run. Search track S2, first run.

## Why
The S1 evaluator v1 (search/evaluator.py, search/device.py; docs/S1_evaluator_design.md) works end to end in a
three-iteration smoke run. Before a long search, a small preregistered pilot should show (a) whether the search finds
designs better than the hand designs, (b) whether it finds ways to game the evaluator (each one is an evaluator bug to
fix before S2 proper), and (c) how proposals and evaluation time scale, so that the S2 budget can be set.

## Question
With four islands seeded from different known designs, does OpenEvolve find a chassis whose search score (geometric
mean over DeepSeek-R1 FP4, Qwen3-235B FP8 and Llama-3.3-70B FP8 at 35 tok/s per user of chassis ÷ HGX B300 tokens/s per
dollar of four-year cost, reference setting) clearly exceeds the best seed, and does that advantage survive held-out
re-scoring?

## Method
* Pinned upstream OpenEvolve v0.4.1 (`.venv-oe`), proposer claude-opus-5-5 through `claude -p` with all tools off
  (search/llm_claude.py; at most 4 calls at once; stop on a usage limit; no Codex fallback in this run).
* Islands (one seed each): GDDR7 chassis (0.50), LPDDR5X chassis (0.10), custom DRAM die on UCIe-S (0.81), custom
  DRAM die on a silicon interposer (0.57). MAP-Elites features: log capacity per chassis and log $ per GB/s, 4 bins each.
* **Budget: 120 iterations or 3 hours, whichever comes first**; 2 parallel evaluations (the Mac's 4-worker cap is
  shared with other jobs).
* Afterwards: the top five distinct designs are re-scored with `heldout()` (Kimi K2, Qwen3.5-397B, gpt-oss-120b at 35;
  DeepSeek-R1 at 20 and 75 tok/s per user; low and high price vectors; a +50 % DRAM price shock). Each top design's
  score is decomposed (which model, which cost line) and checked by hand for evaluator exploits.

## What would count as a result
* **Search adds value:** the best found design scores ≥ 1.10× the best seed (≥ 0.89) and keeps ≥ 0.9× of that margin
  in the geometric mean of the held-out workloads.
* **Gaming found:** any top design whose score rests on a modelling gap (for example a parameter combination that the
  envelope bounds one at a time but physics forbids together). It is logged, the evaluator is fixed, and the design is
  re-scored. A pilot that only finds exploits is still useful.
* **No value:** best found < 1.10× best seed. Then S2 proper needs a richer design language (device level v2: gain
  cells, NAND tiers, near-bank compute; placement and tiering) before more proposer budget is spent.
* Nothing from this pilot goes into the deck as a finding. Only S3-verified designs do.

My prior: the search tunes the custom-die island to about 0.9–1.0 by trading chips, FLOP per byte and bandwidth per
die. It will also find at least one exploit; the most likely is the custom die's price and energy at the envelope's
edges.

## Cost
About 120 proposals of 2–4k output tokens each (roughly 0.4M output tokens), 2 Mac CPU cores for up to 3 h. No GPU.

## Amendment before the run (2026-12-05 00:54, session 5)
Two inputs changed between this preregistration and the launch; both were decided by other experiments, not by looking at
any search result:
* The GPU reference now uses EXP06's corrected B300 measurement (mean lengths, whole-request Little's law; 45,281
  instead of 48,193 tok/s per server at 35 tok/s per user), and the GDDR7 PHY area is the verified 6.4/7.7/9 mm².
  Seed scores at launch: custom DRAM die on UCIe-S 0.87, custom die on an interposer 0.60, GDDR7 0.53, LPDDR5X 0.11. The
  "search adds value" threshold is therefore ≥ 1.10 × 0.87 = **0.95**.
* The evaluator times the chassis with the step model as fitted (EXP06's "as fitted" reading). If Plan 3.8 shows the
  B300's large-batch speed-up is shared, every score scales up by about the same factor. The ranking of chassis
  designs, which is what the pilot tests, should change much less.
Launched detached in tmux session `exp05` with OE_HOURS=3 and 120 iterations.

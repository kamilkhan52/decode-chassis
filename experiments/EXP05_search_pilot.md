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

## Results (2026-12-05, session 6) `[sim]` OpenEvolve v0.4.1 + search/evaluator.py v1; tools/exp05_analyze.py → results/EXP05/analysis.json
**What ran.** 120 iterations in 16 minutes (00:54–01:10), far inside the 3 h cap. **Only 81 proposals were real.** At 01:10:01
the Claude Code CLI updated itself and the `claude` binary was missing for a few seconds; iterations 82–120 each failed
instantly with "No such file or directory: 'claude'". The proposer now waits and retries up to 10 × 30 s when the binary is
missing (search/llm_claude.py). The run was not extended: 81 proposals answer the pilot's questions, and the budget was
"120 iterations", which were spent. 181k output tokens in total, 2.2k per proposal; median call 20 s.
88 programs in the final database, islands 21/20/23/24.

| Design | Search score | Held-out workloads | Low prices | DRAM price +50 % |
|---|---|---|---|---|
| Seed: custom DRAM die on UCIe-S (24 chips, 300 FLOP/B) | 0.866 | 0.827 | 1.383 | 0.786 |
| Seed: custom die on an interposer | 0.604 | 0.549 | 1.056 | 0.577 |
| Seed: GDDR7 chassis | 0.530 | 0.492 | 0.821 | 0.508 |
| Seed: LPDDR5X chassis | 0.108 | 0.135 | 0.157 | 0.087 |
| **Best (iteration 72): custom die on UCIe-S, 44 chips, 145 FLOP/B** | **1.010** | **0.968** | 1.681 | 0.896 |
| Iteration 76 / 81 / 78 (48, 45, 46 chips; 120–138 FLOP/B) | 1.001 / 1.001 / 0.990 | 0.953 / 0.956 / 0.944 | ≈1.67 | ≈0.88 |

**Against the criteria: the search adds value.** Best 1.010 ≥ the 0.952 threshold (+16.7 % over the best seed); the
held-out geometric mean keeps +17.0 %, a retention of 1.02 (≥ 0.9 needed). The best GDDR7 design it found scores 0.629
(+19 % over its seed).

**What the search actually did.** Every top design is the custom-die seed with two knobs turned: nearly twice the chips (24 →
44) and half the compute per byte (300 → 145 FLOP/B). That buys bandwidth (98 → 180 TB/s) at a higher price ($128k → $206k)
and the same power cap. Per model, it trades DeepSeek-R1 (0.78 → 0.69) for the bandwidth-bound models (Qwen3-235B 0.98 →
1.40, Llama-3.3-70B 0.84 → 1.06; held out: Kimi K2 0.61 → 1.00, Qwen3.5 0.87 → 1.13). This is a real trade-off that the
geometric mean rewards, not a new kind of design. The prior (tuning the custom-die island to 0.9–1.0) was right.

**Exploit hunt.** No design scores by a modelling gap of the kind feared (all parameters sit inside the envelope, none at an
envelope bound). Four evaluator problems were found; each must be fixed before S2 proper:
1. **The "high prices" held-out vector is not a price vector.** `heldout()` runs the whole unfavourable scenario, which
   also raises energy per bit and per FLOP. Every custom-die and GDDR7 design then exceeds 14 kW and scores 0 (the best design:
   17.5 kW). Fix: separate a price-only high vector from a technology-unfavourable one.
2. **The winners sit at the power cap** (13.8 of 14 kW, 98 %). Under unfavourable energy inputs they are infeasible, so the
   search's gain is partly bought with zero power margin. Fix: score at the mid inputs but require feasibility under the
   unfavourable energy inputs (or report the power margin as a MAP-Elites feature).
3. **The proposer prompt says "sober" overheads; the evaluator uses the reference setting** (53 µs per layer, collectives
   1×, memory efficiency 0.62). Harmless to the scores; the prompt is to be corrected.
4. **Diversity collapsed onto one family.** The LPDDR5X island was overwritten by migrants; all top five are custom-die
   variants. The design language (chips, FLOP/B, one die type) is too narrow for a discovery search, as the preregistration
   anticipated. S2 needs device level v2 (NAND tier with the lifetime rule, gain cells, near-bank compute) and placement.

**Budget for S2.** One proposal plus evaluation takes about 12 s of wall time with 2 evaluation workers, so 1,000 iterations
is about 3–4 h and about 2.2M output tokens. Nothing from this pilot goes into the deck as a finding.

**Evaluator fixes made after the analysis (2026-12-05, session 6; for S2, not applied retroactively to the pilot's search):**
`heldout()` now has price-only low and high vectors (every cost input, the margin and the yield move; technology stays at
mid; the GPU price moves with them) and keeps the old whole-scenario checks as `all_favourable` / `all_unfavourable`.
`score()` reports `feasible_unfavourable`. The proposer prompt names the reference setting. Re-scored with the price-only
vectors, the best design keeps its lead: prices high 0.705 vs the seed's 0.637 (+11 %), prices low 1.432 vs 1.167 (+23 %).
Under the whole unfavourable scenario both are infeasible (seed 14.8 kW, best 17.5 kW against the 14 kW cap).

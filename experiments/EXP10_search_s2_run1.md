# EXP10: first full OpenEvolve search (S2 run 1) on evaluator v2

Preregistered 2026-12-05 03:25 PT (Claude Opus 5.5, session 7), before launch. Plan: search track S2.

## Question
Under evaluator v2's rules (power-provisioning rule, DeepSeek-V3.2 at 128k among the four scored workloads), does an
OpenEvolve search find a chassis design that beats the best hand-made seed by a margin that survives held-out re-scoring,
and does any design reach parity (score ≥ 1.0) with HGX B300 per four-year dollar?

## Method (fixed now)
* Evaluator: `search/evaluator.py` v2 at commit of this note (docs/S1_evaluator_design.md, "Evaluator v2"); design language
  = commodity memories (GDDR7, LPDDR5X, DDR5 RDIMM, SOCAMM2) and the custom DRAM die on UCIe-S or an interposer. No NAND,
  near-bank compute or gain cells (docs/device_level_v2_screen.md).
* OpenEvolve v0.4.1 (pinned, unedited; identity check in the run directory), proposer claude-opus-5-5 through `claude -p`
  with all tools disabled, at most 4 calls at once; Codex not allowed (OE_ALLOW_CODEX unset).
* Four islands seeded from `search/seeds/*.py` (v2): custom die on UCIe-S 0.738, GDDR7 24 × 16 × 6 GB 0.429, custom die on
  an interposer 0.399, LPDDR5X 0.129. MAP-Elites features: capacity per chassis and $ per GB/s (4 × 4 bins).
  **Migration every 25 generations** (EXP05 used 5 and its LPDDR5X island was overwritten by migrants).
* **Budget:** 600 iterations or 3 hours of wall time, whichever comes first (`OE_HOURS=3`); about 1.3M output tokens. Two
  evaluation workers (Mac cap: 4 workers in all).
* Analysis (tools/exp05_analyze.py adapted as tools/exp10_analyze.py): the top five distinct designs and the best design of
  each memory family are re-scored with `heldout()`: held-out workloads (Kimi K2, Qwen3.5-397B, gpt-oss-120b, DeepSeek-R1 at 20
  and 75 tok/s per user, V3.2 at 64k, R1 at 128k), price-only low and high vectors, a +50 % DRAM price shock, and launch-day
  attention (0.078, 0.162).

## What would count
* **Search adds value:** best score ≥ 1.10 × the best seed (≥ 0.812) and held-out-workload retention (best's held-out geometric
  mean ÷ best seed's held-out geometric mean, divided by the same ratio on the search set) ≥ 0.9.
* **Candidate for S3 (not yet a finding):** a design with score ≥ 1.0 and held-out-workload score ≥ 0.9. Any such design goes
  to S3 (fresh-agent feasibility review, novelty check, NRE) before the deck calls it a finding.
* **Diversity:** at least two memory families among the top ten distinct designs; otherwise the next run needs system-level
  widening first (two memory types per chip).
* Failures to report: lost proposals, exploits (designs at an envelope bound that score by a modelling gap), usage limits.

## Prior
Best about 0.85–0.95, again from the custom-die family, with more capacity per die for the 128k workload and less compute per
byte to fit the power rule; no design at 1.0. The GDDR7 island improves to about 0.5–0.6.

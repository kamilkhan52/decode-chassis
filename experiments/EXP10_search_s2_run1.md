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

## Result (2026-12-05 04:30 PT, session 9)

**Stopped early, and its winners rest on an evaluator gap.** The run was stopped at iteration 310 of 600 (about 1 h 50 min of
3 h) after the fresh-agent S3 review found that every leading design takes 281–313 GB/s from one DDR5-density DRAM die. *(Correction 2026-12-08: the run's archived top ten take 286–323 GB/s per die, `results/EXP10/analysis_v3_as_run.json` top10; 281–313 was the review's reading of the leaders at the time.)* The
envelope's own coupled-quantity rule caps a die at bank groups × column access / tCCD_L, about 51 GB/s for a DDR5-class
datapath; `search/device.py` checked only the activation limit (410 GB/s). Continuing would have spent proposals optimising
the gap. Proposals: 316 calls, 0 failures, 752k output tokens, no usage limit.

**As run (evaluator v3, `results/EXP10/analysis_v3_as_run.json`):**
* Best 1.396 (custom DRAM die: 13 chips × 32 dies, 313 GB/s per die, edge density 1.79 Tb/s/mm at the envelope top, 14.0 kW
  provisioned, not buildable under unfavourable inputs). Best seed 0.738 (the custom-die seed, itself at 256 GB/s per die).
* **Value test fails:** 1.89× the best seed, but held-out retention 0.83 (< 0.9): held-out 1.198 vs the seed's 0.764.
* S3 candidates existed (score ≥ 1.0, held-out ≥ 0.9), all from the custom-die family; none survives v4.
* **Diversity fails:** all top ten are custom die on a standard package (family counts over 80 distinct designs: custom
  standard 56, custom interposer 9, GDDR7 14, LPDDR5X 1).
* Exploit (the preregistered "failures to report"): the per-die bandwidth above. The search also pushed every other free
  parameter to the envelope edge (edge density 1.79, density 0.565, provisioned power 13.97–14.0 of 14 kW).

**Under evaluator v4 (post hoc):** every custom-die design of the run is inadmissible. The best admissible design is GDDR7
(30 Gb/s, 16 × 4 GB per chip, 32 chips, 323 FLOP/B, 12 lanes): **0.559**, buildable under unfavourable inputs, held-out
0.523. Against the best admissible seed (GDDR7, 0.429 / held-out 0.425) that is 1.30× with retention 0.945, so within the
GDDR7 family the search did add value. The prior (GDDR7 island 0.5–0.6) held; the custom-die prior did not apply.

**What follows.** The S3 re-optimisation of the custom-die family under v4 (`results/S3/reopt_v4`, a coarse sensitivity
grid) gives 0.73 as searched and **0.644** for a design buildable under unfavourable inputs at the typical edge density
(32 GDDR7-class custom dies of 120 GB/s per chip, 20 chips), 0.60 with mid package-yield/refresh/background adders, 0.51 with
a 2× custom-die premium, and **0.54 with mid NRE over 5,000 boxes** (GDDR7: 0.47). No admissible design reaches parity with
the B300 per four-year dollar on the search workloads. EXP11 (preregistered on v3, seeded from this run) is withdrawn; the
next search runs on v4 after the package floorplan and reach check the review also asked for.

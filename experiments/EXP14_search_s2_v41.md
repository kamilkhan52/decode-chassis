# EXP14: OpenEvolve search on evaluator v4.1 (S2 run 3; replaces the withdrawn EXP11)

Preregistered 2026-12-05 at 04:42:26 PT in `e08e069` (Claude Opus 5.5, session 9). OpenEvolve logged its start at
04:42:33 PT. The earlier 04:55 timestamp in this note was a transcription error. The preregistration commit pins
evaluator v4.1 (per-die column-path limit and package floorplan / link reach; `docs/S1_evaluator_design.md`).

## Question
With the two gaps closed that carried EXP10's winner, (1) can the search find a design that reaches parity with the HGX
B300 per four-year dollar (score ≥ 1.0) and survives held-out re-scoring, and (2) does a second memory type per chip (EXP11's
question) beat the best single-memory design?

## Method (fixed now)
* Evaluator v4.1 (unchanged during the run; any edit goes to a worktree, as the standing rule says). Design language as
  EXP10 plus `second_memory` / `placement` (v3) and the column-path and reach rules (v4, v4.1).
* OpenEvolve v0.4.1 (pinned, unedited), proposer claude-opus-5-5 via `claude -p`, all tools disabled, at most 4 calls at
  once, Codex not allowed. Prompt = search/run_search.py at this commit (which states the column-path rule).
* **Four islands**, seeded (scores under v4.1):
  1. `search/seeds/custom_dram_d2d.py`: custom DRAM die, GDDR7-class datapath, 20 chips × 32 dies (0.644, the S3 v4.1 grid's
     best design buildable under unfavourable inputs at typical edge density);
  2. `search/seeds/exp14/gddr7_exp10_best.py`: EXP10's best GDDR7 design (0.559);
  3. `search/seeds/two_memory/gddr7_lpddr5x.py` (0.251);
  4. `search/seeds/two_memory/custom_gddr7.py` (0.175, custom die updated to v4).
  LPDDR5X alone (0.129) and the interposer custom die (0.059; only one ring of dies fits within UCIe-A's 2 mm reach) are
  left out: both lost every earlier run, and four islands keep the budget per island equal to EXP10's.
  MAP-Elites features as EXP10; migration every 25 generations.
* **Budget:** 600 iterations or 3 hours, whichever first (`OE_HOURS=3`); two evaluation workers.
* Analysis: `tools/exp10_analyze.py results/EXP14 <four seeds>`; the best design overall, the best per family and the
  best two-memory design are re-scored with `heldout()`, and S3 (fresh-agent feasibility review, sensitivity, NRE) runs on
  any design with score ≥ 0.9.

## What would count
* **Search adds value:** best ≥ 1.10 × the best seed (≥ 0.708) with held-out retention ≥ 0.9.
* **Parity candidate (to S3, not yet a finding):** score ≥ 1.0 and held-out ≥ 0.9.
* **A second memory pays:** best two-memory design ≥ 1.05 × the best single-memory design of the run, with held-out
  retention ≥ 0.9 relative to it.
* **Diversity:** at least two memory families among the top ten distinct designs.
* Report exploits (designs at an envelope bound that score by a modelling gap), lost proposals and usage limits.

## Prior
Best 0.68–0.75 from the custom-die family (the S3 grid found 0.68 as searched with a coarse grid; the search can tune finer),
GDDR7 to about 0.6; no parity; a second memory does not pay (chip-level cost per GB/s, Plan 2.5). If the search finds
something far above 0.75, suspect another evaluator gap first.

## Follow-up feasibility audit (registered after the search, before the new re-scoring)
The as-run leader crossed 0.9, which triggers the S3 checks in the method. Preserve the as-run scores and original seeds at
`e08e069`. Re-score every distinct positive-score program from the last saved population on the candidate v4.2 evaluator
and re-rank using the new score. Keep geometry failures, and report the best surviving single- and two-memory candidates
on both search and held-out workloads. Check the final winner with each review correction enabled in isolation, under
typical standard-package link density, and with the existing S3 package cost and non-recurring engineering sensitivities.
Use only evaluated points from the existing search and already-running fixed sensitivity grid.

## Result

**No parity candidate.** The best layout that passed the updated package checks produced 0.7391× the HGX B300's decode
tokens per four-year dollar and 0.7128× on held-out workloads [model]. It delivers 0.322–0.450× B300's total decode
throughput per chassis across the four scored workloads, each at 35 output tokens/s per user. Including mid estimated
non-recurring design cost at 5,000 chassis reduces its value score to 0.593× [model and estimate].

Scores below use the final saved OpenEvolve population in `results/EXP14/openevolve/checkpoints/checkpoint_600`.
Model sources are `search/evaluator.py` and `search/device.py` at `e08e069` as run and `c3b1c4e` for v4.2.
The raw and corrected rankings are preserved in `results/EXP14/analysis.json` and `analysis_v42.json`.

| Preregistered check | As run on v4.1 [model] | Post-hoc re-score on v4.2 [model] |
|---|---|---|
| Search adds value | 0.9030 vs 0.6440 seed. Retention 1.070. Passes numerically. | 0.7391 vs 0.5591 best admissible original seed. Retention 1.030. The old custom seed was rejected. |
| Parity candidate | None. The leader's held-out score is 0.8154. | None. The leader's held-out score is 0.7128. |
| A second memory pays | 0.3331 vs 0.9030. Relative score 0.369, retention 1.159. Fails. | 0.3115 vs 0.7391. Relative score 0.422, retention 1.073. Fails. |
| Diversity | One family in the top ten. Fails. | Two families remain in the top ten after re-ranking. |

**Budget deviation.** Claude reached its usage limit at 05:25 PT [measured, `USAGE_LIMIT`, `run.log`,
`llm_calls.jsonl`]. OpenEvolve's iteration counter continued through all 600 slots. There were 171 successful proposer
calls, one call hit the limit, and 428 slots logged that the proposer had stopped. The last saved population retained
131 programs and 49 distinct positive-scoring designs. Re-scoring left 21 distinct positive-scoring designs.
The run had no Codex proposals.

### Which assumption carried the original leader

The winning proposal put 54 custom 18 Gb DRAM dies around each of 16 logic dies, using 120 GB/s per memory die.
Under v4.1 the link used the shortest radial distance to the logic die. Detouring toward the logic die from the
ends of a ring uses part of the link's length. At the proposed geometry the radial check alone accepts up to
60 dies. Counting lateral distance reduces that to 48, and reserving the SerDes edge further reduces it to 47.
The v4.2 DRAM-side interface footprint grows from 73.1 to 77.9 mm² total die area at mid inputs. Holding the original
radial geometry, that area increase alone still passes the 54-die design. All slot counts are properties of the
evaluator's ring model [model, `tools/exp14_package_ablation.py`, `results/EXP14/package_ablation.json`].
The public standard specifies reach from bump to connected bump. Its stacked standard-package modules may need
at least four signal routing layers [vendor spec]. [UCIe 1.1, §1.5 and §5.7.3.1](https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0011.pdf#page=179)

The previous session's independent hardware review examined the evaluator and an earlier leader. This session
applied its findings to the finished population and reproduced the failure of the final leader.
The review's scope and findings are preserved in `results/EXP14/feasibility_review.md`.

### How the surviving design changes under scrutiny

The best surviving layout uses 13 logic dies, each with 48 custom DRAM dies. Its mid-input chassis provisions
13.78 of 14 kW [model]. At the typical 0.9 Tb/s per mm link density, the same design needs a 1,053 mm² logic die,
above the 800 mm² evaluator limit. Under all unfavourable technology inputs it also exceeds that size limit.
Its power margin tolerates roughly 0.26 pJ extra link energy per payload bit after a mid standby allowance of
0.1 W per DRAM die [estimate]. There is no detailed bump-to-bump route, substrate cost quote, or thermal model for
this survivor. A similar design at 1.2 Tb/s per mm scores 0.729× [model, `analysis_v42.json`].

| Sensitivity [model unless marked] | Custom DRAM survivor | GDDR7 survivor |
|---|---:|---:|
| Base four-year value | 0.739 | 0.559 |
| High component-price scenario | 0.474 | 0.375 |
| Mid design cost at 5,000 chassis [estimate] | 0.593 | 0.474 |
| Same design cost plus a $300–$1,000 premium per large custom package [estimate] | 0.541–0.576 | — |

Source: `results/EXP14/s3_best_survivor.json`, `s3_best_gddr7.json`, `tools/s3_sensitivity.py`, and NRE estimates
in `docs/lit/H_nre_custom_chip_and_dram.md`. The chassis-only pre-2025 DRAM price scenario reaches 1.067× for the
survivor [model, `analysis_v42.json`]. This varies only chassis memory prices and carries no contemporaneous B300-price
estimate. The 32 Gb fixed-layout sensitivity grid reaches 0.416× at typical link density with unfavourable-input
feasibility [model, `results/S3/reopt_v42/summary.json`]. That grid uses coarser chip and memory counts than the search.
Its advanced-package points used a superseded link density and are inadmissible.

The closest published prior art already proposes native UCIe on a DRAM die. The project configuration applies that
interface to dozens of flat dies around a decode ASIC. Its distinctive claim would be the chassis economics, which
these runs have yet to establish. [On-Package Memory with UCIe](https://arxiv.org/abs/2510.06513)

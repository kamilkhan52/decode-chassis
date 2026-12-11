# EXP44 — OpenEvolve search on evaluator v5.6 (memory per compute chip), families compared through the AISim hook

Preregistered 2026-12-11 03:35 PT, Claude research worker (Opus 5.5), before any proposer call. Not launched in this
session (decision 2026-12-11: a fresh adversarial review of the EXP43 headline was running; launching first would let
the search exploit any rule the review changes, as EXP10 did with an unimplemented coupled rule). Launch at the start
of the next research session, after the review's corrections are applied and the seeds re-scored. If a correction
changes a v5.6 rule, record the evaluator commit and the re-scored seeds below as an amendment before launch.

## Question

EXP43 found by grid plus local refinement that tokens per four-year dollar rise with memory per compute chip
(HBM3E 0.997, HBM4 1.015, GDDR7 via chiplets 0.797 ÷ HGX B300 steady). (1) Does an LLM-guided search over the v5.6
design language improve any seeded family by at least 5% beyond the dense grid? (2) After the AISim serving check with
layout re-pick, which family leads, and does any design reach parity on real traffic?

## Setup

- **Evaluator v5.6** (`search/evaluator.py` at the launch commit), objective as in EXP35: geometric mean over the four
  search cases of decode tokens/s per four-year dollar, chassis ÷ HGX B300, at 35 tokens/s per user.
- **OpenEvolve v0.4.1 at `73448d7`**, pinned and unedited (`.venv-oe`), via `search/run_search.py` with the v5.6 system
  prompt (three new memory options, `logic_dies`, pin rates capped by `RATE_CAP`). Proposer: Claude Opus 5.5 through
  `claude -p` with all tools disabled, at most 4 calls at once. No Codex (`OE_ALLOW_CODEX` unset); no Fable routing.
- **Islands (one per seed, `search/seeds/v56/`)**, MAP-Elites niches 4 × 4 on capacity and price per unit bandwidth,
  migration every 25 iterations:

  | Island | Seed | v5.6 steady (EXP43) |
  |---|---|---:|
  | HBM3E | `a_hbm3e.py` (12 chips × 8 stacks, 64-lane torus) | 0.997 |
  | HBM4 | `b_hbm4.py` | 1.015 |
  | GDDR7 via chiplets, ≤ 32 devices | `c_gddr7_chiplets_32.py` | 0.70 |
  | GDDR7 via chiplets, 64 devices | `d_gddr7_chiplets_64.py` | 0.797 |
  | GDDR7 on the chip (G5 leader) | `e_gddr7_leader.py` | 0.4575 |

- **Hook** (`tools/g5_hook_watch.py`, detached): top 2 distinct designs per memory family after each checkpoint and on
  the final population; corrected = steady score × best-layout replay factor (EXP31/33 method, with the 2026-12-11
  capacity-bound fallback for layouts whose latency never binds before the trace ends).

## Budget and stopping rule

- One run, **at most 150 iterations or 1.2 wall hours**, 2 evaluator workers. The grid already covers the language
  densely, so the budget is small on purpose. Stops on the first Claude usage limit, the deadline, a `STOP` file for a
  confirmed evaluator fault, or the budget. In the nightly window the deadline must fall before 04:50 PT. No top-up
  under this ID after seeing results.
- Fewer than 60 completed proposer responses: descriptive only.
- Local: under 4 CPU-hours for the run plus under 3 CPU-hours of AISim for the hook [estimate]. Zero GPU.

## Tests

1. **Search value per family:** best v5.6 ≥ 1.05× the seed, with held-out retention ≥ 0.9.
2. **Family ruling (hook only):** a family leads if its best hook-corrected score ≥ 1.10× every other family's.
3. **Parity:** any design with hook-corrected ≥ 1.0 goes to held-out and price re-scoring (seller's margin 0.65 and
   0.75, high prices), a fresh-agent adversarial review and a novelty check before any claim.
4. **Exploit screen:** every top-10 design is checked against the review's findings (lanes, die edge, package area,
   board reach); a design that uses a parameter at an unvalidated bound is reported but not ranked.

## Prior [estimate]

The search finds at most +2–4% within families (EXP35 found +0.29% on a grid-covered language); HBM stays the steady
leader and the hook-corrected scores stay below 1.0 (HBM3E about 0.86–0.89, as EXP43's replays).

## Amendment 1 (2026-12-11 03:40 PT, before launch)

Evaluator v5.7 energy basis applied (EXP43 addendum B, finding 3). Seed scores on v5.7 (`results/EXP43/v57_energy_rescore.json`):
HBM3E 0.931, HBM4 0.939, chiplets ≤ 32 devices 0.638, chiplets 64 devices 0.724, G5 leader 0.420. Before launch the
remaining review rules (joint HBM + SerDes perimeter, pair rule for direct fabrics, 36 GB HBM4) go in, the seeds are
re-scored again, and the launch commit is recorded here. The hook also reports DeepSeek-R1 on traffic alone (finding 1).

## Amendment 2 (2026-12-11 03:47 PT, before launch)

Joint HBM + SerDes perimeter rule applied (v5.7 complete for findings 3 and 5; findings 6 and 8 still open). The v5.6 HBM
seeds are illegal under it, so the islands are seeded from `search/seeds/v57/` (v5.7 scores): HBM3E 0.909, HBM4 0.9836,
chiplets ≤ 32 devices 0.6375, chiplets 64 devices 0.7244, G5 leader 0.4201. Launch with `results/EXP44_launch.sh`
(hook in v5.7 mode, `HOOK_EVALUATOR=v5.7`, reporting R1 on traffic alone). The search prompt states the perimeter rule.

## Amendment 3 (2026-12-11 03:49 PT): launch

A 2-iteration smoke test into a scratch directory (two proposer calls, both answered; scores 0.8435 and 0) checked the
plumbing; it is not part of the run. Launched with `results/EXP44_launch.sh`, `OE_HOURS=0.85` (deadline about 04:40 PT,
before the 05:00 nightly stop), evaluator v5.7 at the launch commit (findings 3 and 5 in; findings 6 and 8 open and
handled by test 4's exploit screen: any top design using a 64-lane direct fabric is checked for cable pairs, and HBM4 at
24 GB stacks is flagged as an unannounced part).

## Result (2026-12-11 04:15 PT; hook on the final population still running)

The run stopped on its iteration budget: **150 successful proposer responses, 0 failures** [measured,
`results/EXP44/llm_calls.jsonl`], 161 programs, 36 distinct feasible designs (`tools/exp44_analyze.py` →
`results/EXP44/analysis.json`). Evaluator v5.7.

1. **Search value: no family passes** (≥ 1.05× seed). HBM4 0.9836 → 0.9922 (+0.9%; held out 0.891, retention 1.01;
   FLOP/byte 150 → 159); GDDR7 via chiplets > 32 devices 0.7244 → 0.744 (+2.7%; 4 GB devices, 324 FLOP/byte); ≤ 32
   devices +1.3%; GDDR7 on the chip +0.2%. HBM3E has no design in the final population: its seed was evicted from its
   MAP-Elites cell by an HBM4 proposal at iteration ~10 (niches are capacity and price per bandwidth, not memory type).
2. **Family ruling (hook, so far on the seeds at checkpoint 5):** four-model blend HBM4 0.901, HBM3E 0.756, chiplets
   0.669, GDDR7 0.489, so HBM4 "leads" by the preregistered rule (≥ 1.10×). **DeepSeek-R1 alone on real traffic reverses
   the order of the HBM pair: HBM3E 0.661, HBM4 0.586**, chiplets 0.550, GDDR7 0.469 [sim, `results/EXP44/hook/hook.jsonl`].
   The blend rewards HBM4 for Qwen3 and Llama, which were never replayed. Final-population replays are still running;
   the search bests differ from the seeds by < 3%, so the ruling is not expected to move. First search-best replay
   (checkpoint 150, 04:22): HBM4 iteration 147 (steady 0.9922) gives blend 0.860, **R1 on traffic 0.576**, below its seed's
   0.586.
3. **Parity: none** (best blend 0.901, best R1 on traffic 0.661). S4 is not triggered.
4. **Exploit screen:** every top-10 design uses a 64-lane torus (flagged). Review finding 6 found the pair count and the
   wrap link non-binding, so the flag does not change the ranking.

Prior: right (≤ +2–4% within families; no parity). The search confirms what the grid and v5.7 refinement found; the
language is exhausted at this level. Deviation: the HBM3E island lost its family (above).

### Addendum C: final-population replays (2026-12-11 04:50, Claude Opus 5.5)

All replays done [sim, AISim, `results/EXP44/hook/hook.jsonl`, 20 rows; `tools/exp44_analyze.py` rerun 04:44].
Search bests (checkpoint 150 and final population are the same designs) on DeepSeek-R1 real traffic: HBM4 iteration
147 **0.576** (blend 0.860), GDDR7 via chiplets **0.517 / 0.516** (blend 0.616), all *below* their seeds (0.586, 0.550).
HBM3E has no final-population design (evicted, above), so its seed's 0.661 stands as the best R1-on-traffic value.
GDDR7 on the chip: no final-population or checkpoint-150 entry could be replayed (`ValueError: grouped attention needs
attention data parallelism with >= 2 groups`: these layouts have a single attention group, which the AISim grouped
table does not support); its seed's 0.469 stands, and its steady value (0.41 for the final entry) is below the seed's
0.470, so nothing is lost. **Ruling unchanged:** R1 on traffic HBM3E 0.661, HBM4 0.586 (search best 0.576), chiplets
0.550, GDDR7 0.469; no parity. Deck slides 61 and 64 need no number change; slide 61's line "Replays of the final
population were still running" should read "final-population replays: no search best beats its seed on R1 traffic".

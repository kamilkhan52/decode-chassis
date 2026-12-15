# EXP69: design search with speculative decoding in the objective (evaluator v5.8), OpenEvolve

Preregistered 2026-12-13 01:21 PT (Claude Fable 5.2, research session), before the grid analysis below and before any proposer
call. Seen when this was written: the five EXP44 seeds and the older custom-memory seeds scored under the new objective (HBM3E
0.909 → 0.915, HBM4 0.984 → 0.749, GDDR7 via chiplets 0.72 → 0.74, custom memory 0.45), and the top four HBM3E rows of the first
2,933 grid rows. Nothing else.

## Why

Every earlier search (EXP05–EXP44) scored designs without speculative decoding for Qwen3 and Llama. The final report's numbers have
drafts on both sides (EXP53), and EXP68 found that the final HBM designs then lack compute per byte, a chip count that forms expert
groups of 2, 4 or 8 (or a switch), and, for HBM4, capacity. EXP54 part A re-scored the old grid on Qwen3 alone. No search has had
drafts in its objective.

## Objective: evaluator v5.8 (opt-in; default scoring stays v5.7, `tests/test_v58_spec_objective.py`)

`search/evaluator.py` with `DC_OBJECTIVE=spec69` (`enable_spec()`): the v5.7 score (geometric mean over DeepSeek-R1, Qwen3-235B,
Llama-3.1-70B at 8k in / 1k out and DeepSeek-V3.2 at 128k, chassis ÷ HGX B300 tokens per four-year dollar, 35 tok/s per user,
reference setting, busiest-group term, every v5.7 rule) with one change: **Qwen3 and Llama may use draft depths 0–3 on both sides**
(EAGLE-style head on the multi-token-prediction path), acceptance per position α = 0.6 for Qwen3 and 0.708 for Llama (EXP53's
central values), the best depth per layout. DeepSeek keeps its fitted multi-token prediction (α 0.708). The B300 references with
drafts are precomputed by `tools/exp69_refs.py` → `results/EXP69/gpu_ref_spec.json` with EXP53's GPU-favourable rules (Qwen3: model
with drafts × R1's measured ÷ model factor 1.546; Llama: best of three fits with drafts × the same factor); a missing reference
scores 0, never a recomputation inside a worker.

**The ranking does not depend on the B300 references.** The score is a product of per-workload ratios, so any change to a
reference (Qwen factor 1.33 instead of 1.546, the Llama calibration) multiplies every design's score by the same constant
(`test_ranking_does_not_depend_on_the_gpu_reference`). The search therefore uses the GPU-favourable bound; the report restates the
winners at the other references afterwards. The memory-efficiency assumption stays 0.62 for the chassis (0.76 as a reporting
sensitivity only, EXP68).

## Stage 0 (this session, plain grids, not a search): `tools/exp69_grid.py`

- `known`: every v5.7-feasible design of `results/PHASE7/pareto_v57.jsonl` with a v5.7 score ≥ 0.3 (17,342 designs).
- `ext`: HBM designs the EXP43 grid left out: full-mesh groups and 2-D mesh, every chip count 2–16, 5 and 7 stacks, 64 lanes.

Predictions (fixed now):
- **P1, matched memory.** With drafts a step emits 1.6–2.6 tokens per sequence, so at 35 tok/s per user it may last 46–73 ms instead
  of 28.6 ms; every resident byte (weights and KV) is still read once per step. The memory that is neither short of capacity nor of
  bandwidth holds about (read time × attained bandwidth) bytes, so the best capacity per unit of bandwidth should rise by about the
  same factor as the step. Predicted: the HBM order reverses (HBM3E above HBM4; already seen on the seeds); the best HBM4 design
  uses 36 GB stacks (17.6 GB per TB/s, not 11.7); the best HBM3E design stays at 23–35 GB per TB/s; the best GDDR7-via-chiplets
  design moves to 4 or 6 GB devices (36–54 GB per TB/s). Refuted if the best HBM4 design keeps 24 GB stacks and the HBM order does
  not reverse on the full grid.
- **P2, EXP68's levers per dollar.** EXP68 measured tokens per TB/s, not per dollar. Predicted: 8 chips on a switch does not beat
  the best torus design by 5 % (the switch costs more than it returns); a full mesh of 8 chips may (uncertain, 50 %); the best HBM4
  compute per byte rises from 150 to 200–300.
- **P3.** The best grid design stays below 1.0 at these references (0.92–0.97).

## Stage 1: OpenEvolve on the v5.7 design language with the v5.8 objective

No new hardware rule: the language, envelope and every coupled rule are v5.7's, so nothing unreviewed can be exploited. What is
new for the search is the objective and the regions no grid covered: the custom memory die's own parameters (capacity, density,
bandwidth per die, link) under an objective that now rewards capacity per unit of bandwidth, two-memory chips, and mixed fabrics.

- OpenEvolve v0.4.1 at `73448d7`, pinned and unedited (`.venv-oe`), `search/run_search.py` with a run-specific prompt paragraph
  (`search/prompts/exp69_extra.txt`: the objective, what EXP68 and stage 0 found). Proposer: Claude Opus 5.5 through `claude -p`,
  all tools disabled, at most 4 calls at once. No Codex, no Fable routing.
- Islands, one per seed (`search/seeds/exp69/`, fixed after stage 0 and recorded in an amendment before launch): the stage-0 best
  HBM3E, HBM4 and GDDR7-via-chiplets designs; the best `ext` design if it beats its family's `known` best; the best legal
  custom-memory design (`g5/b_custom_1x2_40x16`); a custom-memory seed with a dense DDR5-class die (51.2 GB/s per die, more GB per
  TB/s), the matched-memory idea inside the custom family.
- MAP-Elites niches: memory family (8) × capacity per unit bandwidth (4, 3–300 GB per TB/s, log) × compute per byte (4, 50–800,
  log): EXP68's two levers, and a family dimension so that no family is evicted as HBM3E was in EXP44. Migration every 25.
- **Budget:** one run, at most 200 iterations or 1.5 wall hours, deadline no later than 04:30 PT, 2 evaluator workers. Stops on the
  first Claude usage limit, the deadline, a `STOP` file, or the budget. No top-up under this ID. Fewer than 60 completed proposer
  responses: descriptive only. Under 3 CPU-hours [estimate], zero GPU.

Tests:
1. **Search value:** a family's best ≥ 1.03× its stage-0 grid best (custom memory: ≥ 1.03× its seed), with held-out retention ≥ 0.9
   (`tools/exp69_heldout.py`: α 0.5 / 0.7 / 0.8 for Qwen3 and 0.6 / 0.8 for Llama on both sides, the two Bailian window lengths,
   50 tok/s per user, the v5.7 held-out workloads and price vectors).
2. **Parity:** any design ≥ 1.0 goes to held-out re-scoring, an AISim replay by EXP54 part B's method (traffic factor × steady with
   drafts), a fresh-agent adversarial review and a novelty check before any claim (S3).
3. **Matched memory in the custom family:** the custom-memory best has more capacity per unit of bandwidth than its seed (18.8 GB per
   TB/s) and beats it by ≥ 5 %; otherwise the idea does not carry over to the custom die (its cost or its package limits it).
4. **Exploit screen:** every top-10 design is checked against the review lists (EXP29–33 R1–R7, EXP43 findings 1–8); a design that
   sits at an unvalidated bound is reported, not ranked.

Prior [estimate]: stage 1 finds ≤ +3 % in the HBM and GDDR7 families (the grids are dense), +5–15 % in custom memory (its seeds
were tuned for the old objective) but custom memory stays below 0.6 and HBM3E leads; no parity.

## Stage 2 (design only; not run under this note without an amendment)

If the stage-1 leaders are limited by KV capacity on at least two of the four workloads, the next language change is **HBM for the
weights plus a second, capacity-matched memory for the KV cache on the same chip** (today `second_memory` is refused with in-package
memory). Rules it needs before any search: the joint perimeter rule must count the second memory's interfaces, die growth and board
area as for commodity chips, the KV read rate limited by the second memory's own bandwidth, one test per rule, and a fresh-agent
review of the rule set before launch.

## Stage 0 result (2026-12-13 01:41 PT) [model; plain grids]

Runs: `tools/exp69_grid.py known` (17,342 designs, all scored), `ext` (stopped after its priority part: all 40,314 designs with
64 lanes or a full mesh, plus 1,561 others; 6,643 feasible; the remaining 47k low-lane variants were not scored, a recorded cut to
free the cores for stage 1), `tools/exp69_custom_grid.py` (1,536 custom-memory designs, 408 feasible), analysis
`tools/exp69_analyze_grid.py` → `results/EXP69/stage0.json`. About 0.9 CPU-hour. Scores are chassis ÷ HGX B300 tokens per
four-year dollar, geometric mean of the four workloads, drafts on both sides, GPU-favourable references.

| Family | Best without drafts in the objective (v5.7) | The same design with drafts (v5.8) | Best with drafts (v5.8) |
|---|---|---|---|
| HBM3E per chip | 0.909 (9 chips × 8 stacks, torus) | 0.915 | **0.929**: 8 chips × 8 stacks of 24 GB, 300 FLOP/byte, full mesh of 8, two logic dies, $135k (R1 0.75, Qwen3 1.03, Llama 1.04, V3.2 at 128k 0.93) |
| HBM4 per chip | 0.984 (9 × 7 stacks, 150 FLOP/byte, torus) | 0.749 | 0.807: 8 chips × 6 stacks, 200 FLOP/byte, full mesh |
| GDDR7 via chiplets | 0.724 (9 × 64 devices of 3 GB) | 0.742 | 0.742 (the same design) |
| GDDR7 on the chip | 0.441 | 0.465 | 0.477 |
| Custom memory die | 0.460 (18 Gb die, 120 GB/s) | 0.456 | 0.456; dense 16 Gb die at 51.2 GB/s: 0.409 → 0.448 |

Against the predictions:
- **P1 (matched memory): supported across families, not within them.** The HBM order reverses (HBM3E 0.929, HBM4 0.807; HBM4 led
  0.984 to 0.909 without drafts): the leader moves from 11.7 to 23.4 GB per TB/s, as predicted. Inside each family the capacity
  lever does not pay per dollar: the best HBM4 design keeps 24 GB stacks (36 GB: 0.79), the best HBM3E with 36 GB stacks scores
  0.906, and GDDR7 via chiplets keeps 3 GB devices (4 GB: 0.68, 6 GB: 0.67). By the stated rule P1 is not refuted (the order
  reversed), but two of its four sub-predictions failed: more capacity per stack costs more than the longer step returns.
  In the custom family the same direction shows (dense dies gain 9–32 %, the fast die loses 1–4 %) without changing the leader.
- **P2: right on the switch and on HBM4 compute, wrong on the size of the full-mesh gain.** 8 chips on a switch scores 0.78
  (HBM3E) against the 9-chip torus's 0.915. A full mesh of 8 (seven 9-lane links per chip, no switch) gives +1.5 % for HBM3E and
  +4.6 % for HBM4 over the best torus, below the 5 % I gave even odds. HBM4's best compute per byte rises from 150 to 200.
- **P3: right.** Best 0.929; no design reaches 1.0 at these references. On Qwen3 and Llama the leader is at 1.03–1.04.
- **Stage 2 gate (free-capacity bound, `build_design` with the leader's capacity raised at no cost):** +25 % capacity gives Llama
  +2.6 % and the 128k workload +19 %; +100 % gives +53 % on the 128k workload only, so at most +11 % on the score with free
  capacity and about +7 % at +50 %. A second KV memory would have to be nearly free to matter; **stage 2 is dropped**.

## Amendment 1 (2026-12-13 01:41 PT, before launch): seeds and launch

Seven islands (`tools/exp69_seeds.py` → `search/seeds/exp69/`, `results/EXP69/seeds.json`; both HBM families' extension-grid
bests beat their known bests, so each gets an island): HBM3E torus 0.9154, HBM4 torus 0.7717, GDDR7 via chiplets 0.7419, HBM3E
full mesh 0.9288, HBM4 full mesh 0.807, custom 1×2 0.453, custom dense die 0.4475. Test 1's baselines are the stage-0 bests
(HBM3E 0.9288, HBM4 0.807, chiplets 0.7419, custom 0.4558). A 2-iteration smoke test in a scratch directory (two proposer calls,
both answered, seven islands, niche features present) checked the plumbing; it is not part of the run. Full test suite: 255 pass.
Launch with `results/EXP69_launch.sh` (run directory `results/EXP69/run`), `OE_HOURS=1.4`, evaluator at the launch commit.
Exploit screen in advance: the full-mesh seeds use 63 of 64 lanes per chip over seven links, inside the lane and reach rules that
EXP43's review checked for 64-lane direct fabrics (finding 6).

## Amendment 2 (2026-12-13 01:43 PT): launch fault, relaunch

The first launch (01:41:30) ran with the wrong settings: the launch script exported them in its own shell, but a tmux server was
already running (the grid sessions), and a new session takes the server's environment. The workers therefore scored with the v5.7
objective, the default four-hour deadline, migration every 5 and no run-specific prompt. Seen at 01:42 when checkpoint 5 reported
0.9646 for an HBM4 design whose v5.8 score is 0.7685 (its grid row). Stopped at 01:43 after 12 proposer calls; directory kept as
`results/EXP69/run_fault_0141`; nothing from it is used. This is a plumbing fault, not a restart after seeing results: no v5.8
search result existed. Fix: the settings are passed inside the tmux command, and `search/run_search.py` now writes
`settings.json` into the run directory. Relaunched 01:43:12 with `OE_HOURS=1.35` (deadline about 03:04), same seeds, same
budget; `results/EXP69/run/settings.json` shows the preregistered settings. The smoke test had not caught this because it ran
without tmux.

## Amendment 3 (2026-12-13 01:53 PT): the fresh review of stage 0, and a priced stage-2 gate (written before either is computed)

Fresh review (Fable 5.2, `results/EXP69/review_stage0_2026-12-13.md`): **stands with changes**; the objective is symmetric or
GPU-favourable and both headline scores reproduce. Changes it requires, all accepted:
- **M1 (grid step in compute per byte).** The grids stepped 300 → 400 FLOP/byte; the leader keeps improving to the 1,400 W
  package rule near 380. So "0.929" is the best grid point, not the best design, and test 1's baselines are too easy (the search's
  0.9635 at checkpoint 40 is the same design at 360 FLOP/byte). **Test 1 is judged against a refined plain grid**
  (`tools/exp69_refine.py fpb`: the 40 best designs per family, 100–600 FLOP/byte in steps of 10; started 01:51, before the search
  ends). The 1.03 threshold and the retention rule stay.
- **M4.** The "without drafts" column used the old grid only; `tools/exp69_refine.py v57ext` scores the extension grid under v5.7
  so both columns cover one population.
- **M3.** The full mesh's lead rests on one cable price for every length and an ideal pairwise shuffle; `tools/exp69_checks.py`
  (`mesh`) records where it reverses. The family is reported as "HBM3E, 8–9 chips on a direct fabric" until a routed check.
  Amendment 1's sentence about EXP43 finding 6 was wrong: that finding checked the 9-chip torus, not a 63-lane full mesh.
- **M2.** "Stage 2 is dropped" did not follow: the preregistered trigger is met (Llama and the 128k workload are KV-limited on
  the leaders), the bound is larger on the new leaders, and no option was priced. `tools/exp69_checks.py` (`gate`) is the
  committed version of the bound. **Stage 2 is deferred to a priced gate, defined now:**
  - Designs: the refined HBM3E full-mesh leader, the refined HBM3E torus leader and the refined HBM4 full-mesh leader, each
    with a second memory that is used **only** for DeepSeek-V3.2's latent rows (per workload the better of "use the pool" and
    "ignore it"; its price, power, die area and die edge are always paid): LPDDR5X (8–32 channels of 8 or 16 GB), SOCAMM2
    (1–4 modules of 96–256 GB), DDR5 RDIMM (1–4 channels of 64 or 128 GB), or a NAND tier (low-latency SLC or pSLC, 2–8
    channels × 4–8 dies, the EXP09 model with its lifetime rule); the main memory keeps its stacks or gives up one or two.
  - Rules beyond v5.7: the joint perimeter rule also counts the second memory's (or the NAND channels') die edge; everything
    else (die growth, board area, provisioning power, package power, prices) is the existing two-memory and NAND code.
    Tool-level only (`tools/exp69_stage2_priced.py`); the search language is not changed.
  - Decision: if the best priced variant scores ≥ 1.03× its own base leader, the language change (rules, one test per rule,
    fresh review, then a search) is the next work unit; otherwise stage 2 is dropped with these numbers.
  - Prior: DRAM second memory +0–2 % (the review's break-even is about $28 per GB against $17–24 in the inputs); NAND ≤ 0
    (EXP09: scattered-read rate binds).
- Minors m1–m8 are applied in the corrected result section below once the refined grids are in.

## Stage 1 result (2026-12-13 04:40 PT, Opus 5.5) [model; OpenEvolve run + refined plain grids]

The run (`results/EXP69/run`) stopped on the first Claude usage limit at 01:55 PT, 12 minutes after launch: 83 proposer calls,
**78 completed** (≥ 60, so the tests apply), 67 programs, 36 distinct feasible designs. The refined grids of Amendment 3
(`grid_fpb.jsonl`, 7,931 designs; `grid_v57ext.jsonl`, 6,643) finished at 02:15; `tools/exp69_analyze_refine.py` →
`results/EXP69/refined.json`, `leaders.json`; `tools/exp69_analyze_run.py` → `results/EXP69/analysis.json`.

- **Refined grid leaders (v5.8, speculation on both sides):** HBM3E **0.971** (8 chips × 8 stacks of 24 GB, 380 FLOP/byte,
  full mesh of 8, package 1,379 W; R1 0.86, Qwen3 1.01, Llama 1.08, V3.2 128k 0.94; the 9-chip torus at the same settings 0.945);
  HBM4 0.818 (6 stacks, 210 FLOP/byte); GDDR7 via chiplets 0.764; plain GDDR7 0.487; custom memory 0.466. Without drafts (v5.7) on
  the same population HBM4 still leads (1.024 against HBM3E 0.912): the family order flips with speculation, as at stage 0.
- **Test 1 (search value): fails in every family.** The search's best HBM3E design (0.971, iteration 60) is the same design as the
  refined grid's best: gain 1.00× against the refined grid (1.045× against the coarse stage-0 grid, which M1 ruled too easy).
  HBM4, GDDR7 via chiplets: the search did not improve on its seed (1.00×); custom memory 0.994× its seed; plain GDDR7 not visited.
- **Test 2 (parity):** no design ≥ 1.0. Nothing goes to S3.
- **Test 3 (matched memory in the custom family):** fails (18.8 GB per TB/s, the seed's; 0.994×).
- **Test 4 (exploit screen):** all of the top 10 are HBM3E full-mesh designs flagged "direct fabric with more than 32 lanes"
  (Amendment 3 M3: one cable price per length, ideal pairwise shuffle). They are reported, not ranked, until the routed mesh check.
- **Held-out retention reads 0.41: explained (04:37 PT).** Every HBM3E full-mesh design above 330 FLOP/byte is infeasible under the
  "all inputs unfavourable" held-out set (die 1,351 mm² at 340 → 1,482 mm² at 380 against the 1,333 mm² limit there), so that set
  scores zero and the geometric mean collapses (held-out mean 0.38 vs 0.89–0.91 at 300–330). The search and the refined grid climb
  compute per byte to the nominal die/package bound; the gain from 330 to 380 is 2.4 % (0.9487 → 0.971). **The robust leader is
  330 FLOP/byte: 0.949 under v5.8, feasible under unfavourable inputs (0.54 there), held-out mean 0.907** (retention against the
  300 FLOP/byte stage-0 best 0.907/0.949 ÷ 0.889/0.929 = 1.00). Quote 0.95 for HBM3E, 8 chips on a full mesh; 0.971 only as "at the
  nominal die bound" [model, `results/EXP69/fpb_unfav_check.json`].
- Prior was "≤ +3 % in the HBM families, no parity": consistent. **Reading:** under speculation the best design in the v5.7 language
  is HBM3E, 8–9 chips on a direct fabric, at about 0.95 (robust; 0.97 at the nominal die bound) of the B300's tokens per four-year dollar at GPU-favourable references
  (margin 0.5); the search found nothing a dense grid misses. No top-up under this ID (preregistered).
- Compute: run < 0.5 CPU-h; refine grids + analysis ≈ 1 CPU-h [estimate from wall time]. 0 GPU.

## Stage 2 priced gate (2026-12-13 04:40 PT, Opus 5.5) [model; `tools/exp69_stage2_priced.py` → `results/EXP69/stage2_priced.json`]

Run as defined in Amendment 3 (bases from `leaders.json`: the refined HBM3E full mesh and torus at 380 FLOP/byte, the HBM4 full mesh
at 210; 342 variants each, 219–263 feasible). **Every best variant scores below its base:** HBM3E mesh 0.971 → best second memory
0.949 (LPDDR5X 4 × 8 GB, −2.3 %), best NAND 0.961 (low-latency SLC, 2 channels × 4 dies, −1.0 %); HBM3E torus 0.945 → 0.907 / 0.935
(−4.0 % / −1.0 %); HBM4 mesh 0.818 → 0.815 / 0.810 (−0.3 % / −0.9 %). In no case does a workload use the pool except HBM4 on
V3.2 128k. **Decision (preregistered rule, best variant ≥ 1.03× base): stage 2 is dropped with these numbers.** Prior (DRAM +0–2 %,
NAND ≤ 0) was slightly optimistic for DRAM. Caveat: the HBM3E bases sit at the nominal die bound (above 330 FLOP/byte, see stage 1),
so any added die edge costs them compute per byte; the HBM4 base is not at that bound and also loses, so the conclusion does not
rest on the bound. Compute 0.05 CPU-h.

## Full mesh check (Amendment 3 M3; 2026-12-13 04:41 PT) [model; `tools/exp69_checks.py` → `results/EXP69/checks.json`]

On the refined leaders the full mesh of 8 leads the 9-chip torus by 2.7 % (HBM3E 0.971 vs 0.945) and 3.2 % (HBM4 0.818 vs 0.793).
The lead **reverses** when every direct lane-link costs about 1.7× the modelled 0.9 m cable (HBM3E: ×1.5 → 0.951, ×2 → 0.932;
HBM4 about ×1.85) or when the full mesh's pairwise shuffle bandwidth is derated to about 0.87 (HBM3E: 0.9 → 0.957, 0.8 → 0.940;
HBM4 about 0.77). It holds at every lane count from 28 to 64. Both margins are thin against the unknowns (routed cable lengths,
retimers, no path diversity), so the family stays reported as **"HBM3E, 8–9 chips on a direct fabric, 0.945–0.95"** (torus or
robust-mesh), not as a full-mesh win, until a routed check. The free-capacity bound for a second memory is negative at every
setting tested (−39 % to −84 %), consistent with the priced gate.

## Close-out correction: the robust range (2026-12-13 04:44 PT, Opus 5.5) [model; `tools/exp69_torus330.py` → `results/EXP69/torus_330_check.json`]

The quoted range "0.945–0.95" mixed the torus at the die bound (380 FLOP/byte, 0.945) with the mesh at the robust setting (330,
0.949). At the robust 330 FLOP/byte the 9-chip torus scores **0.930** (300: 0.915; 380: 0.945) and the full mesh of 8 **0.949**, so
the mesh leads by 2.0 % there. **Corrected reading: HBM3E, 8–9 chips on a direct fabric, 0.93–0.95 of the B300's tokens per
four-year dollar (robust, 330 FLOP/byte; GPU-favourable references, margin 0.5)**; 0.97 only at the nominal die bound. The mesh
reversal thresholds above were computed at 380 and are slightly looser at 330 (lead 2.0 % instead of 2.7 %). The AISim replay
(next step) uses the 330 settings for both fabrics.

## Amendment 4 (2026-12-13 04:45 PT, before any replay): AISim replay of the robust leaders (preregistration)

Question: does the robust HBM3E family hold its model ratio under real traffic? Designs: `leaders.json` HBM3E mesh and torus with
flop_per_byte = 330 (v5.8: 0.949 / 0.930). Method: EXP54 part B (`tools/exp54_partB.py`) unchanged except the design list and the
proxy (the v5.8 per-model ratio from `torus_330_check`-style scoring): table built as the HBM4 seed's (EXP45 arm C,
`F.serving_slowest`, slowest mode; `single_stage=True` fallback if AISim refuses, EXP62), EXP51 cells (steady-window p99 TTFT ≤
2 s, 24k Bailian windows) for Qwen3; Llama and R1 by EXP62's runners (`tools/exp62_other_models.py`). Applied = v5.8 ratio ×
(design traffic factor ÷ seed factor). Unique table stems per work dir; delete prediction.json after each run (disk).
Expected: traffic factor within ±5 % of the HBM4 seed's, so the applied ratios stay 0.88–1.0 on Qwen3 and below 1 on R1.
Supports "HBM3E ≈ 0.93–0.95 under real traffic" if every applied ratio is within 5 % of its v5.8 ratio; refutes (needs a
correction on the deck and in the report) if any falls more than 10 % below. A design is a "match" on a model only at ≥ 1.0 on
both windows at the primary reference, as EXP54. Full-mesh caveat: if `fullmesh_groups` cannot be expressed in the AISim
provider, replay the torus only and say so. Budget < 2 CPU-h, 0 GPU.

## Close-out review (fresh Opus 5.5, 2026-12-13 04:45 PT): stands with changes — applied here
Review: `results/EXP69/review_closeout_2026-12-13.md`. Tests 1–3, no parity and the stage-2 drop stand. Changes:
1. (major) Robust range is 0.93–0.95, not 0.945–0.95: already corrected above ("Close-out correction").
2. (major) **The "free-capacity bound … negative (−39 % to −84 %)" sentence in the mesh check is wrong as labelled.** Those numbers
   are the free *slow pool* placements. Extra per-chip capacity at no cost is *positive*: HBM3E torus (380) 0.945 → 0.997 at 1.25×,
   1.029 at 1.5×, 1.069 at 2×; the mesh 1.027 at 1.25×, 1.063 at 1.5× (`checks.json` gate.free_capacity). Almost all of it is
   DeepSeek-V3.2 at 128k (+19 % to +57 %) and Llama (+4 %); R1 and Qwen3 gain nothing. So capacity is the largest lever left, but
   only if it comes nearly free: priced 36 GB stacks (stage 0) and every priced second tier (stage 2) lose. Read the parity
   crossing at 1.25–1.5× free capacity as an upper bound, not a design.
3. (minor) Shuffle-derate reversal is about 0.83 (not 0.87); cable-price reversal about 1.66× stands.
4. (minor) Stage 2: the best NAND variants do use the pool on V3, Qwen3 and Llama (`stage2_priced.json` pool_used); they still lose.
5. (minor) HBM4 test 1: the search's best (0.807, its seed) is 0.987× the refined grid's 0.818, not 1.00×.
6. (minor) The mesh check was at 380; at 330 the mesh lead is 2.0 %, so the reversal points sit closer (≈1.5× cable price).
Corrected family reading for the deck and report: **HBM3E, 8–9 chips on a direct fabric, 0.93–0.95 (330 FLOP/byte); parity only
with nearly free extra capacity, driven by long-context V3.2.**

## Replay result, part 1: 9-chip torus at 330 FLOP/byte (2026-12-13 04:49 PT, Opus 5.5) [sim, AISim × model; `tools/exp69_replay.py` → `results/EXP69/partB.json` (renamed `replay.json` when the mesh finishes)]
Qwen3-235B, Bailian windows, EXP51 cells, table built as the HBM4 seed's (1.30 TB of KV room per replica, last batch row 1,416:
no edge). Both windows qualify (window share 0.71–0.75).

| Window | Trace / synthetic goodput (tok/s) | Own traffic factor (seed 0.900 / 0.889) | Factor ÷ seed | v5.8 Qwen3 ratio | Applied |
|---|---|---|---|---|---|
| chat (bltraceA) | 25,087 / 32,448 | 0.773 | 0.860 | 0.945 | **0.81** |
| coding (blcoder) | 15,624 / 19,163 | 0.815 | 0.917 | 0.945 | **0.87** |

**Against Amendment 4's rule this refutes "the HBM3E torus holds its model ratio under real traffic" on chat (−14 %, past the 10 %
line) and is in between on coding (−8 %).** The HBM4 designs of EXP54 part B lost only 2–3 % against the same seed (factors
0.869 / 0.873). Prior (±5 %) was wrong. Not yet known why HBM3E loses more: candidates are the larger table concurrency (AISim
selects 719–928 on chat against a modelled operating point of 356 per replica) and longer queueing at bursts with the same
28.6 ms per-token limit. The full-mesh replay is still running (tmux `exp69r`). Until it is diagnosed, the deck and report
should quote the HBM3E family as **0.93–0.95 as modelled, about 0.81–0.87 on Qwen3 under replayed traffic (torus)**.
Method caveat (04:50): EXP54's proxy included the HBM4 seed's traffic adjustment, which is why it multiplied by (design factor ÷
seed factor). Here the proxy is the raw v5.8 Qwen3 ratio; if v5.8 already contains a different traffic adjustment (or none), the
absolute applied numbers need re-basing. The relative loss against HBM4 (factor ratio 0.86 / 0.92) does not depend on this.

## Replay result, part 2: full mesh of 8 at 330 FLOP/byte (2026-12-13 04:53 PT) [sim, AISim × model; `results/EXP69/replay.json`]
AISim accepts the full-mesh layout. Chat: 26,883 / 36,098 tok/s (factor 0.745, ÷ seed 0.828), applied **0.85** from a v5.8 Qwen3
ratio of 1.025; coding: 15,025 / 19,044 (0.789, ÷ seed 0.888), applied **0.91**. Both qualify (window share 0.71–0.74).
**The model's mesh lead does not appear in AISim:** synthetic goodput is +11 % over the torus on chat but −0.6 % on coding (model:
+8 % on Qwen3), and the mesh loses more to real traffic than the torus. Both HBM3E designs refute "holds under real traffic" on chat
(−14 % to −17 %) and come within 8–11 % on coding. Reading until diagnosed (same method caveat as part 1): **HBM3E, 8–9 chips,
0.93–0.95 as modelled; 0.81–0.91 on Qwen3 under replayed traffic; the full mesh is not shown to beat the torus.** Compute ≈ 0.3 CPU-h.

## Correction to both replay results (2026-12-13 23:28 PT, EXP70 after its fresh review) — read this instead of the "applied" numbers above
`experiments/EXP70_hbm3e_traffic_factor_diagnosis.md` ("After the fresh review"): (1) the torus table replayed here equals the
EXP45 HBM3E seed's below batch 1,416 (no drafts in the table, so 330 against 380 FLOP/byte changes nothing that is reached);
(2) "applied" divided by the HBM4 seed's traffic factor where the B300's belongs, and used the 8k / 1k ratio with the
busiest-group term on where the window-length ratio with the term off belongs. Corrected, Qwen3, GPU-favourable reference:
share of the modelled ratio kept under traffic 0.89–0.98 on tables without drafts, 0.98–1.0 with drafts in the tables; per
four-year $ against the B300 **torus 0.76–0.81 chat / 0.94–1.00 coding, mesh 0.78–0.86 / 0.99–1.08** (chat is low because of
its short requests: steady at chat lengths is 0.82 / 0.88, not 0.945 / 1.025). Against Amendment 4's rule (share kept): torus
in between on chat (−7.5 %, AISim B300 basis) and supported on coding (−3.6 %); mesh refuted on chat by 0.9 points (−10.9 %) on the
no-draft AISim-B300 basis, in between on the table basis (−5.5 %); with drafts in the tables both are supported on chat (−1 to −2 %).
HBM3E's lead over HBM4 rests on coding and the four-workload score; on Qwen3 chat they tie.

## Addendum 3, preregistered 2026-12-15 04:20 PT: the HBM3E winners at the central Qwen3 and Llama references (deck round 39)
**Question.** EXP69's 0.93–0.95 (HBM3E torus of 9 / full mesh of 8 at 330 FLOP/byte) uses v5.8's GPU-favourable B300
references for Qwen3 and Llama (each × R1's measured ÷ model factor, 1.546 at 35 tok/s per user). The project's central
references are EXP57's Qwen-family factor (1.3256 in the measured layout) and EXP52's C_trt Llama reference (Llama-calibrated
TRT fit, no borrowed factor). What are the four-workload scores at those, and does either winner reach 1.0?
**Method** (`tools/exp69_alt_refs.py`, model only, < 0.01 CPU-h): score both designs under v5.8 with the stored references, then
(a) Qwen3 reference × 1.3256 / 1.5458 (both terms of the GPU-favourable max scale by the same factor); (b) Llama reference
recomputed as max(C_trt with drafts at α 0.708, C_trt without drafts), factor 1, same `best_at_target` call as `exp69_refs.py`;
(c) both. Ratios on other workloads are unchanged; the score is the geometric mean of the four.
**Reading rule.** If (c) ≥ 1.0 for a design, the deck says "about parity at the central references, short of it at the
GPU-favourable bound" (a win still needs the bound ≥ 1, Decisions 12 Dec 03:13); if (c) < 1.0, "short of parity at both".
Expected (reviewer estimate, round 39): (a) ≈ 0.97–0.99.

### Result (2026-12-15 04:16 PT) [model, `results/EXP69/alt_refs.json`, `tools/exp69_alt_refs.py`]
| design (330 FLOP/byte) | stored (GPU-favourable) | Qwen3 central (×1.3256) | Llama central (C_trt) | both central |
|---|---|---|---|---|
| HBM3E full mesh of 8 | 0.949 | **0.986** (Qwen3 1.02 → 1.19) | 1.058 (Llama 1.06 → 1.64) | **1.099** |
| HBM3E 9-chip torus | 0.930 | **0.967** (Qwen3 0.95 → 1.10) | 1.037 (Llama 1.08 → 1.67) | **1.078** |

R1 (0.76–0.79) and V3.2 at 128k (0.94–0.96) are unchanged. Both changes are exact constants on every design: the Qwen3 one
multiplies the score by (1.5458 / 1.3256)^¼ = 1.039, the Llama one by 1.5458^¼ = 1.115 (C_trt is the stored reference ÷ R1's factor,
the no-draft term never binds), so the family ranking and the margins between families do not change. The reviewer's estimate
(0.97–0.99) holds. **Reading (by the rule above): about parity at the central references (1.08–1.10 as modelled; 0.97–0.99 with
only the Qwen3 reference central), short of parity at the GPU-favourable bound (0.93–0.95), so in between, not a win (a win needs
the bound ≥ 1).** Caveats: the Llama central reference is the one EXP52's own review called "probably still 5–10 %
GPU-favourable" in the other direction, and its 1.64–1.67 Llama ratio is the open Llama estimate the deck already shows (Llama
0.60–1.65); the score is steady-state, before EXP70's replayed Qwen3 traffic (chat 0.76–0.86, coding 0.94–1.08 at the
GPU-favourable reference); and per box it is before EXP73's packaging (−4 to −5 % per four-year $). Not reviewed by a fresh agent
(arithmetic only: two exact constants, checked against the stored ratios: 1.6423 / 1.0624 = 1.5458).

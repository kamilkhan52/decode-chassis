# EXP35 — G5: OpenEvolve search on evaluator v5.4, families compared only through the AISim hook

Preregistered 2026-12-06 17:31 PT, Claude research worker, before any proposer call. Replaces the never-launched EXP19
(its seeds and evaluator are superseded by v5.3/v5.4). Plan item G5. A 2-iteration smoke test into a scratch directory
(17:32, two proposer calls) checked the plumbing before launch; it is not part of the run. Launched 17:33 PT
(`results/EXP35_launch.sh`, tmux `exp35` and `exp35hook`).

## Question

On the corrected evaluator (v5.3 package and chiplet rules, v5.4 serving term), (1) does the search improve each seeded
memory family by at least 5%, and (2) after the AISim serving check with layout re-pick, which family leads per
four-year dollar against HGX B300, and does any design reach parity?

## Setup

- **Evaluator v5.4** (`search/evaluator.py` at the launch commit; EXP33 rules R1–R7, EXP34 serving term limited to input
  ≤ 32k tokens, floor of 20 sequences per data-parallel attention group). The objective is the geometric mean over the
  four search cases of decode tokens/s per four-year dollar, chassis ÷ HGX B300, at 35 tokens/s per user.
- **OpenEvolve v0.4.1 at `73448d7`**, pinned and unedited (`.venv-oe`), via `search/run_search.py` with the updated
  v5.4 system prompt (split logic, 21.42 mm reach, 90 × 90 mm / 105 mm package limit, serving term). Proposer: Claude
  Opus 5.5 through `claude -p` with all tools disabled (`search/llm_claude.py`), at most 4 calls at once; Codex only if
  Claude is limited (`OE_ALLOW_CODEX` unset at launch, so a limit stops the run).
- **Islands (one per seed)**, MAP-Elites niches on capacity and price per unit bandwidth (4 × 4 bins), migration every 25
  iterations:

  | Island | Seed (`search/seeds/g5/`) | v5.3 | v5.4 | Held out (v5.4) | Hook-corrected (EXP33) |
  |---|---|---:|---:|---:|---:|
  | GDDR7 | `a_gddr7_leader.py` (32 chips × 16 GDDR7) | 0.5591 | 0.5001 | 0.4496 | 0.582 |
  | Custom, 1×2 split | `b_custom_1x2_40x16.py` | 0.6115 | 0.5231 | 0.4631 | 0.475 |
  | Custom, one die | `c_custom_1die_32x20.py` | 0.5631 | 0.4843 | 0.4377 | 0.462 |
  | GDDR7 + LPDDR5X | `d_gddr7_lpddr5x.py` | 0.2506 | 0.1683 | 0.2370 | — |

  SerDes-attached memory has no island: it is not in the design language, and EXP23 found it fails its own rule
  (0.77–0.78× of direct attach). Decision recorded 2026-12-06.
- **Hook** (`tools/g5_hook_watch.py`, detached beside the run): after every checkpoint (5 iterations) the newest
  checkpoint's top 2 distinct designs of each memory family get the AISim serving check with layout re-pick (EXP31/33
  method, cached by design hash); corrected = v5.3 score × best-layout factor. It also processes the final population.

## Budget and stopping rule

- One run, up to **300 iterations or 3 wall hours**, whichever comes first; 2 evaluator workers. Stops on the first
  Claude usage limit, the deadline, a `STOP` file for a confirmed evaluator fault, or the iteration budget. No top-up
  under this ID after seeing results.
- Amendment 17:49 PT (before any result was read): the project has a scheduled pause at 19:19 PT (Kamil's stop); a
  guard writes the run's `STOP` file at 19:12 if it has not finished, so no proposer calls continue into the pause. At
  the observed ~4.9 iterations per minute the 300-iteration budget ends first.
- Fewer than 120 completed proposer responses: descriptive only (tests below unresolved).
- Local, niced: under 8 CPU-hours for the run plus under 3 CPU-hours of AISim for the hook [estimate]. Zero GPU.

## Tests

1. **Search value per family:** a family's best v5.4 ≥ 1.05× its seed's v5.4, with held-out retention ≥ 0.9 (held-out
   ratio ÷ search ratio, both against the seed).
2. **Family ruling (hook only):** a family leads if its best hook-corrected score ≥ 1.10× every other family's best.
   Otherwise "not separated". v5.4 scores are never used to compare families.
3. **Parity:** any design with hook-corrected ≥ 1.0 goes to held-out re-scoring, price re-scoring (high prices and design
   cost), a fresh-agent adversarial review and a novelty check (S4) before any claim.
4. **Diversity:** at least two memory families among the ten best distinct designs by v5.4.

## Prior [estimate]

GDDR7 stays the hook leader (best hook-corrected 0.58–0.66); custom improves within its family by 5–10% on v5.4 but
stays below GDDR7 on the hook; no design reaches parity. The search will favour layouts with fewer, larger attention
groups or tensor-parallel attention, that is, fewer and larger chips or more capacity per chip.

## Result (2026-12-06, Codex)

Claude's quota stopped the run after 253 successful responses and 5 failed calls [measured,
`results/EXP35/llm_calls.jsonl`]. This clears the 120-response minimum and is below the 300-iteration budget.
The final population analysis (`results/EXP35/analysis.json`) found 29 distinct feasible designs and the hook logged
124 completed scored rows across checkpoints including the final population.

1. **No search-value pass.** GDDR7, one-die custom and mixed memory tied their own seeds at 0.5001, 0.4843 and
   0.1683. The split custom design moved from 0.5231 to 0.5246 (+0.29%, held-out 0.4655 vs 0.4631), shy of +5%.
2. **GDDR7 leads after the hook.** GDDR7 0.5818, split custom 0.4831, mixed memory 0.1121 HGX B300 per four-year
   dollar [model and AISim]. GDDR7 leads split custom by 20.4%, above 10%. The GDDR7 winner is its seed.
   The hook leader for custom uses 305 FLOP/byte, versus 306 at its within-family evaluator maximum.
3. **No parity.** The best replayed design scores 0.5818. The existing family ruling stands and this result does
   not trigger S4.
4. **Diversity fails.** The best ten distinct designs all use custom DRAM by the preregistered memory-family
   definition. The objective's cross-family ranking has no bearing on the family ruling.

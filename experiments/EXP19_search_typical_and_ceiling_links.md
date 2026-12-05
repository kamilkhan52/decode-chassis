# EXP19 — Can a typical-link custom memory compete with GDDR7?

Preregistered 2026-12-05 (Codex fallback), before any proposer calls. The fixed EXP18 audit is
complete. Status is **registered, awaiting launch**.

## Question and method

Can OpenEvolve find a standard-organic-package custom-DRAM design at the typical link density
that beats the GDDR7 seed, and how much more does the search find with the full sourced envelope?
This stage keeps the archived v4.2 evaluator (`c3b1c4e`), workloads, GPU baseline and cost model
frozen for comparison. A numeric winner with optimistic links is a model result. The EXP18
module, package and link audit applies before advancing any winner. If the independent review
provides a quantitative correction affecting feasibility, preserve this preregistration and
write a prospective revision with new seed scores before starting a changed evaluator.

Run pinned unedited OpenEvolve v0.4.1 at `73448d7`, using the tool-disabled Claude Opus 5.5
CLI proposer. This stage chooses one backend for a comparable budget. Use the four existing
or archived seeds below. Niche variables are memory capacity and price per unit bandwidth,
with four bins per axis and migration every 25 generations. A seed starts an island. Later
proposals can change its link parameter and migrate. Rank the typical-link subset by the
actual declared design parameters across the entire final saved population.

| Seed | File | Search score | Workload holdout | Feasible with unfavourable technology |
|---|---|---:|---:|:---:|
| Typical, standard organic package, 0.9 Tb/s/mm | `search/seeds/custom_dram_d2d.py` | 0.4164 | 0.3640 | Yes |
| Optimistic, standard organic package, 1.79 Tb/s/mm | `search/seeds/exp19/custom_dram_ceiling.py` | 0.7391 | 0.7128 | No |
| GDDR7 | `search/seeds/exp14/gddr7_exp10_best.py` | 0.5591 | 0.5234 | Yes |
| Custom DRAM plus GDDR7 | `search/seeds/exp19/two_memory_survivor.py` | 0.3115 | 0.3223 | Yes |

Scores are modeled decode tokens/s per four-year dollar, chassis ÷ HGX B300, from
`search/evaluator.py` and its held-out score, on the same cases as EXP14. Keep the original
EXP14 histories and snapshots. The 48-die winner and the lower-density sister from that run
are already known. Typical performance has not been measured on a DRAM-process link.

## Budget and stopping rule

- One run, up to **240 evolutionary iterations or two wall hours**, whichever comes first.
  Use two evaluation workers (the shared proposer ceiling is four). Run detached and niced
  on the Mac, logging standard output and errors to `results/EXP19/run.log`.
- Stop on the first Claude quota limit, the wall clock deadline, a manual `STOP` for a
  confirmed evaluator problem, or exhaustion of the full iteration budget. The chooser
  checks for a stop before a CLI call. The runner requests upstream shutdown and saves
  `final_population/`, even if the last accepted iteration falls between checkpoints. A
  canceled call or a skipped iteration does not count as a completed proposer response.
- Archive successes, failures, saved population, stop reason and achieved budget. **Fewer
  than 120 completed Claude responses is descriptive only**: report observed candidates
  and feasibility failures but leave the preregistered search-value and diversity tests
  unresolved. At 120 or more, evaluate thresholds on the observed population and label any
  shortened budget. A positive hardware finding always requires the held-out, independent
  feasibility and novelty checks. No top-up under the same ID after seeing the results.
- Expected local compute is under six CPU-hours [estimate, two evaluator workers plus the
  controller, two wall hours]. No GPU or remote jobs. Record actual CPU use in the ledger.

## Tests and reporting

1. A custom DRAM design at declared standard-package density ≤0.9 Tb/s/mm beats the fixed
   GDDR7 seed if it reaches at least 1.05× the seed's search score (0.5871) and retains at
   least 90% of that relative gain on the held-out workloads. Retention is the held-out
   candidate ÷ comparator ratio divided by the search candidate ÷ comparator ratio. Report
   its feasibility under unfavourable technology inputs. Re-score prices and launch-day
   attention after selection. Report the typical subset's size and the threshold even if
   the candidates migrate to higher densities.
2. Search adds value at the full envelope if the best is at least 1.10× the best seed
   (0.8130) with retention ≥0.9. Keep the EXP14 parity-candidate gates of search ≥1.0 and
   workload holdout ≥0.9. Report split-memory performance, and require two memory families
   among the best ten distinct candidates for the diversity test.
3. Review the best positive result under both typical- and optimistic-link assumptions, including
   integer PHY width, routing, power, public build evidence, and design-cost sensitivities.
   If a program needs a footprint or power regime that EXP18 shows is presently unverified,
   carry the conditional label.

**Prior [estimate].** The typical subset will improve its seed but stay below GDDR7. The
full-envelope best is 0.74–0.80. Launch with `/bin/bash results/EXP19/launch.sh` after the
fresh package review. Re-score the population with
`python -B tools/exp10_analyze.py results/EXP19 <the four seed paths above> --rescore --typical-cap 0.9`
from the isolated environment.

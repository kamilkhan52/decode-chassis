# EXP34 — the busiest-group term out of sample, and a group-size floor (Plan G4 → G5 objective)

Preregistered 2026-12-06 17:22 PT, Claude research worker, before any prediction for the EXP33 designs was computed.
The AISim factors themselves are already known (`results/EXP33/hook.json`); what is not yet known is how well the
analytic term predicts them.

## Why

EXP32 left G5 without a serving objective: no analytic busiest-group term passed its gate, so "G5 may not launch on the
steady-state objective alone: either the AISim hook runs on every candidate whose steady score could reach the top, or a
third form passes the gate". Form 2 (trace-sampled excess, `tools/exp32_form2.py`) failed narrowly: 22 of 24 points
within ±20%; the two misses were the smallest attention groups (11 and 17 sequences per group, +21% and +32%), and the
GDDR7 leader's best layout, which is tensor-parallel and has no groups, was 10.8% low. EXP33's hook run gives 12 new
AISim points on two designs the term has never seen (custom 1×2 40 × 16 and one-die 32 × 20, three layouts each,
two traces). The GDDR7 leader in EXP33 is the EXP31 design, so its points are not new.

## Question

(1) Out of sample: are form 2's predictions within ±20% of AISim on the 12 new points? (EXP32 preregistered this as the
test any provisional admission would have to pass.)
(2) Form 3 = form 2 plus a design-language floor: **data-parallel attention layouts with fewer than 20 sequences per
attention group are not allowed** (they are dropped from the layout choice; a design with no allowed layout is
infeasible). The value 20 is fixed here: the in-sample misses were at 11 and 17, the smallest passing point at 24, and 20
is the round number between. Is every allowed point, in sample (EXP31, 24 points) and out of sample (EXP33, 12 points),
within ±20%?

## Method

`tools/exp34_oos.py`: the EXP32 form-2 code unchanged (same excess tables from `results/EXP32/excess_table.json`, same
`tok_s`, same β = the hook's even-work adjustment of the evaluator's own layout on that trace, first row = evaluator's
layout), applied to the EXP33 hook rows with the designs built under ruleset v5.3 exactly as `tools/exp33_hook.py` builds
them. Sequences per group n = the layout's batch at target speed ÷ number of groups, as in form 2. Output
`results/EXP34/analysis.json`.

## Decision rule (for G5's objective)

- **Form 3 passes** (every allowed point in both sets within ±20%, and every custom design's best allowed layout within
  ±10%): G5's search objective is the steady-state score times the form-3 serving factor with β = 1 and the layout
  chosen with the term and the floor; the AISim hook runs on each generation's top 5 and is the authority for every
  reported number and for the final ranking. The GDDR7 tensor-parallel bias (−10.8% in sample) is accepted and recorded
  because the hook re-scores the top designs of every family.
- **Form 3 fails:** G5's design language keeps only layouts with ≥ 40 sequences per attention group or tensor-parallel
  attention (EXP31: these lose at most ~15% to the busiest group), the objective stays steady state, and the hook
  re-scores the top 10 per generation instead of 5.
- Form 2 out of sample is reported either way; it is not admitted (EXP32 ruling stands).

## Predictions

Form 2 out of sample: the two 16- and 20-group points (n ≈ 14 and 11) miss on at least one trace; the rest are within
±15%. Form 3 passes, with the GDDR7 tensor-parallel point the largest allowed miss.

## Budget

Local, one process, under 5 CPU-minutes. No AISim run, no GPU.

## Result (2026-12-06 17:23 PT)

`nice python3 -B tools/exp34_oos.py` (under 1 s) → `results/EXP34/analysis.json`. The re-implemented batch search was
asserted equal to form 2's on all 36 points [model against sim, AISim factors from EXP31 and EXP33].

- **Form 2 out of sample: 10 of 12 within ±20%**, median |error| 7.5%; best layouts within 2.5% (one die −1.0%,
  1×2 +2.5%). The two misses are the 16- and 20-group layouts on the tools trace (+29.7% and +30.5%). Not admitted
  (EXP32's ruling stands), as predicted.
- **Form 3 (floor of 20 sequences per group): passes.** All 16 allowed points within ±20% (11 in sample, 5 out of
  sample; median |error| 3.7%, worst −12.7% on the GDDR7 tensor-parallel layout). Best allowed layout per custom design
  within ±4.3% (out of sample −1.0% and +2.1%). The GDDR7 tensor-parallel best stays −10.8%, the bias this note accepted
  in advance. My prediction (form 3 passes, the GDDR7 tensor-parallel point the largest allowed miss) was right.
- **How strict the floor is.** n here is form 2's own batch at each trace's mean lengths with the term included, which
  is smaller than the steady-state sequences per group EXP31 tabulated (for example 14.8 and 20.6 against 28 for the
  40 × 16 design's 8-group layout). So the floor removes 20 of 36 points, including several within ±10%. That makes it
  stricter than intended when the value 20 was picked from EXP31's tabulation. It only removes layout options, and every
  removed layout scores below its own design's best layout in AISim, so it costs the search little; it is recorded, not changed.

**Ruling (preregistered): G5's search objective is the steady-state score times the form-3 serving factor** (β = 1,
excess tables from the two Mooncake traces in units of mean context, the floor of 20 sequences per group computed at
each search case's own lengths with the term included, the layout chosen with the term). The AISim hook re-scores the
top 5 designs of every generation and is the authority for every reported number and the final ranking.
Caveats: two Mooncake traces only; both sets use AISim's default routing; the term is in units of mean context and is
assumed to transfer to the search cases' lengths; 16 allowed points is a small validation set.

## Post-hoc check: v5.4 on the seeds (registered after the ruling, 17:25 PT; reported, changes the ruling's scope)

Implemented as evaluator v5.4 (`Params.skew_form = "trace"`, `group_floor = 20`, `search/evaluator.py` `SERVING_TERM`,
`serving_params`; earlier experiment tools pin it off; 5 new tests, 201 pass). `tools/exp34_v54_seeds.py` scored the
EXP29 archive's 14 feasible designs and the EXP33 hook designs under v5.3 and v5.4 → `results/EXP34/v54_seeds.json`.

- **The term does not transfer to the 128k sparse-attention case.** Applied to DeepSeek-V3.2 at 128k input, it cut every
  family alike to 0.16–0.18× (from 0.41–0.62). No trace exists at that length (the Mooncake means are 9.4k and 14.0k
  input tokens) and its sparse attention reads a fixed 2,048 latents. **Fix:** the term applies only to cases with input
  ≤ 32,768 tokens (`TERM_MAX_ISL`); the long cases keep steady state.
- **With that fix, v5.4 scores** GDDR7 leader 0.559 → 0.500, custom 1×2 40 × 16 0.612 → 0.523, one-die 32 × 20 0.563 →
  0.484 [model]. GDDR7 now picks four replicas of eight chips with tensor-parallel attention for DeepSeek-R1, the layout
  AISim found best. Rank correlation with v5.3 over the 14 archive designs: 0.88.
- **v5.4 and AISim disagree on the family order.** v5.4 puts custom 1×2 at 1.05× GDDR7 (on DeepSeek-R1 alone 1.03×);
  the hook puts it at 0.82× (on DeepSeek-R1 alone 0.78×). The gap is GDDR7's tensor-parallel layout: on real traffic it
  does about 10% better than its steady-state rate predicts, a layout-dependent trace effect the term cannot see
  (EXP32 found the same, −10.8%, at the trace lengths). The term also omits B300's own loss on the traces (β = 1), so
  v5.4 absolute values sit below the hook's B300-normalised ones.

**Amended ruling for G5.** v5.4 (term limited to input ≤ 32k) is the search objective **within** a memory family: it
removes the small-group layouts that lose on real traffic and ranks designs of one family consistently with AISim
(custom best layouts within ±4%). Families are compared **only** through the AISim hook. Each generation the hook
therefore runs on the top 2 designs **of each family** (not the global top 5), and every cross-family statement, the
stopping rule and the final ranking use hook-corrected scores.

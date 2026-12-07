# EXP34 — the busiest-group term out of sample, and a group-size floor (Plan G4 → G5 objective)

Preregistered 2026-12-06 17:45 PT, Claude research worker, before any prediction for the EXP33 designs was computed.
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

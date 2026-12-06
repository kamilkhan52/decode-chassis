# EXP32 — a busiest-attention-group term in the evaluator (Plan G4, evaluator v5.2)

Preregistered 2026-12-06 14:35 PT, Claude research worker, before any prediction was computed. Follows EXP31.

## Question

EXP31 showed, in AISim, that charging the busiest data-parallel attention group cuts every chassis's real-traffic
DeepSeek-R1 goodput to 0.34–0.89 of its steady state at layouts with groups, while tensor-parallel attention (no groups)
loses nothing. Can a zero-parameter analytic term, computed from the traffic's own spread of context lengths, reproduce
those 24 AISim points well enough to go into the search objective, so that the search's layout choice sees the loss?

## The term (in `model/chassis.py` `evaluate`, active only when `Params.skew_cv > 0`; default 0 leaves every existing
result unchanged)

For a layout with data-parallel attention over G = width ÷ attention width ≥ 2 groups per replica, n = B ÷ G sequences
per group at running batch B: each group's KV is the sum of n contexts, so the busiest group exceeds the mean by about
cv × m_G × √n contexts, where cv is the traffic's coefficient of variation of context length and m_G the expected
maximum of G independent standard normals (m_2 = 0.56, m_4 = 1.03, m_8 = 1.42, m_16 = 1.77). The step therefore adds

    t_attn × cv × m_G ÷ √n

where t_attn is the model's per-group attention time at the mean context. Tensor-parallel attention and separate
replicas add nothing (replicas do not synchronise). **cv is not fitted:** it is the Mooncake windows' measured context
spread, 1.234 (chat) and 1.229 (tools), i.e. 1.23 [measured, trace files]. Speculative decoding and expert imbalance
are outside the term, as in EXP31.

## Validation against EXP31 (before the evaluator uses the term)

For each of EXP31's 12 layouts and both traces, predict factor = (layout's tokens/s with the term, at the trace's mean
lengths) ÷ (the evaluator layout's tokens/s without the term, at the same lengths), assuming the B300's own trace loss
equals the chassis's non-skew trace loss (EXP31's even-work arm: 0.99–1.09). Compare with the AISim factor.

**Admission gate:** (a) every one of the 24 points within ±20% of AISim, and (b) each design's best-layout factor within
±10% of AISim's best-layout factor (0.886, 0.893, 1.041). If it fails, fit one multiplier k on cv (least squares in
log space) and repeat the gate with leave-one-design-out predictions. If that also fails, the analytic term is not
admitted; G5 then uses the AISim hook's factor on each generation's top designs only, and records this as a blocker.

## Evaluator v5.2 and re-score

If admitted: the search evaluator sets `skew_cv` (1.23, or k × 1.23) for all four search workloads, so `evaluate`
picks the best layout with the term. Required regression: with `skew_cv = 0` every EXP29 archive row and the EXP30
per-split bests keep their v5.1 scores to four decimals. Then re-score the EXP29 archive (commodity families), the
EXP30 grid's per-split bests and the three EXP31 seeds, and report each family's best design under v5.2 with its
layout.

**Prediction:** custom-memory designs lose 8–15% and the GDDR7 leader 0–5%, because the GDDR7 leader can move to
tensor-parallel attention; the ordering of families may change. Ruling for G5: a family leads only if it is ≥ 1.10×
the next under v5.2 (as before); otherwise the islands stay unranked.

Caveats fixed now: the term overstates DeepSeek-V3.2's sparse attention, whose per-token latent reads are capped at
2,048 tokens (only its index-key reads scale with context); the evaluator applies it anyway, which is conservative for
the chassis. The B300 reference is not changed.

## Budget

Local, niced, at most 3 workers, under 1 CPU-hour. Zero GPU. Outputs `results/EXP32/`.

## Result of the preregistered form (2026-12-06 14:37 PT)

`nice python3 -B tools/exp32_validate.py` → `results/EXP32/validation.json`. **Not admitted.** Zero-parameter term
(cv 1.234 / 1.229): 18 of 24 points within ±20%, median |error| 12%; best-layout factors 0.80 vs 0.89 (2×2), 0.85 vs
0.89 (one die), 0.86 vs 1.04 (GDDR7, −17%). The one-multiplier fallback fits k = 1.25 overall (1.20–1.35 leave-one-out)
and also fails (21 of 24; GDDR7 best −17%). Two systematic misses: (1) tensor-parallel layouts, which have no skew, are
13–18% low, so part of the AISim factor is a non-skew trace effect; (2) the smallest groups (11–17 sequences) lose
more than the normal approximation allows (up to +59% error), because single 100k-token requests dominate.
Post-hoc diagnostic (`tools/exp32_posthoc.py`, `results/EXP32/posthoc_beta.json`): multiplying by the even-work
adjustment of the evaluator's own layout (EXP31 balanced arm) brings the median to 8% and two of three best layouts
within 4%, but the small-group points stay +26% to +60%.

## Amendment: second form, registered after the first failed and before it was computed

Form 2 replaces the normal approximation by the trace's own distribution and keeps the non-skew trace effect separate:

- **Excess.** e(G, n) = E[max over G groups of the group's summed context − mean over groups] ÷ mean context, by Monte
  Carlo (4,000 trials; fixed seed) with n sequences per group drawn from the trace's in-flight contexts: a request is
  drawn with probability proportional to its output length (time in flight) and its context is input + U(0, 1) × output.
  Non-integer n is interpolated linearly between ⌊n⌋ and ⌈n⌉. The step adds t_attn × e(G, n) ÷ n.
- **Non-skew trace effect β** = the AISim even-work adjustment of the evaluator's own layout on that trace (EXP31), a
  per-design hook measurement, not fitted.
- Same 24 points, same gate (every point within ±20%; best layouts within ±10%). Because the form was chosen after
  seeing the data, a pass admits it only **provisionally**: the next AISim hook run on a design outside EXP31 must also
  fall within ±20%, otherwise it is withdrawn.
- If admitted, the evaluator uses e(G, n) from the pooled chat and tools distributions (equal weight) at the evaluator's
  own lengths' scale (the excess is in units of mean context, so it transfers) and β = 1 (the search cannot run AISim
  for every candidate; the hook supplies β for the top designs).

## Result of form 2 (2026-12-06 14:38 PT)

`nice python3 -B tools/exp32_form2.py` (34 s) → `results/EXP32/form2.json`, `excess_table.json`. **Not admitted, narrowly.**
22 of 24 points within ±20%, median |error| 7.2% [model against sim]. The two misses are the smallest groups on the tools
trace (+21% for 16 groups of 17, +32% for 20 groups of 11). Best layouts: one die −0.7%, 2×2 −4.3%, GDDR7 −10.8% (limit
±10%). The GDDR7 miss is the non-skew part: its best layout is tensor-parallel (no groups), and the even-work adjustment
of its data-parallel layout does not transfer to it (its two tensor-parallel layouts are 7–13% low).

**Ruling (preregistered):** no analytic group term is admitted into scores. The term stays in the code, off by default
(`Params.skew_cv = 0`, tested), so every existing result is unchanged. G5 may not launch on the steady-state objective
alone: either the AISim hook runs on every candidate whose steady score could reach the top, or a third form passes the
gate. Logged as a blocker in Status. What was learned: the loss is a heavy-tail effect (single long requests), best
described by sampling the trace, and about a tenth of the AISim factor is a layout-dependent non-skew trace effect
that a step-time term cannot see. 0.02 CPU-hours.

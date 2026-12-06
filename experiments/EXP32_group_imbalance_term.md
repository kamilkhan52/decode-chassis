# EXP32 — a busiest-attention-group term in the evaluator (Plan G4, evaluator v5.2)

Preregistered 2026-12-06 14:55 PT, Claude research worker, before any prediction was computed. Follows EXP31.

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

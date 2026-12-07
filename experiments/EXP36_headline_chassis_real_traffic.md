# EXP36 — Does the hand-designed DeepSeek-R1 headline chassis keep its ratio on real traffic?

Preregistered 2026-12-06 17:45 PT, Claude research worker, before the run. Requested by the deck lane
(`slides_deck/reviews/OPEN_ITEMS.md`, from EXP31): the headline chassis (EXP06: 24 chips × 16 GDDR7 × 3 GB at 30 Gb/s,
750 FLOP/byte, 16 SerDes lanes; 1.01× HGX B300 per purchase dollar at GPU-equal overheads, DeepSeek-R1, 35 tokens/s per
user) has never been replayed with its busiest attention group charged. EXP13/15's replays used the search's GDDR7
leader, which EXP31 cut to 0.65 at its own layout (1.04 with tensor-parallel attention).

## Method

The G5 hook as `tools/g5_hook_watch.py` runs it (`hook()`): AISim serving check on the Mooncake chat and tools traces with
the busiest group charged, at the evaluator's steady-state layout, then the layout re-pick over single-stage layouts
within 60% of the best steady rate (EXP31 method). The step table uses the evaluator's reference setting (53 µs per
layer, memory efficiency 0.62), not the headline's GPU-equal overheads, so only the factor transfers: corrected
headline = 1.01 × best-layout factor [sim]. `tools/exp36_headline_hook.py` → `results/EXP36/hook.json`.

## Prediction and rule

Prediction: the evaluator layout uses data-parallel attention with small groups (factor 0.55–0.70); the best layout
recovers to 0.85–1.0, so the corrected headline is 0.86–1.01× per purchase dollar.
Rule: if the best-layout factor is below 0.90, every deck and report statement of the 1.01× headline must carry the
real-traffic value beside it; at or above 0.90 the headline stands with the factor noted.

## Budget

One AISim process, about 10–20 min, under 0.5 CPU-hours. Zero GPU.

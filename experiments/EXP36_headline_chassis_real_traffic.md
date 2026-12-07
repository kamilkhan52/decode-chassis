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

## Result (2026-12-06 18:00 PT)

Run: `python3 -B tools/exp36_headline_hook.py` (two attempts: the first crashed because `serving_slowest` assumed
data-parallel attention; fixed in `search/fidelity.py` to replay tensor-parallel layouts as-is, commit after `c078ac7`)
→ `results/EXP36/hook.json`, `results/EXP36_run.log` [sim, AISim].

- **The check did not test the headline's own layout.** The headline (EXP06, GPU-equal overheads, two-token MTP drafts)
  runs 24 chips with data-parallel attention in 12 groups of about 35 sequences. The hook builds its table at the
  evaluator's reference setting (53 µs per layer, no drafts), where the steady-state best layout pipelines the layers
  over several stages, which AISim cannot simulate. The hook therefore anchored on the best single-stage layout (24 chips,
  tensor-parallel attention, no groups), which runs at **0.778** of the pipelined steady rate.
- **On real traffic that layout gains:** factor **1.101** against its own synthetic rate, B300-normalised (other
  single-stage layouts: 16-chip tensor-parallel 0.907, 24-chip expert-parallel 0.833, 8 groups 0.763, 4 groups 0.730).
- **Two readings of the headline** [sim, applied to the 1.01× model headline]: if the pipelined layout keeps its
  steady-state edge on real traffic, about 1.01 × 1.10 = **1.11×**; if only what the simulator can run counts,
  1.01 × 0.778 × 1.101 = **0.86×** per purchase dollar.
- **Side finding:** under the search evaluator's provisioning rule the headline chassis is infeasible: 17.1 kW with
  unfavourable energy inputs against the 14 kW cap (13.0 kW at mid inputs). Without that rule it scores 0.391× per
  four-year dollar on the search's four cases (DeepSeek-R1 0.670) [model, evaluator v5.3].

**Ruling.** The preregistered rule assumed the hook would replay the headline's layout; it did not, so the rule is
applied conservatively: the effective factor against the steady-state best is 0.857 < 0.90, and every statement of the
1.01× headline should carry "0.86–1.1× on real traffic, not settled" beside it, plus the provisioning-power caveat.
My prediction (evaluator layout with small groups, 0.55–0.70) was wrong: at the reference setting the best layouts are
pipelined or tensor-parallel. **Next step to settle it:** let the hook take the setting (GPU-equal overheads) and MTP
drafts, and replay the headline's own 12-group layout.

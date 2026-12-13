# EXP67: do merchant HBM accelerators sell near the chassis's assumed price?

Preregistered 2026-12-13 00:47 PT (Claude Opus 5.5, research session), before any price is collected. Desk work on public
sources; no new simulation.

## Question

Every per-dollar verdict in the final report (`docs/final_report.md`, draft 7) rests on the price at which the chassis's compute
package with its in-package HBM would sell. The evaluator builds it at cost and applies a seller's margin of 0.5 (price = twice
build cost, HBM included), giving about $10.2k per accelerator for the HBM3E design (192 GB, 8.2 TB/s; build cost $5.1k) and
$15.7k for the HBM4 design (168 GB, 14.3 TB/s; build cost $7.9k) [model, `search/evaluator.py` v5.7, `build_design`]. Three
independent reviewers of the report asked whether merchant HBM accelerators actually sell that close to cost. Do they?

## Method (fixed now)

1. Collect dated public prices or credible public estimates (list price, reported street or contract price, analyst
   estimate, public kit price divided by accelerator count) for merchant HBM accelerators sold to third parties since 2024:
   AMD Instinct MI300X, MI325X, MI350X / MI355X; Intel Gaudi 3; any other merchant HBM accelerator with a public price.
   NVIDIA parts are excluded (the B300 is the baseline, priced separately). Hyperscaler in-house parts (Trainium, TPU, Maia)
   have no public selling price and are excluded. Record source URL, date, what the price covers (module only, or baseboard /
   server), and a low / mid / high where sources differ. Rows go into vault `assets/prices.csv` (tag `press_report` or
   `analyst_estimate`).
2. Normalise each to price per TB/s of HBM bandwidth and per GB of HBM, module only (remove server or baseboard share where a
   source gives it; otherwise mark the row as including it and do not use it for the mid).
3. Apply the median merchant price per TB/s (mid; low and high from the spread) to each chassis accelerator's bandwidth to get
   an implied selling price, hence an implied seller's margin m = 1 − build cost / implied price (capped at 0.9).
4. Re-state the report's standing ratios at that margin with the existing cost-only formula of `tools/phase7_spec_price.py`
   (ratio(m) = ratio(0.5) × C4(0.5) / C4(m)), for Qwen3 chat / coding / long conversation (both ends), Llama (calibrated and
   bound) and DeepSeek-R1. No replays.

Budget: under 0.1 CPU-hour, 0 GPU. One web-research subagent (public pages only). Script `tools/exp67_merchant_price.py` →
`results/EXP67/merchant_price.json`.

## What would support or refute

- **Supports the report's 0.5-margin pricing** if the median merchant price per TB/s implies a chassis margin of 0.6 or less
  (selling prices within about 1.25× of the assumed ones).
- **Refutes it (the report's per-dollar ratios are optimistic for a merchant product)** if the implied margin is above 0.7
  (selling prices more than about 1.7× the assumed ones). The report would then state the ratios at the implied margin as the
  merchant case and keep 0.5 as the at-cost-plus case a hyperscaler or a price-cutting entrant might reach.
- Between 0.6 and 0.7: inconclusive; report both.
- If fewer than three independent price points exist for at least two products, the result is "not enough public data", the
  report keeps its disclosure, and the gap is recorded.

## Caveats known in advance

Merchant prices include the seller's own R&D recovery and software; MI-series prices are often reported for large customers and
vary by volume; per-TB/s normalisation ignores compute and capacity differences (the chassis accelerators have 150–300 FP8 FLOP per
byte against MI355X's roughly 600 [vendor spec, to be confirmed by the collection]). Exchange-rate and date effects are small next to the spread.

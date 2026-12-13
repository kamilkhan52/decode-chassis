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

## Result (2026-12-13 00:55 PT) [press report, analyst estimate, vendor list price; model arithmetic]

Data: 32 public price rows and 8 vendor spec rows collected by a web-research subagent (`results/EXP67/collected_prices.csv`,
`collected_specs.csv`); curated under the rule above into `results/EXP67/prices_used.json`; analysis
`tools/exp67_merchant_price.py` → `results/EXP67/merchant_price.json`. Only Intel publishes list prices (Gaudi 3 kit of 8 on a
baseboard $125,000, Gaudi 2 $65,000, June 2024). AMD prices are secondhand analyst estimates (Citi for MI300X; UBS and HSBC for
MI355X; Epoch AI and Silicon Analysts ranges) plus one deal (Reuters: Crusoe, about $400M for about 13,000 MI355X, scope unstated).
Point count: MI355X has four independent sources, MI300X one analyst source plus listings, MI325X only unsourced ranges; the
"at least three points for two products" condition is met only with the listings counted, so the result leans on MI355X.

Module price per TB/s of HBM bandwidth (low / mid / high): MI300X $1,887 / $2,358 / $2,830; MI325X $1,667 / $2,500 / $3,333;
MI355X $3,125 / $3,438 / $3,850; Gaudi 3 kit/8 (baseboard included, high only) $4,223; Gaudi 2 kit/8 $3,303. Band used: low
$1,667, **mid (median of module mids) $2,500**, high $4,223. The chassis accelerators as assumed: HBM3E design $10.2k for 8.2 TB/s
($1,244 per TB/s), HBM4 design $15.7k for 14.3 TB/s ($1,098).

| design | implied price (low / mid / high) | × assumed | implied seller's margin | cost factor on every ratio |
|---|---|---|---|---|
| HBM3E per chip | $13.7k / **$20.5k** / $34.6k | 1.34 / **2.01** / 3.39 | 0.63 / **0.75** / 0.85 | 0.87 / **0.68** / 0.48 |
| HBM4 per chip | $23.9k / **$35.8k** / $60.5k | 1.52 / **2.28** / 3.84 | 0.67 / **0.78** / 0.87 | 0.78 / **0.59** / 0.39 |

Ratios at the mid merchant price (chassis ÷ HGX B300 per four-year $, speculation on both sides, range over the borrowed GPU
factor): DeepSeek-R1 HBM3E 0.45, HBM4 0.34; Qwen3 chat HBM3E 0.52–0.61, HBM4 0.49–0.57; Qwen3 coding HBM3E 0.65–0.76, HBM4
0.54–0.63; Llama-70B chat HBM3E 0.67–1.13 (calibrated 1.13), HBM4 0.43–0.78.

**Verdict by the preregistered rule: refutes the 0.5-margin pricing for a merchant product** (implied margin 0.75–0.78 at the mid,
above 0.7; inconclusive at the low end, 0.63–0.67). Priced like today's merchant HBM accelerators per TB/s, the chassis would lose
on every model except Llama against the calibrated B300.

Cross-checks (post hoc, not in the rule):
- The cleanest single comparison: MI355X has the same HBM3E bandwidth as the chassis's HBM3E accelerator (8.0 against 8.2 TB/s),
  1.5× its memory (288 against 192 GB) and about twice its compute (about 625 against 300 FP8 FLOP per byte), and sells for about
  $25k–31k against $10.2k assumed. Building MI355X at the evaluator's own prices would cost roughly $7k–9k [estimate: 288 GB ×
  $15/GB ÷ assembly yield plus two-die-class compute], so AMD's own margin on it would be about 0.7, close to NVIDIA's company
  gross margin (about 0.75). Merchant HBM accelerators sell at about 0.7, not 0.5.
- Per GB of HBM instead of per TB/s (median module price $65 per GB: MI300X $65, MI325X $59, MI355X $95): the HBM3E accelerator
  would sell for $12.5k (margin 0.59, cost factor about 0.90) and the HBM4 accelerator for $10.9k, below the $15.7k already
  assumed. Per GB the assumption looks reasonable; per TB/s it does not. HBM4 carries about 1.8× the bandwidth per GB of HBM3E, so
  per-TB/s prices from HBM3E-generation parts overstate an HBM4 part's price; no merchant HBM4 part has a public price (MI455X: not
  found). For the HBM4 design the honest reading is "between the two normalisations".
- Excluded rows (sensitivity only): used MI300X asks of $26k–32k (December 2026), a little-known broker's 8-way baseboards at
  $22k–41k per GPU, whole servers.

What it changes: the report's per-dollar ratios are the case of a seller at a 0.5 margin, which merchant accelerator vendors do
not charge today (about 0.7). They hold for a hyperscaler building for itself (build cost plus design cost, Section 9 of the
report) or for an entrant willing to price at cost plus 0.5. For a merchant product the HBM3E design's ratios fall by about a third
(×0.68), to 0.45 on R1 and 0.52–0.76 on Qwen3.

Compute ≈ 0, 0 GPU. One web-research subagent (Opus 5.5, public pages only). No review yet (exploratory desk work; next session
or the deck lane's review can check the curation).

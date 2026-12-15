# EXP48 addendum (drafts on both sides): adversarial review, 2026-12-15

Reviewer: fresh Claude Opus 5.5 agent. Model-only checks.

**Verdict: stands with changes.** Rubin's smaller draft gain is real model physics, not a coding artifact. The cause is HBM
capacity, not FLOP per byte.

What binds at mid Rubin inputs (Qwen3 FP8, 35 tok/s per user):

| | No drafts | With drafts |
|---|---|---|
| B300 chat | TP8, batch 1,369 (memory allows 6,631), 28.6 ms: **speed target** | TP2, depth 3, batch 651 (allows 969), 28.6 ms: **speed target** |
| Rubin chat | TP4, batch 2,031 (allows 2,594), 28.6 ms: speed target | TP2, depth 3, batch 837 = **memory limit**, 17.0 ms |
| B300 coding | TP8, batch 734 (allows 2,567), 28.6 ms | TP4, depth 2, batch 778 (allows 1,106), 28.6 ms |
| Rubin coding | TP8, batch 2,139 (allows 2,364), 28.6 ms | TP4, depth 2, batch 1,004 = **memory limit**, 17.8 ms |

All layouts use expert parallelism of the same width as TP, with data-parallel attention. Without drafts the B300 spends
10.5 ms of its 28.6 ms step on fixed per-layer and all-to-all overheads, which is why Rubin ÷ B300 (2.97) is above the
bandwidth ratio (2.4). Drafts lift that floor, and the B300 gains 1.90–2.12 times. Rubin fills 250 GB with KV first and leaves
about 40 % of its time budget unused, serving about 57 tok/s per user instead of 35.

The deciding test is to give both GPUs unlimited capacity. Rubin then gains 2.43–2.76 times against the B300's 1.90–2.15
times, as the prior predicted. The prior failed because it left out capacity. Every Rubin layout (TP2, TP4, TP8 at depths 0–3)
scores below the chosen one, so the layout search is not the cause.

Findings by severity:

1. **Medium: capacity now decides the result, and only one value is used.** With drafts, Rubin is memory-limited at every
   bandwidth and capacity tested. At mid bandwidth, Rubin ÷ B300 is:

   | Rubin HBM | Rubin ÷ B300, chat / coding | HBM4 chassis ÷ Rubin, primary reference | R1-uplift bound |
   |---|---|---|---|
   | 250 GB (current) | 2.17 / 2.08 | 0.83 / 0.97 | 0.71 / 0.83 |
   | 268 GB | 2.34 / 2.15 | 0.77 / 0.93 | not run |
   | 288 GB | 2.47 / 2.21 | 0.73 / 0.91 | 0.62 / 0.78 |

   250 GB is the chassis-favourable end; the B300 has 268. Add capacity as a band (250 / 268 / 288 GB). Coding stays at or
   above the 0.9 "cut, not refutation" line, narrowly.
2. **Low: KV sized at the maximum context.** `max_batch` reserves isl+osl tokens for every sequence, which only matters for the
   memory-limited side. Sizing at the mean gives 2.26 / 2.10 and chassis ÷ Rubin 0.79 / 0.96. This is project-wide practice:
   state it rather than change it.
3. **Low: wording.** Replace the FLOP-per-byte explanation with the capacity explanation.
4. **None: the setup is correct.** The Rubin hardware entry has the same fields as the B300 entry, with no silent
   defaults, and the batch search goes up to the memory limit with no fixed ceiling. The Qwen3 toggle in `MTP_MODELS` gives
   depths 0–3 or depth 0 only, as intended. The B300 numbers with drafts (91,083 / 54,461 tokens/s) equal
   `results/EXP57/result.json`, and `applied.json` comes from EXP53 at acceptance 0.6 on the same lengths.

**Corrected statement:** drafts narrow Rubin's lead over the B300 from about 2.9 times to 2.1–2.5 times, because Rubin's
250–288 GB fills before its speed limit is reached. HBM4 chassis ÷ Rubin per four-year dollar (primary reference; mid
bandwidth, price and power) is 0.73–0.83 on chat and 0.91–0.97 on coding.

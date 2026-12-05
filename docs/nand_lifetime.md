# NAND in the decode loop: the lifetime condition (Plan 5.1, first part; 2026-12-05, session 6)

Answers part (2) of Kamil's 2026-12-04 ruling ("state the lifetime condition and the parameter region where NAND in the
decode loop survives 4–5 years"). Code: `search/nand.py` (tested in `tests/test_nand.py`), sweep
`tools/nand_lifetime_sweep.py` → `results/P5/nand_lifetime.json`. All values `[model]` on envelope inputs.

## Mechanism and condition
A read does not wear a cell. Each page read disturbs the other wordlines of its block; after a block has taken `rd` page
reads the controller rewrites its data elsewhere (read reclaim), and **that rewrite consumes one P/E cycle**. With a share
*f* of the tier's pages read every decode step (spread evenly over its blocks), *s* steps per second, *n* pages per block,
over-provisioning *op* and write amplification *wa*:

  P/E per block per second = s · f · n / rd · wa / (1 + op),   life = P/E endurance ÷ that.

So the tier lasts *Y* years only if **f ≤ PE · rd · (1 + op) / (Y · 3.16×10⁷ s · s · n · wa)**. Check: with every page read
every 30 ms step, FLINT's 10⁶ reads per block, 1,024 pages per block, 10⁵ P/E and no over-provisioning, the life is 34 days, matching the
"about a month" in the 2026-12-04 decision.

## Result: largest share of the NAND tier that may be read per decode step for a 5-year life (op = 0.28, wa = 1)
| NAND type | Envelope case | Read limit | P/E | Pages/block | Max share read per step, 5 y (16 / 35 / 50 steps/s) | Life if all read, 35 steps/s |
|---|---|---|---|---|---|---|
| slc | pessimistic | 1e+06 | 1e+05 | 1024 | 0.05 / 0.023 / 0.016 | 41.3 days |
| slc | typical | 1e+06 | 1e+05 | 256 | 0.2 / 0.091 / 0.063 | 165 days |
| slc | optimistic | 1e+06 | 1e+05 | 64 | 0.79 / 0.36 / 0.25 | 661 days |
| pslc_on_3d_tlc | pessimistic | 5.46e+04 | 3e+04 | 3072 | 0.00027 / 0.00012 / 8.6e-05 | 0.226 days |
| pslc_on_3d_tlc | typical | 1e+05 | 5e+04 | 2048 | 0.0012 / 0.00057 / 0.0004 | 1.03 days |
| pslc_on_3d_tlc | optimistic | 5.18e+05 | 1e+05 | 1024 | 0.026 / 0.012 / 0.0082 | 21.4 days |
| tlc_3d | pessimistic | 5.46e+04 | 2.5e+03 | 3072 | 2.3e-05 / 1e-05 / 7.2e-06 | 0.0188 days |
| tlc_3d | typical | 1e+05 | 3e+03 | 2048 | 7.4e-05 / 3.4e-05 / 2.4e-05 | 0.062 days |
| tlc_3d | optimistic | 5.18e+05 | 1.1e+04 | 1024 | 0.0028 / 0.0013 / 0.0009 | 2.36 days |

Inputs: read-disturb limit and P/E from `data/tech_envelope.yaml` (flash_read_tier; SLC 10⁶ reads and 10⁵ P/E are the
envelope's single sourced values; 3D TLC read limits 54,560–518,420 from the STRAW 160-chip study). Pages per block are
`[estimate]`: planar SLC 64 × 4 KB (Kioxia 4 Gb SLC, 256 KB blocks), FLINT's HBF assumption 1,024, 3D NAND 1,024–3,072.
**pSLC read limits are an assumption:** the envelope has no pSLC row, so 3D TLC's are used; pSLC's wider margins probably
raise them, so its rows are pessimistic. Doubling over-provisioning (op = 1.0) raises every share by 1.56×.

## What it means for the chassis
- **Weights and live KV in steady large-batch decode cannot sit on NAND.** In steady state almost every resident byte is read
  every step (Decisions 2026-12-04: useful capacity ≈ bandwidth × time per token); that needs *f* ≈ 1, and even optimistic
  SLC allows at most 0.25–0.8.
- **SLC (XL-FLASH class) can hold data touched by up to about 2–20 % of steps** (pessimistic–typical, 35 steps/s), and up to
  36 % with 64-page blocks. Candidates: cold experts of very large MoE models at small batch per chip, and sparse-attention
  KV (DeepSeek-V3.2's top-2,048 selection reads a few per cent of a long context per step).
- **pSLC and 3D TLC are capacity tiers only:** at ≤ 1 % and ≤ 0.1 % per step they suit parked KV of idle agent sessions
  (read once on resume) and model swap-in, not anything read per token.
- Mitigations that move the bound: a DRAM hot-set cache (cuts *f*), smaller blocks (cuts *n*), more over-provisioning, and
  read-disturb management (Vpass tuning, refresh in place) that raises *rd*; none of the latter has a public number for
  current parts, so they stay outside the envelope.
- This is a sensitivity result, not a verdict (as the ruling asked). It becomes the lifetime rule of the search evaluator's
  device level v2: a NAND tier is admitted only with a placement whose per-step read share satisfies the condition.

## Not yet done (rest of Plan 5.1)
Bytes in flight and access size for each medium (latency insensitivity), the NAND page-read pipeline, and the
cost-per-token comparison (Plan 5.2).

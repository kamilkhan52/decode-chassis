# EXP68: where do the final HBM designs lose tokens per TB/s against the B300?

Preregistered 2026-12-13 01:02 PT (Claude Opus 5.5, research session), before any counterfactual is run. Model only.

## Question

The final report's best designs, HBM3E per chip (9 chips × 8 stacks, 74 TB/s, 300 FLOP/byte) and HBM4 per chip (9 × 7 stacks,
129 TB/s, 150 FLOP/byte), have 1.2–2.0× the HGX B300's memory bandwidth (64 TB/s) but, with speculative decoding on both sides,
deliver only 0.42–0.61× its Qwen3-235B coding tokens (`docs/final_report.md` Section 2.4): about 0.26–0.42× its tokens per TB/s.
The report explains this only with an [estimate] list (Section 5.2 "Where the bandwidth goes"). EXP42 split the same gap for the
abandoned 32-chip GDDR7 design without speculation. **Which differences between the HBM designs and the B300 account for the gap
on the speculation basis, and how much does each cost?**

## Method (fixed now)

Counterfactual decomposition in the chassis step model (`model.chassis.evaluate`, evaluator v5.7 reference setting
`search.evaluator.SETTING` = mid inputs, 53 µs per layer, collective factor 1.0, memory efficiency 0.62), steady model, as in EXP42
(`tools/exp42_decompose.py`). Cases at 35 tok/s per user:
1. Qwen3-235B FP8, Bailian coding lengths (5,836 in / 796 out), EAGLE-style drafts on both sides at α 0.6 (EXP53 path: Qwen3 added
   to the draft-capable set, fitted parameters with mtp_alpha 0.6 for both sides).
2. Qwen3-235B FP8, Bailian chat lengths (2,151 in / 416 out), same.
3. DeepSeek-R1 FP4, 8k in / 1k out, multi-token prediction on both sides (α 0.708, the evaluator default).

Starting from each design, swap in the B300's value for each of six terms, in all 2^6 = 64 combinations, and record tokens/s per
TB/s of the design's own memory bandwidth (held fixed):
- **A compute per byte:** per-chip FP8 / FP4 / BF16 peaks raised to the B300's FLOP per byte (562.5 / 1,687.5 / 281).
- **B fabric bandwidth per byte:** per-chip link raised to the B300's NVLink per byte of memory bandwidth (900 GB/s ÷ 8 TB/s).
- **C memory efficiency:** 0.62 → the B300's fitted value.
- **D serving term:** the evaluator's busiest-attention-group charge (chassis only, ≤ 32k in) off.
- **E chip granularity:** 9 chips → 8 chips with the same totals (bandwidth, capacity, compute, link scaled by 9/8).
- **G memory capacity per TB/s:** per-chip capacity raised to the B300's 33.5 GB per TB/s (268 GB usable ÷ 8 TB/s).

Shapley values on log(tokens per TB/s) give each term's share. Outside the chassis model, **F evaluation asymmetry**: the B300
reference is its model × its measured ÷ model factor (R1 1.546; Qwen3 1.546 at the R1 end, 1.33 at the Qwen end); its share is its
log. **Closure:** with A–G all swapped, the chassis model should reproduce the B300's own modelled tokens per TB/s
(`model.gpu_baseline.best_at_target("b300", …)` with the same draft setting) within ±10 %; otherwise the remainder is a named
residual.

## What the result means

- A term is **material** if its Shapley share is ≥ 15 % of the log gap on Qwen3 coding.
- If A (compute per byte) is material on Qwen3 with drafts but not without (compare EXP42), the report's statement that drafts
  favour the higher-compute design is confirmed as the main mechanism, and a speculation-aware search should explore compute per
  byte above 300 with its power and area cost.
- If G (capacity per TB/s) is material, the final designs are short of KV room for speculation; a search should explore 36 GB
  stacks (allowed) and more stacks per chip.
- If F is the largest single term, the chassis loses mainly to the GPU's measured software advantage (as on R1 in EXP42).
- Prior (written now): Qwen3 coding, HBM4: A 25–40 %, G 15–25 %, F 20–30 %, D under 10 %, B under 10 %, C about 10 %, E under 5 %;
  HBM3E: A smaller (10–20 %), G smaller, F larger.

Budget: under 0.2 CPU-hour on the Mac, single process. Script `tools/exp68_decompose.py` → `results/EXP68/analysis.json`. No
pricing follow-up in this experiment (that would be the speculation-aware search's job).

## Result (2026-12-13 01:05 PT) [model]

Run: `python3 -B tools/exp68_decompose.py` → `results/EXP68/analysis.json` (3 s); post-hoc diagnostic
`tools/exp68_scale_diag.py` → `results/EXP68/scale_diag.json`.

**Deviation:** term E (9 chips → 8 with the same totals) was dropped before the Shapley run: the torus model admits no 8-chip layout,
so every E combination returned zero. Its effect is in the closure residual (named below). Five terms remain (A, B, C, D, G).

Gap in tokens per TB/s, B300 reference ÷ chassis (R1 end .. Qwen end for Qwen3): HBM3E coding 2.77 .. 2.37, chat 3.24 .. 2.78,
R1 3.66; HBM4 coding 4.13 .. 3.54, chat 4.67 .. 4.00, R1 6.21.

Shapley factors (multiplicative; F = the GPU's measured ÷ model factor) and shares of the log gap, Qwen3 coding, R1 end:

| term | HBM3E factor | HBM3E share | HBM4 factor | HBM4 share |
|---|---|---|---|---|
| A compute per byte (to 562.5 FP8 FLOP/byte) | 1.08 | 8 % | 1.42 | 25 % |
| B fabric per byte | 1.00 | 0 % | 1.00 | 0 % |
| C memory efficiency (0.62 → 0.76) | 1.19 | 17 % | 1.14 | 9 % |
| D busiest-group charge | 1.04 | 4 % | 1.01 | 1 % |
| G capacity per TB/s (to 33.5 GB) | 1.01 | 1 % | 1.88 | 44 % |
| F GPU measured ÷ model | 1.55 | 43 % | 1.55 | 31 % |
| residual (closure) | 1.33 | 28 % | 0.87 | −10 % |

Chat is similar with larger A (HBM3E 1.14, HBM4 1.80) and G for HBM4 (2.21). On DeepSeek-R1 compute per byte dominates (HBM3E
A 1.63, 38 %; HBM4 2.65, 53 %), the serving charge D is 1.13–1.17, F 1.55 (24–34 %), G nil.

**Closure fails the preregistered ±10 %** (HBM3E 0.75 coding, 0.63 chat, 0.87 R1; HBM4 1.15, 1.47, 0.77). Post-hoc diagnostic: scaled
to the B300's 64 TB/s total, the fully swapped HBM3E and HBM4 chassis become the same machine and reach 0.76 (coding), 0.64 (chat)
and 0.87 (R1) of the B300 model, so (i) HBM4's overshoot is scale (twice the B300's total bandwidth lets weight reads amortise over a
larger batch), and (ii) a common residual of 1.15–1.55× remains. Its cause, from the step breakdowns at equal per-byte terms
(Qwen3 coding): the 9-chip chassis can form expert groups only of 3 or 9 chips, the B300 of 4 (or 2, 8); with groups of 3 each chip
reads a third more expert weights per step (expert time 12.2 against 9.3 ms), and the torus expert exchange costs more than NVLink at
similar group width (communication 14.3 against 11.5 ms; chat 20.0 against 9.4). That is the chip-granularity and fabric-topology
term that E could not isolate.

Reading against the preregistration:
- **Material on Qwen3 coding (≥ 15 %):** HBM4: G capacity per TB/s (44–50 %), A compute per byte (25–28 %), F (22–31 %). HBM3E: F
  (33–43 %), C memory efficiency (17–20 %), the granularity / torus residual (28–33 %).
- **HBM4 is short of KV capacity and compute per unit of bandwidth**, as the report stated; capacity is the larger term (it holds
  1.5 TB for 129 TB/s, 11.7 GB per TB/s against the B300's 33.5). A speculation-aware search should try 36 GB stacks and fewer,
  larger stacks per TB/s, and compute per byte above 150.
- **HBM3E is not short of compute or capacity on Qwen3** (A 1.08, G 1.01); its gap is the GPU's measured software factor, the
  evaluator's lower memory efficiency for the chassis, and 9-chip granularity on a torus.
- **New and GPU-favourable:** the evaluator models the chassis's HBM at the DRAM reference efficiency 0.62, while the B300's HBM is
  fitted at 0.76. Both are HBM on an interposer; giving the chassis the B300's efficiency raises the HBM3E ratios by ×1.14–1.20 and
  HBM4 by ×1.03–1.14 (single swap). The final report does not list this; it leans against the chassis.
- **Fabric bandwidth is never binding** (B = 1.00 everywhere); the torus costs latency and hops, not bandwidth.
- Prior (HBM4: A 25–40 %, G 15–25 %, F 20–30 %) was right on A and F and low on G; for HBM3E the residual was not anticipated.

Compute < 0.01 CPU-h, 0 GPU. No review yet.

**Verdict: stands with changes.** Moving the Qwen3 primary off R1's 1.546 is supportable, but not to a single 1.19, and "HBM4 1.08 / 1.20" must not be quoted as a win.

# EXP57 adversarial review

Reviewer: fresh Claude Fable 5.2 agent, no prior context, 2026-12-12 03:11 PST. All numbers [model against measured], recomputed with the
repository's functions (`GB.best_at_target`, `exp55_qwen_factor.frontier`, `interp_frontier(strict=True)`, `C.load_points`,
measured lengths, EXP01 fit, α 0.6 Qwen / 0.708 R1), short scripts run with `nice -n 5 python3 -B`. `results/EXP57/result.json`
reproduces exactly; this review disputes its reading, not its arithmetic.

## Blocker 1: f_Q = 1.19 divides a measured TP16 run by a model layout nobody ran
The Qwen3.5 GB300 FP4 frontier with speculation has **three** runs: (45.6 tok/s, 87,193, TP16 EP16, concurrency 4,301), (83.2,
77,613, TP8 EP8), (117, TP8 EP8). "Measured at 50" is a straight line between the first two, 88 % the TP16 run. The model's
best layout at 50 is TP4 EP4 with data-parallel attention, which appears in no Qwen3.5 run (measured TP4 is EP1 only). R1's
factor is like-for-like (model best = measured layout, TP8 EP8). Model restricted by layout, at 50 tok/s:

| Model layout | Model tok/s | Factor | HBM4 chat / coding |
|---|---|---|---|
| best (TP4 EP4, unmeasured) | 72,475 | 1.19 | 1.08 / 1.20 |
| TP8 EP8 | 68,917 | 1.25 | 1.02 / 1.14 |
| TP16 EP16 (the measured layout) | 64,936 | **1.33** | **0.97 / 1.08** |
| at 75 (TP8 EP8 both sides) | 53,318 | 1.50 | 0.86 / 0.96 |
| at the 83.2 run itself (TP8 EP8, runnable on a B300) | 48,011 | 1.62 | 0.79 / 0.88 |
| R1 B300 at 35 | | 1.546 | 0.83 / 0.92 |

The chat result crosses 1.0 inside the family's own evidence. **Fix:** primary Qwen-family factor = same-layout 1.33
(defined as R1's is, and the stronger B300): **HBM4 0.97 chat / 1.08 coding**, HBM3E 0.89 / 1.11, chiplets 0.70 / 0.86
(EXP53 applied ratios × 1.546 / 1.326). Quote 1.19 (1.08 / 1.20) as the chassis-favourable end and R1's 1.546 (0.83 / 0.92)
as the GPU-favourable bound. No "beats the B300 on Qwen3 chat" wording; EXP54 part B is triggered only if designs qualify at 1.33.

## Blocker 2: the notes give the wrong reason for the low factor
Runs without speculation cover 35 tok/s for Qwen3.5 on GB300 (23.9–279 tok/s; TP16 at 23.9 → 81,672; TP8 at 37.9 → 73,539;
they are dominated by the 45.6 speculative run, so the pooled frontier starts at 45.6). Split by speculation, FP4:

| Speed | Qwen3.5 no-speculation factor | R1 B300 no-speculation factor | Qwen3.5 speculation gain, measured / model | R1, measured / model |
|---|---|---|---|---|
| 35 | **1.60** (75,234 / 47,152) | **1.55** | no speculative run / 1.85 | 1.52 / 1.53 |
| 45.7 | 1.63 | 2.06 | 1.29 / 1.86 | 2.84 / 3.61 |
| 50 | 1.64 | 1.85 | 1.35 / 1.86 | 3.81 / 4.35 |
| 75 | 1.67 | 0.96 | 1.90 / 2.13 | 8.4 / 4.9 |

So the Qwen family's kernel uplift, in range at 35, equals R1's. The whole gap is that one speculative run gains 1.3× where
the draft model (depth 3, α 0.6) predicts 1.86×. That makes check (a) moot (kernels are not immature) and changes the claim:
"R1's factor, fitted with a depth-1 draft gain of 1.5, overstates a B300 whose model already takes a 1.9–2.1× draft gain"
(Qwen3 model gain: 91,083 / 47,925 chat, 54,461 / 25,694 coding). Whether Qwen3-235B with an EAGLE-style draft on an HGX
B300 inherits Qwen3.5's native-head shortfall on a 16-GPU worker is unmeasured. **Fix:** write this decomposition into the
EXP57 result; state that f_Q rests on one run; correct "no in-range data at 35" (dominated runs exist; they give a hard
floor f(35) ≥ 87,193 / 87,022 = 1.00, since a 45.6 tok/s run satisfies a 35 tok/s target).

## Major 1: checks (a) and (b) do not test what they claim
The "zero-overhead ceiling" keeps the fitted efficiencies, and measured R1 exceeds it: 1.16 at 26, **1.19 at 35**, 1.08 at
50, 0.87 at 75. (a) passes at the preregistered 50 (0.86) but fails its own 0.8 line where the factor is applied: Qwen3.5's
slowest in-range fraction 0.92 against R1's 1.19 at 35 gives 0.78 (0.82 at 45.7). (b): the R1-factor Qwen3 reference at
1.13 / 1.21 of the ceiling is the same excess R1 itself measures, so it is not implausible, and unlike Llama (EXP52) the
family data show a real uplift (1.60). **Fix:** drop both checks as evidence; do not cite the Llama precedent for Qwen3.

## Major 2: forking paths and an inconsistent rule
EXP55's rule was "at 35 tok/s"; it cannot be evaluated there. EXP57 fixed a replacement rule after 1.19 was known (the note
says so) and it favours the chassis. The trigger is met at 50 under either reading (27 % or 18 %), not at 75 (9 %) or 83
(0 %). Meanwhile the evaluator gives Qwen3.5 itself max(R1, Qwen3.5), and the 2026-12-04 decision keeps a "GPU-strongest"
column with the larger factor for model-only cases; giving Qwen3, which has no data, the smaller factor is the opposite
convention. **Fix:** label EXP57 exploratory; always print the R1-factor bound next to the primary; record one frozen rule in
Decisions (primary = same-layout family factor; win claims need the bound ≥ 1.0 too); no further reference change without new
public runs (Qwen3 or Qwen3.5 speculative runs at ≤ 45 tok/s, ideally TP ≤ 8).

## Major 3: acceptance and factor move together
f_Q(50) at α 0.5 / 0.6 / 0.7 = 1.48 / 1.19 / 0.93. With α moved on both sides, HBM4 is 1.05 / 1.08 / 1.22 chat and 1.08 /
1.20 / 1.45 coding (× 0.90 for the same-layout factor). **Fix:** report this co-moved band only.

## What holds
- **EXP56 fix is right.** `data` defines `qwen35_397b` as MoE (512 routed experts, 10 active, hybrid attention); the diff is
  one tuple element; R1 rows are identical old / new in `exp55_recheck.json`; `qwen3_235b` was already in the list. NVIDIA's
  own runs use EP = TP with data-parallel attention, so EP layouts are legitimate.
- **Holding the factor from 50 to 35 is GPU-favourable.** The no-speculation factor is flat (1.56–1.67) and the measured
  speculation gain shrinks toward low speed (1.90 → 1.35 → 1.29), so the trend points below 1.19; the floor is 1.00.
- **GB300 for B300:** the 16-GPU run raises the measured side (favours the GPU); the model is evaluated on GB300 hardware
  too, so the size of the bias is small and its sign for the speculation gain is unknown.

## Minors
- `exp55_recheck.json` key "45.6" rounds below the slowest run (45.626), so strict returns 0; the slowest run's own factor
  is 1.14 best-layout / 1.30 same-layout.
- The Qwen3 reference is an FP8 model raised by FP4-run factors. FP8 runs sit below the model (R1 B300 FP8 0.75 at 35;
  Qwen3.5 GB300 FP8 0.80). Say so on the slide: every candidate reference is GPU-favourable against FP8 evidence. The
  model's FP4 Qwen3 B300 with no factor is 162,572 tok/s (chat), above all of them, if a public NVFP4 checkpoint exists.
- EXP56's note still lacks its result section.

## Deck wording I would accept
"Qwen3-235B, speculation on both sides, 35 tok/s per user, chassis ÷ B300 per four-year dollar, HBM4 per chip: **about
parity on chat (0.97), ahead on coding (1.08)** when the B300 is raised by Qwen3.5's own measured ÷ model factor at the
layout NVIDIA ran (1.33, GB300, one run at 46 tok/s); 1.08 / 1.20 if the model's unmeasured best layout is used; 0.83 / 0.92
with DeepSeek-R1's B300 factor (GPU-favourable bound). No Qwen3 B300 measurement exists."

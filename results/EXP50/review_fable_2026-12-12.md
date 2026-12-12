# Adversarial review of EXP49, EXP50 and the speed/context sensitivity (slides 65, 70)

Fresh reviewer (Claude Fable 5.2 subagent), 2026-12-12 01:12 PST. Read-only: JSON results, tool code, and short step-model
calls (`best_at_target`, `step_time`, `chassis.evaluate`). No AISim run, no file edited.

## Verdicts
| Claim | Verdict |
|---|---|
| EXP49 TTFT rule reproduces the earlier TPOT-bound cells | **stands** (count is 47, not 46) |
| EXP49 Llama HBM4 0.94 chat / 1.25 coding; HBM3E 1.14 / 1.06 | chat **stands**; coding **stands with changes** (a range, 0.97–1.32) |
| EXP49 "R1 numbers unaffected by the clamp" | **not verified** (argument from mean lengths) |
| EXP50 "HBM4 leads the B300 at every speed" (Qwen3) | **stands with changes** (smaller leads; 20 tok/s coding not steady) |
| EXP50 "lead grows 1.52 → 1.73–1.76 at 50–75" | **does not stand** |
| EXP50 "HBM3E near parity at 50" (1.03 / 1.13) | **does not stand** on the like-for-like B300 (0.76 / 0.90) |
| Steady speed sensitivity (`speed_context.json`) | **stands with changes** (B300 extrapolation not unique; knife-edge at 50) |

## Blocker 1: at 50 tok/s the two B300s in the formula are different machines
The applied number is steady ratio (denominator: `gpu_reference`) × chassis factor ÷ B300 factor (from the EXP47 table).
At 35 tok/s the table's mean-length control reproduces the reference (39.2k vs 39.7k coding, 71.8k vs 74.1k chat), so the
product equals a direct replay comparison. At 50 it does not [`results/EXP50/u50.json`, `speed_context_gpu_cache.json`]:

| Qwen3, 50 tok/s | reference B300 (steady denominator) | like-for-like table, mean-length control | table ÷ reference |
|---|---|---|---|
| chat | 32,300 tok/s | 45,445 | 1.41 |
| coding | 19,662 | 24,344 | 1.24 |

Cause: the reference carries R1's correction as a throughput multiplier (×1.616) on the raw model's best layout (coding:
tensor parallel 4, no expert parallel, batch 122, 12.2k); the table carries it as a step-time scale (÷1.231) on the
35 tok/s layout (tp8, ep8). Near the step floor a 1.23× faster step is worth far more than 1.6× throughput. The chassis
side is consistent (control ÷ steady = 0.98–0.99). The project's own GPU-favourable rule ("the better of") selects the
stronger B300. Trace goodput ÷ trace goodput against the table B300, with the cost ratio backed out of the steady ratio
(HBM4 1.765, HBM3E 2.284):

| 50 tok/s | slide | direct against the table B300 |
|---|---|---|
| HBM4 coding / chat | 1.73 / 1.61 | **1.37 / 1.19** |
| HBM3E coding / chat | 1.13 / 1.03 | **0.90 / 0.76** |

By EXP50's own decision rule 1.37 ÷ 1.52 = 0.90 sits on the "cut to flat" / "reversed" boundary, not "kept".
**Fix:** at each speed set the steady denominator to max(reference, table control at that speed), or report the direct
replay ratio; restate slide 70 as a range (HBM4 coding 1.37–1.73 at 50) and the rule's outcome as "not kept".

## Blocker 2: the 75 tok/s B300 factor comes from a B300 running 13–16 % of the reference's throughput
At 75 the table (still tp8/ep8) has a control of 1,783 (chat) / 1,409 (coding) tok/s against a reference of 13,621 / 8,740;
`best_at_target` picks tp8 with no expert parallel there (batch 71–111). The table's factors 0.792 / 0.795 are integer
ratios of 19/24 and 15/19 concurrent sequences spread over eight expert groups (about two per group) under slowest-group
timing. Meanwhile the HBM4 chassis switched to no expert parallel at 75 and its factor rose to 0.92–0.95 (0.81–0.83 with
ep 9 at 50). The comparison at 75 is therefore chassis-without-imbalance against B300-with-maximal-imbalance in a layout
the reference does not use. The deviation is chassis-favourable, not neutral. With a B300 factor equal to the chassis's
own no-expert-parallel factor, HBM4 is 1.48 coding / 1.31 chat; with the 35 tok/s factor held, 1.55 / 1.40.
**Fix:** build the B300 table in the reference layout at each speed (as the chassis table re-picks its layout), rerun 75
(and 50 coding, where the reference is tp4 × 2); until then show 75 as "about 1.3–1.55, B300 factor not measured" and
remove 1.76.

## Major 3: the AISim B300 factor at 50 is also off-regime
AISim's B300 selects 89–175 concurrent sequences (4.4–8.7k tok/s, 22–27 % of the reference) because its ~18 ms floor
nearly fills the 20 ms target. Its factors (0.780 / 0.692) describe a machine pinned at its floor. The asymmetric rule
only chooses between two off-regime factors; it was applied consistently in code (`exp50_speed_replay.py`, checked on
every cell), but it does not bound the error. The sentence "the B300 loses more to real traffic at high speed" rests on
these two factors only. **Fix:** as Blocker 2; drop the mechanism sentence until a reference-layout table confirms it.

## Major 4: the steady ratio at 50 is a knife-edge on one shared parameter
Step breakdown at coding lengths [`model/gpu_step.step_time`]: expert-parallel layouts carry a 10.5 ms fixed term on both
sides (53 µs per layer; granted "GPU-equal" to a chip that does not exist). At 20 ms the B300 (tp8/ep8) has
20 − 10.5 − 6.0 (batch-independent) = 3.5 ms of batch budget, HBM4 5.6 ms. The raw model B300 halves from 35 to 50
(25.7k → 12.2k) while HBM4 goes 32.6k → 18.7k; about 1 ms on the floor moves the B300 batch by roughly 30 %. The gain is
real in direction (HBM4: 14.3 TB/s raw per chip × 9 against 8 TB/s × 8) but its size at 50 is not robust. No B300 Qwen3
measurement exists at 50 or 75. **Fix:** add a ±20 % fixed-term sensitivity at 50/75 to `phase7_speed_context.py`; label
50–75 "model extrapolation, no measurement".

## Major 5: EXP49 Llama HBM4 coding 1.25 is set by the TTFT threshold, not by TPOT
Both coding cells are capacity-bound: trace 440 sequences at median TPOT 18.6 ms, control 705 at 23.3 ms (target 28.6),
control p90 TTFT 1.61 s [`results/EXP49/ext.json`]. The 0.808 factor is where a whole-run p90 crosses 2 s: 1.20 (0.45 s),
1.32 (5 s), 0.97 (p99). The cited MLPerf server rule is a p99 rule, and the note says the percentile was not checked.
Chat is robust (0.93–0.95). **Fix:** slide 65 bar as 1.25 with a 0.97–1.32 whisker and "queue-limited" label; verify the
MLPerf percentile from a saved public source and, if p99, make p99 primary with a steady-window TTFT (keep per-request
records) so the start-up burst does not cut the B300 control.

## Minor
6. **R1 clamp audit.** "KV holds 174–324 sequences, below the grid top 336–420" uses mean lengths; admission is by
   tokens, so a short-request cluster can exceed the mean count, and the ranges nearly touch. Fix: rerun the five layouts
   with extended tables or log the maximum running batch.
7. **20 tok/s.** HBM4 coding cells never fail on TPOT (35.8 / 42.3 ms against 50, `first_fail` null): capacity-bound and
   not steady. HBM4 chat: the steady layout is three 3-chip replicas (63k tok/s, KV-limited) but the replay table (built
   at 8k) is one 9-chip replica (control 54k). Concurrency above 2,400 (10 % of the window) puts the start burst into
   whole-run p90 TTFT. Treat 20 tok/s as diagnostic only.
8. **Slide 70 figure text** gives HBM4 1.32 and HBM3E 1.28 at 20 tok/s (the held values); measured are 1.22 and 1.32.
9. **R1 factor quoted "1.48 at 20 → 1.73 at 75"**; reference ÷ (8 × model) from the cache gives 1.37, 1.55, 1.62, 1.63.
10. **"About 7 TB/s per chip" (HBM4)**: the device entry is 14.3 TB/s raw, 8.9 TB/s at efficiency 0.62.
11. **Gate count**: 52 cells − 5 flagged = 47 unchanged, not 46 [`gate_p90_2000.json`].
12. Extended rows reach batch 481 per one-chip replica at 1k context against a maximum of 53 at 8k; rows inside the old
    grid are identical, but the step model's validity at that batch was not checked against any measurement [unverified].

## What survives
HBM4 per chip is ahead of the B300 on Qwen3 at 35 and 50 tok/s on both windows under every B300 variant examined
(coding 1.37–1.73, chat 1.11–1.61). Supported wording: "HBM4's lead holds from 35 to 50 tok/s per user (about 1.4–1.7×
on coding); whether it grows depends on how the B300 correction is extrapolated; 75 tok/s is not measured on a
comparable B300; HBM3E is behind at 50 and above on the like-for-like B300."

# EXP66: Qwen3-235B on long-context conversation traffic, with speculation on both sides

Preregistered 2026-12-12 23:25 PT (Claude Opus 5.5, research session), before any replay on this window.

## Question
The speculation-basis context sweep (`results/PHASE7/spec_context.json`, slide 77) puts every chassis design at or above the
HGX B300 on Qwen3-235B from 32k tokens in, and HBM3E per chip ahead of HBM4 from 8k, but only in the steady model: real
traffic was replayed only on the 2.2k / 5.8k Bailian windows. On real long-context conversation traffic, with speculative
decoding on both sides, does any design reach the B300 per four-year dollar, and does HBM3E lead HBM4 there?

## Window
The full public Mooncake conversation trace (FAST'25 release; `~/vidur-rl-explain/vidur-rl/data/processed_traces/
mooncake_conversation_trace.csv`), rows with prompt + output ≤ 122,752 tokens (the rule of the 2,000-request ConvHW window),
converted with `~/vidur-rl-aisim/tools/window_to_mooncake.py` at time scale 4.8 → `results/EXP66/traces/conv_full_s4.8.jsonl`
(12,020 requests; mean 12,445 in / 342 out; median 7,407, p90 27,806; 6.9 % ≥ 32k). Its first 2,000 lines equal EXP45 arm A's
window byte for byte (checked by the runner). Arm A's 2,000 requests left HBM4 unqualified (steady-window share 0.40); six
times as many requests should qualify it. Not committed to git (81 MB; rebuilt by the steps above).

## Method (`tools/exp66_conv_replay.py`)
- Machinery of EXP45 arm C: AISim, `Qwen/Qwen3-235B-A22B-FP8`, 96,256 KV bytes per token, slowest-group mode, crash or
  refusal counted as a failure; layouts and timing tables chosen at 8k in / 1k out as in every EXP45 arm; the three replayed
  designs (EXP44 seeds, evaluator v5.7). Standing goodput rule: median TPOT within 35 tok/s per user and p99 TTFT ≤ 2 s over
  the steady window (EXP51), tables extended to the KV capacity (EXP49 amendment A).
- B300 rows on the same window first (EXP17 settings, DEP8; real and mean-length goodput, bracket start 256) → B300 traffic
  factor. Chassis traffic factor ÷ B300's = adjustment. A trace qualifies if every run behind it spends ≥ 0.5 of the replay in
  the steady window.
- `apply`: steady ratio at the window's mean lengths (12,445 / 342), serving term off, without drafts and with drafts on
  both sides (EXP53 rule for the B300 reference, acceptance 0.5 / 0.6 / 0.7, 0.6 fitted); applied = steady without drafts ×
  adjustment × (steady with ÷ without). Range: lower end = B300 with R1's measured uplift; upper end × 1.166 (EXP57's Qwen
  same-layout factor), neither preferred (EXP60).
- Budget: ≤ 8 CPU-hours on the Mac, one process, not under nice (AISim calls os.nice); 0 GPU; no proposer calls.

## Decision rule (α 0.6, qualifying families only)
- **Supported on long-context Qwen3 traffic** for a design if its lower end ≥ 1.0.
- **Refuted** for a design if its upper end < 1.0.
- Otherwise **open**. "HBM3E leads HBM4" if HBM3E's range lies above HBM4's at both ends.
- Expected from the steady sweep at ~12k and arm A's adjustments (HBM3E 0.897 on the 2,000-request window): HBM3E about
  0.95–1.15, HBM4 about 0.9–1.15, chiplets about 0.8–1.0. A result far outside these is checked before it is reported.

## Known limits, stated in advance
- The B300 factor is AISim's B300. The EXP47 / EXP50 rule also replays a B300 timed like the chassis (our step-model table)
  and uses the stronger B300; that check is a second step (next session) and the result stays interim until it is done.
- Layouts at 8k: a layout chosen at 12k could differ; the steady ratio is length-matched, the traffic adjustment is not.
- The B300 reference has no measured Qwen3 run at 12k (step model × R1's factor at 8k, the evaluator rule).

## Amendment A (2026-12-12 23:27 PT, after the first ten B300 runs, before any chassis run)
The B300's p99 time to first token over the steady window is 2.14–2.48 s at every load from 6 to 256 concurrent requests
(p90 0.56–0.66 s; `results/EXP66/replay.log`). On this window that tail is the prefill of prompts up to 122k tokens, flat with
load, not queueing, so EXP51's p99 ≤ 2 s cap would reject the B300 at every load and leave the factor undefined. The cap's
purpose (EXP49) is to catch capacity-bound layouts that queue instead of slowing; queueing moves most requests, so the cap
becomes **p90 TTFT ≤ 2 s over the steady window** (`GOODPUT_TTFT_PCT=win_p90`) for both machines. The TPOT-only reading
(EXP45 arm A/C rule) is reported beside it. The ten B300 runs are reused (same settings; only the acceptance test changed).

## Result (2026-12-12 23:36 PT; exploratory replays done, verdict by the preregistered rule)
Replays (`tools/exp66_conv_replay.py replay`, about 4 minutes of AISim; amendment A rule): every run qualifies. B300 (AISim,
DEP8): goodput 7,241 tok/s on the trace against 9,562 on mean lengths, **factor 0.757** (window shares 0.85 / 0.71).
Chassis slowest-group factors and adjustments (÷ 0.757): **HBM3E 0.724 → 0.956, HBM4 0.818 → 1.080 (qualifies now: window
share 0.77, against 0.40 on arm A's 2,000 requests), GDDR7 via chiplets 0.708 → 0.935** [sim, AISim; `results/EXP66/*.json`].
Step 2, B300 timed like the chassis (`tools/exp66_b300_table.py`, EXP47's step-model table): variant B (calibrated) factor
**0.800**, variant A 0.732, both qualified. EXP47's asymmetric rule takes the B300 that gives the lower chassis number, so
every adjustment is cut by 0.757 ÷ 0.800 = 0.947 [sim; `results/EXP66/b300_table.json`].
Length-matched steady ratio at 12,445 / 342 (serving term off): without drafts HBM3E 1.170, HBM4 1.723, chiplets 0.899
[model]. With drafts on both sides and the rule above, chassis ÷ HGX B300 per four-year $, margin 0.5 (`results/EXP66/applied.json`):

| design | α 0.5 | **α 0.6 (fitted)** | α 0.7 | without drafts |
|---|---|---|---|---|
| HBM4 per chip | 1.15–1.34 | **0.99–1.16** | 0.88–1.03 | 1.76 |
| HBM3E per chip | 1.02–1.19 | **0.94–1.10** | 0.90–1.05 | 1.06 |
| GDDR7 via chiplets | 0.84–0.98 | **0.78–0.90** | 0.74–0.87 | 0.80 |

Range = B300 with R1's measured uplift .. × 1.166 (Qwen same-layout factor) [model × sim].
**Verdict (preregistered rule, α 0.6): HBM4 open (lower end 0.99), HBM3E open (0.94), GDDR7 via chiplets refuted (upper
end 0.90; applied.json 0.9047). HBM3E does not lead HBM4 on this traffic (the preregistered test); the two are tied within replay resolution,
HBM4 ahead at α ≤ 0.65 and HBM3E at α 0.7 (fresh review, finding 1).** Before the EXP47 cut, HBM4's lower end was 1.05 (the
letter of "supported"); the like-for-like B300, preregistered as part of the result, removes that.
The p90 TTFT cap of amendment A never binds (highest steady-window p90 in any passing run 1,014 ms), so the result equals the
TPOT-only reading; under the original p99 cap every run of every machine fails. The TTFT tail is load on the fixed prefill
pool (32 workers in every run), the same for any machine at the same request rate (review finding 2). Sensitivity: a p90 cap
of 1 s would lower HBM4 to about 0.92–0.99 at α 0.6, tying or reversing the order with HBM3E.
Readings:
- The steady context sweep (slide 77) put HBM3E ahead from 8k (here steady with drafts: HBM3E 1.04 vs HBM4 0.97 at the
  lower end); real traffic closes the gap, because HBM4 loses less to traffic than the B300 does (adjustment 1.08) and HBM3E
  more (0.96). At α 0.6 the two HBM designs are within 3–8 % of each other on every replayed Qwen3 trace (chat 2.2k: HBM4
  ahead; coding 5.8k: HBM3E ahead; conversation 12.4k: HBM4 ahead); at α 0.7 HBM3E leads on all three. Neither is the clear
  recommendation. (EXP57 and EXP66 move acceptance by different rules, so cross-trace comparisons at α ≠ 0.6 are rough.)
- Acceptance decides as much as the B300 uplift: public EAGLE-3 acceptance for Qwen3-235B on chat-like data is 0.62–0.72
  (`results/EXP57/public_acceptance.json`), which puts HBM4 at about 0.88–1.16 and HBM3E at about 0.90–1.10.
- Long context helps less on real traffic than in the steady sweep: 6.9 % of requests are ≥ 32k, the mean is 12.4k.
Limits: the traffic factors are measured without drafts on fixed layouts (B300 DEP8; with drafts its best layout is
tp4 ep4 at batch 524, and EXP47 shows the factor depends on batch), so they are assumed independent of speculation;
each factor is resolved to about ±2–3 % by the concurrency bisection; layouts and tables at 8k (as every EXP45 arm); TTFT cap at p90 (amendment A); the B300 reference has no measured Qwen3
run at 12k; output length 342 is short, so the steady ratio weights prefill-heavy requests little (decode-only question).
Compute: about 0.2 CPU-h (Mac), 0 GPU. Fresh Opus 5.5 review (`results/EXP66/review_2026-12-12.md`): "stands with changes";
the numbers reproduce; findings 1, 2, 3 and 4 applied above.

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

## Amendment A (2026-12-12 23:30 PT, after the first ten B300 runs, before any chassis run)
The B300's p99 time to first token over the steady window is 2.14–2.48 s at every load from 6 to 256 concurrent requests
(p90 0.56–0.66 s; `results/EXP66/replay.log`). On this window that tail is the prefill of prompts up to 122k tokens, flat with
load, not queueing, so EXP51's p99 ≤ 2 s cap would reject the B300 at every load and leave the factor undefined. The cap's
purpose (EXP49) is to catch capacity-bound layouts that queue instead of slowing; queueing moves most requests, so the cap
becomes **p90 TTFT ≤ 2 s over the steady window** (`GOODPUT_TTFT_PCT=win_p90`) for both machines. The TPOT-only reading
(EXP45 arm A/C rule) is reported beside it. The ten B300 runs are reused (same settings; only the acceptance test changed).

## Result
(pending)

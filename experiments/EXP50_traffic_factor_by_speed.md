# EXP50: does the real-traffic adjustment hold at other per-user speeds? (Qwen3-235B, HBM designs and B300)

Preregistered 2026-12-12 00:26 PT (Claude Opus 5.5, research session), before any EXP50 run.

## Question
Slide 70 / `results/PHASE7/speed_context.json` show the HBM4-per-chip chassis's lead over the HGX B300 growing with per-user
speed on Qwen3-235B coding traffic (1.32× at 20 tok/s, 1.52× at 35, 1.77× at 50, 1.55× at 75 per four-year $), but the traffic
adjustment (chassis loss to real traffic ÷ B300 loss) was measured at 35 tok/s only and held. At other speeds both systems run
other batches and the B300's loss to traffic changes. Does the measured adjustment at 20, 50 and 75 tok/s keep the claim?

## Method
- Same as EXP45 arm C + EXP47 + EXP49: the EXP44 seeds (HBM4, HBM3E per chip, GDDR7 via chiplets), Qwen3-235B FP8, the
  24k-request Bailian chat and coding windows, slowest-group replay, goodput = largest concurrency with median TPOT ≤ 1/u
  **and** p90 TTFT ≤ 2 s (EXP49 rule), replay tables with batch rows up to the KV capacity at 1k context (EXP49 amendment A).
- Per u ∈ {20, 50, 75}: chassis table built at u (layout re-picked by the evaluator at that speed); B300 in AISim (8 GPUs,
  attention data parallel 8, expert parallel 8, as EXP45 arm C); B300 timed like the chassis (EXP47 variant B table, its
  35 tok/s scale kept, operating point at u). Applied number = steady ratio at the window's lengths and u
  (`results/PHASE7/speed_context.json`) × chassis factor ÷ B300 factor, with EXP47's asymmetric rule (the table factor is
  used only when it lowers the number). Qualification: window share ≥ 0.5 for every cell used.
- New option in `tools/exp13_replay.py`: `GOODPUT_TPOT_MS` (default 1000/35 = unchanged). Runner `tools/exp50_speed_replay.py`,
  output `results/EXP50/`, work folders per speed. Budget ≤ 3 CPU-h on the Mac, one AISim process, not under nice; no GPU.

## Decision rule (HBM4, coding window, the slide-70 claim)
- **Claim kept** ("the lead grows with per-user speed"): measured value at 50 tok/s ≥ the measured 35 tok/s value (1.52)
  and both qualify.
- **Claim cut** to "roughly flat with speed": 50 tok/s value within 0.9–1.0× of 1.52.
- **Claim reversed**: below 0.9 × 1.52 = 1.37. Chat window, HBM3E and chiplets reported alongside; the slide shows the
  measured values in place of the held ones whatever the outcome.

## Prior
At higher per-user speed both systems run smaller batches, so both lose less to traffic variation; the adjustment should
stay within ±10 % and the claim be kept or cut to flat.

## Amendment A (registered 2026-12-12 00:47 PT, after the 20 tok/s B300-table cells, before any rerun)
At 20 tok/s the B300 table (EXP47's builder, batch rows to 1.3× the max batch at 8k + 1k) stopped both its trace and its
mean-length control at 2,309 sequences with TPOT 30–45 ms under the 50 ms target: the grouped table fails past its last
batch row, which the runner counts as a failure, so the cell is grid-bound, not latency-bound (the EXP49 amendment-A artefact
on the B300 side). Change: the B300 table's batch rows are extended to its KV capacity at 1k context, as the chassis tables
already are; rows inside the old grid are unchanged (checked). Every B300-table cell at each speed whose selected
concurrency reached the old grid top (2,310 sequences per replica) is rerun in a new work folder (`work_b300_table_ext`), and so
is every cell of that speed whose bracket met a grid crash (at 20 tok/s all four: the coding trace stopped at 1,962 after a
crash at 2,771, window share 0.40); cells that stopped below the top without a crash are kept (50 tok/s: all four). The chassis cells are not affected (their tables were extended from the start).

## Deviation (decided 2026-12-12 00:58 PT, written 01:04; after the 75 tok/s B300 cells, before any 75 tok/s chassis number)
At 75 tok/s (13.3 ms per token) AISim's own B300 has no goodput on any window: its step floor (~18 ms, EXP45 check c) is
above the target, so every B300 AISim cell is concurrency 0 and its traffic factor undefined. At 75 tok/s the B300 factor
is therefore the like-for-like table's alone (qualification from the table cells), and the asymmetric rule cannot apply.
The runner's first pass stopped on the missing factor (no chassis number was produced); it was patched and rerun from the
cached runs.

## Result (2026-12-12 01:07 PT)
Qwen3-235B, tokens per four-year $ ÷ HGX B300, seller's margin 0.5, steady ratio at each window's own lengths × the traffic
adjustment **measured at that speed** (35 tok/s: EXP47's applied values). In brackets the value with the 35 tok/s adjustment
held (slide 70 before this experiment). "n.q." = a cell under half its run in steady state (diagnostic only)
[model × sim, `results/EXP50/u20.json`, `u50.json`, `u75.json`]:

| design, window | 20 tok/s | 35 | 50 | 75 |
|---|---|---|---|---|
| HBM4 per chip, coding (5.8k in) | 1.22 n.q. (1.32) | **1.52** | **1.73** (1.77) | **1.76** (1.55) |
| HBM4 per chip, chat (2.2k in) | 1.13 (1.16) | 1.11 | 1.61 (1.63) | 1.52 (1.40) |
| HBM3E per chip, coding | 1.32 n.q. (1.28) | 1.07 | 1.13 (0.91) | 0.90 (0.71) |
| HBM3E per chip, chat | 1.06 (1.00) | 0.94 | 1.03 (0.84) | 0.76 (0.60) |
| GDDR7 via chiplets, coding | 1.09 (1.03) | 0.81 | 0.90 (0.70) | 0.65 (0.50) |
| GDDR7 via chiplets, chat | 0.90 (0.83) | 0.74 | 0.83 (0.66) | 0.50 (0.39) |

B300 traffic factors (trace ÷ mean-length goodput): AISim 0.878 / 0.898 at 20, 0.780 / 0.692 at 50, none at 75 (step floor
above 13.3 ms); the like-for-like table 0.742 / 0.786 at 50 and 0.792 / 0.795 at 75 (chat / coding). At 20 tok/s the
extended table's trace cells ran under half their window in steady state (amendment A), so the AISim factor is used there.

**Decision rule: claim kept.** HBM4 on coding at 50 tok/s is 1.73 (qualified) ≥ its 1.52 at 35. The held adjustment was
close for HBM4 (within 2 % at 50, 12 % low at 75) but **understated HBM3E and the chiplet design at 50–75 tok/s (held values 18–24 % below the measured ones)**:
the B300 loses more of its goodput to real traffic at high per-user speed (0.69–0.80) than at 35 (0.79–0.85), while the
chassis loses about the same (0.81–0.97). At 20 tok/s the coding cells of both HBM designs miss steady state (share 0.49):
the B300 and the chassis run 1,500–2,300 concurrent sequences against a 24,000-request window.

**Reading.** On Qwen3 the HBM4 per-chip chassis is ahead of the B300 at every speed from 20 to 75 tok/s per user on both
windows (1.11–1.76), and its lead grows from 35 to 50–75 tok/s. HBM3E per chip is near parity at ≤ 50 tok/s (0.94–1.13)
and behind at 75 (0.76–0.90); GDDR7 via chiplets is behind except at 20 tok/s coding (1.09). Conditions as before: seller's
margin 0.5, decode only, B300 not Rubin; at 75 tok/s the B300 factor rests on our table alone. Compute: ~0.7 CPU-h (AISim),
0 GPU, no subagents.

## Amendment B (registered 2026-12-12 01:10 PT, before any run): Llama-3.1-70B at 50 tok/s per user
Same question for the dense model (EXP46 / EXP49 at 35 tok/s: HBM4 0.94 chat / 1.25 coding; held at 35, the steady model
gives HBM4 1.43 / 1.66 at 50). Method as EXP49 + this note: AISim B300 at TP1 × 8, TP2 × 4 and TP4 × 2 (best absolute trace
goodput per window, EXP46's rule), the Llama B300 table (EXP47 amendment A scale, operating point at 50 tok/s, batch rows to
its KV capacity at 1k), the three seeds' Llama tables at 50 tok/s with extended batch rows; TPOT ≤ 20 ms and p90 TTFT ≤ 2 s;
asymmetric rule; steady ratios from `results/PHASE7/speed_context.json` (llama, u50). Runner `tools/exp50_llama.py` →
`results/EXP50/llama_u50.json`. Read-out only (no separate decision rule): does HBM4's Llama lead at 50 tok/s hold on both
windows once the adjustment is measured?

## Fresh review (Fable 5.2, 2026-12-12 01:12) and amendment C (registered 01:16 PT, before any run)
Review: `results/EXP50/review_fable_2026-12-12.md`. Blocker 1: at 50 tok/s the steady denominator (our B300 reference: the
step model's best layout at that speed × R1's measured ÷ model factor) and the like-for-like table (EXP47's 35 tok/s layout
tp8/ep8 with a step-time scale) are different machines: the table's mean-length goodput is 1.24× (coding) and 1.41× (chat)
the reference (at 35 they agree within 3 %); against the stronger one HBM4 is 1.37 / 1.19, not 1.73 / 1.61. Blocker 2: at
75 the table stays in tp8/ep8 at 1.4–1.8k tok/s (13–16 % of the reference, which uses tp8 without expert parallel) and its
factor (0.79) is an imbalance artefact of ~2 sequences per expert group; chassis-favourable. Majors: AISim's B300 at 50 is
also off-regime (its ~18 ms floor); the steady ratio at 50 is sensitive to the shared fixed term; Llama HBM4 coding 1.25 is set
by the TTFT threshold (0.97–1.32). Accepted in full; the slide-70 claim "lead grows with speed" is withdrawn now.
**Amendment C:** a B300 table **in the reference's own layout at each speed and window** (best_at_target: 35 chat/coding and
50 chat tp8 ep8 attention-DP; 50 coding tp4 × 2 replicas; 75 tp8 no expert parallel), its step time scaled so that its
throughput at the speed target equals the reference at that window's lengths, batch rows to the KV capacity at 1k; replayed
like the chassis (grouped slowest-group when attention-DP, plain otherwise), u ∈ {35, 50, 75}, both windows, EXP49 goodput
rule. 35 tok/s is the check (its factor should be near EXP47's 0.79–0.85). **Applied number from now on (GPU-favourable):**
the minimum over every qualified B300 variant: AISim's B300, EXP47's table, and the reference-layout table, each with its
mean-length level capped from below by the reference (i.e. steady ratio × chassis factor × reference ÷ max(reference ×
factor, the variant's trace goodput)). Decision rule unchanged (HBM4 coding at 50 vs at 35).

## Result after the review (amendment C, 2026-12-12 01:22 PT) — supersedes the 01:07 table for 50 and 75 tok/s
Reference-layout B300 tables reproduce the reference within 1–2 % at every speed (control ÷ reference 0.984–0.995); their
traffic factors: 35 tok/s 0.797 chat / 0.852 coding (EXP47's table 0.788 / 0.846: check passed), 50 tok/s 0.730 / 0.941
(tp4 × 2 on coding), 75 tok/s 0.893 / 0.936 (tp8, no expert parallel) [sim, `results/EXP50/ref_table.json`]. Applied =
steady × chassis factor × reference ÷ the strongest B300 variant (AISim's, EXP47's table, the reference-layout table; each
max(reference × factor, own trace goodput)) [model × sim, `results/EXP50/applied_review.json`]:

| Qwen3, ÷ HGX B300 per four-year $ | 35 tok/s | 50 | 75 | binding B300 at 50 / 75 |
|---|---|---|---|---|
| HBM4 per chip, coding / chat | **1.52** / 1.11 | **1.40** / 1.20 | **1.49** / 1.35 | EXP47 table / reference-layout table |
| HBM3E per chip, coding / chat | 1.07 / 0.94 | 0.91 / 0.77 | 0.76 / 0.67 | same |
| GDDR7 via chiplets, coding / chat | 0.81 / 0.74 | 0.72 / 0.62 | 0.55 / 0.44 | same |

(35 tok/s: the published EXP47 values; the reference-layout table there gives HBM4 coding 1.51, within 1 %, from its extended
batch rows; kept, see Decisions 01:22.) **Decision rule: claim cut to "roughly flat with speed"** — HBM4 coding at 50 is
1.40 = 0.92 × its 35 value (0.9–1.0 band). HBM4 per chip stays ahead of the B300 at 35, 50 and 75 tok/s on both windows
(1.11–1.52); HBM3E and the chiplet design fall behind as speed rises (HBM3E 0.67–0.91 at 50–75). 20 tok/s stays diagnostic
(coding cells not steady; no reference-layout table run). The mechanism sentence of the 01:07 result ("the B300 loses more to
traffic at high speed") is withdrawn: on the reference-layout tables the B300's factor at 50–75 is 0.73–0.94, not uniformly
lower than at 35. Remaining caveats from the review: the steady ratio at 50–75 rests on a shared fixed per-layer term (a
±20 % sensitivity is still to run) and no measured B300 Qwen3 point exists above 35 tok/s per user.

## Sensitivity D (registered 2026-12-12 01:25 PT, before any run): the shared fixed per-layer time (review major 4)
All fixed step terms (per layer 53 µs, per collective, per expert dispatch) × 0.8 and × 1.2 on both sides (B300 fit and
chassis), the B300 reference re-anchored to R1's measured point as usual; steady ratios recomputed for HBM4 and HBM3E per chip
at 35 / 50 / 75 tok/s on both windows (Qwen3); amendment C's traffic adjustments held. Script `tools/exp50_fixed_time.py` →
`results/EXP50/fixed_time.json`. Read-out: if HBM4 coding stays ≥ 1.2 at every speed under both settings, "ahead at every
speed" stands; report the spread.

## Sensitivity D result (2026-12-12 01:26 PT)
Fixed step terms × 0.8 / 1.0 / 1.2 on both sides (Qwen3, ÷ B300 per four-year $, traffic adjustments held)
[model × sim, `results/EXP50/fixed_time.json`; × 1.0 reproduces the applied values exactly]:

| HBM4 per chip, coding / chat | 35 tok/s | 50 | 75 |
|---|---|---|---|
| × 0.8 | 1.54 / 1.16 | 1.49 / 1.09 | 1.63 / 1.46 |
| × 1.0 | 1.52 / 1.11 | 1.40 / 1.20 | 1.49 / 1.35 |
| × 1.2 | 1.48 / 1.11 | **1.00 / 0.85** | 1.33 / 1.27 |
| HBM3E, coding / chat, range over k | 0.98–1.15 / 0.87–1.01 | 0.87–0.97 / 0.77–0.78 | 0.65–0.93 / 0.54–0.90 |

**Read-out: "ahead at every speed" does not stand as a general statement.** At 35 tok/s HBM4's lead is robust to the shared
fixed time (1.48–1.54 coding, 1.11–1.16 chat). At 50 tok/s it hinges on it: with 20 % more fixed time per layer HBM4 is at
parity on coding (1.00) and behind on chat (0.85), because both machines spend most of the 20 ms step on fixed overhead and
the B300 re-picks a cheaper layout. Supported wording: "HBM4 per chip leads the B300 at 35 tok/s per user; above that its
lead depends on per-layer overheads that no public measurement pins down for either machine at those speeds."

## Amendment B, revised (registered 2026-12-12 01:50 PT, before any run of this version)
The first Llama attempt (01:13) stopped on a full disk after one AISim B300 cell and used the pre-review method. Redone with
the reviewed method: Llama-3.1-70B FP8 at 50 tok/s per user; AISim B300 TP1/2/4 (best absolute trace goodput per window), the
EXP47-layout Llama table at 50 tok/s, and a B300 table in the reference's own layout (best_at_target at each window's lengths,
step-time scale to the reference); the three seeds on extended tables; goodput rule TPOT ≤ 20 ms and steady-window p99 TTFT ≤
2 s (EXP51); applied = against the strongest simulated B300 (Decisions 01:16); fixed per-layer time ±20 % band on the steady
ratio (sensitivity D method). Runner `tools/exp50_llama.py` (rewritten), fresh folders `results/EXP50/llama_u50_v2/`. Read-out
only: Llama HBM4 / HBM3E at 50 tok/s against 35 (0.93 / 1.06 HBM4, 1.14 / 1.06 HBM3E).

## Amendment B result (2026-12-12 02:06 PT): Llama-3.1-70B at 50 tok/s per user
[model × sim, `results/EXP50/llama_u50_v2.json`; rule: TPOT ≤ 20 ms and steady-window p99 TTFT ≤ 2 s; against the strongest
simulated B300, which is the EXP47-layout table on both windows (AISim TP2 / TP4 and the reference-layout table weaker)]

| Llama-70B, ÷ HGX B300 per four-year $ | 35 tok/s (EXP51) | 50 tok/s | fixed time ±20 % at 50 |
|---|---|---|---|
| HBM4 per chip, chat / coding | 0.93 / 1.06 | **1.44 / 1.42** | 1.40–1.55 / 1.42–1.43 |
| HBM3E per chip | 1.14 / 1.06 | 0.78 / 0.88 | 0.73–0.81 / 0.77–0.98 |
| GDDR7 via chiplets | 0.84 / 0.79 | 0.61 / 0.68 | 0.57–0.66 / 0.58–0.77 |

Why HBM4 gains: its nine one-chip replicas (14.3 TB/s raw each) keep almost their whole throughput from 35 to 50 tok/s per
user (steady model 22.8k → 21.0k tok/s) and at 50 are no longer KV-capacity-bound (batch 47 against a limit of 53), so on
real traffic they stop queueing (chat factor 0.92); the B300's throughput falls with its batch. HBM3E and the chiplet design
(three 3-chip tensor-parallel replicas) lose ground as on Qwen3. On the dense model the fixed-time band is narrow (no expert
dispatch term). All cells qualified. Compute ~0.3 CPU-h.

## Fresh review of amendment B (Opus 5.5 subagent, 2026-12-12 02:13; `results/EXP50/review_llama50_2026-12-12.md`)
Verdict: stands with changes; **"HBM4 ~1.4× on Llama at 50 tok/s" is not reported.** The arithmetic and all replay cells check
out (none grid-, crash- or window-bound). Blocker: the jump comes from the B300 step model's fixed and collective overheads,
fitted on DeepSeek-R1; at 50 tok/s the model puts Llama on 2–4 GPUs and charges ~7 ms fixed + 2.5–3.8 ms communication, while
public InferenceX B200 Llama-70B FP8 runs (in the repo) measure 14.6 / 9.7 / 6.6 / 5.4 ms per token at 1 / 2 / 4 / 8 GPUs
against the model's 16.3 / 13.0 / 10.1 / 8.6. Refitted to those (33 µs per layer, 5 µs per collective), HBM4 is ~1.20 chat /
1.14 coding at 50 and ~0.93 / 0.97 at 35; HBM3E ~0.71 / 0.77 at 50. Majors: the stated mechanism was wrong (the traffic
adjustment barely moves; the gain is all in the steady ratio); HBM4 is still capacity-limited on coding at 50; the ±20 %
band scales both sides and cannot detect a GPU-only overhead error; no speculative decoding on either side for Llama. Our
Llama B300 reference has **no measured B300 Llama point** (`run_exp03.gpu_side`: measured 0, model only × R1's correction).
**Reported instead:** Llama HBM4 at 50 tok/s 1.14–1.44 depending on the B300 overhead fit; the Llama B300 reference is to be
calibrated on public Llama data before any Llama number is headlined (next: EXP52).

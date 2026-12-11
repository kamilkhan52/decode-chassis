# EXP45: do the HBM designs keep their steady-model lead over the B300 on real traffic for Qwen3-235B?

Preregistered 2026-12-11 04:27 PT (Claude Opus 5.5, research session), before any EXP45 run; method checked against the
code the same session.

## Question and prior

The Phase 7 sensitivity grid (`results/PHASE7/sensitivity.json`, evaluator v5.7, steady model) puts the HBM designs above
the HGX B300 per four-year dollar on models other than DeepSeek-R1: HBM4 per chip 1.41× on Qwen3-235B-A22B FP8 at 35 tok/s
per user, HBM3E 0.93×; on Llama-3.1-70B 1.58× and 1.07×. Every real-traffic replay so far is DeepSeek-R1 (EXP33–EXP44),
where all designs lose (best 0.66×). If a "yes" exists for some models, it is here, so it must be tested on traffic before
it is claimed.

Prior: the lead shrinks on traffic. EXP20 found that charging the slowest attention group removed the earlier Qwen3 traffic
advantage of the GDDR7 chassis (1.26–1.37 → 0.92–1.01). The HBM designs have 9 chips, each its own attention group, so the
busiest-group charge should be smaller than for 32-chip designs. Expected: HBM4 0.95–1.25× on Qwen3 traffic, HBM3E
0.70–0.95×.

## Method (checked against the code 04:27)

- Designs: the EXP44 seeds of HBM4 (9 chips × 7 stacks × 24 GB, two logic dies, 64-lane torus) and HBM3E (9 × 8 stacks),
  as stored in `results/PHASE7/rack_carryover.json`; the GDDR7 via chiplets seed as a third arm. Frozen.
- Replay: `search/fidelity.serving_slowest` (the check the R1 hook uses) with its workload set to Qwen3-235B-A22B FP8,
  8k in / 1k out, 35 tok/s per user (`SERVING` patched; `make_table` takes the model), AISim model
  `Qwen/Qwen3-235B-A22B-FP8` with 96,256 KV bytes per token (EXP17/EXP20 settings, read by `tools/exp13_replay.py` at import),
  Mooncake chat and tool traces with mean-length synthetic controls, balanced and slowest-group modes.
- GPU side: B300 rows archived by EXP17 (`results/EXP17/goodput.jsonl`, target `gpu`, traces `conv` and `tool`, real and
  mean-length: GPU traffic factor = real ÷ synthetic goodput), as in EXP20's primary denominator.
- Score: the design's steady Qwen3 ratio (`ratio_qwen3_235b_35`, evaluator v5.7) × the slowest-mode adjustment (chassis
  traffic factor ÷ GPU traffic factor, geometric mean over qualifying traces), the same construction as the R1 hook's
  `corrected_r1`. The steady layout is used as is (no layout re-pick); if it pipelines over several stages the run stops
  and says so (AISim tables are single-stage).
- Budget: ≤ 20 CPU-hours on the Mac, one process (the EXP44 hook runs beside it), not under nice; 0 GPU, no proposer calls.
  Output `results/EXP45/<family>.json`, written per design; a rerun skips finished designs.

## Decision rule

- **Supports a model-dependent "yes"**: HBM4 ≥ 1.0× on both Mooncake traces with both pairs qualifying the steady-window rule.
- **Refutes**: HBM4 < 0.9× on both traces.
- Between: "not settled"; report both numbers and the qualification status.
- Either way, the R1 answer (no design reaches the B300) stands; this test decides only whether the project's answer is
  "no" or "no for DeepSeek-R1, yes for Qwen3-class models with HBM per chip".

## Amendment A (registered 2026-12-11 04:31 PT, after the first family's Mooncake replay, before any longer-window run)

The first family (HBM4) qualified on neither Mooncake trace (steady-window share 0.40 and 0.19 against 0.5 for the slowest
mode), the same failure EXP20 met with 2,000-request windows. Arm B, as EXP20's registered longer-window sensitivity:
replay every family on the 8,000-request Bailian windows (chat `bl_traceA`, coding `bl_coder`) built by EXP20 in
`results/EXP20/bailian_extended/traces/`, with the B300 rows of that run (`results/EXP20/bailian_extended/analysis.json`;
its real ÷ mean-length goodput as the GPU traffic factor). Same decision rule, applied to arm B's qualifying traces; arm A's
unqualified numbers are reported as diagnostics only.

## Result (interim, 2026-12-11 04:31 PT; arm A only)

**HBM4, arm A (Mooncake): not qualified.** Steady Qwen3 ratio ÷ B300 1.583 (serving term off, the hook's basis) and 1.411
(on). Layout: one 9-chip replica, 9-way expert parallel, 9 attention groups, ~700 sequences. Slowest-group adjustments
(chassis traffic factor ÷ B300's): chat 0.863 ÷ 0.757 = 1.140, tools 0.714 ÷ 0.607 = 1.176, but the chassis trace runs spend
only 40% and 19% of the replay in the steady window, so neither qualifies and the preregistered factor is undefined
[sim, AISim, `results/EXP45/hbm4.json`]. Diagnostic only: on Mooncake, real Qwen3 traffic costs the HBM4 chassis no more
than it costs the B300.

**HBM3E, arm A:** steady 1.143 (off) / 0.929 (on); 9 attention groups, ~356 sequences. Slowest-group adjustment chat
0.679 ÷ 0.757 = 0.897 (qualified, window 0.63), tools 0.933 (not qualified, 0.47). **Qwen3 on traffic 1.143 × 0.897 =
1.025× B300** on the one qualifying trace [sim, `results/EXP45/hbm3e.json`].

**GDDR7 via chiplets, arm A:** steady 0.886 / 0.699; adjustments chat 0.934, tools 0.909, both qualified; factor 0.922;
**Qwen3 on traffic 0.816× B300** [sim, `results/EXP45/gddr7_fanout.json`].

Same construction as the R1 hook's `corrected_r1` (steady ratio with the serving term off × slowest-group adjustment), so
directly comparable: on DeepSeek-R1 traffic the same seeds gave HBM3E 0.661, HBM4 0.586, chiplets 0.550. **On Qwen3 traffic
the chassis does 1.5–1.6× better relative to the B300 than on R1, and HBM3E reaches parity on chat traffic.** Decision rule
(HBM4, both traces qualifying): not applicable yet, because HBM4 qualifies on neither Mooncake trace; arm B decides.
Caveat: the serving-term-on steady ratio (the evaluator's search basis) is 0.93 for HBM3E, which would give 0.83 on traffic;
the hook basis is used throughout the project's real-traffic numbers, so it is kept here, and both are reported.

**Arm B, HBM4 (04:32): simulator failure, recorded honestly.** Both the two-mode run and a slowest-only rerun stop at
concurrency 1,577 on the 8k chat window: AISim's grouped `chassis_table` pass fails with "resolve_attention_lane_order:
unknown backend 'trtllm' — no framework defaults available" (files in `results/EXP45/failed/`). Likely cause [estimate]:
the goodput search raises concurrency past the batch range of the 9-group table (HBM4 holds ~700 sequences in the steady
model, ~78 per group), and the lookup falls back to framework defaults that the custom provider lacks. Next fix: cap the
concurrency search at the table's largest batch × groups (or extend the table's batch grid) and rerun; the HBM3E and chiplet
arm B runs continue (`tmux exp45b`, `results/EXP45_armB.log`).

**Deviation (04:36, before the HBM4 rerun's result):** `EXP45_CRASH_AS_FAIL=1` makes the runner count a concurrency at which
AISim's grouped chassis table fails as a TPOT failure, so the goodput bracket stops below it (the table's batch grid ends
at 1.3 × the model's largest batch, so the chassis cannot hold that many sequences in the model either). Used for HBM4 arm B
(slowest mode only). Reported separately from the families that ran without it.

## Result, arm B (2026-12-11 04:35 PT; chiplet arm added 04:37)

| Design | Steady Qwen3 ÷ B300 (serving term off / on) | Bailian chat 8k: adjustment (qualified?) | Bailian coding 8k | Qwen3 on traffic |
|---|---|---|---|---|
| HBM3E per chip | 1.143 / 0.929 | 0.780 ÷ 0.839 = 0.929 (no, window 0.43) | 0.836 ÷ 0.841 = **0.994** (yes, 0.51) | **1.136** |
| HBM4 per chip (crash-as-failure, slowest only) | 1.583 / 1.411 | 1.089 (no, 0.34) | 1.130 (no, 0.36) | undefined |
| GDDR7 via chiplets | 0.886 / 0.699 | 0.916 (no) | **0.982** (yes) | **0.869** |

[sim, AISim, `results/EXP45/armB_hbm3e.json`, `armB_hbm4.json`, `armB_gddr7_fanout.json`; B300 factors from `results/EXP20/bailian_extended/analysis.json`]

**Reading.** HBM3E per chip reaches the B300 on Qwen3-235B traffic on both qualifying traces (1.025 Mooncake chat, 1.136
Bailian coding); its unqualified traces give 0.93 adjustments, i.e. ~1.06. HBM4 never keeps its chassis replay in steady
state for half the run: it holds ~850–1,100 concurrent sequences, so even 8,000-request windows end before it settles; its
adjustments are 1.09–1.18 everywhere, so on its steady 1.58 it would be far above the B300, but the preregistered rule
cannot be applied. **Decision (preregistered rule on HBM4): not applicable after both arms.** Supported by the evidence that
qualifies: on Qwen3 traffic, HBM per chip matches or beats the B300 per four-year $ on the hook's basis (1.03–1.14 for
HBM3E). Caveats: (1) on the search's own basis (serving term on) HBM3E's steady Qwen3 ratio is 0.929, so 0.83–0.92 on
traffic; the project's R1 traffic numbers use the hook basis, so the comparison 0.66 (R1) against 1.03–1.14 (Qwen3) is like
for like. (2) The seller's margin 0.5 assumption on HBM (EXP43) still holds under all of these. (3) Not yet reviewed by a
fresh agent; it is a headline-changing claim and needs the adversarial review before the deck calls it a "yes".

## Adversarial review (2026-12-11 04:39–04:43 PT, Claude Fable 5.2, the research session itself; partial)

Checked from the result files and the EXP17 note; no new replays.

1. **B300 reference: strong in configuration, not checked against a public measurement.** EXP17 ran the B300 with FP8 and
   eight-way attention data parallelism, and found that this layout has the best absolute goodput on every trace (the
   tensor-parallel diagnostic loses less to traffic but is lower in absolute terms), so the denominator is the B300's best
   simulated setting. It is AISim only: no public measured B300 Qwen3-235B number was looked up. **Open.**
2. **Hook basis (serving term off) is the right one here.** The replay measures the traffic loss that the serving term
   models, so keeping the term on would count it twice. The 0.83–0.92 "serving term on" numbers are not a fair alternative.
3. **Qualification is thin but not biased in one direction.** The Bailian coding window qualifies at a steady-window share
   of 0.513 against a 0.5 threshold. The four HBM3E slowest-group adjustments are 0.897 and 0.994 (qualified), 0.933 and
   0.929 (not): 1.03–1.14× B300 whichever are kept. The claim does not rest on the choice of traces.
4. **The replays do not exercise the 8k-input capacity limit.** The steady model holds 356 sequences at 8k in / 1k out; the
   replays ran at 456–953 concurrent sequences, because trace requests are shorter. The adjustment is a real ÷ mean-length
   ratio, so this cancels to first order, but the steady ratio it multiplies is set at 8k. **Unverified.**
5. **Seller's margin carries the result.** Every number assumes the chip and its in-package memory sold at a 0.5 margin.
   Recomputed exactly for the HBM3E design on Qwen3: at 0.6 it is 0.92–1.02, at 0.65 **0.86–0.95**, at 0.75 0.70–0.78 (steady 1.143 / 1.024 / 0.954 / 0.782 at margins 0.5 / 0.6 / 0.65 / 0.75, times the measured adjustments 0.897–0.994; break-even margin about 0.52 on Mooncake chat and 0.61 on Bailian coding) [model, `tools/exp45_margin.py`, `results/EXP45/review_margin.json`].
   The margin applies to the compute chip and the memory alike; the B300's price is its market price.
6. HBM4 remains undefined (never qualifies).

**Verdict.** "Yes for Qwen3-class models" is not supported. Supported: **on Qwen3-235B traffic HBM3E per chip is at about
parity with an HGX B300 (1.03–1.14× per four-year $) if the memory comes at a seller's margin ≤ 0.5, and below it (0.86–0.95) at 0.65**; against 0.66× on DeepSeek-R1. Parity, not lower cost, and conditional on price. Still to do: items 1 and 4.

### Review check (b), part 1: public B300 Qwen3-235B numbers (2026-12-11 04:46, Claude Opus 5.5)
SemiAnalysis InferenceX does not cover Qwen3-235B (its model list has Qwen3.5 instead). NVIDIA's TensorRT-LLM 1.2.1
performance page (FP4, 4 GPUs, attention data parallel plus expert parallel, `trtllm-bench` at maximum load, output
tokens/s per GPU; B300 and GB300 marked beta) gives B300 8,143 / 4,938 / 1,730 / 383 at 1k/1k, 1k/8k, 8k/1k, 32k/1k;
B200 6,423 / 3,881 / 1,518 / 326; H200 FP8 3,494 / 1,677 / 679 / 143 [vendor spec,
https://nvidia.github.io/TensorRT-LLM/1.2.1/developer-guide/perf-overview.html]. These are throughput-maximum points with no
per-user-speed limit, so they bound from above what the B300 does at 35 tok/s per user. Part 2 (next session): compare
with the analytical model's and AISim's B300 Qwen3 rates at the same lengths, FP4 and FP8; if our B300 is far below the
vendor bound at equal settings, the 1.03–1.14× parity is flattered.

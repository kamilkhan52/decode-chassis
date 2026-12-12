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

### Review check (b), part 2: our B300 Qwen3 reference against NVIDIA's numbers (2026-12-11 23:03, Claude Opus 5.5)
NVIDIA's page has both models in the same benchmark (B300 beta, DEP4, FP4, `trtllm-bench throughput` at maximum load,
prefill on the same GPUs, no MTP): DeepSeek-R1-0528 6,046 / 6,235 / 2,177 / 1,489 output tok/s per GPU at 1k/1k, 1k/8k,
1k/32k, 8k/1k; Qwen3-235B 8,143 / 4,938 / 1,922 / 1,730 (and 383 at 32k/1k) [vendor spec, page of 2026-04-16]. Absolute
levels are not comparable with a disaggregated decode reference at 35 tok/s per user (our measured R1 decode is 5,660 per
GPU at 8k/1k against the page's aggregated 1,489), but the Qwen3 ÷ R1 relation inside one benchmark is. The evaluator's
B300 Qwen3 reference (30,653 tok/s per server, FP8, 35 tok/s per user) is our step model (19,830) times R1's measured ÷
model factor (1.546); AISim's own B300 is lower still (check (c) below).
That factor transfers only if the model gets the Qwen3 ÷ R1 relation right.

Method (`tools/exp45_vendor_check.py` → `results/EXP45/vendor_check.json`): our model's decode-only maximum throughput (FP4,
no MTP, layouts of ≤ 4 GPUs) plus prefill FLOPs per output token from each model's shape; two shared constants (decode
efficiency 0.96, effective prefill rate 1.30 PFLOP/s per GPU) fitted on the R1 column only; the Qwen3 column predicted with
them. **Result: NVIDIA's Qwen3 numbers ÷ predicted = 0.76–1.18 over five lengths, geometric mean 0.96; 1.00 at 8k/1k, 0.89
at 1k/8k, 1.01 at 1k/32k** (R1's own residuals 0.76–1.16, so the check resolves about ±15–20 %; the same Qwen3 ÷ R1 ratios
differ by up to 0.13–0.24 between the page's B300 and B200 columns). Reading: the B300 does not do relatively better on
Qwen3 than our model says, so transferring R1's factor does not understate the B300 and does not flatter the chassis's
Qwen3 parity; if anything the reference is ~4 % generous to the GPU. Caveats: B300 numbers are beta; FP4 on the page, FP8
in the reference; no per-user-speed limit on the page, so the 35 tok/s operating point itself stays model-plus-AISim only.
**Check (b) passes** [vendor spec, model].

### Review check (c), preregistered 2026-12-11 23:04 PT before any run
Question: the steady ratio that the EXP45 adjustments multiply is set at 8k in / 1k out (356 chassis sequences), but the
replays ran shorter requests. Does AISim, run at exactly 8k / 1k on both sides, give the same chassis ÷ B300 rate as the
step model? Method (`tools/exp45_fixed8k.py`): AISim goodput (median TPOT ≤ 28.6 ms, same bracket and window rule as
every replay) with all requests 8,192 in / 1,024 out, for the HBM3E arm B tables (`results/EXP45/work_B_hbm3e/t_slowest.json`,
`t_balanced.json`) and the B300 (EXP17 settings, DEP8, FP8). Compare AISim chassis ÷ AISim B300 with the model's
12,469 ÷ 19,830 = 0.629 (both uncorrected). Rule: within ±10 % → the steady ratio stands and the review's item 4 is closed;
AISim lower by more than 10 % → multiply the EXP45 Qwen3 numbers by AISim ÷ model and report them as the corrected values;
higher by more than 10 % → report, do not raise the claimed numbers (asymmetric on purpose). Also run the GDDR7 chiplet arm B
table if time allows (same rule). Budget: ≤ 2 CPU-h on the Mac, no GPU.

### Review check (d), preregistered 2026-12-11 23:06 PT before any run: AISim's own B300 against NVIDIA's numbers
Why: check (c)'s first runs show AISim's native B300 on Qwen3-235B FP8 at 0.39–0.60× our step model at matched lengths
(Bailian chat means 1,889 / 371: 19,882 vs 51,156 tok/s per server; coding 5,501 / 847: 14,100 vs 26,682; 8k / 1k: 11,816
vs 19,830), with a fixed step floor of ~18 ms against the model's 10.5 ms. The claimed numbers use the stronger (model ×
1.546) reference, so this cannot flatter the chassis directly, but the B300 traffic factors in every Qwen3 adjustment come
from AISim's B300. If AISim's B300 is far too slow, its traffic losses may be wrong too. Method
(`tools/exp45_aisim_vendor.py` → `results/EXP45/aisim_vendor.json`): AISim B300 decode, 4 GPUs (attention data parallel 4,
expert parallel 4, trtllm 1.4.0rc2), synthetic 1,024 in / 8,192 out (prefill ≈ 2–4 % of GPU time on the page's numbers, so
decode-only is comparable), concurrency 256 / 512 / 1,024 / 1,500 with 1,500 requests (the page's count), whole-run output
tok/s per GPU, best over concurrency; models nvidia/Qwen3-235B-A22B-NVFP4 and nvidia/DeepSeek-R1-NVFP4 (FP4 as on the page).
Compare with the page: B300 Qwen3 4,938, R1 6,235. Reading rule: AISim ÷ page within 0.8–1.25 on both → AISim's B300 is
plausible and the traffic factors stand; Qwen3 below 0.8 while R1 is within → AISim's Qwen3 B300 profile is pessimistic,
and the Qwen3 adjustments are flagged as possibly flattering the chassis (they would then need a B300 traffic factor from
another source before any parity claim). Budget ≤ 1 CPU-h.

### Result, check (c) (2026-12-11 23:06 PT): AISim at exactly 8k / 1k
| | AISim goodput, tok/s per server (concurrency) | step model | AISim ÷ model |
|---|---|---|---|
| B300 (DEP8, FP8, AISim's own trtllm model) | 11,816 (338) | 19,830 (567) | 0.60 |
| HBM3E per chip, slowest-group table | 15,074 (433) | 12,469 (356) | 1.21 |
| GDDR7 via chiplets, slowest-group table | 12,425 (356) | 9,980 | 1.24 |

**AISim's chassis ÷ B300 at 8k / 1k: HBM3E 1.28 (model 0.63), chiplets 1.05 (model 0.50), about 2.0× the model's ratio.**
Preregistered rule: AISim higher by more than 10 % → report, do not raise the claimed numbers. The 8k capacity limit does not
hurt the chassis in AISim; the review's item 4 is closed. Two causes, neither a chassis advantage that should be claimed:
(1) the chassis tables' step time at the model's operating point is 26.5 ms against the evaluator's 28.6 ms (the evaluator
carries ~2 ms per step that the table leaves out), so AISim fits 21–24 % more sequences; it cancels in every trace ÷ steady
adjustment, because both runs use the same table. (2) AISim's own B300 step is 20–23 % slower than our model's at 8k, FP8,
DEP8 (28.4 vs 23.7 ms at 338 sequences, 35.1 vs 28.6 ms at 567; floor ~18 vs 10.5 ms), and on a flat TPOT curve that costs
40 % of the batch at the 28.6 ms target. At matched trace mean lengths AISim's B300 is 0.39× the model on Bailian chat
(19,882 vs 51,156) and 0.53× on coding (14,100 vs 26,682). The evaluator's reference (model × 1.546) is therefore 1.7–2.6×
AISim's B300: GPU-favourable [sim, AISim; model; `results/EXP45/fixed8k.json`, `tools/exp45_fixed8k.py`].

### Result, check (d) (2026-12-11 23:07 PT): AISim's B300 against NVIDIA at maximum load
AISim B300, 4 GPUs, attention DP 4 + EP 4, FP4, 1k / 8k, 1,500 requests, whole-run output tok/s per GPU, best over
concurrency: **Qwen3-235B 4,479 (page 4,938, 0.91); DeepSeek-R1 6,121 (page 6,235, 0.98)**. Both inside the preregistered
0.8–1.25 band: AISim's B300 is plausible at maximum load, and the B300 traffic factors in the EXP45 adjustments stand.
AISim is ~8 % relatively weaker on Qwen3 than on R1 there; at 1k / 8k FP4 its step times are 0.95× our model's on R1 and
1.08–1.14× on Qwen3 (B = 256 / 512: 30.3 / 37.9 ms vs 32.0 / 37.0 on R1; 24.7 / 33.2 vs 22.8 / 29.1 on Qwen3). So the large
AISim-vs-model gap of check (c) is specific to the latency-bound point (per-step floor), not to bandwidth or compute at
load [sim, AISim; vendor spec; `results/EXP45/aisim_vendor.json`, `tools/exp45_aisim_vendor.py`].

### Sensitivity: if the B300's simulated traffic loss were an artefact
EXP17 traced the B300's larger traffic loss (Mooncake 24–39 %, Bailian 8k 16 %) to attention-data-parallel imbalance, a real
effect that the chassis is also charged for (slowest group). As a bound, if the B300 lost nothing to traffic (factor 1),
HBM3E per chip on Qwen3 traffic would be 1.143 × its own factor 0.679 / 0.836 = **0.78 (Mooncake chat) / 0.96 (Bailian
coding)** at a seller's margin of 0.5, instead of 1.03 / 1.14 [model × sim].

### Review closed (2026-12-11 23:10 PT)
Checks (b), (c), (d) done. The B300 reference is not understated (vendor ratio check, geometric mean 0.96; AISim's own B300
is 0.4–0.6× the reference at the operating point and matches NVIDIA at maximum load). **Final wording: on Qwen3-235B
traffic, HBM3E per chip reaches about parity with an HGX B300 per four-year $ (1.03–1.14×) at a seller's margin of 0.5;
0.86–0.95× at 0.65; 0.78–0.96× if the B300's simulated traffic loss is set to zero. Against 0.66× on DeepSeek-R1.**
Parity, not lower cost: the research question's "match at lower cost" holds only at the optimistic margin on Qwen3-class
(grouped-query attention, 22B active) models.

## Amendment B (registered 2026-12-11 23:09 PT, before any 24k-window run): arm C, 24,000-request Bailian windows
Why: HBM4, the design the decision rule names, never qualified (steady-window share 0.19–0.40 on Mooncake, 0.34–0.36 on the
8k Bailian windows; it holds ~850–1,100 sequences). Ramp-up and drain take about the same time whatever the window length, so
tripling the request count should lift the share to about 0.6 [estimate: 3 × 0.35 ÷ (3 × 0.35 + 0.65)].
Method: the first 24,000 rows of the same cleaned Bailian CSVs (`~/vidur-rl-explain/vidur-rl/data/cleantrace/`), converted
with the same converter at scale 1 (`~/vidur-rl-aisim/tools/window_to_mooncake.py`), checked to match the 8k windows' first
8,000 rows byte for byte. The B300 (EXP17 settings, DEP8, FP8) is replayed on the same windows, real and mean-length, starting
at concurrency 256 (EXP20's start); its traffic factor = real ÷ mean goodput, and it must itself spend ≥ 0.5 of the run in the
steady window. Chassis: the three EXP45 seeds, slowest-group mode only (the mode the rule uses), with the crash-as-failure
deviation for all three families (stated before the run; it changes nothing where AISim does not crash). Same score
(steady Qwen3 ratio, serving term off × slowest adjustment) and the same qualification rule (both cells ≥ 0.5 window share).
Decision rule (unchanged, applied to arm C): HBM4 ≥ 1.0× on both windows, both qualifying → supports "yes for Qwen3-class
models" (still subject to the seller's-margin condition found by the review); < 0.9× on both → refutes; otherwise not settled.
Runner: `tools/exp45_qwen_replay.py --armC` (B300 rows first, `results/EXP45/armC_gpu.json`). Budget ≤ 6 CPU-h, one process.

## Result, arm C (amendment B), HBM4 (2026-12-11 23:10–23:15 PT)
B300 on the 24k windows (EXP17 settings, DEP8): chat 16,437 ÷ 19,660 = **0.836** (window shares 0.81 / 0.71), coding
11,016 ÷ 13,876 = **0.794** (0.79 / 0.70); both qualify (8k windows: 0.839, 0.841) [sim, AISim, `results/EXP45/armC_gpu.json`].
HBM4 per chip, slowest-group table, no AISim crash (every bracket stopped at a TPOT failure):

| Window (24,000 requests) | chassis trace ÷ mean (concurrency) | window shares | B300 factor | adjustment |
|---|---|---|---|---|
| Bailian chat | 38,461 ÷ 42,770 = 0.899 (1,099 / 1,215) | 0.70 / 0.72 | 0.836 | **1.076** (qualified) |
| Bailian coding | 28,463 ÷ 32,023 = 0.889 (809 / 919) | 0.57 / 0.71 | 0.794 | **1.120** (qualified) |

**HBM4 per chip on Qwen3-235B traffic: 1.5825 × 1.097 = 1.74× HGX B300 per four-year $** (seller's margin 0.5) [model × sim,
`results/EXP45/armC_hbm4.json`]. **Preregistered decision rule: HBM4 ≥ 1.0 on both windows, both qualifying → supports a
model-dependent "yes"** (no for DeepSeek-R1-class models, yes for Qwen3-class models with HBM4 per chip), subject to review.
Same rule as amendments A and B, applied for the first time; HBM4's 2k and 8k diagnostics (1.09–1.18) agree in direction.

Checks run at once (not preregistered; reported as sensitivities):
- **Seller's margin** (`tools/exp45_margin_c.py` → `results/EXP45/armC_margin.json`): steady 2.18 / 1.58 / 1.39 / 1.28 / 1.02
  at margins 0 / 0.5 / 0.6 / 0.65 / 0.75 (chassis $125k / $205k / $245k / $273k / $365k); on traffic 1.70–1.77 at 0.5,
  1.38–1.43 at 0.65, **1.10–1.14 at 0.75**; break-even margin above 0.75 on both windows [model × sim].
- **FP4 on both sides** (B300 Qwen3 FP4 reference 38,749 tok/s per server): HBM4 steady 1.508 (FP8 1.583), HBM3E 1.187,
  chiplets 0.965: precision does not drive the result [model].
- **Held-out re-score** (evaluator `heldout()`, serving term on, steady): Qwen3 at high prices 1.167, DRAM price × 1.5 1.154,
  launch-day attention kernels 0.958–1.411, every input unfavourable 0.828; held-out models Kimi K2 1.04, Qwen3.5-397B 1.19,
  gpt-oss-120b 1.35; DeepSeek variants 0.67–0.71 [model].
- A fresh adversarial review (Claude Fable 5.2 subagent) and a novelty check run next; the claim is not on the deck as a
  "yes" until they report.

## Result, arm C, all families (2026-12-11 23:18 PT)
All six slowest-mode cells qualify (window shares 0.57–0.78). Qwen3 on traffic = steady (serving term off) × geometric-mean
adjustment over both windows [model × sim, `results/EXP45/armC_<family>.json`, margins `results/EXP45/armC_margin.json`]:

| Design | steady | chat adj. (chassis factor) | coding adj. | **on traffic, margin 0.5** | margin 0.65 | margin 0.75 | break-even margin |
|---|---|---|---|---|---|---|---|
| HBM4 per chip | 1.583 | 1.076 (0.899) | 1.120 (0.889) | **1.74** (1.70–1.77) | 1.38–1.43 | 1.10–1.14 | > 0.75 |
| HBM3E per chip | 1.143 | 0.925 (0.773) | 1.027 (0.815) | **1.11** (1.06–1.17) | 0.88–0.98 | 0.72–0.80 | 0.55–0.64 |
| GDDR7 via chiplets | 0.886 | 0.902 (0.754) | 0.994 (0.789) | **0.84** (0.80–0.88) | 0.70–0.77 | 0.60–0.66 | (< 0.2) |

The HBM3E and chiplet numbers agree with arms A and B (HBM3E 1.03 and 1.14; chiplets 0.82 and 0.87), so longer windows do
not move the families that already qualified; they only let HBM4 qualify. Why HBM4 loses less to traffic than HBM3E (chassis
factor 0.89–0.90 against 0.77–0.82): its 9 attention groups hold ~120 sequences each against HBM3E's ~50–80, so the busiest
group's excess over the mean is a smaller share [estimate, from the concurrencies above].

## Fresh adversarial review of the arm C claim (2026-12-11 23:16–23:30 PT, Claude Fable 5.2 subagent)
Full text: `results/EXP45/review_hbm4_fable_2026-12-12.md`. **Verdict: "does not stand as worded"; a narrower claim stands
with conditions.** Findings, and what this session did with each:
1. **Blocker, length mismatch (accepted, applied).** The 1.58 steady ratio is at 8k / 1k; the adjustment comes from traces
   with other mean lengths. Re-scored at each trace's own mean lengths (`tools/exp45_length_rescore.py` →
   `results/EXP45/length_rescore.json`; trace means: Bailian chat 24k 2,151 / 416, coding 24k 5,836 / 796, Mooncake chat
   14,006 / 352, tools 9,437 / 183):

   | Design (margin 0.5) | Bailian chat (2.2k in) | Bailian coding (5.8k) | Mooncake chat (14k; qualified for HBM3E) | Mooncake tools (9.4k; not qualified) |
   |---|---|---|---|---|
   | HBM4 per chip | **1.11** | **1.62** | 2.01 (not qualified) | 1.90 |
   | HBM3E per chip | 0.94 | 1.14 | 1.05 | 1.07 |
   | GDDR7 via chiplets | 0.74 | 0.87 | 0.84 | 0.81 |

   [model × sim]. The chassis's edge grows with context: at 2k-token chat the fixed step floor and the 9-chip collectives
   dominate, at long contexts its 2× bandwidth pays. **DeepSeek-R1's real-traffic numbers barely move** (length factor
   0.99–1.00, because the Mooncake traces average 9–14k input): HBM3E 0.65, HBM4 0.59, chiplets 0.54. The R1 "no" stands.
2. **Major, B300 traffic factor at a smaller batch (accepted as an estimate, not applied to the headline).** AISim's B300
   runs 2–4× fewer sequences than the reference B300; on the project's own 1/√n imbalance scaling its traffic loss would
   shrink, giving adjustments ~0.98–1.05: HBM4 at trace lengths ~1.0 (chat) and ~1.45–1.5 (coding). Untested by replay.
3. **Major, price not architecture (accepted, into the wording).** The design makes 0.90× the B300's tokens with 2× its
   bandwidth and wins on dollars ($291k against $513k over four years); a merchant-silicon margin (0.5) against NVIDIA's
   (~0.85 implied by the project's B200 cost note). Break-even margin ~0.75 at 8k / 1k; at 0.75 on traffic lengths: chat
   ~0.7, coding ~1.0.
4. **Major, Rubin (accepted as a condition).** HBM4 at 2027 prices is Rubin's generation; not tested against Rubin.
5. HBM4 price attack failed (break-even ~$74/GB at cost against a 2027 band of $24–44); with the 8-high premium 1.48, at the
   top of the band 1.26 (steady, 8k).
6. **Major, decode-only accounting (accepted, wording).** With prefill on GPUs on both sides the whole-request saving is
   ~1.15–1.2× [estimate].
7. **Major, torus collective latency (sensitivity).** Collective latency × 2 gives 1.10 (steady, 8k).
8–9. Feasible at the limits (1,349 of 1,400 W per package; 13.6 of 14 kW); thin statistics (two windows, one provider).
Novelty: a compute-light HBM4 accelerator on a TPU-style torus; the decode-only sizing (150 FLOP/byte) is the project's,
the advantage comes from the margin.

**Ruling (research session, 23:33):** the preregistered rule on the 8k basis says "supports"; on the length-matched basis
both windows are still ≥ 1.0 (1.11 chat, 1.62 coding), but chat falls to ~1.0 under finding 2. **Recorded outcome:
supported for long-context Qwen3-class traffic, borderline for short chat.** Wording for notes and deck: *"On Qwen3-235B
traffic an HBM4-per-chip chassis beats the B300 per four-year dollar where contexts are long: 1.6× on coding traffic (5.8k
tokens in), about 1.1× on short chat (2k), at a 0.5 seller's margin (merchant silicon against NVIDIA's margin). At a 0.75
margin it is at best parity. Decode only (about 1.2× for the whole request), not tested against Rubin. On DeepSeek-R1 it
loses (0.59×)."*

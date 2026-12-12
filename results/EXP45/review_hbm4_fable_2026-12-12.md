# Adversarial review: "HBM4 per chip reaches 1.74× an HGX B300 on Qwen3-235B real traffic"

**Verdict: does not stand as worded.** A narrower claim stands with conditions (wording at the end of each finding and in
the summary box below). Reviewer: Claude Fable 5.2, fresh context, 2026-12-11/12. No AISim runs; evaluator v5.7 run serially
with patched inputs (`tools/exp43_analyze.patched`, flags restored to v5.7); public web sources only.

What survives: at the project's fixed operating point (8k in / 1k out, 35 tok/s per user, FP8), the HBM4 design is above
the B300 per four-year $ at a seller's margin of 0.5 under every single-input attack I tried (lowest single result 1.10).
What does not survive: the number 1.74, the phrase "on real traffic", and "stays above 1.0 even at a 0.75 margin".

| Wording the project may use | Number |
|---|---|
| 8k in / 1k out, margin 0.5, trace-shaped variability, B300 traffic loss as simulated | 1.70–1.77 (as claimed; upper bound) |
| Same, B300 traffic loss rescaled to the reference B300's batch (finding 2) | **about 1.55–1.66** |
| Same, B300 loses nothing to traffic (bound) | 1.41–1.42 |
| At the replayed windows' own mean lengths, margin 0.5 (finding 1) | **chat about 1.0 (0.97–1.06); coding 1.44–1.59** |
| Margin 0.75, 8k in / 1k out | about 1.0 (0.92–1.14): parity, not a win |
| Margin 0.75, windows' own lengths | chat 0.64–0.68; coding 0.92–1.03 |

---

## Findings

### 1. BLOCKER — "on real traffic" is an 8k/1k steady ratio multiplied by a variability factor from much shorter traffic; at the traffic's own lengths the evaluator gives about 1.0 on chat

Evidence. The 1.5825 steady ratio is the evaluator at 8,192 in / 1,024 out. The two qualifying windows have mean lengths
1,889 in / 371 out (Bailian chat) and 5,501 / 847 (coding) (`experiments/EXP45_qwen3_hbm_replay.md`, check (d) preamble).
The adjustment (trace ÷ mean-length goodput) carries only the variability of those requests, not their length. I re-ran the
evaluator at other lengths (serving term off, same design, same B300 rule: step model × R1's 1.546; the off-8k code path
reproduces the 8k number, 1.5824 at 8,191) [model, `search/evaluator.py` score/gpu_reference, v5.7, commit 4799bd75]:

| in / out | chassis ÷ B300 per 4-yr $ | chassis tok/s (batch) | B300 reference tok/s | chassis step: comm / attention ms |
|---|---|---|---|---|
| 1,889 / 371 (chat window mean) | **0.987** | 44,211 (1,263) | 79,076 | 8.7 / 3.2 |
| 2,048 / 1,024 | 1.057 | 42,448 | 70,900 | 8.4 / 3.7 |
| 5,501 / 847 (coding window mean) | **1.423** | 33,258 (950) | 41,245 | 6.6 / 6.8 |
| 8,192 / 1,024 | 1.583 | 27,479 (785) | 30,653 | 5.5 / 8.2 |
| 16,384 / 1,024 | 1.788 | 17,986 | 17,754 | 3.7 / 10.5 |
| 32,768 / 1,024 | 1.853 | 10,396 | 9,905 | 2.3 / 11.9 |

The chassis tables agree with these: AISim's mean-length goodput for the chassis was 42,770 (chat) and 32,023 (coding)
against the evaluator's 44,211 and 33,258, so the short-length numbers are not an evaluator artefact on the chassis side.

Effect. On the traffic actually replayed: chat 0.987 × 1.076 = **1.06**, coding 1.423 × 1.120 = **1.59** (with finding 2's
correction: 0.97–0.99 and 1.44–1.49). At margin 0.75: chat 0.636 × 1.076 = 0.68, coding 0.918 × 1.120 = 1.03. At 0.65: chat
0.86, coding 1.29. The decision rule ("≥ 1.0 on both windows") is met on chat only by the width of a rounding error once
the steady ratio is taken at the window's lengths, and not met with finding 2 applied.

Why it happens. The chassis's edge is memory bandwidth (129 TB/s against the B300's 64), which pays in attention over long
contexts. At short contexts the step is the fixed floor (10.5 ms, equal on both sides) plus expert-parallel collectives,
and the 9-chip torus pays 8.7 ms of collectives where the B300 pays 6.1 ms; the B300 then holds 1,462 × 1.546 sequences to
the chassis's 1,263 at 0.57× the cost. Caveat: the B300 reference at 1.9k input is the step model × a factor measured at
8k; AISim's own B300 is only 0.25× of it there, so the chat row is uncertain in both directions.

Honest wording: "at 8k in / 1k out with trace-shaped length variability" — not "on real traffic". Report the length
dependence as the result: about parity at 2k-token chat, 1.4 at 5.5k coding traffic, 1.6 at 8k, 1.8 at 16k–32k. The same
objection applies to every earlier `corrected_r1`-style number in the project that multiplies an 8k steady ratio by a
factor from shorter traces.

### 2. MAJOR — the adjustment above 1.0 (1.076 / 1.120) is mostly an artefact of AISim's B300 running at a quarter to a half of the reference B300's batch

Evidence. The adjustment divides the chassis's traffic factor (0.899 / 0.889, from our own table at 1,099 / 809 concurrent
sequences = 122 / 90 per attention group) by the B300's (0.836 / 0.794, from AISim's native B300 at 469 / 312 sequences
= 59 / 39 per group; `results/EXP45/armC_gpu.json`). But the B300 the steady ratio is measured against is the step model
× 1.546, which holds 2.6–4.0× (chat) and 1.9–2.9× (coding) more sequences than AISim's B300 at these lengths (check (c):
AISim B300 0.39× / 0.53× of the model, before the 1.546). The loss is attention-group imbalance (EXP17), which the
project's own formula scales as 1/√(sequences per group) (`model/chassis.py` `skew_extra`: "adds t_attn × cv × m_G / √n").
Rescaling the B300's loss to the reference batch: chat 16.4% → 8–10% (factor 0.90–0.92), coding 20.6% → 12–15% (0.85–0.88)
[estimate, from the formula's scaling]. The chassis's own measured loss (0.89–0.90) equals what the evaluator's serving term
already charges (1.411 ÷ 1.583 = 0.89), so the replay added information only on the B300 side, and that side is the
mismatched one.

Effect. Adjustment becomes 0.98–1.00 (chat) and 1.01–1.05 (coding); 1.74 → **1.55–1.66** at 8k/1k. The note's own bound
(B300 loses nothing) gives 1.41–1.42. At margin 0.75: 1.00–1.07 (rescaled) or 0.91–0.92 (bound). So "1.10–1.14 at 0.75"
should read "about parity (0.92–1.14) at 0.75".

Related: AISim times the chassis from our own table, so the replay cannot detect an error in the chassis step model; it
tests scheduling and length variability only. The "real-traffic" label must not be read as outside validation of the
chassis. The chassis step uses the GPU-fitted software constants (attention efficiency 0.318, 53 µs per layer, 50 µs per
expert dispatch, all fitted on NVIDIA's TensorRT-LLM stack) on a chip with no software; the held-out "launch-day kernels"
row (0.958, serving term on) is the fairer first-year number.

Honest wording: quote the steady ratio and the range 1.41–1.66; do not multiply by an adjustment above 1.0 until the B300
traffic factor is measured at the reference B300's batch (for example AISim's B300 with its step floor set to the model's).

### 3. MAJOR — the win is NVIDIA's price, not the architecture; at equal seller's margin it is a tie or a loss

Evidence [model]. Chassis price $204,795 = HBM4 $114,477 + chips $27,236 + host $20,000 + fabric, boards, power, mechanical
$19,522, then 13% box-builder margin on the cost base. It delivers 27,479 tok/s against the B300's 30,653 (0.90×) while
carrying 2.0× the memory bandwidth. So the design is *less* efficient than the B300 per unit of bandwidth and wins only on
dollars: $291k against $513k over four years. The chassis buyer pays $75.7/GB for HBM4 (32 ÷ 0.845 package yield ÷ 0.5),
about $114k; NVIDIA's cost for the B300's 2,304 GB of HBM3E at the project's own $15/GB is about $35k. The project's B200
cost note (Epoch AI: about $5.9k of HBM, logic, packaging and yield loss per GPU, `data/chassis_inputs_v3.yaml:83`) against
a GPU price near $40k implies a seller's margin near 0.85 for the B300. Steady ratio by chassis margin: 0.5 → 1.58,
0.65 → 1.28, 0.75 → 1.02, 0.80 → 0.87, 0.85 → 0.69.

Effect. No change to 1.58 at margin 0.5, but it changes what the result means: a compute-light HBM4 accelerator sold at a
merchant-silicon margin undercuts a B300 sold at NVIDIA's margin. That is also true of any competent accelerator at 0.5
(see novelty). A 0.5 margin is defensible for a merchant or custom-silicon seller (AMD, Broadcom-built parts), so the
condition is not unrealistic, but it must be in the headline, not a footnote.

Honest wording: "at a seller's margin of 0.5 (merchant silicon); break-even margin about 0.75 at 8k/1k".

### 4. MAJOR — baseline generation: an HBM4 chassis is contemporary with Rubin, not with the B300

Evidence. HBM4 volume ships for Vera Rubin (Micron "HBM4 36GB 12H for NVIDIA Vera Rubin", envelope line 695) and AMD
MI455X (shipping from end of Q3 2026). Rubin carries 288 GB of HBM4 at 22 TB/s per GPU, 2.8× the B300
(https://www.techpowerup.com/350947/nvidia-shares-rubin-gpu-deep-dive-and-die-annotation ; NVIDIA claims up to 10× lower
cost per token than Blackwell on Kimi-K2 at 32k/8k, a vendor claim). The evaluator's mid HBM4 price ($32/GB) is the 2027
price, not 2026's ($2.05/Gb = $16.4/GB, TrendForce via
https://www.techtimes.com/articles/331031/20261118/trendforce-hbm4-contract-prices-2027.htm). So the comparison sets a
2027-priced HBM4 design against the 2025 GPU. An 8-GPU Rubin HGX has 176 TB/s against the chassis's 129 TB/s.

Effect. Not quantified (no Rubin row in `model/gpu_step.py`, no public HGX Rubin price or measured decode). Rough
[estimate]: with 2.75× bandwidth and the same step floor, the step model would give Rubin roughly 1.8–2.3× the B300's
Qwen3 tokens at 8k; the chassis then keeps its 1.58 lead only if a Rubin HGX costs 1.8–2.3× a B300 over four years, and
falls below 1.0 if it costs less than about 1.1–1.5× a B300. Kamil fixed the B300 as the main baseline, so this is a
condition on the wording rather than a refutation: "against the HGX B300 (HBM3E generation); not tested against Rubin".

### 5. MAJOR (attack failed, with two corrections) — HBM4 cost does not break the claim on its own

Evidence. Inputs: HBM4 $16 / 32 / 40 per GB at cost against HBM3E $12 / 15 / 18 (`data/chassis_inputs_v3.yaml:70,90`), so
HBM4 is charged 2.1× HBM3E per GB, consistent with public reports (TrendForce 2027 band $3–5.50/Gb = $24–44/GB; Samsung
asking "mid-to-high $4" per Gb; about $1,300 per 36 GB stack = $36/GB, Seoul Economic Daily via the TechTimes article above).
Steady ratio (8k/1k, margin 0.5) by HBM4 cost per GB [model]: 16.4 → 2.02; 24 → 1.78; 32 → 1.58; 40 → 1.42; 44 → 1.36;
48 → 1.29; 64 → 1.10; 80 → 0.95. **Break-even about $74/GB at cost ($9.3/Gb; the buyer then pays about $175/GB)**, about
1.7× the top of TrendForce's 2027 band; with the 1.097 adjustment about $86/GB. At margin 0.75 the break-even is about
$33/GB, i.e. the mid input itself.

Corrections that do apply:
- The design uses 24 GB (8-high) stacks at the 12-high price per GB. TrendForce expects 8-high to cost 10–20% more per Gb
  in 2027 (base die not shared over as many layers; https://eetimes.itmedia.co.jp/ee/spv/2609/30/news066.html, reporting
  TrendForce 2026-09-29). At +15%: 1.58 → **1.48**. With 36 GB stacks instead (the volume part): **1.29** (capacity is not
  needed, so the search rightly took 24 GB; the price per GB is what is off).
- The high input ($40) is below TrendForce's top ($44). At $44 × 1.15: **1.26**.
- Package inputs at their unfavourable values ($0.65/mm², attach yield 0.972): 1.43.

Supply: "Micron has said 75% of fiscal 2027 volume is already committed"; "GPU and ASIC makers are considering less HBM per
device because supply is scarce" (TechTimes, 2026-11-18). A new chassis vendor needing 63 stacks per box would buy at the
top of the band or not at all in 2027. Not a number, but the mid price is not the price a small buyer sees. Honest wording:
"1.26–1.58 across the 2027 HBM4 price band for 8-high stacks".

### 6. MAJOR — decode-only accounting: with prefill on GPUs on both sides, the end-to-end saving is about 1.2×, not 1.6–1.7×

Evidence. Both sides are scored decode-only with prefill elsewhere. NVIDIA's own page gives the B300 on Qwen3 at 8k/1k with
prefill on the same GPUs at 1,730 tok/s per GPU (FP4, maximum load); the project's decode-only reference is 3,832 (FP8) or
4,844 (FP4) per GPU at 35 tok/s per user. So prefill takes roughly 55–64% of GPU time at 8k/1k, i.e. prefill costs about
1.2–1.8× decode per output token [estimate; mixes maximum-load and latency-bound points]. The chassis cannot prefill
(150 FLOP per byte), so that cost stays on GPUs whichever box decodes.

Effect. Serving cost ratio including a common prefill fleet: (1 + x) ÷ (1/1.58 + x) = **1.15–1.20** for x = 1.2–1.8
(1.17–1.24 using 1.74). Honest wording: "decode share of the cost only; about 1.2× for the whole 8k/1k request".

### 7. MAJOR — sensitivity to collective latency on the torus is large and untested for this design

Evidence [model]. The reference setting gives the 9-chip torus NVLink's fitted collective latency (factor 1.0) plus 0.8 µs
per hop. Collectives are already 5.5 ms of the 28.6 ms step (B300: 2.4 ms). Collective factor 2.0 (the input's high value,
`coll_latency_factor`): **1.10**. Memory efficiency 0.49 instead of 0.62: 1.30. Per-layer overhead 80 µs instead of 53: 1.38.
Nine-way expert-parallel all-to-all over a switchless 3 × 3 torus with a new software stack matching NVLink plus
TensorRT-LLM is the least supported assumption on the chassis side. The held-out "all inputs unfavourable" row (0.828,
serving term on) already shows the claim is not robust to joint pessimism.

### 8. MINOR — physical feasibility: plausible, built at the limits

- Package 2,165 mm² (1.2 × (logic + 7 × 141 mm²)) against a 4,719 mm² limit and about 3,080 mm² for a B200-class package:
  fine. Seven stacks per package is less than Rubin's 8 and MI455X's 12 (432 GB). Two logic dies of about 380 mm² each.
- Perimeter: needs 7 × 11 + 64 × 0.33 = 98 mm. The HBM4 block inherits HBM3E's 11 mm adjacent side although the stack is
  12.8 × 11 mm (`chassis_inputs_v3.yaml:96–98`); with 12.8 mm the design still builds, and 6 stacks gives 1.576, so no effect.
  No gap between stacks is modelled.
- Power: one package draws 1,349 W at unfavourable inputs against the 1,400 W cap (8 stacks fails at 1,527 W); the box is
  13.64 of 14 kW. Feasible, with 4% and 3% headroom; power and cooling hardware is priced on the 9.8 kW mid draw
  ($4.4k), not the provisioned 13.6 kW (about +$1.7k, negligible).
- Pin rate 8 Gb/s is conservative (shipping HBM4 runs 10.7–11.7 Gb/s; Rubin 22 TB/s over 8 stacks). This favours the GPU
  side of the argument: the chassis could have more bandwidth, at a PHY cost the inputs do not model.
- KV capacity: 785 sequences × 9.2k tokens × 96 KB = 0.70 TB plus 0.24 TB weights in 1.51 TB: fits (`kv_limited: False`).
- Compute: expert and attention times are memory-bound at 150 FLOP per byte (expert 3.0 ms against the B300's 4.7); not
  compute-starved in the step model.

### 9. MINOR — thin statistics and a moved goalpost

Two windows, one run each, from one provider (Bailian); the rule was applied after two amendments that lengthened the
window until HBM4 qualified. The amendments were registered before each run and the direction of earlier diagnostics
matches, so this is not p-hacking, but "both windows qualify" rests on window shares 0.57–0.72 and a goodput bracket with a
step of about 2% in concurrency. The B300 FP4 check (1.508) and the vendor-ratio check (b) are sound as far as they go.

---

## Novelty assessment

The design is a small Rubin or MI455X: HBM4 stacks on a silicon interposer around two logic dies, with about a quarter of
the compute per byte of bandwidth (150 FLOP per byte against the B300's about 560), nine per box on a switchless torus.
HBM-per-accelerator with a direct-connect torus is what Google's TPUs (Ironwood: HBM per chip, 3D torus) and AWS Trainium
already ship; Microsoft Maia 200 and Meta MTIA are inference-first HBM parts built to undercut GPU pricing; AMD's MI455X is
the merchant HBM4 part at roughly a 0.5 margin. None of these is public as a decode-only box at 150 FLOP per byte, so the
compute sizing is the project's own contribution, but it is a sizing choice inside a known architecture, and the measured
advantage comes from the price assumption (finding 3), not from the sizing: the chassis uses its bandwidth less
efficiently than the B300. The finding to report is: "a merchant-margin HBM4 accelerator sized for decode would undercut a
B300 on long-context grouped-query models", which is a pricing statement and close to what hyperscaler custom silicon
already demonstrates. It is not evidence for the project's original thesis (cheap commodity memory across the chassis).

## Checks I could not do

- Rubin (HGX Rubin NVL8) as the baseline: no step-model row, no public price or decode measurement (finding 4 is a rough estimate).
- The B300 traffic factor at the reference B300's batch (finding 2 uses the √n scaling, not a replay); no AISim runs were allowed.
- Any outside check of the chassis step model (collectives on the torus, software efficiency): none exists.
- The B300 reference at 1.9k-input chat lengths against a public measurement (the 1.546 factor is measured at 8k only).
- `assets/prices.csv` is not in the repository checkout; HBM prices were checked against the YAML notes and the web only.
  The sedaily 2026-07-12 article was not re-read; TrendForce's November figures were read through TechTimes, and the
  8-high premium through EE Times Japan (both secondary).
- B300 street price ($425k mid) and the implied 0.85 GPU margin were not re-sourced.
- Prefill share (finding 6) mixes NVIDIA's maximum-load page with the latency-bound decode reference.

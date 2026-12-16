# EXP74: per-user speed and whole-request cost on the speculation basis (report Section 12)

Status: **preregistered 2026-12-15 23:04 PT (file created 23:03:57) (Claude Opus 5.5, research lane), before any number below was computed.**
Plan item: "Redo per-user speed, Rubin and whole-request cost on the speculation basis" (Rubin done in the EXP48 addendum,
15 Dec 04:24). This note covers the other two.

## Why
Every current verdict is on the speculation basis (drafts on both sides: Qwen3 and Llama with EAGLE-style heads, DeepSeek with
its multi-token-prediction head). Two sensitivities in report Section 8 are still on the old basis:
- **per-user speed**: EXP50 (Qwen3, no drafts) found HBM4 flat from 35 to 75 tok/s per user; R1 at 20 tok/s was checked only in
  the steady model; EXP63 did Llama at 50 with drafts. Nobody has asked where the speculation-basis winners (EXP69's HBM3E 8–9
  chips) stand at 20, 50 and 75 tok/s, nor how fast each system can go at all (the time-per-output-token floor), which is one of
  the adversarial checks AGENTS.md names.
- **whole request with prefill on GPUs**: `results/PHASE7/whole_request.json` used no-draft decode ratios and a no-draft B300
  decode rate for Qwen3 and Llama. With drafts the B300 decodes faster, so prefill is a larger share of the bill and every ratio
  is pulled further toward 1.

## Part A: per-user speed (steady model, evaluator v5.8 objective, drafts on both sides)
- **Designs:** EXP69's HBM3E full mesh of 8 and 9-chip torus at 330 FLOP/byte (the robust leaders), EXP69's HBM4 torus leader,
  and the three replayed EXP45 arm-C seeds (HBM4, HBM3E, GDDR7 via chiplets) for continuity with EXP50 and EXP53.
- **Speeds:** 20, 35, 50, 75 tok/s per user on the four search workloads (DeepSeek-R1 8k, Qwen3-235B 8k, Llama-3.1-70B 8k,
  DeepSeek-V3.2 128k), 1k out, acceptance 0.6 (Qwen3) / 0.708 (Llama), DeepSeek's fitted MTP, serving term as in v5.8.
- **B300 reference at each speed:** the v5.8 rule (`tools/exp69_refs.py`): GPU-favourable bound = max(step model with drafts,
  without drafts) × R1's measured ÷ model factor *at that speed* (`run_exp03.gpu_side`, InferenceX B300 R1 frontier). R1 and
  V3.2 use the evaluator's own reference (`gpu_reference`). Built into a copy of the caches under `results/EXP74/` (the evaluator's
  shared caches are not touched). Second reading, central: Qwen3 × (EXP57's 1.3256 ÷ R1's 1.546 factor at 35, held constant over
  speed, a stated assumption) and Llama at EXP52's Llama-calibrated C_trt at each speed (no borrowed factor), as in EXP69 addendum 3.
- **Top per-user speed (TPOT floor):** for each workload, the highest speed on a grid 20 … 300 tok/s at which each design and the
  B300 (model with drafts, no factor: the factor is a throughput correction, not a latency one) still find a layout. Reported
  separately; a floor is a hard limit, not a cost ratio.
- **Rule A (fixed now).** Let S(u) = the HBM3E leaders' four-workload score at the GPU-favourable references (0.930 / 0.949 at 35).
  - If S ≥ 1.0 at 50 or 75 for either leader: **"speed-dependent parity"** (would be new; needs a review and the central reading).
  - If S falls more than 10 % below its 35 value at 50 (or at 75): **"speed-limited"**: the in-between reading holds only near 35.
  - Otherwise: **"flat; answer unchanged"**.
  - Floor: if a chassis leader's top speed on any search workload is below the B300's, record **"cannot serve that tier"** with
    the speed; if above, record it as the chassis's one latency advantage.

## Part B: whole request with prefill on GPUs (arithmetic on stored results)
- Same construction as `tools/phase7_whole_request.py`: x = B300 GPU-seconds of prefill per output token ÷ B300 GPU-seconds of
  decode per output token; whole ratio = (1 + x) ÷ (1/R + x); prefill at 1.3 and 3.0 PFLOP/s per B300 GPU.
- **Decode ratios R and B300 decode rates on the speculation basis, each reading with its own reference:**
  Qwen3 chat / coding: EXP57 `applied.json` primary (B300 = v5.8 window reference × 1.3256 / 1.546) and GPU-favourable (× R1's
  factor) for the three seeds; EXP70's re-based HBM3E leaders (`analysis.json`, table basis) as a second row.
  Llama chat / coding: EXP63 central (C_trt with drafts at 0.708 if present, else 0.6 as stored) and bound.
  DeepSeek-R1: unchanged (already MTP on both sides).
- **Rule B (fixed now).** The transform cannot move a ratio across 1 (it is monotone and fixes 1), so no verdict changes side.
  Reported: how much each gap closes. If the best design's whole-request ratio on any model is within ±0.05 of 1 at the
  high-prefill-efficiency end (the GPU-favourable end for this purpose: less prefill, less dilution), record "indistinguishable
  for a buyer of whole serving systems" for that model.

## Prior (written before running)
I expect Part A to be nearly flat for Qwen3 and Llama (EXP50 found flat without drafts, EXP63 found the B300 reference matters more
than the speed) and the chassis to lose ground on R1 at 75 (the B300's measured R1 frontier is relatively strong at high speed).
I expect the chassis's top speed to be below the B300's on R1 (9 small chips run tensor-parallel attention badly) and similar on Llama.
Part B: the R1 gap closes most (prefill is 7–15× the decode bill); Qwen3 coding a little more than before.

## Outputs
`tools/exp74_speed_spec.py` → `results/EXP74/speed.json`; `tools/exp74_whole_request_spec.py` → `results/EXP74/whole_request.json`.
Compute < 2 CPU-h (Mac, serial), 0 GPU. Fresh Opus review of the result before the deck.

## Results (23:06–23:12 PT; model, no review yet)

### Run notes
- First run (archived in `results/EXP74/run1_no_set_lengths/`) computed R1's factor without `calibrate_gpu.set_lengths("measured")`,
  which the evaluator and EXP52 use: factor at 35 came out 1.645 instead of 1.546 and the 35 tok/s scores did not reproduce EXP69.
  Fixed; the rerun reproduces EXP69 at 35 exactly (full mesh 0.9487, torus 0.9304) and EXP69 addendum 3's both-central values
  (1.0992 / 1.078), and the 35 / 50 references equal EXP69's cache to the token.
- **20 tok/s is below the B300's slowest measured R1 run (26.0 tok/s per user).** `interp_frontier` clamps there, so the plain 20
  tok/s cell reads the 26 tok/s run's throughput as the B300 at 20 and its factor falls to 1.374. Decision 12 Dec 02:57 says never to
  read a frontier below its slowest run, so the **strict arm** (`u20_strict`) is the one quoted: factor = measured ÷ model at 26.0
  (1.486), applied to the model at 20; R1 reference max(model × 1.486, the clamp) = 53.7k tok/s (clamp 49.7k). The factor rises with
  speed (1.49 at 26, 1.51 at 30, 1.55 at 35, 1.62 at 50, 1.63 at 75), so holding 1.486 at 20 is, if anything, GPU-favourable.

### Part A: four-workload score vs the HGX B300 per four-year $ (GPU-favourable references; central in brackets)
| Design | 20 (strict) | 35 | 50 | 75 |
|---|---|---|---|---|
| HBM3E full mesh of 8, 330 | 1.023 (1.174) | 0.949 (1.099) | 0.899 (1.054) | 0.869 (1.020) |
| HBM3E 9-chip torus, 330 | 0.994 (1.141) | 0.930 (1.078) | 0.865 (1.013) | 0.828 (0.973) |
| HBM4 9-chip torus, 210 | 0.825 (0.946) | 0.793 (0.918) | 0.774 (0.907) | 0.861 (1.011) |
| HBM4 seed | 0.788 (0.904) | 0.749 (0.868) | 0.754 (0.884) | 0.809 (0.950) |
| HBM3E seed | 0.978 (1.122) | 0.915 (1.061) | 0.859 (1.006) | 0.819 (0.963) |
| GDDR7 via chiplets seed | 0.798 (0.915) | 0.724 (0.839) | 0.701 (0.821) | 0.574 (0.665) |

Per workload, full mesh (GPU-favourable): R1 0.92 / 0.79 / 0.67 / 0.81; Qwen3 1.10 / 1.02 / 1.06 / 0.93; Llama 1.10 / 1.06 / 1.02 /
0.97; V3.2 128k 0.98 / 0.94 / 0.90 / 0.78 at 20 (strict) / 35 / 50 / 75. R1's dip at 50 and recovery at 75 follow the B300's measured
frontier, which is linearly interpolated over a wide gap (42.5 → 95.2 tok/s; linear sits above the true curve there, GPU-favourable
at 50 and 75).

B300 references (v5.8 rule, ×R1 factor at the speed): Qwen3 8k 66.2k (20, clamp factor) / 71.1k / 57.9k / 40.4k tok/s; Llama
50.7k / 57.0k / 58.5k / 56.2k; R1 measured 49.7k (clamp; strict 53.7k) / 45.3k / 37.4k / 23.3k.

**Rule A:** no leader reaches 1.0 at 50 or 75 (not "speed-dependent parity"). At 50 both are within 10 % of their 35 value
(−5 %, −7 %): flat. At 75 the full mesh is −8 % (flat by the rule) and the **9-chip torus −11 % (speed-limited by the rule)**.
**Verdict: flat to 50 tok/s; at 75 the in-between reading weakens (torus speed-limited, mesh 0.87).** Outside the rule (20 was in
the grid but not in the parity clause): **at 20 tok/s per user the HBM3E leaders reach parity at the GPU-favourable references
(1.02 / 0.99 strict; 1.11 / 1.08 with the clamped reading) and 1.14–1.17 central**; this is a slow, batch-like tier, and the B300 side
at 20 rests on a factor read at 26 tok/s. HBM4 designs gain at 75 (0.79 → 0.86) as their larger bandwidth per chip pays at small
batch; GDDR7 via chiplets falls to 0.57 at 75 (Qwen3 0.48).

### Part A: top per-user speed (model, drafts on both sides, step 10 tok/s from 150)
| System | R1 8k | Qwen3 8k | Llama 8k | V3.2 128k |
|---|---|---|---|---|
| HGX B300 (model, no factor) | 380 | 300 | 280 | 370 |
| HBM3E full mesh of 8 | 350 | 270 | 260 | 340 |
| HBM3E 9-chip torus | 330 | 250 | 240 | 320 |
| HBM4 9-chip torus | 350 | 260 | 260 | 350 |
| GDDR7 via chiplets seed | 320 | 240 | 240 | 310 |

Every chassis tops out 7–16 % below the B300 (the B300's fastest measured R1 run is 319 tok/s per user, consistent with its model).
**Floor rule: the chassis cannot serve the fastest tier (above ~240–350 tok/s per user by model); no floor binds between 20 and 75.**

### Part B: whole request with prefill on GPUs (decode-only → whole, at 1.3 / 3.0 PFLOP/s prefill per GPU)
Drafts make the B300 decode faster, so prefill is a larger share: x (prefill ÷ decode GPU-seconds per output token) rises from
1.71 / 0.74 to 2.79–3.25 / 1.21–1.41 on Qwen3 chat and from 1.46 / 0.63 to 2.65–3.09 / 1.15–1.34 on Qwen3 coding; on Llama it
falls at the central reading (5.93 → 4.45 chat; the old basis used the GPU-favourable no-draft reference) and rises at the bound
(6.88). R1 unchanged (x 15.3 / 6.6).
- Qwen3 chat, primary: HBM3E full mesh 0.997 → 0.999 / 0.999; torus 0.948 → 0.986 / 0.976; HBM4 seed 0.965 → 0.991 / 0.984;
  GPU-favourable: mesh 0.855 → 0.962 / 0.934, HBM4 0.828 → 0.953 / 0.920. GDDR7 0.60–0.70 → 0.78–0.90.
- Qwen3 coding, primary: mesh 1.225 → 1.053 / 1.093; torus 1.136 → 1.034 / 1.059; HBM4 1.078 → 1.020 / 1.035; GPU-favourable:
  mesh 1.050 → 1.012 / 1.021, HBM4 0.924 → 0.980 / 0.966.
- Llama chat / coding, central: HBM3E 1.65 → 1.08 / 1.16 (both); HBM4 1.24 → 1.04 / 1.07 chat, 1.00 coding; bound: HBM3E
  1.01 / 0.93 → 0.98–1.00; HBM4 0.76 / 0.61 → 0.93–0.96 / 0.86–0.93.
- R1 (carried over): HBM3E 0.65 → 0.97 / 0.93, HBM4 0.59 → 0.96 / 0.92.

**Rule B:** no ratio changes side (by construction). Within ±0.05 of 1 at the high-prefill-efficiency end: Qwen3 chat at the primary
reading for the HBM designs (0.95–1.00), Qwen3 coding for every HBM design at both readings except the full mesh primary (1.09), Llama
at the bound (0.86–1.00; HBM3E 0.98). Not within: R1 (0.92–0.94), Qwen3 chat at the GPU-favourable reading (0.89–0.93), Llama central
(HBM3E 1.16). **For a buyer of whole serving systems, the chassis and the B300 are indistinguishable (within 5 %) on Qwen3 at the
primary reading and on Llama at the GPU-favourable bound; R1 stays 6–8 % behind; only Llama at its central reading keeps a gap above
5 % in the chassis's favour.**

### How much is the borrowed factor (arithmetic on the table)
Qwen3, Llama and V3.2 references scale with R1's factor at the speed (R1 itself is read from the measured frontier). Holding the
factor at its 35 tok/s value (1.546) multiplies the 75 tok/s scores by (1.634 / 1.546)^(3/4) = 1.042: full mesh 0.906 (−4.5 % vs 35),
torus 0.863 (−7.2 %), both inside the 10 % band. At 20 (strict, all four references on the model × 1.486) holding 1.546 multiplies by
1.486 / 1.546 = 0.961: full mesh 0.983, torus 0.955. So the torus's "speed-limited" verdict at 75 and the parity at 20 both rest on how
the B300's measured advantage varies with speed, which is measured only for R1 (Decisions 12 Dec 00:08, the borrowed factor).

### Against the prior
Qwen3 and Llama were not flat at the GPU-favourable references: every HBM3E design loses 5–11 % from 35 to 75, about half of it
because R1's measured ÷ model factor rises with speed (1.55 → 1.63). R1 did not simply lose at 75 (it dips at 50 and recovers on the
interpolated frontier). The top-speed prior was right (chassis 7–16 % slower at the limit). Part B went as expected.

## After the fresh review (23:18 PT; `results/EXP74/review_2026-12-15.md`, Opus, "stands with changes"; applied 23:25)
The arithmetic reproduced. Three verdict statements above did not follow from the numbers; they are replaced here, and the text
above is kept only as the record of the first reading. New readings: `tools/exp74_readings.py` → `results/EXP74/readings.json`
(each ratio rescaled exactly by old reference ÷ new reference).

1. **Monotone reference (finding 1).** The v5.8 rule lets a B300 reference fall as the speed drops (Llama 57.0k at 35 vs 58.5k at 50;
   V3.2 24.8k vs 25.9k), because both are capacity-bound from 20 to 50 and only the borrowed factor moves. A B300 that serves 50
   tok/s users can serve 20 tok/s users, so the GPU-favourable reference is now the envelope ref(u) = max over u′ ≥ u. Four-workload
   score, full mesh / torus: **20 tok/s 0.986 / 0.958; 35 0.932 / 0.914; 50 0.899 / 0.865** (central 1.13 / 1.10, 1.08 / 1.06,
   1.05 / 1.01). **The 20 tok/s "parity" is withdrawn**: the gain from 35 to 20 is +4–6 %, and on two of four workloads it is only the
   borrowed factor. The clamped 1.11 / 1.08 is not a valid reading (Decision 12 Dec 02:57).
2. **75 tok/s is not decided by the B300 data (finding 2).** R1's measured ÷ model factor at the measured runs is 1.486 (26.0 tok/s),
   **1.629 (42.5)**, **1.283 (95.2)**; the earlier "factor rises with speed, 1.63 at 75" came from a straight line across a 53 tok/s gap
   with no runs. Interpolating the factor between runs gives 1.415 at 75: full mesh **1.003**, torus **0.957**, HBM4 torus 0.994
   (central 1.18 / 1.12 / 1.17). So at 75: **full mesh 0.87–1.00, torus 0.83–0.96** between the straight-line (GPU-favourable) and
   factor-interpolated readings. "Speed-limited" fires only at the straight-line bound; parity is not claimed either. The
   "about half is the borrowed factor" sentence above rests on the straight line and is withdrawn.
   **Rule A verdict (revised): flat to 50 tok/s per user (−3.5 % and −5.4 % from 35 on the monotone reference); 75 undetermined by
   the public B300 data; no speed in 20–75 reaches parity at the GPU-favourable reference (0.83–1.00).** The answer does not change.
3. **Rule B summary (finding 3), replaced:** at the high-prefill-efficiency end, **within 5 % of the B300: Qwen3 chat at the primary
   reading (HBM3E full mesh 0.999, torus 0.976, HBM4 seed 0.984) and Llama at the GPU-favourable bound for HBM3E only (0.98–1.00);
   chassis ahead by more than 5 %: Qwen3 coding at the primary reading (full mesh 1.093, torus 1.059) and Llama central (HBM3E
   1.15–1.16); chassis behind by more than 5 %: Qwen3 chat at the GPU-favourable reading (0.89–0.93 for the HBM3E designs), Llama bound
   for HBM4 (0.86–0.93), DeepSeek-R1 (HBM seeds 0.92–0.93, GDDR7 0.90).**
4. **R1 for the EXP69 leaders (finding 4)** is estimated, not replayed: the HBM3E seed's replayed 0.652 × steady leader ÷ seed ratio
   gives full mesh ~0.72, torus ~0.69 decode-only, **0.95 / 0.94 whole request at 3.0 PFLOP/s** (0.98 / 0.97 at 1.3): on the ±5 % edge
   [estimate, `readings.json` r1_whole_leaders_estimate].
5. **Bases (finding 5).** Seeds in part B use EXP47's no-draft traffic factors rescaled by steady ratios; the leaders use EXP70's
   with-drafts tables, which add 1–6 points. Rows are not ranked against each other.
6. **Top speed (finding 6), restated:** by model on both sides (same per-layer and collective constants, draft depth ≤ 3, batch ≈ 1),
   the chassis designs top out **5–20 % below the B300** (HBM4 seed on R1 −5 %) (B300 380 / 300 / 280 / 370 tok/s per user on R1 / Qwen3 / Llama / V3.2;
   HBM3E full mesh 350 / 270 / 260 / 340, torus 330 / 250 / 240 / 320, HBM4 seed 360 / 270 / 260 / 360, HBM3E seed 330 / 250 / 240 /
   320, GDDR7 seed 320 / 240 / 240 / 310). The B300's fastest measured R1 run is 319 tok/s per user at batch 1, ~19 % below its model,
   and above ~140 tok/s the model's throughput is 1.6–2.5× the measured runs: these constants are unchecked at batch 1. Verdict
   unchanged in kind: the chassis cannot serve the very fastest tier by model; nothing binds at 20–75.
7. **Llama bound rate (finding 7):** matching x to EXP63's implied bound reference moves whole ratios by ≤ 0.012; not rerun.
8. **Central readings (finding 8)** use model × factor(u) × 1.3256 / 1.546 for Qwen3, so finding 2 applies to the bracketed values too.

**Decision (vault Decisions 15 Dec 23:25):** the monotone envelope is the GPU-favourable B300 reference for any comparison across
speeds. EXP69's 35 tok/s headline (0.93–0.95 on the v5.8 rule) is 0.91–0.93 with it; the deck and report keep 0.93–0.95 where
only 35 tok/s is discussed and give the envelope value where speeds are compared. Revisit if a measured B300 Qwen3 or Llama
frontier replaces the borrowed factor.

## Exploratory addendum (23:35 PT, not preregistered, no review): a B200 witness for the 75 tok/s gap
InferenceX has disaggregated B200 FP4 DeepSeek-R1 runs inside the B300's gap. Measured ÷ model factor on each Pareto run (same model,
`best_at_target("b200", …)`): 1.34 (29.9 tok/s), 1.23 (35.7), 0.88 (38.1), 1.13 (54.3), **1.33 (75.7)**, 0.80 (106.3); the B300 FP4
runs: 1.49 (26.0), 1.63 (42.5), 1.28 (95.2). On the B200 the factor at 75.7 is as high as at 30–36 and falls only past ~100 tok/s, so
if the B300 behaved the same its factor at 75 would stay near its 35–42 level (1.55–1.63), i.e. near the straight-line reading.
This leans toward the GPU-favourable end at 75 (full mesh ~0.87, torus ~0.83, −7 % / −9 % from the monotone 35 value, inside the
10 % band of Rule A on the monotone basis). The B200 frontier is noisy (0.88 at 38.1 between 1.23 and 1.13), so the 75 tok/s cell stays
"undecided, leaning to 0.87 / 0.83"; it does not change the verdict "no parity at any speed". [measured, model; computed in-session,
`tools/exp74_b200_witness.py` → `results/EXP74/b200_witness.json`.]

## Number check of the report text (23:28 PT; `results/EXP74/numcheck_report_2026-12-15.md`, fresh Opus)
Four mismatches in the new report text, all fixed in the report and here: torus at 50 is 0.86 (0.8646), not 0.87; top-speed gap 5–20 %
(HBM4 seed on R1 −5 %), not 7–20 %; R1 replayed designs 0.90–0.93 at the 3.0 PFLOP/s end (HBM 0.92–0.93); Llama central 1.15–1.16.
Wording: "flat from 35 to 50"; "no speed clearly exceeds parity (best 1.00)"; Qwen3 coding at the GPU-favourable reading is also within
5 % (0.97–1.02); the larger prefill share holds on Qwen3, not on Llama central. The E72 paragraph matched in full.

### Correction to the exploratory addendum (15 Dec 23:55 PT): the witnesses disagree
The same file (`results/EXP74/b200_witness.json`) holds the FP8 frontiers too. B300 FP8 R1: factor 0.765 (37.5 tok/s), 0.768 (66.4),
**0.564 (76.5)**; B200 FP8: 0.765 (51.4) → 0.474 (70.4). On FP8 the factor falls by about a quarter between ~40–65 and ~75 tok/s, which
leans to the factor-interpolated (chassis-favourable) end at 75; only the B200 FP4 frontier keeps its factor to 76 tok/s. FP4 is the
precision of the R1 reference, but the FP8 runs are the B300's own. **So the 75 tok/s cell stays undecided (full mesh 0.87–1.00, torus
0.83–0.96) with no lean either way**; the sentence above ("leans toward the GPU-favourable end") is withdrawn.

### Central readings corrected (16 Dec 00:11 PT; report round-6 number check, `docs/final_report_review/round6_numcheck_2026-12-16.md`)
`tools/exp74_readings.py` had applied the GPU-favourable envelope to the central reading too, lowering its Llama term, although the
central Llama reference (EXP52's C_trt) carries no borrowed factor and is highest at 35 tok/s. Fixed (the central basis now takes its
own envelope); GPU-favourable values unchanged. Central, full mesh / torus: **20 tok/s 1.15 / 1.12; 35 1.09 / 1.07; 50 1.05 / 1.01;
75 1.02–1.14 / 0.97–1.08** (were 1.13 / 1.10, 1.08 / 1.06, 1.05 / 1.01, 1.02–1.18 / 0.97–1.12 in "After the fresh review").

### Pointer (16 Dec 04:17 PT)
A third witness for the 75 tok/s cell, from public B200 Llama runs, is EXP76 (`experiments/EXP76_llama_speed_factor_witness.md`):
preregistered statistic no lean; read run by run the Llama factor holds to 75 tok/s. The cell stays 0.87–1.00 / 0.83–0.96.

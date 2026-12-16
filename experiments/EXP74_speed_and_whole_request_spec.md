# EXP74: per-user speed and whole-request cost on the speculation basis (report Section 12)

Status: **preregistered 2026-12-15 23:10 PT (Claude Opus 5.5, research lane), before any number below was computed.**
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

## Results
(to be filled in)

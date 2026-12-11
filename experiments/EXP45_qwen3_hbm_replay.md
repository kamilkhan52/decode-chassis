# EXP45: do the HBM designs keep their steady-model lead over the B300 on real traffic for Qwen3-235B?

Preregistration **draft** written 2026-12-11 04:25 PT (Claude Opus 5.5, research session), before any EXP45 code or run.
The next session finalises the method section against the code (marked "to verify") and commits it before the first run.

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

## Method (to verify against the code before running)

- Designs: the EXP44 seeds of HBM4 (9 chips × 7 stacks × 24 GB, two logic dies, 64-lane torus) and HBM3E (9 × 8 stacks),
  as stored in `results/PHASE7/rack_carryover.json`; the GDDR7 via chiplets seed as a third arm if time allows. Frozen.
- Traffic and GPU side: EXP20's frozen paired design (`tools/exp20_qwen_group_replay.py`): Mooncake chat and tool traces,
  2,000-request windows, B300 denominators archived in `results/EXP17`, slowest-attention-group charging on both sides,
  steady-window goodput at median time per output token ≤ 1000/35 ms. To verify: how EXP20 built its chassis lookup tables
  (`gddr7_qwen3`, `custom_qwen3`) and whether the same builder accepts a v5.7 design dict, or needs the AISim
  `chassis_table` provider path used by the hook (`tools/g5_hook_watch.py`, `exp31_layouts`).
- Score: the design's steady Qwen3 ratio (`ratio_qwen3_235b_35` from `search/evaluator.py` v5.7) × the replay factor
  (trace goodput ÷ steady), as in the R1 hook, so the number is tokens per four-year $ ÷ B300 on Qwen3 traffic.
- Budget: ≤ 20 CPU-hours on the Mac (≤ 4 workers, not under nice for AISim, see memory note), 0 GPU, no proposer calls.

## Decision rule

- **Supports a model-dependent "yes"**: HBM4 ≥ 1.0× on both Mooncake traces with both pairs qualifying the steady-window rule.
- **Refutes**: HBM4 < 0.9× on both traces.
- Between: "not settled"; report both numbers and the qualification status.
- Either way, the R1 answer (no design reaches the B300) stands; this test decides only whether the project's answer is
  "no" or "no for DeepSeek-R1, yes for Qwen3-class models with HBM per chip".

## Result

Not run.

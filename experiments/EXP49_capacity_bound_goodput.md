# EXP49: a goodput rule that also holds for KV-capacity-bound layouts (TTFT limit), and the two cells it decides

Preregistered 2026-12-12 00:12 PT (Claude Opus 5.5, research session), before any run with the new rule.

## Question
Our replay goodput (`tools/exp13_replay.goodput`) is the largest closed-loop concurrency whose median TPOT is ≤ 28.6 ms
(35 tok/s per user). A layout that runs out of KV capacity before its TPOT rises does not slow down: AISim queues the extra
requests, TPOT stays flat and the bracket climbs to the 8,192 cap. This left HBM4 per chip on Llama-3.1-70B "never steady"
(EXP46: nine one-chip replicas, ~53 sequences each at 8k) and gave EXP47 amendment A's Llama chat control a 0.32 factor
(an artefact). Does a goodput rule with a time-to-first-token (TTFT) limit (a) reproduce every earlier TPOT-bound cell
exactly, and (b) settle the HBM4 Llama cells and the Llama chat control?

## What the existing runs already show (read before preregistering; no new run)
In EXP46's cached runs, every TPOT-bound cell has AISim whole-run p90 TTFT of 0.10–0.30 s (B300 TP2, HBM3E, both windows,
trace and mean-length). HBM4's cells jump from 0.1–0.7 s to 2–250 s once concurrency passes its capacity (chat trace
c 1,082 → 1,624: p90 0.67 → 7.1 s; coding trace already 3.75 s at c 480). So a TTFT limit separates the two regimes.

## Method
- **Rule (primary):** a concurrency passes if median TPOT ≤ 28.6 ms **and** AISim's whole-run p90 TTFT ≤ 2,000 ms. The
  bracket and bisection are unchanged. The limit follows MLPerf Inference's Llama-2-70B server scenario (TTFT ≤ 2 s,
  TPOT ≤ 200 ms; interactive variant 450 ms / 40 ms) [benchmark rule, AMD and NVIDIA MLPerf v5.0 write-ups; the MLPerf
  percentile (p99) not re-checked here]. Whole-run TTFT, not steady-window TTFT, because the window helper discards
  per-request records and all cached runs carry the whole-run percentiles; the prefill pool (32 × TP8 B300) is the same for
  both sides, so TTFT differences come from decode admission.
- **Sensitivity:** p90 ≤ 450 ms, p90 ≤ 5 s, p99 ≤ 2 s. Reported, not used for the headline.
- **Implementation:** `tools/exp13_replay.py` gains the option through environment variables (`GOODPUT_TTFT_MS`,
  `GOODPUT_TTFT_PCT`, default off = old behaviour, byte-identical). Runner `tools/exp49_regoodput.py`.
- **Reproduction check (gate):** re-derive, from the cached runs and with the rule off, every goodput cell of EXP45 arm C
  (Qwen3-235B, 24k Bailian windows: B300 and the three HBM/chiplet seeds), EXP46 (Llama-3.1-70B: B300 TP1/2/4, three seeds)
  and EXP47 (Qwen3 B300 tables A and B; Llama table), forbidding any uncached run, and require the stored concurrency.
  Then rerun every cell with the rule on. **Gate:** every cell that EXP46/47 did not already flag as capacity-bound (HBM4
  Llama ×4, Llama table chat control) keeps its concurrency exactly. If any other cell changes, the rule is not applied
  and the change is reported.
- **Apply (if the gate passes):** HBM4 Llama chassis factors per window → adjustment ÷ AISim B300 factor (EXP46) →
  length-matched with EXP46's steady ratios at each window's mean lengths → EXP47's asymmetric rule with the Llama table
  factor (coding 0.951; chat from the corrected control). Qualification: window share ≥ 0.5 for both cells, as before.
- **Budget:** ≤ 2 CPU-h on the Mac, one AISim process, not under nice; no GPU, no proposer calls. Runs land in the
  existing work folders (same names = same simulations, so the cache is reused); outputs `results/EXP49/`.

## Decision rule
- Rule adopted if the gate passes; otherwise not adopted.
- HBM4 on Llama, EXP46's preregistered rule applied with the new goodput: **supports** "the HBM lead holds on dense
  models" if HBM4 ≥ 1.0× B300 per four-year $ on both windows (both qualified); **refutes** if < 0.9× on both; otherwise
  not settled (reported per window).
- Llama chat control: if the corrected B300-table chat factor is below AISim's 0.852, the asymmetric rule cuts the Llama
  chat numbers (HBM3E 1.18, chiplets 0.86); otherwise they stand.

## Prior
HBM4 drops on both windows (its trace runs queue earlier than its mean-length controls because long requests hold KV):
coding near 1.2, chat near 0.7, so "not settled". The Llama chat control should land near the AISim B300's 0.85.

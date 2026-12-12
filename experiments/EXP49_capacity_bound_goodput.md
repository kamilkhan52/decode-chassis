# EXP49: a goodput rule that also holds for KV-capacity-bound layouts (TTFT limit), and the two cells it decides

Preregistered 2026-12-12 00:06 PT (Claude Opus 5.5, research session), before any run with the new rule.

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

## Amendment A (registered 2026-12-12 00:14 PT, after the primary run, before any extended-table run)
The primary run (gate passed, below) exposed a second artefact in the same cells: plain (one-group) replay tables cover
batch only up to 1.3× the maximum batch at 8k + 1k context, and AISim's `chassis_table` **clamps** at the table edge
(`crates/core/src/chassis_table.rs`, "clamped to the table's edges"). HBM4 on Llama has a 68-sequence grid top per replica
while its KV holds ~190 sequences at chat lengths, so its chat cells (trace 1,217 / 9 = 135, control 1,827 / 9 = 203 per
replica) were timed at batch 68. The Llama B300 table (grid top 342 per replica) has the same problem on its chat control
(3,928 / 4 = 982 per replica; 143k tok/s, an artefact). Grouped tables error out instead of clamping, and every other cell's
selected batch per replica lies inside its grid (HBM3E 167 ≤ 384, chiplets, Qwen3 1,215 ≤ 1,536), so only these cells move.
- **Change:** `tools/chassis_timing_table.make_table` gains `batch_cap` (default None = unchanged, byte-identical). The
  extended tables use batch rows up to the KV capacity in sequences at 1,024 tokens of context (HBM4 480, Llama B300 table
  2,454), same step model, same context grid; rows inside the old grid must equal the old values exactly (checked).
  Llama B300 table: the same rows added to EXP47's table builder.
- **Runs:** new work folders with unique table stems (`results/EXP49/work_hbm4_ext/t_ext.json`,
  `results/EXP49/work_llama_ext/b300_llama_ext.json`), TTFT rule p90 ≤ 2 s, both windows, trace and mean-length controls.
- **Applied numbers** use the extended cells for HBM4 and for the Llama B300-table factor; HBM3E and chiplets keep their
  (unchanged) cells. Same decision rule. Budget unchanged.

## Result (2026-12-12 00:21 PT)
**Gate passed; rule adopted.** With the TTFT limit (p90 ≤ 2 s) every one of the 47 unflagged cells (52 in all, 5 flagged) of EXP45 arm C, EXP46 and
EXP47 (Qwen3 and Llama, B300 and chassis, trace and mean-length) keeps its concurrency exactly; their selected points have
p90 TTFT 0.14–0.29 s. Only the four flagged HBM4 Llama cells and the Llama table's chat control move
[sim, `results/EXP49/gate_p90_2000.json`, `cells_p90_2000.json`]. The cache-only pass reproduced every stored cell (52) after one
runner fix (deviation): a run that AISim had refused for host memory in the original bracket can succeed on a rerun (the
budget depends on free memory), so runs first written after EXP49 started are replayed as the original failure.

**Amendment A (extended batch range) mattered more than the TTFT limit.** Rows inside the old grids reproduce exactly. HBM4
chat trace: 1,059 sequences, 37.1k tok/s (TPOT-bound, p90 TTFT 1.66 s) against 61.4k on the clamped table at 1,217; the
Llama B300-table chat control: 51.8k tok/s at 1,470 (TPOT-bound) against 143k on the clamped table [sim, `results/EXP49/ext.json`].

| Llama-3.1-70B, per four-year $ ÷ HGX B300, length-matched, margin 0.5 | chat (2.2k in) | coding (5.8k in) |
|---|---|---|
| B300 traffic factor: AISim (TP2 × 4) / our table timed like the chassis | 0.852 / **0.881** | 0.910 / 0.951 |
| HBM4 per chip: chassis factor; applied (asymmetric rule) | 0.915; **0.94** | 0.808; **1.25** |
| HBM3E per chip (unchanged cells; chat now cut by the table factor) | **1.14** (was 1.18) | **1.06** |
| GDDR7 via chiplets | **0.84** (was 0.86) | **0.79** |

[model × sim, `results/EXP49/applied_p90_2000.json`; primary-rule-only values in `applied_p90_2000_primary_only.json`]

**Decision rule (EXP46, HBM4 on both windows): not settled** — 0.94 on chat, 1.25 on coding, both qualified (window shares
0.70–0.75). Not ≥ 1.0 on both, not < 0.9 on both. **Llama chat control:** the corrected table factor 0.881 is above AISim's
0.852 (the B300 timed like the chassis loses less to chat traffic), so by the asymmetric rule the Llama chat numbers are cut:
HBM3E 1.18 → 1.14, chiplets 0.86 → 0.84.

**Sensitivity (HBM4, extended tables)** [`results/EXP49/sensitivity_ttft.json`]: p90 ≤ 0.45 s gives 0.93 / 1.20; p90 ≤ 5 s
0.95 / 1.32; p99 ≤ 2 s 0.93 / 0.97 (the B300 table's coding control is then itself cut by the start-up burst, factor 1.09 > 1,
an artefact of whole-run p99). Chat is below 1 at every limit; coding above 1 except under p99.

**Audit of other replays for the clamp** (post-hoc): five fidelity-cache layout tables of the R1 hook (nine-chip
tensor-parallel layouts) had passing runs at concurrency per replica above their grid top (336–420), but at the Mooncake
traces' lengths their KV holds only 174–324 sequences per replica, below the grid top, so at mean lengths the running batch stays inside the
grid: the R1 numbers are very likely unaffected (plausible, not verified: admission is by tokens, so a cluster of short
requests could exceed the mean-length count; the fresh review asks for a rerun with extended tables or a logged maximum batch). EXP43's plateau fallback (best TPOT-passing run when the window is capped) was used only
on layouts that were not picked. Grouped tables error out rather than clamp.

**Dependent numbers rerun:** whole-request cost with prefill on GPUs (`results/PHASE7/whole_request.json`): Llama HBM3E 1.02–1.04
chat / 1.01–1.02 coding; HBM4 0.98–0.99 chat / 1.05–1.09 coding.

**Learned.** (1) Two artefacts hide in a TPOT-only goodput on a fixed table: queueing at KV capacity (TTFT catches it) and
the table's batch edge (step time frozen past it; only a wider table catches it). Both inflate a capacity-rich system at
short contexts. (2) On a dense 70B model the HBM4 per-chip chassis (nine one-chip replicas) wins only at coding lengths;
at 2.2k-token chat its nine small replicas cannot use their bandwidth. Compute: ~0.5 CPU-h (AISim), 0 GPU, no subagents.

## After the fresh review (Fable 5.2, 2026-12-12 01:12; `results/EXP50/review_fable_2026-12-12.md`)
- Gate count corrected: 52 cells, 5 flagged, **47** unchanged (not 46).
- **Llama HBM4 coding 1.25 is queue-limited** (both cells capacity-bound, TPOT 18.6 / 23.3 ms against 28.6): it is set by the
  TTFT threshold and is quoted as **1.25 (0.97–1.32 over p90 0.45–5 s and p99 2 s)**. Chat 0.94 (0.93–0.95) is robust.
- MLCommons states its LLM latency limits at the 99th percentile (Llama-3.1-405B server 6 s; Llama-2-70B interactive 450 ms;
  the 2 s Llama-2-70B server limit is very likely p99 as well), so our p90 is laxer than MLPerf. A p99 limit over the
  steady window (per-request records kept) is the follow-up; whole-run p99 is distorted by the start-up burst.
- R1 clamp audit: plausible, not verified (see the Result).

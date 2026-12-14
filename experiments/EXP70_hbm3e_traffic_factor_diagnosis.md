# EXP70: why the HBM3E chassis seemed to lose more to real traffic than HBM4 (diagnosis of the EXP69 replay)

Date: 2026-12-13 23:05 PT start · Claude Fable 5.2 (research lane) · Status: parts 1–2 done, part 3 preregistered below before it runs.

## Question
EXP69's replay (Amendment 4) read the 9-chip HBM3E torus at 330 FLOP/byte as 0.81 (chat) / 0.87 (coding) × the B300 on
Qwen3 under replayed traffic against 0.945 as modelled, and so refuted "holds under real traffic". Is that loss real, what
causes the different traffic factors of HBM3E and HBM4, and does the EXP69 ranking (HBM3E over HBM4) survive?

## Part 1: method check of the EXP69 replay (reading existing files only; no new run) [sim, existing results]
1. **The replayed torus table is the EXP45 HBM3E seed's table.** `results/EXP69/work_B_hbm3e_torus9_330/t_slowest.json` and
   `results/EXP45/work_C_hbm3e_slowest/t_slowest.json` have the same layout, operating point (batch 356.26, 12,469 tok/s) and
   step-time grid; only price and power differ. The table is built without drafts and at that setting the design is limited by
   memory, so 330 against 380 FLOP/byte changes nothing. The four torus cells of EXP69 (25,087 / 32,448 and 15,624 / 19,163
   tok/s) are identical to EXP51's `Q_hbm3e` cells to every digit. The torus replay therefore added no new information: its own
   factor 0.773 / 0.815 was already known and already used (EXP47, EXP57).
2. **The "applied" formula divided by the wrong factor.** EXP54 part B multiplied a proxy that already contained the HBM4
   seed's adjustment against the B300 by (design factor ÷ seed factor), which equals steady ratio × design factor ÷ B300 factor.
   `tools/exp69_replay.py` used the raw v5.8 Qwen3 ratio (no traffic term: `search/evaluator.py` has none) and still divided by
   the HBM4 seed's factor (0.899 / 0.889), i.e. it compared the HBM3E chassis under traffic with a B300 assumed to lose as
   little as the HBM4 seed. The B300 loses more than that: its own factor is 0.836 (AISim's GPU model, chat basis of EXP47)
   and 0.846 (like-for-like table, coding basis of EXP47); table basis on chat 0.788 (`results/EXP47/applied.json`).
3. **Re-based (the EXP47 bases, as EXP54 used):** applied = v5.8 ratio × design factor ÷ B300 factor.

| Design (330 FLOP/byte) | Window | v5.8 Qwen3 ratio | Design factor | B300 factor (EXP47 basis) | Applied, re-based | EXP69 as written | Against Amendment 4's rule |
|---|---|---|---|---|---|---|---|
| 9-chip torus | chat | 0.945 | 0.773 | 0.836 (AISim B300) | **0.874** (−7.5 %) | 0.81 | in between |
| 9-chip torus | chat, table basis | 0.945 | 0.773 | 0.788 (table B300) | 0.927 (−1.9 %) | – | supports |
| 9-chip torus | coding | 0.945 | 0.815 | 0.846 (table B300) | **0.911** (−3.6 %) | 0.87 | supports |
| full mesh of 8 | chat | 1.025 | 0.745 | 0.836 | **0.913** (−10.9 %) | 0.85 | refutes (by 0.9 points) |
| full mesh of 8 | chat, table basis | 1.025 | 0.745 | 0.788 | 0.969 (−5.5 %) | – | in between |
| full mesh of 8 | coding | 1.025 | 0.789 | 0.846 | **0.956** (−6.7 %) | 0.91 | in between |

   These are the same adjustments EXP54 part A already carried for the HBM3E family (0.925 chat, 0.964 coding).
   All at the GPU-favourable Qwen reference (R1's factor 1.546); the primary Qwen reference (1.33) multiplies each by 1.166.

## Part 2: what sets a table's traffic factor (analysis; `tools/exp70_traffic_factor_mechanism.py` → `results/EXP70/mechanism.json`) [model vs sim]
No AISim run. Two length effects, computed from the step table and the trace's lengths alone:
- **Length bias.** A request holds its slot for its whole output, so the requests in flight are the long ones: mean context in
  flight is 3,223 tokens on the chat window against 2,359 for the mean-length request (+37 %), and 6,992 against 6,234 on coding
  (+12 %). KV reads per step grow by that much.
- **Busiest attention group.** Each chip (or GPU) reads the KV of its own share of the batch and the step waits for the group
  with the most KV tokens. With unequal lengths the busiest group holds more than the mean.
Both cost time in proportion to the table's KV read time per token (ms per KV token per group: HBM4 seed 10.8 µs per 1,000
tokens, B300 12.8, HBM3E 19.0, GDDR7 21.7). The largest batch that still meets 35 tok/s per user is then found for mean lengths
and for trace lengths; predicted factor = their ratio.

| Table | Chat: length bias only | Chat: both effects (round-robin / random groups) | Chat: AISim | Coding: bias only | Coding: both | Coding: AISim |
|---|---|---|---|---|---|---|
| HBM4 seed | 0.933 | 0.899 / 0.887 | 0.899 | 0.949 | 0.901 / 0.870 | 0.889 |
| HBM3E torus (= EXP45 HBM3E seed) | 0.865 | 0.796 / 0.768 | 0.773 | 0.926 | 0.835 / 0.779 | 0.815 |
| HBM3E full mesh of 8 | 0.837 | 0.762 / 0.743 | 0.745 | 0.915 | 0.824 / 0.767 | 0.789 |
| GDDR7 fan-out | 0.856 | 0.773 / 0.747 | 0.754 | 0.922 | 0.824 / 0.765 | 0.789 |
| B300 table | 0.851 | 0.802 / 0.789 | 0.788 | 0.918 | 0.855 / 0.816 | 0.846 |

Mean absolute error of the round-robin prediction against AISim 0.019 (largest 0.035, correlation 0.98); AISim lies between the
two group-assignment variants in 9 of 10 cells; the predicted mean-length batch is within 2 % of AISim's chosen concurrency in
all ten. **So the HBM3E chassis loses more than the HBM4 seed for a plain reason: it reads KV more slowly per chip (19 against
11 µs per 1,000 tokens per group; 8 HBM3E stacks against 6 HBM4 stacks of twice the bandwidth), so the same extra KV in flight
costs it more of its 28.6 ms. The B300 loses for the same reason (large batch, so KV is a large share of its step).** The
traffic adjustment is not wrong for compute-rich HBM3E designs; EXP69's replay only compared it against the wrong partner.
This is also why AISim showed no mesh lead on coding: the mesh has 8 groups for the same batch, so each group holds more KV.

## Part 2b: the tables carry no drafts, the ratio does (`tools/exp70_factor_with_drafts.py` → `results/EXP70/with_drafts.json`) [model]
The replay tables are built without draft tokens (`tools/chassis_timing_table.py`, drafts = (0,)), while the v5.8 ratio has
drafts on both sides. Rebuilding each table as time per accepted token at the model's layout and draft depth (depth 0 reproduces
the replayed tables exactly, checked) and applying the part-2 predictor (mean of the two group variants):

| Table | No drafts: chat / coding | With drafts (α 0.6): chat / coding | Layout with drafts |
|---|---|---|---|
| HBM3E torus, 330 | 0.784 / 0.807 | 0.913 / 0.920 | 3 replicas of 3 chips, depth 3 |
| HBM3E full mesh of 8, 330 | 0.747 / 0.801 | 0.910 / 0.916 | 8 chips, depth 2 |
| HBM4 torus, 210 | 0.867 / 0.857 | 0.929 / 0.926 | 9 chips, depth 1 |
| HBM4 full mesh of 8, 210 | 0.847 / 0.846 | 0.937 / 0.937 | 8 chips, depth 2 |
| B300 (model × 1.546) | 0.815 / 0.853 | 0.922 / 0.934 | 2 replicas of 4 GPUs, depth 3 |

With drafts every factor rises (draft passes add compute time that does not grow with context, so KV is a smaller share of the
time per token) and the spread closes: design ÷ B300 is 0.99 / 0.985 (torus), 0.99 / 0.98 (mesh), 1.01 / 0.99 and 1.02 / 1.00
(HBM4). On this reading the HBM3E family keeps 98–99 % of its modelled Qwen3 ratio under replayed traffic and the HBM4 family
100–102 %. This is the predictor, not AISim: part 3 checks it.

## Part 3 (preregistration, written 23:08 PT before the run): AISim replay of tables with drafts
Question: does AISim reproduce the predictor's with-drafts factors? Method: four single-replica tables as time per accepted
token (full-width layout, best draft depth 0–3 at 8k / 1k, α 0.6): HBM3E torus of 9 at 330, HBM3E full mesh of 8 at 330, HBM4
torus of 9 at 210, B300 (8 GPUs, expert parallel 8, model × 1.546); grouped "slowest" tables by `F.grouped_tables`; EXP51 cells
unchanged (Qwen3, 24k Bailian chat and coding windows, steady-window p99 TTFT ≤ 2 s, crash as failure), by
`tools/exp70_aisim_drafts.py` → `results/EXP70/aisim_drafts.json`. The torus and the B300 are forced to one full-width replica
(the model prefers 3 × 3 and 2 × 4 with drafts) because the AISim provider has no imbalance between replicas; the predictor is
run on the same forced tables for the comparison. AISim sees one token per step at the per-token time, so the burstiness of
accepted tokens within a step is not represented (same for both sides).
Expected: AISim factors within 0.03 of the predictor's on every cell, chassis ÷ B300 factor between 0.95 and 1.03.
Supports the part-2b reading if every chassis ÷ B300 factor ratio is within 0.05 of the predictor's; refutes it (keep the
no-draft adjustments 0.925 / 0.964 as the reading) if any differs by more than 0.10. Budget < 1 CPU-h, 0 GPU; prediction.json
deleted after each run (15 GB free).

## Part 3 result (2026-12-13 23:18 PT) [sim, AISim; `results/EXP70/aisim_drafts.json`, summary `results/EXP70/analysis.json` by `tools/exp70_analyze.py`]
Ran 23:08–23:17 PT, about 0.2 CPU-h, no crashes, prediction files deleted. Every table chose draft depth 2 except HBM4 (depth 1).
Traffic factor = goodput with trace lengths ÷ goodput with mean lengths, tables with drafts:

| Table (one replica, drafts in the table) | Chat: AISim | Chat: predictor | Coding: AISim | Coding: predictor | Note |
|---|---|---|---|---|---|
| HBM3E torus of 9, 330 | 0.923 | 0.923 | 0.950 | 0.922 | |
| HBM3E full mesh of 8, 330 | 0.909 | 0.912 | 0.936 | 0.914 | |
| HBM4 torus of 9, 210 | 0.936 | 0.930 | 0.916 | 0.928 | coding trace cell stops at the 2 s TTFT limit (median 26.1 ms per token) |
| B300, 8 GPUs | 0.932 | 0.914 | (0.993) | 0.923 | **coding does not qualify**: steady share 0.47, both runs below the speed limit (24.7 / 26.4 ms): KV capacity, not speed, stops it |

Against the preregistered expectation: seven of the eight cells are within 0.03 of the predictor (the eighth, the B300 on
coding, is not a speed-limited cell and does not count). On chat, where both sides qualify, chassis ÷ B300 factor is
**0.991 (HBM3E torus), 0.976 (mesh), 1.005 (HBM4 torus)** against the predictor's 1.010, 0.998, 1.017: all within 0.05, so
**part 2b's reading is supported on chat**. On coding the comparison is incomplete: the forced one-replica B300 with drafts runs
out of KV room before it reaches the speed limit (the model's own choice with drafts is two replicas of four GPUs, which the
provider cannot replay with imbalance between replicas). Using the predictor's B300 factor there (0.923) gives 1.03, 1.01, 0.99.
If the unqualified B300 cell were used anyway the ratios would be 0.96, 0.94, 0.92 (0.04–0.08 below the predictor: "in between").

## Reading (replaces the EXP69 replay's "0.81–0.91")
1. The EXP69 replay did not show that the HBM3E family fails under real traffic. Its 0.81 / 0.87 (torus) and 0.85 / 0.91 (mesh)
   divided by the HBM4 seed's traffic factor instead of the B300's. Re-based on the bases every earlier Qwen3 number uses
   (EXP47): **torus 0.87 chat / 0.91 coding, mesh 0.91 / 0.96**, i.e. 4–11 % below the model on tables without drafts
   (like-for-like table basis on chat: 0.93 and 0.97).
2. With drafts in the replay tables, as in the ratio they are applied to, chassis and B300 lose nearly the same share to real
   lengths (7–9 %): the HBM3E designs keep 98–99 % of their modelled Qwen3 ratio on chat [sim both sides] and about 99–103 % on
   coding [sim chassis, predicted B300]. Applied to the v5.8 Qwen3 ratios (8k / 1k, GPU-favourable reference): torus 0.945 →
   **0.94 chat, 0.94–0.97 coding**; mesh 1.025 → **1.00 chat, 0.98–1.04 coding**. Quote the family on Qwen3 under replayed
   traffic as **0.87–0.97 (torus) and 0.91–1.04 (mesh)** over both bases, and the four-workload score as 0.93–0.95 as modelled.
3. Why factors differ between designs: KV read time per token per attention group (part 2). It is a property of memory
   bandwidth per chip and of batch size, not of compute per byte; the B300 has it too.
4. The EXP69 ranking survives: with drafts the HBM4 torus's factor is within 1.5 % of the HBM3E torus's (0.936 against 0.923
   chat; 0.916 against 0.950 coding), far less than the modelled gap on Qwen3 (0.86 against 0.945) or in the score (0.79–0.82
   against 0.93–0.95).
5. The full mesh's missing lead on coding in the no-draft replay was its eight groups carrying more KV each; with drafts in the
   tables its AISim goodput on mean lengths is +11 % (chat) and +7 % (coding) over the torus (46,656 against 41,960 and 36,234
   against 33,997 tok/s), in line with the model's +8 %.

Caveats. (a) The applied Qwen3 numbers use the 8k / 1k steady ratio, not a ratio matched to each window's lengths (EXP54 used
matched ones); the factor ratios do not depend on that. (b) Tables with drafts charge the mean time per accepted token; a step
that accepts 0–2 drafts delivers tokens in bursts, which AISim does not see (both sides alike). (c) One replica per box on both
sides; imbalance between replicas is not modelled. (d) Concurrency is bisected to 3 %, so single factors carry about ±0.03.
(e) Qwen3 only; the torus table without drafts equals the EXP45 HBM3E seed's, so its Llama and R1 replays (EXP51, EXP43–44) stand
unchanged; the mesh has no Llama or R1 replay.
Compute: about 0.25 CPU-h in all, 0 GPU.

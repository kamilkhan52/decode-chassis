# Final report review ledger

Method: vault Decisions 2026-12-12 23:58 (adapted paper-critic loop). One section per round: reviewers' recommendations,
then each finding with its tally (how many independent readers made it), triage and the action taken.

## Round 1 (2026-12-12 23:55 – 2026-12-13 00:06; draft 1 → draft 2)

Reviewer 1 (Opus 5.5): **Major revision**. Reviewer 2 (Fable 5.2): **Major revision**. Verifier (Opus 5.5, full repo): 13
problems, about 150 numbers verified; headline numbers correct.

| # | Finding | Tally | Triage | Action in draft 2 |
|---|---|---|---|---|
| 1 | GPU's 1.546× measured advantage credited to the GPU only; "best case" sentence contradicts it; R1 "refuted" is conditional | R1, R2 (both: top issue) | Apply (ruling 2026-12-05 requires both readings) | Summary table has central / matching-software columns; R1 launch-day 0.21–0.42; Section 4.1 states mechanism tests and that hardware dependence is not shown |
| 2 | "Same space" question not answered: tokens per box and per kW absent | R1 (blocker) | Apply | Summary "Same space" paragraph; Section 2.4 table (0.29–0.72 per box) |
| 3 | HBM memory bill does not reconcile with price sensitivities | R1, R2 | Refuted as an error (evaluator: memory × 2 margin ÷ assembly yield 0.83–0.85, × 1.13 integrator markup), applied as disclosure | Section 2.3 bill of materials table and margin definition |
| 4 | α 0.6 below public figures; conclusion "lower acceptance" wrong; ranges carry one uncertainty only | R1, R2, verifier (α conclusion) | Partly refuted (higher α helps the chassis at the Qwen end, E57 co-moved), applied | Section 4.2 table α 0.5/0.6/0.7; Section 5.2 combined band 0.7–1.4; conclusion rewritten |
| 5 | Llama 0.55 mixes 35 and 50 tok/s; "best chassis" column spans designs; "open" vs central 1.65 | R1, R2, verifier | Apply | Bound 0.60–1.01 at 35; Section 5.3 table; reasons it stays open stated |
| 6 | Rack density 0.35× stale (no drafts) | R1, R2, verifier | Apply | 0.21–0.27× by cost arithmetic |
| 7 | Speed, prefill, Rubin sensitivities on superseded no-draft basis | R1, R2 | Apply (label; not recomputed this session) | Each Section 8 item states its basis; Rubin "would likely fall"; listed in Section 12 |
| 8 | Margin thresholds inconsistent; GPU-favourable-end rule (Decisions 03:13) | R1, R2, verifier | Apply | 0.27–0.42 at GPU-favourable end in summary; Section 8 |
| 9 | Recommendation split HBM4 chat / HBM3E coding contradicts ruling 23:40 | verifier | Apply | Section 11: neither preferred |
| 10 | 9 × 6 vs 6 × 6 confusion; 1.08 belongs to 6 × 6 | R1, R2, verifier | Apply | 9 × 6 1.02–1.07 |
| 11 | Design (NRE) cost, supply, time to market missing | R1, R2 | Apply | Section 9; HBM4 vs Rubin timing in Section 8 |
| 12 | Readability: experiment codes, paths, undefined terms | R1, R2 | Apply | Codes to [E nn] tags + Appendix B; glossary Appendix A; paths mostly in Appendix C |
| 13 | FP4 vs FP8 basis unclear | R1, R2 | Apply | Section 2.1 precision bullet |
| 14 | B300 frontier aggregated or decode-only? | R1 | Refuted from source (EXP03: disaggregated runs) | Stated in Sections 1 and 2.1 |
| 15 | B300 price band missing at server level (×0.95–1.15) | R1, R2 | Apply | Section 2.1; Section 5.2 band |
| 16 | GDDR7 chiplet row is the seed, ratios are the 280 FLOP/byte variant | verifier | Apply | Row now 280 FLOP/byte, $157k, 13.1 kW, $239k |
| 17 | Method claim errors: Qwen3.5 10–22 % held out; "both 27–30 % slow"; launch-day label; COM 0.3 dB; 22 reviews; exploratory list; V3.2 in search set | verifier | Apply | All corrected in Sections 2–3 |
| 18 | Kimi K2 "loses like R1" wrong (HBM4 1.04 steady); Qwen3.5 HBM3E 0.90 | verifier | Apply | Section 5.5 table |
| 19 | "5.3× fewer tokens" includes software term (hardware ~3.4×) | R1 | Apply | Section 5.1 |
| 20 | 1.55 / 1.546 / 1.65 / 27–30 % for "the same quantity"; ×1.166 vs 1.162 | R1, R2 | Apply (explained: 1.65 before E06 correction; 1.546 ÷ 1.326 = 1.166) | Sections 3.4, 4.1 |
| 21 | HBM cheaper per GB/s than GDDR7 at contract price | R2 | Apply | Section 6 item 1 |
| 22 | Hyperscaler shapes untagged; Trainium2 has fewer stacks | R1, R2 | Apply | Section 7 with per-chip figures, "pattern" not "same shape" |
| 23 | "No memory price reaches 1.0" vs 7 % | R2, verifier | Apply | Section 5.1 wording |
| 24 | CXL coverage thin for a CXL reader | R1 | Apply (describe what E23 tested; KV-tier CXL not tested) | Section 6 item 3 |
| 25 | Steps vs tokens (35 steps/s), 9 ms vs "dominates" | R1, R2 | Apply | Sections 3.1, 6, 10 |
| 26 | Same-model-family reviewers | R2 | Apply (disclosed) | Section 3.4 |
| 27 | H200 ratio requested | R1, R2 | Decided: not computed (B300 dominates per token; H200 could only flatter chassis); reason stated | Section 2.1 |
| 28 | Re-score at public α / speed / Rubin with drafts | R1, R2 | New work | Section 12; Status RESUME |
| 29 | "January 2026 builds" not the strongest | R1 | Apply (disclosed; newer software would raise the B300) | Section 2.1 |
| 30 | First-token rule relaxed on the trace where chassis does best | R1, R2 | Refuted (never binds; equals no TTFT limit for both machines, E66 review) and disclosed | Section 3.1 |


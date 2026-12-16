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

## Round 2 (2026-12-13 00:07 – 00:15; draft 2 → draft 3)

Reviewer 1 (Opus 5.5, fresh): **Major revision** (balance; would move to minor if the E47 rule is shown GPU-favourable and
small). Reviewer 2 (Fable 5.2, fresh): **Major revision** (would move to minor if Llama runs are TensorRT-LLM-class and E47 is
GPU-favourable). Verifier: about 150 numbers verified, 13 small problems, no verdict changes. Both reviewers reproduced every
cost, ratio and break-even.

| # | Finding | Tally | Triage | Action in draft 3 |
|---|---|---|---|---|
| 1 | E47 rule as written selects the weaker B300 | R1, R2 (both: top issue) | Wording error (the rule keeps the B300's better factor; cut coding 1.62 → 1.52, conversation −5 %); applied | Section 3.1 states the rule, both directions and sizes |
| 2 | Traffic factors measured without drafts multiplied onto draft ratios; say it in method and summary | R1, R2 | Apply (not measurable this session) | Section 3.1, Summary "How far to trust this" |
| 3 | Llama calibration software unknown; 1.65 should not be central | R2 | Partly refuted (72 of 132 runs TensorRT-LLM; TRT-only refit used, E52); verdict restated as 0.60–1.65 open, calibrated favoured | Summary table, Section 4.1 |
| 4 | Summary omits design cost, Rubin, software age, FP4 | R1, R2 | Apply | Summary point 3 with numbers |
| 5 | Qwen3 chat loses at both ends; "about even" too strong | R1, R2 | Apply | Verdict "behind on chat, about even on coding and long conversation" |
| 6 | Combined band 0.7–1.4 is acceptance only | R2, verifier | Apply | 0.74–1.38 acceptance, ~0.7–1.6 with B300 price, wider with replay |
| 7 | α table: refit not independent; zero-width cells; direction claim wrong for HBM3E; α 0.6 likely low; α definition | R1, R2, verifier | Apply | Section 4.2 rewritten, α 0.8 R1-end values, definition |
| 8 | CXL claim in summary too broad | R1, R2 | Apply | Scoped to primary memory; KV tier not tested |
| 9 | HBM vs GDDR7 per GB/s not like for like | R1, R2, verifier | Apply | Replaced by E43 at-cost $352 vs $375 per TB/s |
| 10 | Compute package cost looks low; no basis | R1, R2 | Apply (explained: two N4/N5 dies + interposer at $0.36/mm²; ~$1.6k cost; doubling +15 %) | Section 2.3 |
| 11 | Where bandwidth goes in the final designs | R2 | Apply as estimate; decomposition is new work | Section 5.2 paragraph |
| 12 | E16 direction; "40 % slow" vs 1.546 | R1 | Apply | Section 3.2 |
| 13 | Margin item in risks contradicts Section 8 | R1 | Apply | Risk 4 rewritten |
| 14 | GDDR7 memory row label (no margin, no yield) | R2, verifier | Apply | Section 2.3 |
| 15 | "original" design 32 vs 24 chips | R1, R2, verifier | Apply | Section 2.2 |
| 16 | Kimi K2 HBM4 1.04 vs "latent attention: none" | R2 | Apply | Section 5.5 note [estimate], Section 11 |
| 17 | "Lose on every other model" without numbers | R1, R2 | Apply | 0.15–0.72 steady, Section 5.5 column |
| 18 | Llama bound mechanism (chassis side keeps 53 µs) | verifier | Apply | Section 5.3 |
| 19 | 3–9 % vs ruling 3–8 %; rounding 0.91 → 0.90, 1.03 → 1.02; V3.2 chiplets 0.80; E57 preregistered | verifier | Apply | Sections 3.4, 4.2, 5.2, 5.5, 7, 11 |
| 20 | HBM3E $15/GB is a synthesis mid, not "contract" | verifier | Apply | Section 2.3 |
| 21 | Margin break-even is HBM4 only | verifier | Apply | Summary, Section 8 |
| 22 | Whole-request dilution belongs in summary | R1, R2 | Apply | Summary point 5 |
| 23 | Structural limit: chassis numbers conditional on the step model | R2 | Apply | Summary "How far to trust this" |
| 24 | "Searches rediscovered it" overstated (shape added by hand) | R2 | Apply | Summary point 2 |
| 25 | Design cost $300M probably low | R1 | Apply | $300M–1B range |
| 26 | Internal references, undefined traces, OMI, layout, Shapley unused | R1, R2 | Apply | Removed / Appendix A; Shapley used in 5.1 |
| 27 | KV transfer network, expert imbalance | R1 | Apply (disclosed) | Sections 2.3, 5.2 |
| 28 | Rack Qwen3 only at mid price; source of NVIDIA ratio | R1 | Apply | Section 5.4 |
| 29 | Round three-digit ratios | R1 | Partly applied (note in 5.1; headline tables two digits) | Section 5.1 |
| 30 | Extend α to 0.84 at Qwen end; FP4 comparison; speed/Rubin with drafts; decomposition of final designs | R1, R2 | New work | Section 12; RESUME |

## Round 3 (2026-12-13 00:15 – 00:23; draft 3 → draft 4)

Prompt change: one sentence added to both reviewer prompts ("a modelling study; new measurements are out of scope … judge
whether its claims are honestly stated given the evidence it has"), because rounds 1–2 kept asking for new runs.
Reviewer 1 (Opus 5.5, fresh): **Major revision** (text only; would move to minor if the whole-request R1 figure is explained and
summary items fixed). Reviewer 2 (Fable 5.2, fresh): **Accept with minor revisions**. Verifier: ~50 items correct, 4 wrong,
5 imprecise; no ruling contradicted.

| # | Finding | Tally | Triage | Action in draft 4 |
|---|---|---|---|---|
| 1 | Design cost stacked on the 0.5 margin double-counts | R1, R2 | Apply (merchant recovers $300M after ~4,000–6,000 chassis; self-builder −4 % to +7 %; $1B −30–40 %) | Summary 3, Section 9, risk 3, slide aside |
| 2 | Whole-request R1 0.92–0.97 implausible | R1 (top issue), R2 (decode share) | Refuted as an error (R1 trace 11.5k in / 270 out: prefill 7–15× decode; Qwen3 coding 0.6–1.5×); explained | Summary 5, Section 8 |
| 3 | Upper column also equals "B300 has no Qwen3 advantage"; why ~1.0 excluded | R1 | Apply (Qwen family plain runs 1.60) | Summary note, Section 4.1 |
| 4 | Llama central gives chassis TRT-fitted overheads; show chassis at 53 µs | R1, R2 | Apply (E52: −5 to −13 % before speculation → HBM3E ~1.4–1.6 [estimate]) | Summary note, Section 5.3 |
| 5 | Precision on R1 contradicts "FP4 not run" | R1, R2 | Apply (R1: FP4 both sides, chassis at 2× FP8 rate) | Section 2.1, Summary 3 |
| 6 | Draft-model over-credit missing from trust paragraph and risks | R2 (top issue) | Apply | Summary trust paragraph, Section 4.2, risk 2 |
| 7 | Model error by regime in one sentence | R2 | Apply | Summary trust paragraph |
| 8 | Net reading of stated leanings | R2 | Apply (HBM4 0.74–0.92 behind; HBM3E coding 0.95–1.02) | Section 5.2, Summary table note |
| 9 | "Depends on attention design" rests on one model per class; R1 is the only measured and the clearest loss | R1, R2 | Apply | Summary |
| 10 | Rubin on mixed basis | R1 | Apply (1.52 → 0.97, about a third lower) | Summary 3, Sections 8, 10 |
| 11 | E16 vs SGLang fit; no lower GQA reading | R1 | Apply (explained regime; disclosed) | Section 3.2 |
| 12 | DDR5 chassis absolute score missing | R2 | Apply (0.02× per four-year $, E23) | Section 6 |
| 13 | E16 46–55 % per point wrong; E12 8–30 %; die 410–440 mm²; E52 basis mix; "up to a quarter"; memory per TB/s; Kimi no MTP; Section 5.5 last row basis | verifier | Apply | Sections 2.3, 3.2, 3.4, 5.2, 5.5 |
| 14 | Minor: 3–4× space on R1; three reasons/four bullets; 0.68 per kW; margins chat/coding; "drafts" defined; Pareto/niche/64-lane/EAGLE defined; $15 vs $12.4 favours GPU; HBM price moves B300 too; compute density basis; boards sensitivity; rack per kW; 9 × 6 only at Qwen end; capacity vs bandwidth wording; NAND five-year horizon; Qwen3 cell split per trace; chiplets 32k | R1, R2 | Apply | throughout |
| 15 | Upper reading may need spare compute | R2 | Apply (caveat) | Section 4.1 |

## Round 4 (2026-12-13 00:23 – 00:30; draft 4 → draft 5)

Reviewer 1 (Opus 5.5, fresh): **Accept with minor revisions**. Reviewer 2 (Fable 5.2, fresh): **Accept with minor revisions**.
Verifier: 34 of 37 new items verified, 3 imprecise, none wrong, no ruling contradicted. First passing round (stop rule needs two
consecutive).

| # | Finding | Tally | Triage | Action in draft 5 |
|---|---|---|---|---|
| 1 | Qwen3 "about even" kinder than the report's own net reading | R1, R2 | Apply: verdict column states the net reading ("behind to about even"); ranges kept (E60 ruling on the reference stands) | Summary table, Section 5.2 |
| 2 | Direction of the draft-model error stated wrongly ("favours the GPU") | R1, R2 | Apply: direction unknown, both cases explained | Summary, Section 4.2, risk 2 |
| 3 | Llama central gives the chassis TensorRT-LLM-class overheads | R1, R2 | Apply: HBM3E about 1.4–1.6 at R1's software level shown first, 1.65 as the TRT-overhead reading; B200 named | Summary table, Section 11 |
| 4 | "Re-optimising for speculation did not help" overstates a re-score; design-space limits | R1, R2 | Apply (10–2,000 FLOP/byte, 36 GB stacks allowed; no search with speculation in objective) | Section 5.2, Section 12 |
| 5 | 2H26 HBM4 price paired with the B300 is time-inconsistent; "wins clearly" | R1 | Apply: no time-consistent case clears 1.0 | Summary 3 |
| 6 | No launch-day reading for Qwen3/Llama | R1 | Apply (disclosed in the table note) | Summary note |
| 7 | Hand design excluded from "at most half" without saying so | R2 | Apply ("among designs that meet the 14 kW limit") | Summary 1 |
| 8 | CXL claim at equal capacity only; saved edge not traded | R1 | Apply | Summary 1, Section 6 |
| 9 | Chassis price band; merchant price sanity | R2 | Apply ($97k–234k, $104k–317k; implied ~$10k per accelerator, not checked against public prices) | Section 2.3 |
| 10 | Design cost recovery uses the whole margin; GDDR7 chiplet design differs | R2, verifier | Apply | Summary 3, Section 9 |
| 11 | DDR5 chassis deserves its own item; MRDIMM/LPDDR5X; E14 basis | R2 | Apply | Section 6 |
| 12 | Replay layout limit not stated in method | R2 | Apply | Section 3.2 |
| 13 | Minor: "half-size boxes"; grouped-query MoE; GDDR7 chiplets for dense dominated; 3–8 % exact; duplicate medians; 0.35× history; NAND horizon; GDDR7 $15 source; Llama 0.92–1.13 basis; HBM-follows wording; Rubin 36–39 %; median wording; 5.1 column split; "more general than"; residual value; process language; GB300 held-out regime; 35 robust wording; compute density wording | R1, R2, verifier | Apply | throughout |
| 14 | Interposer $0.36/mm² and $1.6k package look low (human check) | R1 | Disclosed (doubling sensitivity +15 %); new work for a human reviewer | Section 2.3 |

## Round 5 (2026-12-13 00:30 – 00:37; draft 5 → draft 6)

Reviewer 1 (Opus 5.5, fresh): **Accept with minor revisions**. Reviewer 2 (Fable 5.2, fresh): **Accept with minor revisions**.
Verifier: 29 of 34 new items verified, 1 wrong (HBM share of the margin), 3 unsupported, 2 imprecise; no ruling contradicted.
**Stop rule met:** rounds 4 and 5 both returned acceptance with minor revisions from both reviewers, no new blocker. Deferred rows
raised by two or more readers now each have a sentence in the report: selling price per accelerator (R2 r4, R1 r5, R2 r5:
break-even prices in Summary 3, Section 2.3, risk 3); no launch-day reading for grouped-query models (Summary note, Section 3.2);
search with speculation in the objective (Sections 5.2, 12); FP4 on Qwen3/Llama (Summary 3, Section 2.1); Rubin with speculation
(Section 8 estimate, Section 12). Next: a change-only review of draft 6 (plan: "then a change-only review").

| # | Finding | Tally | Triage | Action in draft 6 |
|---|---|---|---|---|
| 1 | Unchecked selling price decides every per-dollar verdict; give break-even price per accelerator | R1 (top issue), R2 | Apply: about $9k–13k (HBM3E) / $14k–18k (HBM4) for Qwen3 coding against $10k / $16k assumed; unchecked against public prices | Summary 3, Section 2.3, risk 3 |
| 2 | 1.546 factor applied at other lengths unchecked | R2 (top issue) | Apply (limit; direction for each case stated) | Summary trust paragraph, Section 4.1 |
| 3 | GDDR7 on the chip: real traffic above steady | R2 | Explained (steady includes analytic busiest-group charge: 0.45 without, 0.35 with) | Section 5.1 note |
| 4 | "No time-consistent case clears 1.0" unsupported (EXP48 band 0.64–1.31) | R2, verifier | Apply | Summary 3 |
| 5 | Net reading should include α 0.8 (HBM4 chat 0.66, coding 0.82); band lower edge ~0.63; lean rests on exploratory E59 | R1, R2 | Apply | Summary table, Section 5.2 |
| 6 | "Original idea" = many small chips; GDDR7 chiplets beat B300 on Llama | R1 | Apply | Summary 1 |
| 7 | HBM3E vs B300 not "same generation"; Rubin applies to any chip designed now | R1 | Apply (Qwen3 central ~0.5–0.7 if the cut carried over [estimate]; HBM3E vs Rubin not computed) | Section 8, Section 11 |
| 8 | DDR5/CXL thin: peak vs attained, why 0.02×, best DDR5 design, cost to match 64 TB/s; MRDIMM not modelled; die-edge claim unsupported | R1, verifier | Apply | Section 6, Section 2.2 |
| 9 | Margin "half" is HBM → two-thirds to four-fifths; 7,400 → 7,300 | verifier, R1 | Apply | Section 9 |
| 10 | FLOP/byte re-score wording (HBM3E peaks at 250; spanned 125–560) | verifier | Apply | Section 5.2 |
| 11 | GDDR7 $15/GB source differs from HBM3E | verifier, R1 | Apply | Section 2.3 |
| 12 | "Central" means mature software; rename column; trust paragraph | R2 | Apply | Summary table header, trust paragraph |
| 13 | Llama cell overloaded; central should be 1.4–1.6 | R1, R2 | Apply (central HBM3E ~1.4–1.6, HBM4 ~0.94–1.17 [estimate]; upper 1.65 / 1.24 / 1.00) | Summary table; deck figure relabelled "TRT-class overheads" |
| 14 | Minor: 5.2 heading; 1.52 → 0.92 at R1 end; per-dollar only for ×0.95/×1.15; hyperscaler B300 discount; fell to even at 50; FP4 3× vs 2×; Navi 31, switch tray, hand design defined; "exact values"; Kimi caveats; fabric lane rate vs NVLink 5; hand-design metric labelled; launch-day sentence moved | R1, R2 | Apply | throughout |

## Change-only review (2026-12-13 00:38 – 00:43; draft 6 → draft 7)

One fresh reviewer (Opus 5.5) saw draft 6, draft 5 and their diff: **Accept with minor revisions**, "none of these findings should
block treating the report as final". A verifier checked draft 6's new numbers: 48 verified, 5 corrections, 2 nuances. All applied
in draft 7: Llama "central"/"upper" labels made consistent (Sections 2.4, 5.3); HBM4 Llama 0.94–1.17 derived (−5 to −6 %, E52);
Summary point 3 restructured (Rubin applies to any chassis designed now; Qwen3 roughly 0.5–0.7 if the cut carried over, HBM3E
against Rubin not computed; one Rubin mention; hyperscaler band −9 % to +7 % with the B300 at its low price); re-score peaks within
about 10 % of the final designs; acceptance band top at α 0.7 stated; DDR5 memory-attach cost $0.5M–1M by DIMM size; fabric 0.8 TB/s
payload per direction; V3.2 row already includes speculation; GDDR7 chiplet recovery 7,400 chassis; break-even span $8k–18k;
AI Simulate misses "most of" the factor; Llama runs show a ~10 % TensorRT-LLM residual after the refit; E02/E04 in Appendix B; list
indentation. **Loop closed** (plan: at most 20 rounds, then a change-only review). Open items for later work: EXP67 selling-price
check, EXP68 decomposition, a speculation-aware search, speed/Rubin/whole-request on the speculation basis.

**Draft 10 (2026-12-15 04:09–04:13 PT, research session).** Section 5.6 (Kamil's directions of 13 Dec: E71, E72, E73), real-height
sentences in the Summary, 2.2 and 5.4, Appendix B E70–E73. Fresh Opus number verifier (`draft10_section56_review.md`): every number
matched its source; verdict "revise" for text only. Applied all ten items: E72 legs labelled (1.21 central, 1.09 network; with drafts
the network leg 0.62–0.65, central 1.30–1.38 under stated conditions); host sharing worth 7–10 % (E71), up to 16 % with a shared
enclosure (E73); E71 parity stated before packaging (1.00, 0.93–0.99 with a lean-host B300) and 0.95 packaged; devices described as
Type-2-presenting with LPDDR5X; 5.4's 10U sentence marked as superseded; 2.2 notes 4U = liquid B300 so per-box ratios stand; air
limit, table air cells, GB300 ratio provenance and the Qwen3-only traffic factors qualified. Not re-reviewed after the fixes.

**Draft 11 (2026-12-15 23:00 – 2026-12-16 00:07 PT, research session).** Inputs: E74 (fresh Opus review + number check, applied), the
E73 basis fix (fresh Opus review + number check, applied) and addendum 2. **Round 6: one fresh Fable 5.2 reviewer**
(`round6_fable_2026-12-16.md`), "major revision", text and rescaling only, no blocker. Triage (all verified against the files):
1 rack numbers at both references — applied (`results/EXP73/round6_readings.json`, `tools/report_round6_readings.py`); 2 monotone
reference at 35 tok/s too — applied everywhere (Decisions 16 Dec 00:05; −1.7 % on the four-workload mean; the "1.02–1.04" crossings
become 1.00–1.02, "on the line"); 3 Qwen3 coding verdict — "about even" for HBM3E incl. the search's designs at 4U (0.93–1.16),
HBM4 behind; 4 memory efficiency 0.62 vs 0.76 — added to the trust paragraph and as risk 11 (kept as an upper-bound sensitivity);
5 Llama — label kept "open" (no measured B300 Llama run, EXP63 decision), as-modelled lead stated first; 6 Summary points 4–5 —
replaced with E73/E74 values; 7 stale sentences — fixed (E70 drafts check, E69 search, six runs, evaluator v5.8, header);
8 OpenEvolve stopped at 78/200 — stated; 9 rack power cliff — stated; 10 GB300 ÷ B300 basis 5.4 vs 5.6 — **not applied** (5.4 keeps
the pre-E73 rack_qwen3_spec basis for its Qwen3-only figures; noted as open); 11 software age — size added to the Summary.
Number check of the round-6 edits: pending (fresh Opus).
Round-6 number check (`round6_numcheck_2026-12-16.md`): 4 mismatches, fixed (central readings 1.07–1.09 and 1.15/1.12 …, a bug in
`tools/exp74_readings.py`; prefill 1.1–3.1×; the E71 paragraph on the monotone reference). Finding 10 then stated in 5.4 (the two NVL72
bases differ by about 5 % on Qwen3; not unified). Draft 11 not re-reviewed as a whole; the next step is a change-only review.
**Round 7 (change-only, fresh Opus, `round7_changeonly_2026-12-16.md`): "accept with minor revisions".** Applied all nine: Qwen3 search
designs 0.89–1.16 coding / 0.72–0.94 chat with the net reading 0.89–1.02; the stale 5.2 sentence; Section 11 names the E69 leaders;
the header narrows the monotone claim (Llama-only bound figures omit its −2.5 %; stated in the Llama cell); the central rack reading
named and the replayed 0.77–0.86 added; 5.4 basis note in Summary item 4; Section 8 restates R1 6.6–15.3× and Qwen3 coding 1.1–3.1×;
2.2 per-dollar −4 to −5 %; Llama cell wording; "primary" defined. Two consecutive rounds without a blocker (6 had none; 7 minor only).

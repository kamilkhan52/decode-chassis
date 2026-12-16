accept with minor revisions

Round 7, change-only (ff2d6f4a..8d575e30), fresh Opus 5.5, 2026-12-16. Round-6 findings 1, 2, 4, 6, 8, 9, 11 applied correctly; the ledger's reasons on 5 (Llama stays open) and 10 (not unified, now stated) are sound; 3 and 7 are partly unapplied (items 2, 7). The monotone rule is sound (a B300 serving faster users serves slower ones) but not applied everywhere the header says (item 3).

**Spot-checks (all match):** 5.6 torus/mesh 0.835/0.847, central 0.974/0.988 (`EXP73/round6_readings.json`); Section 8 mesh at 35 tok/s 0.932 monotone, 1.087 central (`EXP74/readings.json`); Qwen3 coding primary 1.093/1.059, prefill ÷ decode 1.15–3.09, R1 0.935/0.968 (`EXP74/whole_request.json`).

## Findings

1. **Moderate (overclaim at the headline cell).** Summary line 53: "the search's HBM3E designs (E69/E70, 4U liquid packaging included) 0.93–1.16". The low end uses only the drafts-in-tables replay, whose B300 coding factor is predicted because the simulated cell is "unqualified" (Section 3.1; EXP70 review table 3). Section 7's 0.94–1.08 (GPU-favourable, both bases) is about 0.89–1.03 packaged. Change: "0.89–1.16 (0.93 with drafts in the replay tables, where the B300's coding factor is predicted)". Chat (line 52) likewise: 0.72–0.94. "About even" still fits 5.2's definition; add the HBM3E net reading to the cell, as HBM4 and long conversation have: "(net reading 0.89–1.02)".

2. **Minor (claimed fixed, still stale).** Section 5.2, line 541: "No search was run with speculation in its objective." Change: "E69 later ran one (Section 7)". Section 11, item 1 (line 915) still recommends the v5.7 HBM3E design (300 FLOP/byte) and the HBM4 design as "neither is preferred". That contradicts Section 7 ("speculation moves the lead … to HBM3E") and the Summary table. Change: add a sub-bullet naming the E69 leaders (8 × 8 full mesh or 9-chip torus, 330 FLOP/byte).

3. **Minor (monotone rule incomplete; header overclaims).** Header line 11 says "every GPU-favourable B300 reference is now the monotone envelope". The Llama bound numbers are still at the 35 tok/s reference, but the Llama reference at 50 tok/s is 2.6 % higher (57,019 → 58,507 tok/s, `round6_readings.json`). Affected: Summary Llama cell, 5.3 bound column, 11.2, line 377, Section 8's Llama bound (0.98–1.00, 0.86–0.93). Change: scale them by 0.975 (HBM3E about 0.91–0.98, HBM4 about 0.58–0.73), or narrow the header to "four-workload and rack numbers" and say that the Llama bound omits a −2.5 % correction. Qwen3 and R1 are unaffected (multiplier 1.0).

4. **Moderate (underlabelled reference).** Summary line 39 ("0.37–0.46× at the central ones") and item 4 ("0.97–0.99× at the central ones, before replay"). Values correct, but "central" already names the table's chassis-software column, and on Qwen3 ×1.33 is the end the net reading leans away from (5.2). Change: "0.97–0.99× if the B300's Qwen3 advantage is the Qwen family's ×1.33 and its Llama reference is calibrated on Llama (on Qwen3 the net reading leans to the first figure)", and add the replayed value "0.77–0.86 with E70's Qwen3 traffic factors". Section 5.6 line 688 "at central inputs" → "at mid inputs, GPU-favourable reference".

5. **Minor (two rack bases in one bullet).** Summary item 4: "Qwen3 HBM4 0.86–1.12" uses the 5.4 basis (B300 ÷ NVL72 1.039). The E73 figures beside it use 0.986. Add "(about 5 % lower on E73's basis, Section 5.4)".

6. **Minor (Summary cites what Section 8 no longer states).** Summary item 5: "7–15× … from 0.65 to 0.93–0.97" and "1.1–3.1×". Section 8 no longer states these. Change: in Section 8's first bullet, add "R1: prefill 6.6–15.3× the decode machine, HBM3E 0.65 → 0.93–0.97; Qwen3 coding 1.1–1.3 at 3.0 PFLOP/s".

7. **Minor (round-6 finding 3, part unapplied).** Section 2.2, line 177: "per-box ratios are unchanged". Add "per-dollar ratios fall 4–5 % (Section 5.6)". In the Summary table sources, add "only the search-design entries include packaging".

8. **Minor (Llama wording).** Summary line 55. Change "the B300 calibrated on public Llama runs" to "on 132 public B200 Llama runs". Drop "the deck's 0.55–1.01 also covers 50 tok/s" (a deck reference inside a verdict cell). Change "HBM4 0.60–1.24" to "HBM4 0.60–0.75 at the bound, about 0.94–1.17 central".

9. **Minor (terminology).** Section 8, lines 838, 841, 853: "primary reading / primary reference" is a third name for the Qwen-family reference. Define it once or use the name Section 7 uses.

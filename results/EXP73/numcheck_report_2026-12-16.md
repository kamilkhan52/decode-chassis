3 mismatches

Number check of `docs/final_report.md` for the EXP73 basis fix (V3.2 at 128k without the busiest-group serving term). Fresh checker, 2026-12-16; read-only apart from this file. Every passage edited tonight (diff 1da622aa..HEAD) matches its source. The three items below are in sentences next to those edits that were not updated.

## Mismatches and stale passages

1. **Section 5.6, paragraph after the E73 table: "wiring 2–4 boxes into one 18–36-chip torus loses 8–13 %".** This sentence was not edited tonight. The new `stage2_groups.json` (designs → hbm3e_torus9_330, vs_single_box) gives 0.9236 / 0.8657 / 0.9253 for N = 2 / 3 / 4, which is a loss of 7.6 / 13.4 / 7.5 %. Before the fix it was 8.1–13.4 %.
   Replace with: "loses 7–13 % per four-year dollar".

2. **Same paragraph: "with one host and enclosure for four full-mesh trays the rack reaches 0.95–0.99× the NVL72".** That range covers groups of 2, 3 and 4 trays (designs_one_host → hbm3e_mesh8_330 → nvl72_per_rack_usd_gm: 0.9477 / 0.9787 / 0.9940). Four trays alone give 0.99. The EXP73 note's item 5 uses the same wording.
   Replace with: "with one host and enclosure shared by two to four full-mesh trays the rack reaches 0.95–0.99× the NVL72 per four-year dollar (0.99 at four)".

3. **Line 631 (E71 paragraph), stale: "with E73's packaging, four trays sharing one host reach 0.95."** This sentence was not edited tonight. On the new basis, four torus trays sharing one host give 0.98× the B300 (designs_one_host torus N=4, per_four_year_usd_gm 0.983; full mesh 1.099). Before the fix this was 0.94. The route this sentence describes (a real PCIe root plus ¼ of a front-end server) is now measured by Addendum 2 (`frontend_route.json`): at 4U liquid it is 0.951 for the torus and 0.971 for the full mesh, and 0.88–1.00 after the traffic factors. Addendum 2 concludes that the route does not hold up as "about parity", and the report does not yet say this.
   Replace with: "with E73's 4U liquid packaging the same route gives 0.95 (torus) and 0.97 (full mesh) per four-year dollar, and 0.88–1.00 after E70's replayed Qwen3 traffic factors, so it does not survive packaging and replay as "about parity" (E73 addendum 2; not reviewed)."

No superseded value is quoted as current anywhere in the report. The strings 0.28–0.37, 0.29–0.37, 0.71–0.75, 0.82× and 1.05× no longer appear. The caption's "0.82 / 0.73 / 0.54 / 0.68 / 0.29" is correctly labelled as the first run and matches the pre-fix `stage2_nvl72.json` (0.8213 / 0.7328 / 0.5352 / 0.6758 / 0.2924).

## What was checked

| Report figure | Source value | OK |
|---|---|---|
| Summary: 0.32–0.39× B300 rack | stage1 liquid\|mid per_rack_gm, four non-CXL designs: 0.3227–0.3875 | yes |
| Summary: 0.33–0.40× NVL72 rack | stage2 mid per_rack_gm 0.3314–0.3981 | yes |
| Summary: 1.25–1.4 kW packages | pkg_w 1250–1375 | yes |
| 5.4: nine 4U boxes, 0.39× tokens, 0.85× per $ | torus mid: 9 boxes, 0.3876, 0.8498 | yes |
| Table heights 4U; air 9–11U; CXL 8U (14U air) | 4.0; 10.25/9.25/11.25/11.25; 8.0 (14.0) | yes |
| Packaging factor 0.95/0.95/0.96/0.95/0.96 | 0.9517/0.9466/0.9588/0.9537/0.9566 | yes |
| Per B300 rack 0.38/0.39/0.38/0.32/0.11 | 0.3774/0.3875/0.3791/0.3227/0.1065 | yes |
| Per NVL72 rack 0.39/0.40/0.39/0.33/0.11 | 0.3876/0.3981/0.3894/0.3314/0.1094 | yes |
| Per four-year $ vs NVL72 0.85/0.86/0.73/0.70/0.44 | 0.8498/0.8620/0.7308/0.6993/0.4405 | yes |
| 450k tok/s per NVL72 rack; Llama floor 1.00 | 449,572; floor 1.0 (raw 0.91) | yes |
| −4 to −5 % mid, −12 to −16 % unfavourable | 1−factor: 4.1–5.3 %; 11.6–15.9 % | yes |
| 1.08–1.10 stacked corner | gpu_unfavourable 1.082 / 1.102 | yes |
| 1.02–1.04 central packaging or high price only | 1.0275/1.0423; 1.0198/1.0344 | yes |
| 0.99–1.01 chassis-only excess | review_basisfix: 0.986–1.006 | yes |
| Torus 0.79–0.88 with E70 traffic factors | torus_traffic_reading mid 0.786–0.875 | yes |
| Torus groups lose 8–13 % | 7.5–13.4 % | **no (1)** |
| Shared host, four mesh trays 0.95–0.99× | N=2–4: 0.948–0.994; N=4 0.994 | **wording (2)** |
| Reading: about 16 % with four trays in one enclosure | mesh one-host N=4 vs_single_box 1.159 | yes |
| Reading: about 0.4× a rack's tokens | 0.38–0.40 | yes |
| Line 631: four trays one host 0.95 | groups 0.98 (torus); Addendum 2 0.951/0.971, 0.88–1.00 after traffic | **stale (3)** |
| Section 7: packaging loses a further 4–5 % | 4.8 % / 5.3 % (factors unchanged by the fix) | yes |

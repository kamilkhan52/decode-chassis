4 mismatches

Draft 11 (534d2bbe..8d691829 plus working-tree timestamps), 2026-12-16, Opus 5.5. Monotone factor on a four-workload mean: 0.9827.

## Mismatches

1. **Section 7, line 780, central reading of the search leaders.** "1.06–1.08" comes from `EXP74/readings.json` u35|central|monotone,
   which also lowers Llama by the GPU-favourable envelope (×0.975). Under the central reading Llama's reference is C_trt, which is highest at
   35 tok/s, so the envelope moves only V3.2 (the rule in `round6_readings.json`, used by the rack table). Recomputed from stage1 ×
   central_monotone multipliers: torus 1.066, mesh 1.087. Replace with **"1.07–1.09 with the Llama reference also at its own calibration"**.
   Line 784's ×1.115 becomes ×1.12 on this base. Decisions 16 Dec 00:05 also quotes 1.06–1.08.
2. **Section 8, line 815 (unchanged line, same cause):** the central reading at 35 tok/s, "1.08 / 1.06" → **"1.09 / 1.07"**.
3. **Summary item 5, line 108.** Qwen3 coding prefill ÷ decode (`EXP74/whole_request.json`) is x = 1.149–3.093 over both readings and
   both efficiencies (1.34–3.09 at the GPU-favourable reading only). "1.2–3.1×" fits neither range. Replace with **"1.1–3.1×"**.
4. **Section 5.6, lines 643–645 (unchanged; contradicts "every GPU-favourable number on the monotone envelope").** The front-end route
   figures are on the stored reference (`frontend_route.json`: 1.003, 0.951 / 0.971, traffic 0.879–1.000). × 0.9827 gives:
   "(0.99 with a real PCIe root; 0.91–0.97 if the B300 is also bought with a lean host; not replayed); with E73's 4U liquid packaging the
   same route gives **0.93 (torus) and 0.95 (full mesh)** per four-year dollar, and **0.86–0.98** after E70's replayed Qwen3 traffic factors".
   The lean-host range is scaled, not recomputed.

Not counted: line 774's HBM4 "0.82 with" is on the search's own rule (0.80 monotone); fine if labelled.

## Table

| Where | Report | Source value | OK |
|---|---|---|---|
| Summary: rack ÷ ten B300 / ÷ NVL72, GPU-favourable | 0.32–0.38 / 0.33–0.39 | 0.317–0.381 / 0.326–0.391 | yes |
| Summary: central, both racks | 0.37–0.46 | 0.370–0.456 | yes |
| Summary item 4: NVL72 tokens, per $, central | 0.38–0.39, 0.84–0.85, 0.97–0.99 | 0.381/0.391, 0.835/0.847, 0.974/0.988 | yes |
| Summary table: search HBM3E chat at 4U | 0.77–0.94 | 0.774–0.944 (applied_drafts × 0.9517/0.9466 × 1.1661) | yes |
| Summary table: search HBM3E coding at 4U | 0.93–1.16 | 0.927–1.159 | yes |
| E06 10–20 %; E70 1–6 %, 0.976–0.991; E69 78/200, 36; memory ×1.09–1.20; Llama row | — | notes, Sections 5.2–5.3 | yes |
| 5.4: 0.38× / 0.84×; central 0.44× / 0.97× | — | torus 0.381 / 0.835; 0.444 / 0.974 | yes |
| 5.6 table: four rows × five designs | all | round6 monotone and central_monotone | yes (20/20) |
| 135.7 kW, 0.5 %, 0.41× | — | 9 × 13.57 = 122.1; 10 × = 135.7; 0.371 × 10/9 = 0.412 | yes |
| Stacked / midpack / high-price corners | 1.06–1.08; 1.00–1.02; 0–2 % | 1.063/1.083; 1.002–1.024 | yes |
| Chassis-only excess | about 0.97–0.99 | 0.99–1.01 × 0.983 | yes |
| Torus with E70 factors | 0.77–0.86 | torus_traffic_reading mid 0.786–0.875 × 0.983 | yes |
| One host shared | 0.93–0.98 (0.98 at four) | 0.948–0.994 × 0.983 | yes |
| Section 7: GPU-favourable, without the envelope, Qwen central | 0.91–0.93; 0.93–0.95; 0.95–0.97 | 0.914/0.932; 0.930/0.949; × 1.039 | yes |
| Section 7: Llama central | 1.06–1.08 | 1.066/1.087 | **no (1)** |
| Summary prefill on Qwen3 coding | 1.2–3.1× | 1.15–3.09 | **no (3)** |

No stale 0.85–0.86, 1.02–1.04, 0.95–0.99, 0.79–0.88 or 0.39–0.40 remains. 0.93–0.95 appears only where it is labelled as the search's own rule.

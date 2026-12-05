# Technology envelope source check, 2026-12-04

Scope: the 22 entries of `data/tech_envelope.yaml` that the search evaluator uses as hard bounds. For each entry the cited sources were opened (web fetch, PDF download or search), the quotes were compared with the text, and the low/typical/high values were recomputed from the note's derivation. Every edited entry carries a "Verified 2026-12-04:" line in its note. Sources that could not be opened after two tries keep "search snippet only" and are marked as such.

Result: 17 entries confirmed, 5 corrected, 0 unreachable. Every entry had at least one source that could be opened. The pages that failed twice were the Samsung newsroom, Phoronix, TechPowerUp, AnandTech (closed), the TSMC 3DFabric page, Bohrium, GlobeNewswire and newelectronics.

| Entry | What was checked | Verdict | Value change |
|---|---|---|---|
| gddr7_pin_rate | NVIDIA compare table (RTX 5080 960 GB/s on 256 bits = 30 Gb/s; RTX 5090 1792 GB/s on 512 bits = 28), RTX PRO 6000 page, TrendForce (Micron 28 GT/s mass production, 32 sampling), JEDEC 192 GB/s ceiling | confirmed | none; NVIDIA primary source added |
| lpddr5x_pin_rate | MediaTek Dimensity 9400 spec page (LPDDR5X up to 10667 Mbps), AllAboutCircuits and TrendForce quotes (both tightened) | confirmed | none; MediaTek source added |
| ddr5_rdimm_pin_rate_1dpc | AMD EPYC 9005 datasheet (6400 at 1DPC), ServeTheHome (DDR5-8000 at 1DPC on select Xeon 6700P), AMD EPYC 9006 white paper (EPYC 9996 tested with DDR5-8000 RDIMMs) | confirmed | none; AMD white paper added |
| serdes_lr_energy | IEEE 802.3df survey table (4.5-6.51 pJ/bit LR), MediaTek 212.5G summary (5.3 pJ/b at 50.5 dB) | confirmed | none |
| serdes_lr_shoreline_per_lane | MediaTek 330 um lane width, Synopsys "multiple stacks" quote | confirmed | none; note says the 0.17 low and 0.6 high are our estimates |
| serdes_112g_area_per_lane | IEEE 802.3df area row | confirmed | none |
| fp8_energy_per_flop_compute_only | OCP table (B300 1,400 W, 1,600 mm2), KAIST 32 W per HBM3E stack (heise), GUC 6 W HBM3E PHY, HGX B300 72 PF sparse FP8, MI355X 5,033 TF dense; arithmetic recomputed (0.228 pJ/FLOP) | confirmed | none |
| fp8_dense_tflops_per_mm2 | H100 3,958 sparse, GH100 814 mm2, B300 4.5 PF dense, MI355X XCD 116.6 mm2 and 5,033 TF, CDNA 4 white paper (8 XCDs on N3P plus 2 I/O dies) | confirmed | none; note adds that including the I/O dies gives 2.10 |
| d2d_shoreline_standard_package | UCIe 1.0 KPI table (28-224 GB/s/mm), JSSC 2026 (0.448 Tb/s/mm), Ayar Labs (896 Gb/s/mm at 16 Gb/s), Eliyan press release | **corrected** | high 2.2 → 1.79 Tb/s/mm. The 2.2 came from Eliyan's 2023 first-silicon press release, which is not a shipping product, a standard or a peer-reviewed measurement, and it does not say which directions it counts. 1.79 is the UCIe-S 32 GT/s maximum. Eliyan's figure moved to the frontier text. |
| d2d_energy_standard_package | JSSC 2026 abstract (0.52 pJ/b), UCIe 0.5 pJ/b target | confirmed | none |
| d2d_shoreline_advanced_package | UCIe KPI table (165-1317 GB/s/mm), TSMC/AMD ISSCC 2025 (10.5 Tb/s/mm at 45 um), JSSC 2026 (5.27), Synopsys 21 Tb/s/mm (frontier) | confirmed | none |
| d2d_energy_advanced_package | JSSC 2026 (0.29), ISSCC 2025 (0.6) | confirmed | none; note says the 0.7 V supply is the article's inference |
| dram_activation_limited_bandwidth_per_die_GBps | JESD79-5 tFAW_1K Max(32nCK, 16 ns), tFAW_2K Max(40nCK, 20 ns); 256 and 410 GB/s recomputed | confirmed | none; SemiAnalysis quote corrected to the exact wording |
| dram_die_capacity_Gb | Micron shipping 32 Gb monolithic DDR5 (May 2024), TechInsights B300 HBM3E (12 x 24 Gb), JEDEC HBM4 24/32 Gb (press-release reprint) | confirmed | none; Micron and JEDEC reprint sources added; Samsung and CXMT pages unreachable |
| ddr5_bit_density_Gb_per_mm2 | TechInsights 2021 table, TechInsights Micron D1β DDR5 die (35.83 mm2), the 1b density comparison table, Micron's >30% bits-per-wafer claim | **corrected** (note only) | values unchanged. The note was wrong on two points. The 2021 low die is D1y, not D1z. The 0.435 used for the high is a Micron LPDDR5 die, not DDR5; the measured Micron D1β DDR5 die is 0.447. The high stays 0.565 rather than widening to 0.58, because no measured 1γ die is public. |
| dram_on_die_datapath_energy_pJ_per_bit | FGDRAM text and Table 3 (2.24 average, 1.51 + 1.17), Micron 16 Gb DDR5 Rev D IDD table (DDR5-6400 column); 3.14 and 2.72 pJ/bit recomputed | confirmed | none |
| dram_price_usd_per_Gb_2026q4 | DigiTimes via Sedaily (HBM3E 1.5-1.6 $/Gb), DRAMeXchange 2026-12-04 (DDR5 16 Gb average 57.833 = 3.61 $/Gb), TrendForce 3Q26 revenue of $192.6 B | confirmed | none; the SemiAnalysis quote was corrected to its exact wording and the TrendForce source was added |
| advanced_package_cost | Silicon Analysts full text, TrendForce on the CoWoS price rise | **corrected** | low 700 → 750 (the article states CoWoS-S at about $750 per chip directly); high 1100 → 1200 (Epoch AI's $1,000-1,200 CoWoS-L range). The $10-12k wafer cost is Silicon Analysts' own estimate, not JPMorgan's. |
| interposer_area_2p5d | Tom's Hardware (5.5-reticle CoWoS in mass production, 858 mm2 reticle) | confirmed (caveat) | none. TSMC's own page (snippet) gives CoWoS-S as about 2,700 mm2, so 2,831 is slightly generous. |
| lpddr_phy_shoreline_mm_per_x16 | SemiAnalysis M2 article (128-bit LPDDR5 controller + PHY of about 14 mm2) | **corrected** (note only) | values unchanged. The note's arithmetic gives 1.2-1.8 mm. The 0.8 low holds only if the controller is about 30% or more of the area, a split no source gives, so the low is flagged as an unsourced estimate. |
| gddr7_phy_shoreline_mm_per_x32 | NVIDIA RTX Blackwell white paper (GB202 750 mm2, sixteen 32-bit controllers) | confirmed (estimate) | none. The edge lengths are not published. |
| gddr7_phy_area_mm2_per_x32 | Navi 31 MCD of 37.5 mm2 (search snippets; TechPowerUp returned 403); the note's subtraction recomputed | **corrected** | low 4 → 6.4, typical 6 → 7.7, high 9 unchanged. The note's own subtraction gives 7.3-10.3 mm2 per x32 at N6. Shrinking the controller share (~30%, our estimate) by 1.7x for N4 gives 6.4-9.0. |

## Follow-ups (not done here; only the envelope file was to be edited)

- `tests/test_inputs_envelope.py::test_v3_input_inside_envelope[gddr7_phy_area_mm2_per_x32]` now fails, because the chassis inputs v3 GDDR7 `phy_mm2` of 4/6/9 falls below the corrected low of 6.4. The other 73 tests pass.
- `search/device.py` hard-codes the advanced package cost as $700/1,000/1,100, the CoWoS-S area limit as 2,831 mm2, and the UCIe-S range as 0.22-2.2 Tb/s/mm in its docstring. The package cost should follow the envelope (750/1,000/1,200). The density check and the link-energy interpolation already read the envelope, so they now use 1.79.
- Where better sources should replace estimates: an annotated die shot with GDDR7 or LPDDR5X PHY dimensions, and the Micron 1γ DDR5 die area (TechInsights, paywalled).

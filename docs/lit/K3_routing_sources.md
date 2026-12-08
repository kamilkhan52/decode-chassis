# K3: public engineering parameters for the chassis routing model

Accessed 2026-12-08. Public sources only. The first three columns are low / mid / high. Unless a row says otherwise, values are at 26.56 GHz, the Nyquist frequency of 112 Gb/s PAM4 (53.125 GBd). Where a source quotes 28 GHz, the row says so. Loss in these structures grows roughly with frequency, so a 28 GHz value is about 4–5 % above the 26.56 GHz value for PCB and cable. "Read from plot" means we read the value off a vendor's or a paper's figure to about ±0.3 dB.

Tags: `[vendor spec]`, `[paper]` (a standards-body contribution or a peer-reviewed or conference paper), `[estimate]` (our own reasoning, given in the row).

## 1. PCB stripline loss (100 Ω differential, ultra-low-loss laminate)

| Parameter | Low / mid / high | Tag | Source (page / section) |
|---|---|---|---|
| Megtron-7N, 6/6/6 mil, HVLP foil, stripline: slope of channel loss against trace length | 1.0 dB/in (one measured value) | [paper] (read from plot) | TE, Tracy, IEEE 802.3ck Jan 2019, slide 5: orthogonal channels with 8/20/24/28 in of trace give 12/24/28/32 dB, which is 1.0 dB/in. https://grouper.ieee.org/groups/802/3/ck/public/19_01/tracy_3ck_01b_0119.pdf |
| IEEE 802.3ck COM reference board trace (90–100 Ω) | 0.997 / – / 1.286 dB/in | [paper] | The 1.286 dB/in (0.0506 dB/mm) comes from `board_tl_gamma0_a1_a2=[0 5.99e-4 1.022e-4]`, as printed on Lim, 802.3ck Jul 2019, COM-parameter slides: https://grouper.ieee.org/groups/802/3/ck/public/19_07/lim_3ck_01a_0719.pdf . The 0.997 dB/in comes from `[0 3.8206e-4 9.5909e-5]` in Mellitz, 802.3ck ad hoc 2020-03-04, baseline COM table: https://grouper.ieee.org/groups/802/3/ck/public/adhoc/mar04_20/mellitz_3ck_adhoc_01a_030420.pdf . We evaluated both as 8.686·(a1·√f + a2·f), and the result reproduces Lim's own label of 1.286 dB/in. |
| Isola Tachyon, 9 in host trace at 28 GHz (2017 budget) | 1.5 dB/in (13.5 dB / 9 in) | [paper] | Palkert (Molex), IEEE 802.3 NEA ad hoc May 2017, slide 5: https://ieee802.org/3/ad_hoc/ngrates/public/17_05/palkert_nea_01_0517.pdf |
| **Value for the model** | **0.75 / 1.0 / 1.3 dB/in** (28 GHz: 0.78 / 1.05 / 1.36) | [estimate] | The mid value is the measured Megtron-7N HVLP slope. The high value is the 802.3ck COM board. The low value assumes Megtron 8 or Tachyon 100G with 7–8 mil traces and HVLP/VLP2 foil. Dielectric loss ≈ 2.3·f[GHz]·Df·√Dk ≈ 0.13 dB/in at Df 0.0012, against about 0.22 dB/in for M7N, and conductor loss falls about 20 % for wider traces. No public vendor table gives Megtron 7/8 stripline loss at 26–28 GHz. AMD UG863 Table 2 stops at 12.9 GHz (Megtron 6, 6 mil: 1.15 dB/in). |

## 2. Twinax (Flyover) cable loss per metre

| Gauge | Low / mid / high (dB/m, 26.56–28 GHz) | Tag | Source / reasoning |
|---|---|---|---|
| 34 AWG | 10.5 / 11.4 / 12.5 | [vendor spec] | Samtec white paper "Why use Flyover cable systems?", p. 5: 2.9 dB at 28 GHz for the 10-inch Fig. 1 comparison, which is 11.4 dB/m. A cross-check from the Samtec CPC (Si-Fly LP) 34 AWG test report, 2025-03-31, Figs. 2–4 (read from plot): 6/10/14 in give about 3.2/4.3/5.5 dB at 26.56 GHz, a slope of 0.29 dB/in (11.4 dB/m). https://suddendocs.samtec.com/notesandwhitepapers/samtec-why-use-flyover-cable-systems.pdf ; https://suddendocs.samtec.com/testreports/20250331_t-5304701_hsc_cpc-08-1-xxx-1-02-l-1.pdf |
| 32 AWG | 8.0 / 9.0 / 10.0 | [estimate] | Scaled from Samtec's 30 AWG value. At this frequency conductor (skin-effect) loss dominates and scales as 1/diameter. The Samtec 34→30 AWG ratio (2.9/1.8 = 1.61) matches the diameter ratio (1.59), which supports the scaling. |
| 30 AWG | 6.5 / 7.1 / 8.0 | [vendor spec] | Samtec white paper p. 5: 1.8 dB per 10 in at 28 GHz, which is 7.1 dB/m. Palkert 2017, slide 6, as a cross-check: a Molex BiPass assembly of 10 in of 30 AWG, both connectors included, loses 3.1 dB at 28 GHz. |
| 28 AWG | 5.0 / 5.6 / 6.5 | [estimate] | Scaled by 1/diameter from 30 AWG. |
| 26 AWG | 4.2 / 4.5 / 5.8 | [estimate] for low and mid, [paper] for high | The low and mid values are scaled by 1/diameter. The high value comes from the 802.3ck CR baseline: 2 m of bulk cable plus wire attachment = 11.55 dB at 26.56 GHz, or 5.8 dB/m including terminations (Diminico, 802.3ck Nov 2019, slides 3–4: https://grouper.ieee.org/groups/802/3/ck/public/19_11/diminico_3ck_01_1119.pdf). Palkert 2017 gives 13 dB for 2 m of 26 AWG foam at 28 GHz (6.5 dB/m). |

## 3. Loss per mated connector

| Connector class | Low / mid / high (dB per mated connector) | Tag | Source / reasoning |
|---|---|---|---|
| Near-chip flyover launch (Si-Fly LP class; NovaRay, OverPass and NearStack are similar), including the footprint | 0.5 / 0.7 / 1.0 | [vendor spec] (read from plot) + [estimate] | Samtec CPC report above, linear fit at 26.56 GHz: the intercept of 3.2 − 6 × 0.29 ≈ 1.5 dB covers two mated ends, so about 0.7 dB each. The plot shows resonances above about 29 GHz but is clean at 26.56 GHz. A cross-check from Palkert 2017: BiPass 3.1 dB minus 1.8 dB of 30 AWG cable leaves 1.3 dB for two ends, about 0.65 dB each at 28 GHz. Si-Fly HD is a 224G part, and no 112G-only figure is published for it. |
| Pluggable I/O-type connector (QSFP-DD / OSFP host), for scale | 1.3 / 1.6 / 1.6 | [paper] | 802.3ck baseline: host-connector mating interface 1.3 dB, plus 0.3 dB variation, gives 1.6 dB at 26.56 GHz (Diminico Nov 2019, slide 3). Palkert 2017 used 1.4 dB at 28 GHz. |
| Backplane or cable-backplane connector (ExaMAX2, Paladin HD, Impel, STRADA Whisper), mated pair including both press-fit footprints | 1.0 / 1.5 / 2.5 | [estimate] from [paper] | No vendor publishes a dB figure for any of these products at 26.56 GHz (checked: Amphenol and FCI catalogues, TE and Molex product pages). We derived the range from TE's channels with the Next-Gen STRADA Whisper and Megtron-7N HVLP (Tracy 802.3ck Jan 2019). In the orthogonal direct-plug channel, the zero-length intercept is about 4 dB for one connector, its footprints and both end launch vias, which bounds the connector itself at about 2.5 dB or less. The 12 in traditional backplane with two connectors measures about 15.7 dB (slide 8). Removing 12 dB of trace leaves about 3.7 dB for two connectors and their vias, about 1.2–1.8 dB per connector. A cable-backplane connector has one press-fit footprint, so use about mid − 0.3 dB. |

## 4. Via transition

| Parameter | Low / mid / high | Tag | Source / reasoning |
|---|---|---|---|
| Back-drilled through-hole via in a thick server board, per transition | 0.3 / 0.6 / 1.0 dB | [paper] + [estimate] | The 802.3ck host budget allows 0.73 dB for the BGA via and 0.61 dB for the connector-footprint via at 26.56 GHz, both inside the 6.875 dB host allocation (Diminico Nov 2019, slide 3). Palkert 2017, slide 7, uses "ASIC via 0.5 dB" at 28 GHz. The high value covers a poorly back-drilled stub of about 15 mil: a stepped-via patent (US 10,667,393, HFSS figures) shows about 2.5 dB at 30 GHz for a 15-mil back-drilled stub, so keep the stub at about 10 mil or less (TI SSZTCM4 says back-drilling typically leaves a stub under 10 mil). |

## 5. Package loss per end (large switch or ASIC)

| Parameter | Low / mid / high | Tag | Source / reasoning |
|---|---|---|---|
| 802.3ck COM package transmission line, trace only | 0.108 dB/mm, so 1.30 dB at 12 mm and 3.36 dB at 31 mm | [paper] | `package_tl_gamma0_a1_a2=[0 9.909e-4 2.772e-4]`, `z_p` = 12 mm and 31 mm (TX) / 29 mm (RX), plus a 1.8 mm segment (Lim Jul 2019 COM table; Mellitz Mar 2020). We evaluated it with the same formula as the board line. |
| Per end, including bump, ball and pad capacitance (Cd about 110–120 fF, Cp 87 fF) | 1.5 / 2.5 / 4.0 dB | [estimate] | Trace loss from the row above, plus roughly 0.2–0.7 dB of discontinuity loss. Palkert 2017 budgets "Package 3 dB ???". Samtec ("Achieving 224 Gbps PAM4", p. 7) says co-packaged connectors save "as much as 3 dB" of package via, ball and PCB routing. https://suddendocs.samtec.com/notesandwhitepapers/samtec-achieving-224gbps-pam4-new-interconnect-methods-to-ensure-signal-integrity.pdf |

## 6. IEEE 802.3ck and OIF channel definitions

| Item | Value | Tag | Source |
|---|---|---|---|
| 100GBASE-KR1 objective | ≤ 28 dB at 26.56 GHz, **ball to ball (TP0–TP5), excluding packages**. COM adds the package models (12 / 31 mm) on top. | [paper] | P802.3ck objectives (Mar 2018), slide 2: https://www.ieee802.org/3/ck/P802_3ck_Objectives_2018mar.pdf . Lusted, 802.3dj Jan 2023, slide 5: backplane objectives from 3bj through 3df "were implied as 'ball to ball' (TP0-TP5)" even though "the backplane channels include fixed packages at both ends". https://www.ieee802.org/3/dj/public/23_01/23_0116/lusted_3dj_01a_230116.pdf . The PMD is Clause 163. |
| Implied bump-to-bump KR1 budget | about 28 + 2 × (1.5–4) ≈ 31–36 dB | [estimate] | The row above plus §5. |
| 100GBASE-CR1 (Clause 162) | Reach of at least 2 m (objective). Cable assembly IL ≤ 19.75 dB and ≥ 11.15 dB at 26.56 GHz. Host PCB plus vias 6.875 dB per side, which includes 0.73 dB for the BGA via and 0.61 dB for the connector via. Informative TP0–TP5 channel 28.5 dB = 2 × (6.875 + 1.6) + 11.55. | [paper] | Diminico, 802.3ck Nov 2019, slides 3–4 and the cable-assembly summary table. The 6.875 dB and the 10.975 dB TP0–TP2 value still appear in the D2.2 ballot comments (late draft). We did not verify them against the ratified text, which is paywalled. |
| 100GAUI-1 C2C (Annex 120F) loss | **Not verified.** No public task-force or draft text giving the 120F maximum was found. | – | The OIF equivalents follow in the next row. |
| OIF CEI-112G classes, at 28 GHz | XSR 6–10 dB; VSR 12–16 dB; **MR 20 dB** (chip-to-chip and midplane); LR 28–30 dB, compliance point at the ball | [paper] | OIF, OFC 2020 CEI-112G presentation, slides 17–21: https://www.oiforum.com/wp-content/uploads/00311c-OIF-112G-OFC-slides_ofc20_presentation.pdf . The slide does not state the MR reference point (ball or bump), so treat it as unverified. |

## 7. PCIe channel budget at 16 GHz

| Item | Value | Tag | Source |
|---|---|---|---|
| PCIe 6.0 (64 GT/s PAM4) | **32 dB pad-to-pad** (die pad to die pad, packages included, equivalent to bump-to-bump). Split: root complex 8.0, add-in card 8.5, system 15.5 dB. "13 in system routing requires −32 dB … and PCB loss of 1.0 dB/in." | [paper] (PCI-SIG slides) | Mazumder (Intel, PCI-SIG), SNIA SDC 2021, slides 13–14, quoting the 6.0 Rev 0.9 spec: https://snia.org/sites/default/files/2025-05/SNIA-SDC21-Mazumder-PCIe6p0-A-High-Performance-Interconnect-for-Storage-Networking-Challenges.pdf |
| PCIe 5.0 | 36 dB pad-to-pad (RC 9.0, AIC 9.5, system 17.5 dB) | [paper] | Same slide. Astera Labs calls the 5.0 value "bump-to-bump 36 dB". |
| CXL 3.x on the PCIe 6.0 PHY | Same 32 dB at 16 GHz | [estimate] | CXL reuses the PCIe electricals. |

## 8. DDR5 RDIMM

| Item | Value | Tag | Source |
|---|---|---|---|
| Module outline | 133.35 mm × 31.25 mm nominal (288 pins) | [vendor spec] | Micron DDR5 RDIMM datasheet: https://www.mouser.com/datasheet/2/671/ddr5_rdimm_core-3310292.pdf . Kingston KSM64R52BD8: 133.35 × 31.25 × 3.8 mm bare, 34.12 mm with heat spreader: https://www.kingston.com/datasheets/KSM64R52BD8-32MD.pdf |
| Very-low-profile (VLP) RDIMM height | about 18.75 mm | [vendor spec] (not opened) | SMART/Penguin DDR5 VLP RDIMM page: https://www.penguinsolutions.com/en-us/products/smart-modular/ddr5-vlp-rdimm |
| Socket contact pitch | 0.85 mm (288 positions) | [vendor spec] | TE DDR5 DIMM sockets: https://www.te.com/en/products/connectors/sockets/memory-sockets/dimm-sockets/ddr5-dimm-sockets.html |
| **Socket-to-socket pitch on a server board** | 7.6 / 8.4 / 10.0 mm | [estimate] | **No public source found.** Reasoning: a 1-DIMM-per-channel two-socket SP5 board fits 24 RDIMMs plus two sockets of about 90 mm each into a board about 430 mm wide. (430 − 180) / 24 ≈ 10.4 mm per DIMM, including the gaps between groups, so the in-group pitch is about 8–8.5 mm. A module is 3.8 mm thick bare and about 7.5 mm with a heat spreader, which sets the low end. |
| Maximum channel trace length at 1 DIMM per channel | No public server-platform value. The only public figure is an Intel Agilex 7 M-Series (FPGA) EMIF rule: DQ total length ≤ 4.5 in for DDR5 RDIMM and UDIMM. | [vendor spec] (FPGA, not a server CPU; taken from a search excerpt because the page now redirects) | https://www.intel.com/content/www/us/en/docs/programmable/772538/24-3/routing-guidelines-for-ddr5-rdimm-udimm.html . Intel and AMD server platform design guides are under NDA. For the model use 2 / 4 / 6 in [estimate]. Speed context: Supermicro X14 runs 6400 MT/s at 1 DIMM per channel and 5200 MT/s at 2: https://www.supermicro.com/support/resources/memory/X14_B14_memory_config_guide_SP.pdf |

## 9. GDDR7

| Item | Value | Tag | Source |
|---|---|---|---|
| Package | 266-ball FBGA, 12.0 × 14.0 × 1.1 mm, 0.73 mm ball pitch (PAM3 GDDR7) | [vendor spec] (taken from a search excerpt; the PDF fetch was blocked) | Micron GDDR7 product brief, package table and part-number decoder "DF": https://my.micron.com/content/dam/micron/global/public/products/product-flyer/gddr7-product-brief.pdf . JEDEC JESD239 uses 266 FBGA for PAM3 (AnandTech: https://anandtech.com/show/21287) |
| Routing length or placement distance | **No public guidance found** for GDDR7. Micron's GDDR6 design guide TN-ED-04 exists but could not be fetched. | [estimate] 10 / 25 / 40 mm from the controller package edge to the DRAM ball field | Based on how retail GPU boards place 8–16 devices in a ring next to the package. Clamshell mode puts a second device on the back side over the same breakout, which adds one via transition and no extra length. |

## 10. Twinax cross-section per differential pair (single jacketed pair)

| Gauge | Outer size (mm) | Tag | Source |
|---|---|---|---|
| 34 AWG, 100 Ω | 0.99 × 1.40 | [vendor spec] | Samtec TTF-34100 datasheet: https://suddendocs.samtec.com/notesandwhitepapers/ttf-34100-xx-xx_datasheet.pdf |
| 32 AWG, 100 Ω | 1.11 × 1.65 | [vendor spec] | Samtec TTF-32100: https://suddendocs.samtec.com/notesandwhitepapers/ttf-32100-xx-xx_datasheet.pdf |
| 30 AWG, 95 Ω | 1.35 × 2.06 | [vendor spec] | Samtec TTF-30100 (Rev J, 2017): https://suddendocs.samtec.com/notesandwhitepapers/ttf-30100-xx-xx_datasheet.pdf |
| 28 AWG | about 1.6 × 2.5 | [estimate] | Interpolated between 30 and 26 AWG. |
| 26 AWG, 100 Ω | 2.03 × 3.05 | [vendor spec] | Samtec TTF-26100: https://suddendocs.samtec.com/notesandwhitepapers/ttf-26100-xx-xx_datasheet.pdf |
| Smallest flat-oval pair | 0.56 × 0.88 (gauge not stated, probably 34 AWG without jacket) | [vendor spec] | Molex/Temp-Flex TwinMax: https://www.digikey.com/en/product-highlight/m/molex/temp-flex-twinmax-twin-axial-cables |
| Bundle packing | Count about 1.3× the pair area (ribbon or bundle packing plus the overall wrap) | [estimate] | Example: 30 AWG gives 2.78 mm² per pair × 1.3 ≈ 3.6 mm², so about 280 pairs per 1000 mm². |

These are general-purpose micro-twinax datasheets. Eye Speed ultra-low-skew co-extruded cable of the same gauge is about this size or slightly smaller.

## 11. 51.2 Tb/s switch (Tomahawk 5) and tray depth

| Item | Value | Tag | Source |
|---|---|---|---|
| Lanes | 512 × 100G PAM4 SerDes (106.25 Gb/s, 53.125 GBd), monolithic 5 nm die; Broadcom says the SerDes can drive copper up to about 4 m | [vendor spec] | Broadcom press release (2022-08-16): https://investors.broadcom.com/news-releases/news-release-details/broadcom-ships-tomahawk-5-industrys-highest-bandwidth-switch ; Next Platform: https://www.nextplatform.com/connect/2022/08/17/like-a-drumbeat-broadcom-doubles-ethernet-bandwidth-with-tomahawk-5/1636694 |
| Package size | 70 / 80 / 90 mm square | [estimate] | **No public dimension found.** The OCP TH5 SVK spec was blocked by Cloudflare, and the TechInsights page is paywalled. Reasoning: 2048 SerDes signal balls with about 2–3 grounds each, plus power and ground, comes to about 8–10 k balls at 0.8–1.0 mm pitch, which needs about 75–95 mm on a side. The OIF MCM slide notes that "2.5 cm can accommodate a 70 mm package" for this class of package. |
| Switch box depth | 648–720 mm (all 51.2T TH5 / Spectrum-4 boxes found are 2U) | [vendor spec] | Edgecore AIS800-64D: 440 × 649 × 87 mm (https://stordis.com/wp-content/uploads/2023/11/AIS800-64O_AIS800-64D_Datasheet_R02.pdf). Supermicro SSE-T8164S: 438 × 650 × 87 mm. Juniper QFX5240: 2U, 648 mm deep. NVIDIA SN5600: 438 × 720 × 86 mm (https://docs.nvidia.com/networking/display/SN5000/specifications.pdf). The OCP TH5 SVK board measures 700 × 442 mm according to a search excerpt. |
| 1U fabric tray holding one TH5 | Fits a 432 × 700 mm PCB | [estimate] | The SVK board is about 700 × 442 mm, so the switch PCB itself fits our tray outline. The 2U height of retail boxes comes from 64 OSFP cages and their cooling, not from the PCB. A cabled, cage-less fabric tray needs only the switch heatsink. That is plausible in 1U with liquid cooling, but it has not been demonstrated publicly. |

## Not found or not verified

- Per-connector dB values for ExaMAX2, Paladin HD, Impel and STRADA Whisper at 26.56 GHz.
- Insertion loss for Megtron 7 or 8 and Tachyon 100G from vendor tables at 26–28 GHz.
- The limit in 802.3ck Annex 120F (C2C).
- The ratified Clause 162 and 163 tables. Task-force baselines and late-draft comments were used instead.
- Tomahawk 5 package size.
- DDR5 server socket pitch and maximum channel length.
- GDDR7 routing length.

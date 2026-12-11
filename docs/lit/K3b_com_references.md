# K3b: published COM values for the Intel (Heck/Akinwale) cabled-backplane channels

Purpose: reference COM values for calibrating an open-source COM tool (pychopmarg, EXP40) against the
public IEEE 802.3ck channels `heck_3ck_01a_1118_cable_BKP_{16,20,24,28}dB.zip`. Public sources only:
802.3ck task-force and ad hoc decks on ieee802.org, read with `pdftotext -layout`. Slides that hold only
charts were rendered with `pdftoppm` and read by eye. Searched 2026-12-10: every PDF linked from the
meeting indexes 18_11 through 22_07 and from the ad hoc index (about 700 decks), grepped for
`Cable_BKP`, `cabled backplane`, `0p575`, `0p995` and `Heck1/2/3`.

## Bottom line

- **Exact tabulated values exist for only three of the 16 variants**:
  `Cable_BKP_28dB_0p575m_more_isi`, `Cable_BKP_16dB_0p575m_more_isi` and `Cable_BKP_28dB_0p575m`.
  These are the task force's "highlighted/critical" channels. No deck tabulates the 20 dB, 24 dB or
  0.995 m variants. The only source covering all 16 is a chart: heck_3ck_01_0319, slide 9, made with a
  modified COM 2.58 that has Intel's own floating-tap code. Its read-off is in table B.
- **Latest-version exact values**: COM 2.95 with the Draft 1.3 Clause 163 (KR) spreadsheet
  (wu_3ck_02_1020, slide 14). It gives **2.85 dB** for 28dB_0p575m_more_isi and **5.75 dB** for
  16dB_0p575m_more_isi. No deck found gives a per-channel value for these channels from COM 3.x.
- Channel aliases used in the decks: **Heck1** = `Cable_BKP_28dB_0p575m_more_isi` (IL 28.8 dB),
  **Heck2** = `Cable_BKP_16dB_0p575m_more_isi` (IL 15.2 dB), **Heck3** (also "H5" in Healey) =
  `Cable_BKP_28dB_0p575m` (IL 29.0 dB). Heck3 replaced Heck1 in the July 2019 critical set
  (heck_3ck_01b_0719, slide 9). Sources for the IL values: heck_3ck_01_0519 slide 6, li_3ck_01a_0719
  slide 5 ("IL (dB) at 26.56GHz"), healey_3ck_01a_0120 back-up ("IL, dB at 26.6 GHz").

### Correction to the brief: what "_updated" means
The January 2019 erratum (heck_3ck_02_0119, slides 4 and 6) says the *original* 0.995 m files had about
4 dB less loss than their names. The fix was to **rename** them. The old `Cable_BKP_20dB_0p995m` became
`Cable_BKP_16dB_0p995m_updated`, the old 24 dB became 20 dB_updated, and the old 28 dB became
24 dB_updated. A new `Cable_BKP_28dB_0p995m_updated` set was added, and the old 16 dB 0.995 m set
(really about 12 dB) was dropped. So the `_updated` files in the zips should be close to their nominal
loss. Slide 8 data tips at 26.56 GHz read 16.32, 19.94, 24.26 and 28.99 dB for the four loss groups;
the curves in each group overlay on the plot, but a group can still spread by about 1 dB at
26.56 GHz. For example, the 16 dB data tip reads 16.32 dB, while the more-ISI 0.575 m file is tabulated
at 15.2 dB elsewhere. The chart in table B also behaves this
way: the 28 dB 0.995 m files give COM close to the 28 dB 0.575 m files. The more-ISI 0.995 m files are
spelled `..._0p0p995m_more_isi_updated` in Heck's slides. Check the spelling inside the zip.

## A. Exact (tabulated) values

IL is the channel-only insertion loss at 26.56 GHz unless the row says otherwise. "Pkg" is the
package case: case 1 = 12 mm Tx/Rx, case 2 = 31 mm Tx / 29 mm Rx (30 mm in older sheets).

| Channel | IL @26.56 GHz (dB) | COM (dB) | COM version + config | Package case | Source (URL, slide) | Exact / plot |
|---|---|---|---|---|---|---|
| 28dB_0p575m_more_isi (Heck1) | 28.8 | **2.85** (case 1 params); 2.93 with Z_c=80 Ω, R_d=55 Ω | COM 2.95, D1.3 KR sheet (slide 21: N_b=12, b_max(1)=0.85, N_bg=3, N_bf=3, N_f=40, bmaxg=0.05, B_float_RSS_MAX=0.02, N_tail_start=25, SNR_TX=33, eta_0=8.2e-9, C_d=120 fF, L_s=0.12 nH, C_b=30 fF, C_p=87 fF) | z_p select [1 2]; the reported number is presumably the worse case (31/29 mm); not stated | https://www.ieee802.org/3/ck/public/20_10/wu_3ck_02_1020.pdf slide 14 | exact |
| 16dB_0p575m_more_isi (Heck2) | 15.2 | **5.75** (case 1); 4.85 with Z_c=80, R_d=55 | same as above | same | same, slide 14 | exact |
| 28dB_0p575m_more_isi | 28.8 | 2.85 (R_d=50); 2.78 (R_d=55) | "COM excel sheet in appendix"; version not printed (Sept 2020, most likely 2.93/2.95); KR D1.x | not stated | https://www.ieee802.org/3/ck/public/adhoc/sept30_20/wu_3ck_adhoc_01_093020.pdf slide 8 | exact |
| 16dB_0p575m_more_isi | 15.2 | 5.75 (R_d=50); 5.29 (R_d=55) | same | not stated | same, slide 8 | exact |
| 28dB_0p575m_more_isi | 28.8 | 3.5 (printed to 0.1 dB) | Clause 163 D1.1 KR sheet (slide 27: N_b=12, 3×3 floating, N_f=40, bmaxg=0.05, B_float_RSS_MAX=0.02, N_tail_start=25, SNR_TX=32.5, N_bx=12); version not printed (likely 2.76) | z_p select [1 2]; 3.5 is close to other decks' 12 mm results, so the 31 mm case is probably not the one reported | https://www.ieee802.org/3/ck/public/adhoc/mar04_20/mellitz_3ck_adhoc_01a_030420.pdf slide 7 ("R68") | exact (rounded) |
| 28dB_0p575m (Heck3) | 29.0 | 3.07 (ref Rx type 1: 24 fixed); 3.07 (type 5: 12 fixed + 3×4 float, 40 UI); 3.07 / 3.07 / 3.07 / 3.02 / 3.05 (types 9 / 10 / 11 / 17 / 18) | COM v2.7, "802.3ck LR" sheet (slide 4: b_max(2..)=0.3, bmaxg=0.1, SNR_TX=33, N_bx=24), C_d=120 fF, L_s=120 pH, C_b=30 fF | 31/29 mm | https://www.ieee802.org/3/ck/public/19_07/li_3ck_01a_0719.pdf slide 6 | exact |
| 16dB_0p575m_more_isi (Heck2) | 15.2 | 5.78 (type 1); 5.92 (type 5); 5.78 / 5.84 / 5.84 / 5.80 / 5.83 (types 9 / 10 / 11 / 17 / 18) | same | 31/29 mm | same, slide 6 | exact |
| 28dB_0p575m (Heck3) | 29.0 | 3.06 (type 1); 3.09 (type 5) | same, but simple 90 fF termination | 31/29 mm | same, slide 7 | exact |
| 16dB_0p575m_more_isi | 15.2 | 5.87 (type 1); 5.95 (type 5) | same, 90 fF termination | 31/29 mm | same, slide 7 | exact |
| 28dB_0p575m_more_isi | 28.8 (chan); 34.5 / 42.9 with package | 4.279 (12 mm); 2.674 (32 mm). With Tx c(-3): 4.687 / 3.049 | COM 2.60, 24-tap fixed DFE, no floating taps | each case separately | https://www.ieee802.org/3/ck/public/adhoc/apr24_19/johnston_3ck_adhoc_01_042419.pdf slide 7 | exact |
| 16dB_0p575m_more_isi | 15.2 (chan); 20.8 / 28.8 with package | 5.613 (12 mm); 5.005 (32 mm). With c(-3): 6.405 / 5.564 | same | each case | same, slide 7 | exact |
| 28dB_0p575m_more_isi | 28.8 | 3.31 (CTLE in 1 dB steps); 3.43 (0.1 dB steps) | COM 2.6 sheet (slide 4): N_b=16 fixed, no floating, C_d=110 fF, z_p 12/30 mm, SNR_TX=33 | z_p select [1 2], so presumably the worse case | https://www.ieee802.org/3/ck/public/19_07/rennie_3ck_01b_0719.pdf slide 9 | exact |
| 28dB_0p575m_more_isi | "-29.4" (COM-reported IL, probably fitted at f_b/2) | 1.53 (b1max 0.6); 1.82 (b1max 0.7) | Huawei "FFE-lite" modified config on COM 2.50 (C_d=130 fF, C_p=110 fF); not standard KR. ICN 1.16 mV, ILD 1.07 dB | not stated | https://www.ieee802.org/3/ck/public/adhoc/jan02_19/lu_3ck_adhoc_01a_010219.pdf slides 17–18 | exact (non-standard config) |
| 28dB_0p575m | "-29.7" | 1.78 / 2.11 | same; ICN 1.15 mV, ILD 1.02 dB | not stated | same | exact (non-standard config) |

## B. Values read from plots (label: read from plot)

| Channel | IL (dB) | COM (dB) | COM version + config | Package case | Source | Uncertainty |
|---|---|---|---|---|---|---|
| 28dB_0p575m_more_isi (Heck1) | 28.8 | ≈2.65 (31/29 mm); ≈3.42 (12 mm), at 2 % Tx step | COM 2.76, D1.1 KR reference Rx (12 fixed + 3×3 floating to 40 UI; sheet on slide 6) | each case separately | https://www.ieee802.org/3/ck/public/adhoc/feb19_20/ran_3ck_adhoc_01_021920.pdf slide 7 (blue "Heck1") | ±0.05 |
| 28dB_0p575m (H3) | 29.0 | ≈3.08 at Rx z_p=29 mm (Tx 31 mm); ≈3.1 at 15–25 mm | "parameter values from Table 163–10" (D1.1, Jan 2020), version not printed | Tx 31 mm, Rx swept 15–40 mm | https://www.ieee802.org/3/ck/public/20_01/healey_3ck_01a_0120.pdf slide 12 | ±0.07 |
| 16dB_0p575m_more_isi (H2) | 15.2 | ≈5.87 at Rx 29 mm; ≈6.0 at 15 mm | same | same | same, slide 12 | ±0.07 |
| 28dB_0p575m_more_isi (Heck1) | 28.8 | baseline ≈3.0 (12 mm); ≈2.2 (32 mm) | COM 2.58 modified (Intel floating taps), case 21: 16 fixed + 2×4 floating to 40 UI, C_d=130 fF, b1max 0.85, 4-tap TxFFE | each | https://www.ieee802.org/3/ck/public/19_05/heck_3ck_01_0519.pdf slide 19 | ±0.1 |
| 16dB_0p575m_more_isi (Heck2) | 15.2 | baseline ≈5.5 (12 mm); ≈4.9 (32 mm) | same | each | same, slide 19 | ±0.1 |

**All 16 variants**: heck_3ck_01_0319 slide 9
(https://www.ieee802.org/3/ck/public/19_03/heck_3ck_01_0319.pdf), modified COM 2.58 (fields
`Nb_floating`, `Floating_maxUI`=100, `Floating_maxBound`=0.2; slide 5). Read-off below for the
**24-tap DFE panel at nfloat=0**, which is 24 fixed taps and the closest to an unmodified COM. Channel
files are the January 2019 updated set (slide 8 cites heck_3ck_02_0119). "mm" = Z_PCB mismatch, the
`_more_isi` files. Uncertainty is ±0.1 dB.

| Nominal IL | Cable | mm? | COM 12 mm pkg | COM 32 mm pkg |
|---|---|---|---|---|
| 16 | 0.575 | no | 5.9 | 5.55 |
| 16 | 0.575 | yes | 5.8 | 5.15 |
| 16 | 0.995 | no | 6.25 | 5.3 |
| 16 | 0.995 | yes | 6.2 | 5.35 |
| 20 | 0.575 | no | 5.7 | 5.0 |
| 20 | 0.575 | yes | 5.1 | 4.65 |
| 20 | 0.995 | no | 5.45 | 4.75 |
| 20 | 0.995 | yes | 5.4 | 4.95 |
| 24 | 0.575 | no | 4.95 | 4.0 |
| 24 | 0.575 | yes | 4.55 | 3.85 |
| 24 | 0.995 | no | 4.75 | 3.8 |
| 24 | 0.995 | yes | 4.4 | 3.7 |
| 28 | 0.575 | no | 3.65 | 2.35 |
| 28 | 0.575 | yes | 3.2 | 2.15 |
| 28 | 0.995 | no | 3.85 | 2.6 |
| 28 | 0.995 | yes | 3.5 | 2.45 |

With floating taps (nfloat 4–6) the 28 dB set gains about +0.2 to +0.6 dB at 12 mm and about +0.2 to
+0.5 dB at 32 mm, and stays below 3 dB at 32 mm. The 20-tap panels on the same slide gain more (1.5 to
2.5 dB) from floating taps. heck_3ck_01_1118 and heck_3ck_02_0119 (COM 2.51) hold only charts and were
not read off.

## How the sources agree, and what to calibrate against
- 28dB_0p575m_more_isi with the late KR configuration (12 fixed + 3×3 floating, 40 UI): about 2.6–2.85 dB
  at 31/29 mm (Ran 2.76: ≈2.65; Wu 2.95: 2.85) and about 3.4–3.5 dB at 12 mm (Ran ≈3.42; Mellitz 3.5).
  The worse case is the 31 mm package.
- 16dB_0p575m_more_isi: 5.75 dB (COM 2.95, D1.3), 5.8–5.9 dB (COM 2.7, 31/29 mm), ≈5.9 at Rx 29 mm
  (Healey). This is a stable target.
- 28dB_0p575m: 3.02–3.09 dB (COM 2.7, 31/29 mm), ≈3.08 dB (Healey, D1.1).
- Recommended calibration targets: Wu's D1.3/COM 2.95 numbers, which come with a full config
  screenshot (slide 21). Run both z_p cases and compare the minimum against them. Then use Ran's
  per-package read-off to check that the 12 mm case lands near 3.4 dB.

## Pass threshold (3 dB)
- Every KR configuration sheet sets "COM Pass threshold = 3 dB". Examples: wu_3ck_02_1020 slide 21,
  mellitz_3ck_adhoc_01a_030420 slide 27, ran_3ck_adhoc_01_021920 slide 6, li_3ck_01a_0719 slide 4.
- The task force's own criterion "% channels meeting 3 dB COM" appears in heck_3ck_01_0519 slide 3 and
  heck_3ck_01b_0719 slides 15–16.
- The published standard, IEEE Std 802.3ck-2022, §163.10 (channel COM ≥ 3 dB, with Table 163-10
  parameters), was not opened here. That clause and table number are from memory and **unverified**.

## Did the final KR COM configuration use floating DFE taps? Yes, through the late drafts
- Adopted baseline, July 2019 (walker_3ck_01d_0719, slide "COM Reference Rx DFE"): N_b=12 fixed, N_bg=3
  groups × N_bf=3 taps, N_f=40 UI span, Bmaxg=0.2 at adoption. Group recommendation in
  heck_3ck_01b_0719: "12 fixed taps, 3 banks of 3 or 4 floating taps with 40UI span".
- By November 2019 bmaxg was 0.05 (kasapi_3ck_01_1119 slide 9). Kasapi proposed the tail RSS constraint,
  which became B_float_RSS_MAX=0.02 from N_tail_start=25 UI. That constraint is in the D1.1 sheet
  (Mar 2020, Mellitz) and the D1.3 sheet (Oct 2020, Wu).
- Draft 3.0 (Jan 2022, dawe_3ck_05_0122): "taps 13 to 40 … bgmax 0.05 … protected from bad taps 25-40 by
  the tail RSS limit". That deck quotes the CR table (162-19); KR used the same structure in all the
  sheets above. The final published Table 163-10 values were not checked directly.
- Config file name cited for the critical channels with COM 2.75:
  `config_com_ieee8023_93a=3ck_KR_mellitz_01_100219.xls` (kasapi_3ck_01_1119 slide 6). The COM tool
  zips on the tools page (COM2p50 … COM3p70) contain the KR sheets. They were not downloaded (PDFs only).

## Leads not followed (by the PDFs-only rule)
- Credo "spreadsheet database" of COM for all 115 KR/CR channels, including Heck channels 20–35, all
  16 variants: https://www.ieee802.org/3/ck/public/19_01/sun_3ck_02a_0119.zip (12 MB) and
  https://www.ieee802.org/3/ck/public/adhoc/dec12_18/hidaka_3ck_adhoc_02_121218.zip (4 MB). These are
  results spreadsheets, not channel files. They use COM 2.57 with local changes (24 taps, bmax 0.3,
  full grid search) and the **pre-erratum** file set, so the 0.995 m entries there carry the wrong names.
- heck_3ck_01_0519 says "COM spreadsheet is included in backup slides" for 107 channels; the backup
  holds only screenshots of templates, not per-channel values.
- kasapi_3ck_01_1119 slide 16 plots COM for all study-group channels at both packages, sorted but not
  labelled, so it cannot be used per channel.

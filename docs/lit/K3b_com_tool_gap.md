# K3b: why PyChOpMarg (PRZF path) reads 1.5–2 dB below MATLAB COM on the 802.3ck KR channels

Working notes, written as results arrive (2026-12-10/11). Tool: PyChOpMarg 3.4.0 (unedited), configuration
`tools/exp40_com_config.py`. Reference implementation: `com_ieee8023_93a_370.m` (COM 3.70), read but not run.
All COM numbers below are `[sim]` (PyChOpMarg 3.4.0, fixed 12-tap DFE unless stated); published values are in
`K3b_com_references.md`.

## Cause 1 (main): the cursor (sampling point) rule in `loc_curs()`

**PyChOpMarg** `utility/probability.py:159-223` (`loc_curs`): it scans ±1 UI around the pulse peak, computes the
Mueller-Muller residual `|h(-1) - (h(1) - b1*h(0))|`, and treats every sample with residual `< eps` as an "exact"
solution, where `eps = 0.001` is an **absolute 1 mV** (line 161, 210). It then returns the *last* "exact" sample
at or before the peak (line 216-218). The equalised KR pulse has h(0) of about 10 mV at 28 dB loss, so "within
1 mV" is a band about 10 % of the cursor wide. The function therefore walks the sampling point as late as it can
while the first pre-cursor stays just under 1 mV: it systematically leaves a first pre-cursor of up to 1 mV
(8 % of h(0) at 28 dB, about 3 % at 16 dB) that no equaliser setting can remove, because the rule re-creates it
for every Tx FFE/CTLE candidate. This explains why the gap grows with loss (1 mV is a larger share of a
smaller cursor) and why ISI dominated our sigma breakdown.

**MATLAB** `cursor_sample_index()` (lines 2948-3023): `zxi` = last upward crossing of 1 % of the peak within
4 UI before the peak; then over `zxi + (0 : 2*M)` it takes the **minimum** of
`|h(t-T) - max(h(t+T) - b_max(1)*h(t), 0)|` (line 3018-3023). No tolerance band, no "latest sample" preference.
A candidate with no such crossing is skipped (`no_zero_crossing`, line 6083).

Evidence (28dB_0p575m, 31/29 mm package, at our stored optimum c(-2)=0.04, c(-1)=-0.22, g_DC=-15, g_DC2=-3):
PyChOpMarg's cursor sits at sample 10315 with h(-1)/h(0) = +0.083 (0.83 mV, just under the 1 mV band); pre-cursor
ISI is 0.0077·h0² of a total 0.0088·h0² (fixed DFE residual is zero, taps 13-40 give 0.0006, beyond 40 UI 0.0005).

Re-running the full EQ search with MATLAB's rule substituted for `loc_curs` (nothing else changed):

| Channel, package | before | MATLAB cursor rule | published |
|---|---|---|---|
| 28dB_0p575m, 31/29 mm | 1.06 | 2.36 (FOM 11.36 → 13.74 dB; sigma_ISI 0.70 → 0.26 mV; EQ moves to c(-3)=-0.02, c(-2)=0.08, c(-1)=-0.26) | 3.07 (COM 2.7, 24 fixed taps) |

(Full before/after table at the end.)

## Cause 2 (small): receiver package segment order

**PyChOpMarg** `com.py` `_pkg_models()` (the `rslt = (...)` tuple, Rx entry): `C_p`, then `tline(zp_rx, True)`,
then the flipped die. `tline()` cascades the segments in the transmitter's order (long 87.5 ohm segment first,
1.8 mm 92.5 ohm segment second) and is not flipped, so at the receiver the 1.8 mm segment sits next to the die.
**MATLAB** `make_full_pkg('RX', ...)` (line 5489) builds the receiver package exactly like the transmitter's
(die, long segment, 1.8 mm segment, C_p) and `s21_pkg_tester` (line 9861) attaches it fully flipped
(`combines4p(s11, s12, s21, s22, s22in, s21in, s12in, s11in)`), so the 1.8 mm segment is at the ball side.
(With two segments MATLAB pads to four: lines 8511-8523 add two zero-length 100 ohm segments, which are transparent.)
Effect at fixed EQ (28dB_0p575m, 31/29 mm): FOM +0.06 dB, COM +0.07 dB.

## Cause 3 (small): MATLAB cuts the Gaussian noise PDF at the DER_0 quantile

**MATLAB** `Create_Noise_PDF` (lines 1210-1215): `NS.ber_q = sqrt(2)*erfcinv(2*param.specBER)` (3.72 for 1e-4) and
`NS.gaussian_noise_pdf = normal_dist(NS.sigma_G, NS.ber_q, delta_y)`; `normal_dist` (line 5697) spans only
`+/- nsigma*sigma` and renormalises. **PyChOpMarg** `calc_noise` builds `pG` on the whole grid (support + 10 sigma).
The standard's equation is the full Gaussian, but every published MATLAB value contains the cut-off, which lowers
A_ni. Effect at fixed EQ (same case): COM +0.08 dB.

All three together at that fixed EQ: 2.36 -> 2.52 dB (fixed 12 taps).

## Cause 4 (large at low loss and with the long package): no floating DFE taps
The sheet has N_bg=3 groups of N_bf=3 floating taps within N_f=40 UI (bmaxg 0.05, tail RSS 0.02 from tap 25).
PyChOpMarg's PRZF path has none, and our "fixed12" variant dropped them as a "conservative bound". The bound is
not small: the 31 mm package's own round trip (2 x 32.8 mm x 6.141 ps/mm = 403 ps = 21 UI) puts a reflection at
taps 19-25, outside the 12 fixed taps but inside the floating span, while the 12 mm package's round trip (9 UI)
falls inside the fixed taps. That is why our package-case penalty (1.3-1.6 dB) was larger than Ran's (0.8 dB).
Evidence, 16dB_0p575m_more_isi at 31/29 mm with causes 1-3 fixed, EQ c(-3)=-0.02, c(-2)=0.08, c(-1)=-0.26,
g_DC=-5, g_DC2=-2: post-cursors 19-25 are +0.020, +0.023, -0.013, -0.013, +0.014, +0.008, +0.007 of h(0);
ISI power is 0.0003 h0^2 from pre-cursors, 0.0017 from taps 13-40, 0.0010 beyond 40 UI. The floating groups land
on taps 19-21, 22-24 and 38-40 and take sigma_ISI from 1.24 to 0.85 mV: COM 4.21 -> 5.75 dB at the same EQ.
At 28 dB the cursor rule dominated instead (cause 1), and floating taps add 0.36 dB (2.52 -> 2.88).
The package round trip is not the only source: on the more-ISI 16 dB channel floating taps also add 1.25 dB at
12 mm (5.10 -> 6.35), from the channel's own reflections beyond 12 UI; at 28 dB, 12 mm they add 0.16 dB.

`tools/exp40_com_config_fix.py` adds floating taps (`kr1_float()`) the way MATLAB `floatingDFE()` (3498),
`findbankloc()` (3326), `applyDFEbk()` (2428) and the tail-RSS block of `optimize_fom` (6214-6230) do: groups
placed one at a time where they remove the most ISI power, per EQ candidate, and the winner's per-tap bounds
reused for the final COM (`param.use_bmax`, line 413).

## Checked and found equal (ruled out)
- Package build, transmitter side: C_d, L_s, C_b, two line segments with rho = (Z_c - 2 R_0)/(Z_c + 2 R_0),
  C_p; `make_pkg` (5646), `synth_tline` (10333) vs `sDieLadderSegment`, `sLseries`, `sCshunt`, `sPkgTline`. Same formulas,
  same reference impedance handling (single-ended values, differential S-parameters at 100 ohm; no z0 mismatch
  is inserted in the cascade: channel and package networks both carry z0 = 100).
- Termination: R_d = R_0 = 50, so gamma = 0 in both; (93A-18) is the same expression.
- Transmitter rise-time filter: FORCE_TR=1 sets T_r_filter_type=1, T_r_meas_point=0 (lines 8638-8640), giving
  `exp(-2 (pi f T_r / 1.6832)^2)` times a pure delay (line 9852). PyChOpMarg `calc_Ht` is the same magnitude.
- Receiver noise filter: 4th-order Butterworth at f_r f_b in both (`Butterworth_Filter` 849 vs `calc_Hr`).
- CTLE (93A-22) and its low-frequency stage: same (`optimize_fom` 5880-5912 vs `calc_Hctle`).
- Frequency-to-time conversion: PyChOpMarg's "vtf" path mirrors `s21_to_impulse_DC` (9895) and `interp_Sparam`,
  including the 1e-3 impulse-response truncation. The sheet's `Tukey_Window = 1` is used only for TDR/ERL (4365).
- A_v scaling, A_s = R_LM h(0)/(L-1), sigma_TX = h(0) 10^(-SNR_TX/20), sigma_X^2 = (L^2-1)/(3 (L-1)^2): same.
- Jitter: FOM uses sqrt(A_DD^2 + sigma_RJ^2) sigma_X |h_J| in both (line 6278); the final COM uses Gaussian sigma_RJ
  plus a dual-Dirac PDF from A_DD h_J in both (lines 1205, 1225).
- sigma_N: eta_0 * sum |H_r H_ctf|^2 df in both. MATLAB integrates over the channel file's axis (to 60 GHz for the
  Heck files), PyChOpMarg to 850 GHz; the Butterworth filter makes the difference negligible (< 1 %).
- ISI in the FOM: MATLAB sums all pre-cursors (line 6262: `norm([precursors; excess_dfe_cursors; far_cursors])`),
  which confirms the `n_pre = 40` adaptation already in `exp40_com_config.py`.
- DFE bounds: `dfe_clipper` applies b_min literally, as assumed.
- Final PDF: thru ISI at the cursor phase over all UI, each aggressor at its worst phase, samples below
  delta_y = min(A_s/1000, 10 uV) dropped, A_ni at the first CDF bin above DER_0: same in both.
- Tx FFE: three-post-tap padding puts c(0) in the right place (`np.insert(bs, -3, b0)`); the `_NoFFE` stand-in only
  skips the Rx FFE stage. Neither mis-shapes the pulse.
- Local search rule and loop order (g_DC, g_DC2, c(-3), c(-2), c(-1), c(1), ascending values): same as lines 6019-6031.

## Differences seen but not corrected
- Crosstalk in the FOM: MATLAB uses a frequency-domain integral up to f_b (`get_xtlk_noise`, 5106), PyChOpMarg the
  time-domain worst-phase RSS of (93A-33). Crosstalk is small on these channels (sigma_XT about 0.19 mV against
  sigma_N 0.34 mV at 28 dB), so this can only shift the chosen EQ slightly. The final COM uses PDFs in both.
- MATLAB's `loc_curs` equivalent uses b_max(1) only; PyChOpMarg also clipped at b_min(1). Moot after cause 1 is fixed.
- Whether the local search finds the global optimum was not tested (a full grid is about an hour per case here).

## Result: before and after, against published values
"Before" = `exp40_com_config.py`, fixed 12 taps (results/EXP40/com). "After" = `exp40_com_config_fix.py` with all
three corrections; "fixed12" keeps 12 fixed taps, "float" is the sheet's 12 fixed + 3x3 floating
(results/EXP40/com_fix, one JSON per channel, package case and DFE variant). All `[sim]`, COM in dB.

| Channel | Package | Before | After, fixed12 | After, float | Published |
|---|---|---|---|---|---|
| 28dB_0p575m (IL 29.0) | 31/29 mm | 1.06 | 2.52 | **2.88** | 3.07 (COM 2.7, Li; 24 fixed or 12+float); ~3.08 (Healey, D1.1) |
| 28dB_0p575m | 12 mm | 2.55 | 3.76 | **3.92** | none tabulated |
| 16dB_0p575m_more_isi (IL 15.2) | 31/29 mm | 4.13 | 4.21 | **5.75** | 5.75 (COM 2.95, Wu); 5.78-5.92 (Li); ~5.87 (Healey) |
| 16dB_0p575m_more_isi | 12 mm | 5.06 | 5.10 | **6.35** | ~6.0 at Rx 15 mm (Healey, Tx 31 mm); 5.61 (COM 2.60, Johnston, other config) |
| 28dB_0p575m_more_isi (IL 28.8) | 31/29 mm | 0.77 | not run | **2.53** | 2.85 (COM 2.95, Wu; package case not stated); ~2.65 (COM 2.76, Ran) |
| 28dB_0p575m_more_isi | 12 mm | 2.10 | not run | **3.62** | ~3.42 (Ran); 3.5 (Mellitz) |

Worst-of-both-packages COM, after (float): 2.88 / 5.75 / 2.53 against 3.07 / 5.75 / 2.85 published. The gap of
1.5-2 dB is down to 0.0 dB at 16 dB loss and -0.2 to -0.3 dB at 28 dB loss with the 31/29 mm package; at 12 mm
the 28 dB more-ISI value is 0.1-0.2 dB *above* the two published read-offs, so no one-signed offset remains.
Chosen EQ (float): c(-3)=-0.02, c(-2)=0.08, c(-1)=-0.26 (-0.24 for 16 dB at 12 mm), c(1)=0 (-0.06 for 16 dB at 12 mm);
g_DC/g_DC2 = -15/-3 (28dB, 31 mm), -12/-3 (28dB, 12 mm), -5/-2 and -1/-2 (16dB), -14/-4 and -11/-3 (28dB more-ISI).

Share of each cause (28dB_0p575m, 31/29 mm): cursor rule +1.30 dB; receiver package order +0.07; Gaussian cut-off
+0.08 to +0.11; floating taps +0.36. For 16dB_0p575m_more_isi, 31/29 mm: causes 1-3 together +0.08; floating taps
+1.54. Without the Gaussian cut-off the float results would be 0.03-0.11 dB lower (`com_db_full_gaussian` in each JSON).

## Residual and what is not verified
- The remaining -0.2 to -0.3 dB at 28 dB, 31/29 mm is within the spread between published COM versions (2.65 to
  2.85 for the same channel between COM 2.76 and 2.95), and the published values use older sheets (for example
  Li: b_max(2..)=0.3, bmaxg=0.1, 30 mm). No MATLAB run of COM 3.70 with this exact D3.1 sheet exists to compare with,
  so agreement closer than about 0.3 dB cannot be claimed.
- Not corrected: MATLAB's frequency-domain crosstalk term in the FOM (see below), which may move the chosen CTLE
  by a step. Not tested: whether the local search (both tools use it) finds the global optimum.
- The floating-tap code was checked only by its result (bounded by the fixed-12 value below and consistent with the
  earlier 40-tap bound) and by reading the chosen tap positions; it has no independent reference.
- `exp40_com_config.py`, `exp40_com.py` and the installed package are unchanged. The cursor rule is swapped into
  `pychopmarg.com.loc_curs` only for the duration of each `calc_fom`/`calc_noise` call of a fix instance.

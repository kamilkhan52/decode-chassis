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

(more rows below as they finish)

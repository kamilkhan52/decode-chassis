"""EXP40: corrections that bring PyChOpMarg 3.4.0's PRZF (Annex 93A) path into line with MATLAB COM 3.70.

Use alongside `exp40_com_config.py` (same parameters; nothing there or in the installed package is edited):

    from exp40_com_config import kr1
    from exp40_com_config_fix import make_com_fix
    c = make_com_fix(kr1("fixed12"), channels, n_procs=1)
    com = c(opt_mode=OptMode.PRZF)

Three differences from MATLAB COM 3.70 (`com_ieee8023_93a_370.m`) are corrected, each switchable by a class flag.
Diagnosis and test numbers: docs/lit/K3b_com_tool_gap.md.

1. MATLAB_CURSOR (the main one). PyChOpMarg's `loc_curs()` (utility/probability.py:159) calls any sample whose
   Mueller-Muller residual is below an ABSOLUTE 1 mV an "exact" solution and returns the latest such sample before
   the pulse peak. A KR pulse has a 3-10 mV cursor at these losses, so the sampling point is pushed late until the
   first pre-cursor is just under 1 mV: an irreducible pre-cursor ISI of up to 10 % of the cursor. MATLAB's
   `cursor_sample_index()` (line 2948) takes, over 2 UI after the last upward crossing of 1 % of the peak, the
   sample that minimises |h(t-T) - max(h(t+T) - b_max(1) h(t), 0)|, and skips an EQ candidate with no such crossing.
2. RX_PKG_ORDER. PyChOpMarg's receiver package (com.py `_pkg_models`) cascades C_p, the two line segments in the
   transmitter's order (long 87.5 ohm, then 1.8 mm 92.5 ohm), and the die. MATLAB builds the receiver package like
   the transmitter's and flips the whole of it (`s21_pkg_tester`, line 9861: combines4p(..., s22in, s21in, s12in,
   s11in)), so the 1.8 mm segment sits at the ball (C_p) side.
3. CREST_FACTOR. MATLAB's Gaussian noise PDF is cut off at +/- Q sigma_G with Q = sqrt(2) erfcinv(2 DER_0)
   (`normal_dist(NS.sigma_G, NS.ber_q, ...)`, lines 1210-1215 and 5697; 3.72 sigma at DER_0 = 1e-4) and
   renormalised. PyChOpMarg keeps the full Gaussian tail (com.py calc_noise, `pG`), which is the equation in the
   standard, but the published MATLAB numbers contain the cut-off.

Also added (not a PyChOpMarg defect, a missing feature): the sheet's floating DFE taps, `kr1_float()`. MATLAB
`floatingDFE()` (line 3498) places N_bg=3 groups of N_bf=3 consecutive taps within taps 13..N_f=40, one group at a
time at the position that removes the most ISI power with |b| <= bmaxg=0.05 (`findbankloc`, line 3326), then
scales taps 25..40 so that their RSS is at most B_float_RSS_MAX=0.02 (optimize_fom, lines 6214-6224). Here the
figure of merit is first computed with taps 13-40 at zero, then the ISI term is reduced by what the floating taps
remove; the winner's per-tap bounds are used for the final COM, as MATLAB does (`param.use_bmax`).
"""
from __future__ import annotations

import numpy as np
import skrf as rf
from scipy.special import erfcinv

import pychopmarg.com as _pc
from pychopmarg.utility import sPkgTline, sdd_21
from dataclasses import replace
from exp40_com_config import _KRCOM, _NoFFE, kr1, DFE_MAX, DFE_MIN

N_B, N_BG, N_BF, N_F, BMAXG, B_FLOAT_RSS_MAX, N_TAIL_START = 12, 3, 3, 40, 0.05, 0.02, 25


def kr1_float():
    """KR1 parameters as the sheet gives them: 12 fixed DFE taps plus 3 groups of 3 floating taps within 40 UI.
    Taps 13-40 are given zero bounds here; `_KRCOMFix` (FLOATING) places the groups per EQ candidate."""
    z = [0.0] * (N_F - N_B)
    return replace(kr1("fixed12"), dfe_min=np.array(list(DFE_MIN) + z), dfe_max=np.array(list(DFE_MAX) + z))


def floating_bounds(post, h0):
    """MATLAB `floatingDFE()` + tail RSS limit. `post[k-1]` is post-cursor k (V), `h0` the cursor (V).
    Returns (bmax, bmin) for taps N_B+1..N_F, as fractions of the cursor."""
    h = np.array(post[N_B:N_F], dtype=float)          # taps 13..40
    href = h.copy()
    b = np.zeros(len(h))
    for _ in range(N_BG):
        h0n = abs(href)
        h1n = np.maximum(0.0, h0n - BMAXG * h0)
        gain = np.convolve(h0n**2 - h1n**2, np.ones(N_BF), mode="valid")   # ISI power removed, per start position
        i = int(np.argmax(gain))
        b[i:i + N_BF] = BMAXG
        href[i:i + N_BF] = 0.0
    taps = np.clip(h / h0, -b, b)
    k0 = N_TAIL_START - N_B - 1                        # index of tap 25
    tail_rss = float(np.linalg.norm(taps[k0:]))
    bmax, bmin = b.copy(), -b
    if tail_rss >= B_FLOAT_RSS_MAX and tail_rss > 0:
        lim = B_FLOAT_RSS_MAX * abs(taps[k0:]) / tail_rss
        bmax[k0:], bmin[k0:] = lim, -lim
    return bmax, bmin

_ORIG_LOC_CURS = _pc.loc_curs


class _NoZeroCrossing(Exception):
    "MATLAB's `no_zero_crossing`: the EQ candidate is skipped."


def matlab_cursor(pulse_resp, nspui, dfe_max, dfe_min=None, **_kw) -> int:
    """MATLAB COM 3.70 `cursor_sample_index()` (Mueller-Muller with the first DFE tap at its maximum)."""
    sbr = pulse_resp
    pk = int(np.argmax(sbr))
    mx = sbr[pk]
    s0 = max(0, pk - 4 * nspui)
    z = np.nonzero(np.diff(np.sign(sbr[s0:pk + 1] - 0.01 * mx)) >= 1)[0]
    if not len(z):
        raise _NoZeroCrossing()
    zxi = int(z[-1]) + s0
    rng = zxi + np.arange(0, 2 * nspui + 1)
    rng = rng[(rng >= nspui) & (rng < len(sbr) - nspui)]
    if not len(rng):
        raise _NoZeroCrossing()
    b1max = dfe_max[0] if len(dfe_max) else 0.0
    metric = abs(sbr[rng - nspui] - np.maximum(sbr[rng + nspui] - b1max * sbr[rng], 0.0))
    return int(rng[int(np.argmin(metric))])


class _KRCOMFix(_KRCOM):
    MATLAB_CURSOR = True
    RX_PKG_ORDER = True
    CREST_FACTOR = True
    FLOATING = True     # active only when the parameters carry N_F DFE taps (kr1_float())

    # 1. cursor rule (swapped in only for the duration of this instance's calls)
    def _with_cursor(self, fn, *args, **kw):
        if not self.MATLAB_CURSOR:
            return fn(*args, **kw)
        _pc.loc_curs = matlab_cursor
        try:
            return fn(*args, **kw)
        finally:
            _pc.loc_curs = _ORIG_LOC_CURS

    def _floating(self) -> bool:
        "Floating taps apply only to `kr1_float()`-style parameters: N_F taps, with taps 13..N_F bounded at zero."
        cp = self.com_params
        return bool(self.FLOATING and len(cp.dfe_max) == N_F
                    and not np.any(cp.dfe_max[N_B:]) and not np.any(cp.dfe_min[N_B:]))

    def calc_fom(self, *args, **kw):
        try:
            fom = self._with_cursor(super().calc_fom, *args, **kw)
        except _NoZeroCrossing:
            return -1000.0  # never the best: opt_eq() keeps a candidate only if its FOM beats the best so far
        if not self._floating():
            return fom
        # Floating taps: taps 13-40 were left uncancelled above; remove what the floating groups take out.
        f = self.fom_rslts
        cp = self.com_params
        n_pre = self.N_PRE_FOM
        prs = f["pr_samps"]
        h0 = prs[n_pre]
        post = np.zeros(N_F)
        avail = prs[n_pre + 1:n_pre + 1 + N_F]
        post[:len(avail)] = avail
        bmax, bmin = floating_bounds(post, h0)
        h = post[N_B:]
        taps = np.clip(h / h0, bmin, bmax)
        varX = (cp.L**2 - 1) / (3 * (cp.L - 1)**2)
        varISI = f["varISI"] - varX * float((h**2).sum() - ((h - taps * h0)**2).sum())
        f["varISI"] = varISI
        f["dfe_tap_weights"] = np.concatenate([np.asarray(f["dfe_tap_weights"])[:N_B], taps])
        f["use_bmax"] = np.concatenate([np.asarray(cp.dfe_max)[:N_B], bmax])
        f["use_bmin"] = np.concatenate([np.asarray(cp.dfe_min)[:N_B], bmin])
        return float(10 * np.log10(f["As"]**2 / (f["varTx"] + varISI + f["varJ"] + f["varXT"] + f["varN"])))

    # 2. receiver package: whole package flipped, as MATLAB
    def _pkg_models(self, freqs):
        rslt = super()._pkg_models(freqs)
        cp = self.com_params
        if not self.RX_PKG_ORDER or self.use_devices or cp.include_pcb:
            return rslt
        z_c = cp.z_c_rx if cp.z_c_rx is not None else cp.z_c
        tl = sPkgTline(freqs, cp.R_0, cp.a1, cp.a2, cp.tau, cp.gamma0, list(zip(z_c, cp.zp_rx))[::-1])
        cp_rx = cp.C_p[min(1, len(cp.C_p) - 1)]
        se = rf.network.cascade_list([self.sC(cp_rx / 1e9, freqs), tl, self.sDie(True, freqs)])
        rx = sdd_21(rf.network.concat_ports([se, se], port_order='first'))
        return (rslt[0], rslt[1], rslt[2], rx)

    # 3. Gaussian noise PDF cut off at +/- Q sigma_G, as MATLAB
    def calc_noise(self, cursor_ix=None):
        if self._floating() and "use_bmax" in self.fom_rslts:   # the winner's per-tap bounds, as MATLAB
            keep = self.com_params
            self.com_params = replace(keep, dfe_max=self.fom_rslts["use_bmax"], dfe_min=self.fom_rslts["use_bmin"])
            try:
                As, Ani, cursor_ix = self._with_cursor(super().calc_noise, cursor_ix)
            finally:
                self.com_params = keep
        else:
            As, Ani, cursor_ix = self._with_cursor(super().calc_noise, cursor_ix)
        if not self.CREST_FACTOR:
            return As, Ani, cursor_ix
        r = self.com_rslts
        y = r["y"]
        ystep = y[1] - y[0]
        sig = float(r["sigma_G"])
        q = np.sqrt(2) * erfcinv(2 * self.com_params.DER_0)
        pG = np.exp(-y**2 / (2 * sig**2))
        pG[abs(y) > round(q * sig / ystep) * ystep + ystep / 2] = 0.0
        pG /= pG.sum()
        pN = _pc._conv_pmfs(pG, r["pJ"])
        py = _pc._conv_pmfs(_pc._conv_pmfs(_pc._conv_pmfs(r["pISI"], pN), r["pXT"]), r["pQ"])
        Py = np.cumsum(py)
        Py /= Py[-1]
        r["Ani_full_gaussian"] = Ani
        Ani = float(-y[np.where(Py >= self.com_params.DER_0)[0][0]])
        r.update(Ani=Ani, pG=pG, pN=pN, py=py, Py=Py)
        return As, Ani, cursor_ix


def make_com_fix(params, channels, n_procs: int = 1, cursor: bool = True, rx_pkg: bool = True, crest: bool = True,
                 floating: bool = True):
    """As `exp40_com_config.make_com()`, with the MATLAB-parity corrections (each can be turned off).
    Pass `kr1_float()` as `params` for the sheet's floating DFE taps; `kr1("fixed12")` / `kr1("tail40")` work as before."""
    cls = type("_KRCOMFixVariant", (_KRCOMFix,), dict(MATLAB_CURSOR=cursor, RX_PKG_ORDER=rx_pkg, CREST_FACTOR=crest,
                                                      FLOATING=floating))
    c = cls(params, channels)
    c.null_rx_ffe = _NoFFE()
    c.rx_taps = c.null_rx_ffe
    c.n_procs = n_procs
    return c

"""EXP40: IEEE 802.3ck 100GBASE-KR1 COM parameters for PyChOpMarg.

Transcribed from the task force's own COM 3.70 configuration sheet
`config_com_ieee8023_93a=3ck_d3p1_KR_11_30_21.xlsx` (Mellitz, 802.3ck ad hoc 2022-03-23, public:
https://www.ieee802.org/3/ck/public/tools/tools/mellitz_3ck_adhoc_01_032322_COM3p70.zip).

Two deliberate differences, both reported as bounds (PyChOpMarg has no floating DFE taps):
- "fixed12": 12 fixed DFE taps only, floating taps dropped (N_bg=3 groups of N_bf=3 within N_f=40 UI, |b|<=0.05).
  Less equalisation than the sheet: a conservative bound.
- "tail40": 40 fixed DFE taps, taps 13-40 bounded at +/-0.05 (the floating-tap bound) with no RSS limit. More
  equalisation than the sheet: an optimistic bound.
"""
from dataclasses import replace
import numpy as np
from pychopmarg.config.template import COMParams
from pychopmarg.config.ieee_8023dj import IEEE_8023dj

# gamma0: the sheet gives 0; PyChOpMarg requires >= 1e-7 /mm (adds 3e-5 dB over 31 mm).
# No Rx FFE in KR1: use make_com(), which empties PyChOpMarg's null Rx FFE so no FFE stage is applied.
FB = 53.125
DFE_MAX = [0.85, 0.3] + [0.2] * 5 + [0.1] * 5          # b_max(1), b_max(2..12)
DFE_MIN = [0.3, 0.05] + [-0.03] * 10                   # b_min(1), b_min(2..12), as the sheet gives them


def kr1(dfe: str = "fixed12") -> COMParams:
    dmax, dmin = list(DFE_MAX), list(DFE_MIN)
    if dfe == "tail40":
        dmax += [0.05] * 28
        dmin += [-0.05] * 28
    elif dfe != "fixed12":
        raise ValueError(dfe)
    p = replace(
        IEEE_8023dj,
        fb=FB, fstep=0.01, L=4, M=32, DER_0=1e-4, T_r=0.0075, RLM=0.95,
        A_v=0.413, A_fe=0.413, A_ne=0.608, R_0=50.0,
        A_DD=0.02, SNR_TX=33.0, eta_0=8.2e-9, sigma_Rj=0.01,
        f_z=21.25, f_p1=21.25, f_p2=53.125, f_LF=0.6640625, f_p3=None,
        g_DC=[float(n) for n in range(-20, 1)], g_DC2=[float(n) for n in range(-6, 1)],  # MATLAB order, [-20:1:0] and [-6:1:0]
        # c(-3), c(-2), c(-1), c(1), c(2), c(3): PyChOpMarg's Tx FFE always has three post-cursor taps (Htx calls
        # calc_Hffe with n_post=3), so KR1's single post-cursor tap is padded with two fixed zero taps.
        tx_taps_min=[-0.06, 0.0, -0.34, -0.2, 0.0, 0.0], tx_taps_max=[0.0, 0.12, 0.0, 0.0, 0.0, 0.0],
        tx_taps_step=[0.02, 0.02, 0.02, 0.02, 0.0, 0.0], c0_min=0.54,
        f_r=0.75, dfe_min=np.array(dmin), dfe_max=np.array(dmax),
        rx_taps_min=np.array([]), rx_taps_max=np.array([]), dw=0, Nfix=None, Nwg=0, Nwf=0,
        R_d=np.array([50.0, 50.0]), C_d=[1.2e-4, 1.2e-4], C_b=[0.3e-4, 0.3e-4], C_p=[0.87e-4, 0.87e-4],
        L_s=[0.12, 0.12], z_c=[87.5, 92.5], z_p=[12.0, 31.0], z_pB=1.8,
        gamma0=1e-7, a1=9.909e-4, a2=2.772e-4, tau=6.141e-3,
        zp_tx=[12.0, 1.8], zp_rx=[12.0, 1.8], zp_next=[12.0, 1.8], zp_fext=[12.0, 1.8],
        zp_cases=[dict(zp_tx=[12.0, 1.8], zp_rx=[12.0, 1.8], zp_next=[12.0, 1.8], zp_fext=[12.0, 1.8]),
                  dict(zp_tx=[31.0, 1.8], zp_rx=[29.0, 1.8], zp_next=[29.0, 1.8], zp_fext=[31.0, 1.8])],
        local_search=2, N_qb=0, mlsd=False, include_pcb=0)
    return p


class _NoFFE(np.ndarray):
    """An empty tap vector (so PyChOpMarg's H() applies no Rx FFE) whose scalar index reads 1.0 (so opt_eq()'s
    cursor-tap normalisation is a no-op)."""
    def __new__(cls):
        return np.zeros(0).view(cls)

    def __getitem__(self, ix):
        if isinstance(ix, (int, np.integer)):
            return 1.0
        return super().__getitem__(ix)


from pychopmarg.com import COM as _COM  # noqa: E402


class _KRCOM(_COM):
    """PyChOpMarg's PRZF figure of merit keeps only `dw` pre-cursor ISI samples (`n_pre` defaults to the Rx FFE's
    pre-cursor tap count). With no Rx FFE that is zero, so the EQ search ignores pre-cursor ISI while the final COM
    (calc_noise, 93A-31/178A-42) counts all of it. Annex 93A sums ISI over every UI, so the FOM is given the same:
    n_pre = 40 UI (pr_samps is zero-padded when the cursor is closer to the start)."""
    N_PRE_FOM = 40

    def calc_fom(self, *args, n_pre=None, **kw):
        return super().calc_fom(*args, n_pre=n_pre or self.N_PRE_FOM, **kw)


def make_com(params: COMParams, channels, n_procs: int = 4):
    """A PyChOpMarg COM instance for a receiver without Rx FFE (KR1). PyChOpMarg's null Rx FFE is a one-element
    cursor tap, which its length checks reject when there are no Rx FFE taps; an empty one skips the stage."""
    c = _KRCOM(params, channels)
    c.null_rx_ffe = _NoFFE()
    c.rx_taps = c.null_rx_ffe
    c.n_procs = n_procs
    return c

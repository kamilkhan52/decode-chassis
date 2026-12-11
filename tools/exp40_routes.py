"""EXP40: synthesised differential channels for the EXP39 route classes and for the synthesis check (gate S).

Each channel is a cascade of differential two-ports referenced to 100 ohm (PyChOpMarg's convention for
differential networks: S referenced to 2 * R_0), built from public element models:
- transmission lines with the Annex 93A form gamma(f) = a1*(1+j)*sqrt(f) + a2*(1 - j*2/pi*ln f)*f + j*2*pi*tau*f
  (PyChOpMarg's `sPkgTline`), loss scaled to the element's dB at 26.5625 GHz;
- PCB stripline: shape of the 802.3ck COM reference board (a1 = 3.8206e-4, a2 = 9.5909e-5, 0.997 dB/in), half the
  length at 85 ohm and half at 100 ohm on each end, as in the Intel channels' deliberate impedance mismatch;
- via transition: one shunt capacitance sized so the via alone loses the given dB at 26.5625 GHz;
- flyover launch / backplane mate: shunt C, 6 mm of 85 ohm line, shunt C, with C sized to the element's loss;
- 30 AWG twinax: 95 ohm, 4.8 ns/m, 85% of the loss in the skin-effect term.
Losses (dB at 26.5625 GHz) come from docs/lit/K3_routing_sources.md ("sourced") or data/exp39_routing.yaml ("cfg").
"""
from __future__ import annotations

import csv
import glob
from functools import lru_cache
from pathlib import Path

import numpy as np
import skrf as rf
from pychopmarg.utility.sparams import sPkgTline

ROOT = Path(__file__).resolve().parents[1]
HECK = ROOT / "ext" / "exp40-dl"
FN = 26.5625e9
R0 = 50.0
F = np.arange(0, 60e9 + 1, 10e6)     # the Intel files' grid: 0-60 GHz in 10 MHz steps
DB_IN = 1 / 25.4

LOSS = {  # dB at 26.5625 GHz; PCB per mm, twinax per mm, the rest per element
    "sourced": {"pcb": {"low": 0.75 * DB_IN, "mid": 1.0 * DB_IN, "high": 1.3 * DB_IN},
                "twinax": {"low": 6.5e-3, "mid": 7.1e-3, "high": 8.0e-3},
                "launch": {"low": 0.5, "mid": 0.7, "high": 1.0},
                "via": {"low": 0.3, "mid": 0.6, "high": 1.0},
                "mate": {"low": 1.0, "mid": 1.5, "high": 2.5}},
    "cfg": {"pcb": {"low": 35e-3, "mid": 54e-3, "high": 80e-3},
            "twinax": {"low": 7e-3, "mid": 10e-3, "high": 14e-3},
            "launch": {"low": 0.5, "mid": 1.0, "high": 1.6},
            "via": {"low": 0.15, "mid": 0.35, "high": 0.65},
            "mate": {"low": 0.8, "mid": 1.5, "high": 2.2}},
}

# Worst-loss link of each fabric type across both G5 leaders (EXP39 routes.csv; preregistered in EXP40).
ROUTES = {
    "switch": ("gddr7", "switch", "T01C1", "SW1"),
    "fullmesh": ("gddr7", "fullmesh_groups", "T01C1", "T02C4"),
    "torus": ("gddr7", "torus2d", "T01C1", "T03C1"),
    "mesh": ("gddr7", "mesh2d", "T01C1", "T02C1"),
}
SCENARIOS = [("sourced", "low", False), ("sourced", "mid", False), ("sourced", "high", False),
             ("cfg", "mid", False), ("cfg", "high", False),
             ("sourced", "mid", True), ("sourced", "high", True), ("cfg", "high", True)]
# Gate S: Intel channels re-synthesised from their construction (cable length known; PCB length fitted).
SYNTH_CHECK = {"s_heck_16dB_0p575m": ("16dB", "0p575m", 575.0), "s_heck_20dB_0p575m": ("20dB", "0p575m", 575.0),
               "s_heck_28dB_0p575m": ("28dB", "0p575m", 575.0),
               "s_heck_20dB_0p995m_updated": ("20dB", "0p995m_updated", 995.0)}


def job_names() -> list[str]:
    jobs = list(SYNTH_CHECK)
    for r in ROUTES:
        for lset, scen, svc in SCENARIOS:
            jobs.append(f"r_{r}_{lset}_{scen}" + ("_svc" if svc else ""))
    return jobs


# ------------------------------------------------------------------ elements

def _iN() -> int:
    return int(np.argmin(abs(F - FN)))


def tline(length_mm: float, zc: float, a1: float, a2: float, tau: float) -> rf.Network:
    return sPkgTline(F, R0, a1, a2, tau, 1e-7, [(zc, length_mm)])


def _coeffs(db_per_mm: float, skin_frac: float) -> tuple[float, float]:
    """a1, a2 (per mm) giving db_per_mm at 26.5625 GHz with the given share in the sqrt(f) term."""
    np_mm = db_per_mm / 8.686
    fg = FN / 1e9
    return skin_frac * np_mm / np.sqrt(fg), (1 - skin_frac) * np_mm / fg


BOARD_SKIN = (3.8206e-4 * np.sqrt(26.5625)) / (3.8206e-4 * np.sqrt(26.5625) + 9.5909e-5 * 26.5625)


def pcb(length_mm: float, db_per_mm: float) -> rf.Network:
    """Half at 85 ohm, half at 100 ohm (the Intel channels' mismatch)."""
    a1, a2 = _coeffs(db_per_mm, BOARD_SKIN)
    h = length_mm / 2
    return tline(h, 85.0, a1, a2, 5.79e-3) ** tline(h, 100.0, a1, a2, 5.79e-3)


def twinax(length_mm: float, db_per_mm: float) -> rf.Network:
    a1, a2 = _coeffs(db_per_mm, 0.85)
    return tline(length_mm, 95.0, a1, a2, 4.8e-3)


def shunt_c(c_farad: float) -> rf.Network:
    zd = 2 * R0
    y = 1j * 2 * np.pi * F * c_farad
    s11 = -y * zd / (2 + y * zd)
    s21 = 2 / (2 + y * zd)
    return rf.Network(s=np.stack([np.stack([s11, s21], -1), np.stack([s21, s11], -1)], -2), f=F, z0=R0)


def _il(n: rf.Network) -> float:
    return float(-20 * np.log10(abs(n.s[_iN(), 1, 0])))


@lru_cache(maxsize=None)
def via(db: float) -> rf.Network:
    w = 2 * np.pi * FN
    s21 = 10 ** (-db / 20)
    c = (2 / (w * 2 * R0)) * np.sqrt(1 / s21 ** 2 - 1)
    return shunt_c(c)


@lru_cache(maxsize=None)
def connector(db: float) -> rf.Network:
    """Shunt C, 6 mm of 85 ohm line with board-like loss, shunt C; C found by bisection to give `db`."""
    a1, a2 = _coeffs(0.04, BOARD_SKIN)
    body = tline(6.0, 85.0, a1, a2, 5.79e-3)
    lo, hi = 0.0, 1e-12
    for _ in range(60):
        c = (lo + hi) / 2
        n = shunt_c(c) ** body ** shunt_c(c)
        if _il(n) > db:
            hi = c
        else:
            lo = c
    return shunt_c(lo) ** body ** shunt_c(lo)


def build(pcb_mm_each: float, cable_mm: float, L: dict, scen: str, mates: int = 0) -> rf.Network:
    """Tx PCB, via, launch, [mate], twinax, [mate], launch, via, Rx PCB."""
    side = pcb(pcb_mm_each, L["pcb"][scen])
    parts = [side, via(L["via"][scen]), connector(L["launch"][scen])]
    tw = L["twinax"][scen]
    if mates:  # the two rear blind-mate connectors sit at the tray backs: cable split 1/4, 1/2, 1/4
        parts += [twinax(cable_mm / 4, tw), connector(L["mate"][scen]), twinax(cable_mm / 2, tw),
                  connector(L["mate"][scen]), twinax(cable_mm / 4, tw)]
    else:
        parts.append(twinax(cable_mm, tw))
    parts += [connector(L["launch"][scen]), via(L["via"][scen]), pcb(pcb_mm_each, L["pcb"][scen])]
    return rf.network.cascade_list(parts)


# ------------------------------------------------------------------ channel sets

def heck_set(loss: str, variant: str) -> dict:
    d = HECK / f"heck_3ck_01a_1118_cable_BKP_{loss}" / f"Cable_BKP_{loss}_{variant}"
    fs = sorted(glob.glob(str(d / "*.s4p")))
    return {"THRU": [f for f in fs if "thru" in f], "FEXT": [f for f in fs if "Fext" in f],
            "NEXT": [f for f in fs if "Next" in f]}


def heck_il(path: str) -> float:
    from pychopmarg.utility.sparams import sdd_21
    n = sdd_21(rf.Network(path))
    i = int(np.argmin(abs(n.f - FN)))
    return float(-20 * np.log10(abs(n.s[i, 1, 0])))


def fit_pcb(target_db: float, cable_mm: float) -> tuple[float, rf.Network]:
    """PCB length per side (mm) for which the sourced-mid synthesis matches target_db at 26.5625 GHz."""
    L = LOSS["sourced"]
    lo, hi = 0.0, 600.0
    for _ in range(40):
        m = (lo + hi) / 2
        if _il(build(m, cable_mm, L, "mid")) > target_db:
            hi = m
        else:
            lo = m
    return lo, build(lo, cable_mm, L, "mid")


@lru_cache(maxsize=None)
def route_row(name: str) -> dict:
    fam, fab, src, dst = ROUTES[name]
    for r in csv.DictReader(open(ROOT / "results" / "EXP39" / "routes.csv")):
        if (r["family"], r["fabric"], r["src"], r["dst"]) == (fam, fab, src, dst):
            return r
    raise KeyError(name)


def channels(job: str):
    if job in SYNTH_CHECK:
        loss, var, cable = SYNTH_CHECK[job]
        real = heck_set(loss, var)
        target = heck_il(real["THRU"][0])
        each, thru = fit_pcb(target, cable)
        meta = dict(kind="synthesis check", heck=f"{loss}_{var}", heck_il_db=round(target, 3),
                    pcb_mm_each_fitted=round(each, 2), cable_mm=cable, synth_il_db=round(_il(thru), 3))
        return {"THRU": [thru], "FEXT": real["FEXT"], "NEXT": real["NEXT"]}, meta
    _, rname, lset, scen, *rest = job.split("_")
    svc = rest == ["svc"]
    r = route_row(rname)
    L = LOSS[lset]
    cable = float(r["twinax_mm"])
    each = float(r["host_pcb_mm"]) / 2
    mates = 2 if (svc and r["crosses_trays"] == "True") else 0
    thru = build(each, cable, L, scen, mates)
    xt = heck_set("20dB", "0p575m" if cable < 785 else "0p995m_updated")
    meta = dict(kind="route", route=dict(ROUTES=ROUTES[rname], twinax_mm=cable, host_pcb_mm=float(r["host_pcb_mm"]),
                                         crosses_trays=r["crosses_trays"]),
                loss_set=lset, scen=scen, serviceable_mates=mates, synth_il_db=round(_il(thru), 3),
                crosstalk_from=str(Path(xt["THRU"][0]).parent.name))
    return {"THRU": [thru], "FEXT": xt["FEXT"], "NEXT": xt["NEXT"]}, meta


if __name__ == "__main__":
    for j in job_names():
        ch, m = channels(j)
        print(j, m.get("synth_il_db"), m.get("heck_il_db"), m.get("pcb_mm_each_fitted"), m.get("serviceable_mates"))

"""EXP40 figures: (1) link-level COM of the longest fabric routes against public 802.3ck channels scored by the same
tool; (2) four-year cost of the switched G5 leaders before and after the switch-tray rule (evaluator v5.5).

Reads results/EXP40/com/*.json (tools/exp40_com.py, PyChOpMarg 3.4.0 [sim]) and results/EXP40/v55_rescore.json
(tools/exp40_v55_rescore.py [model]). Published COM values are from docs/lit/K3b_com_references.md [paper].
Run: python3 -B deck_figs/exp40_com.py
"""
import json

import numpy as np

import style
from style import AMBER, BLUE, BLUE_L, INK2, LIGHT, MUTED, ORANGE, RED, RES, apply, plt

D = RES / "EXP40"
COM = {p.stem: json.loads(p.read_text()) for p in (D / "com").glob("*.json")}
PUBLISHED = {  # docs/lit/K3b_com_references.md: Wu 802.3ck Oct 2020 slide 14 (COM 2.95), Li Jul 2019 slide 6 (COM 2.7)
    "heck_28dB_0p575m_more_isi": 2.85, "heck_16dB_0p575m_more_isi": 5.75, "heck_28dB_0p575m": 3.07}
ROUTE_NAMES = {"switch": "switch spoke\n(0.88 m cable)", "fullmesh": "full-mesh group\n(0.93 m)",
               "torus": "folded torus\n(0.62 m)", "mesh": "mesh neighbour\n(0.57 m)"}
SCEN = [("sourced_low", "sourced, favourable", BLUE_L), ("sourced_mid", "sourced, central", BLUE),
        ("sourced_high", "sourced, unfavourable", "#1b4f8f"), ("sourced_high_svc", "unfavourable + blind-mate", AMBER),
        ("cfg_high", "screen inputs, unfavourable", MUTED)]


def save(fig, name):
    style.OUT.mkdir(parents=True, exist_ok=True)
    path = style.OUT / f"{name}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("wrote", path)


def com(job, dfe="fixed12"):
    r = COM.get(f"{job}__{dfe}")
    return None if r is None else r["com_db"]


def fig_routes():
    """Bars: route COM after the measured synthesis correction; black ticks: raw synthesised COM (conservative).
    Orange line: the same tool's COM for the Intel 28 dB channel, which the task force's COM passes (3.07 dB)."""
    apply()
    A = json.loads((D / "analysis.json").read_text())
    rows = A["routes"]
    fig, ax = plt.subplots(figsize=(15, 8.2))
    routes = list(ROUTE_NAMES)
    h = 0.16
    for k, (key, label, col) in enumerate(SCEN):
        ys = np.arange(len(routes)) + (k - 2) * h
        for y, r in zip(ys, routes):
            v = rows.get(f"r_{r}_{key}")
            if v is None:
                continue
            ax.barh(y, v["com_corrected_tool_db"], height=h * 0.92, color=col,
                    label=label if r == routes[0] else None)
            ax.plot([v["com_synth_db"]] * 2, [y - h * 0.45, y + h * 0.45], color="black", lw=2.5)
    ref = A["reference"]["tool_com_db"]
    ax.axvline(ref, color=ORANGE, ls="--", lw=3)
    ax.text(ref + 0.1, -0.62, "public 28 dB test channel, same tool:\nthe standard's tool passes it (3.07 dB)",
            color=ORANGE, fontsize=22, va="bottom")
    ax.axvline(0, color=INK2, lw=1.5)
    ax.set_yticks(range(len(routes)), [ROUTE_NAMES[r] for r in routes])
    ax.set_ylim(len(routes) - 0.5, -0.7)
    ax.set_xlabel("channel operating margin, this tool (dB)")
    ax.plot([], [], color="black", lw=2.5, label="before synthesis correction")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=22)
    save(fig, "exp40_route_com")


def fig_calibration():
    apply()
    fig, ax = plt.subplots(figsize=(13, 6.2))
    jobs = [j for j in PUBLISHED if com(j) is not None]
    x = np.arange(len(jobs))
    ax.bar(x - 0.2, [com(j) for j in jobs], 0.38, color=BLUE, label="this tool (12 fixed DFE taps)")
    ax.bar(x + 0.2, [PUBLISHED[j] for j in jobs], 0.38, color=ORANGE, label="published (MATLAB COM 2.7-2.95)")
    names = {"heck_28dB_0p575m_more_isi": "28 dB loss,\nextra reflections", "heck_16dB_0p575m_more_isi":
             "16 dB loss,\nextra reflections", "heck_28dB_0p575m": "28 dB loss"}
    ax.set_xticks(x, [names[j] for j in jobs])
    ax.set_ylabel("channel operating margin (dB)")
    ax.axhline(3, color=RED, ls=":", lw=2.5)
    ax.text(len(jobs) - 0.55, 3.08, "3 dB pass line", color=RED, fontsize=22, ha="right", va="bottom")
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=22)
    save(fig, "exp40_com_calibration")


def fig_switch_tray():
    apply()
    r = json.loads((D / "v55_rescore.json").read_text())
    fig, ax = plt.subplots(figsize=(13, 6.0))
    fams = [("gddr7/switch", "GDDR7 chassis"), ("custom_dram/switch", "custom-DRAM chassis")]
    x = np.arange(len(fams))
    bars = [("v5.4", "one 1U switch tray (as before)", LIGHT, ""),
            ("v5.5", "two 1U switch trays,\nwhole switch chips", BLUE, ""),
            ("v5.5", "direct torus, no switch", MUTED, "torus")]
    for k, (v, lab, col, alt) in enumerate(bars):
        vals = [r[f.replace("switch", "torus2d") if alt else f][v]["fabric_usd"] / 1e3 for f, _ in fams]
        ax.bar(x + (k - 1) * 0.27, vals, 0.25, color=col, label=lab)
        for xi, vv in zip(x + (k - 1) * 0.27, vals):
            ax.text(xi, vv + 1, f"${vv:.0f}k", ha="center", va="bottom", fontsize=22, color=INK2)
    ax.set_xticks(x, [n for _, n in fams])
    ax.set_ylabel("fabric parts ($k)")
    ax.set_ylim(0, 90)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=22)
    save(fig, "exp40_switch_tray")


if __name__ == "__main__":
    fig_calibration()
    fig_routes()
    fig_switch_tray()

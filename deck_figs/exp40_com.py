"""EXP40 figures: (1) link-level COM of the longest fabric routes against public 802.3ck channels scored by the same
tool; (2) four-year cost of the switched G5 leaders before and after the switch-tray rule (evaluator v5.5).

Reads results/EXP40/com/*.json (tools/exp40_com.py, PyChOpMarg 3.4.0 [sim]) and results/EXP40/v55_rescore.json
(tools/exp40_v55_rescore.py [model]). Published COM values are from docs/lit/K3b_com_references.md [paper].
Run: python3 -B deck_figs/exp40_com.py
"""
import json

import numpy as np

import style
from style import BLUE, BLUE_L, INK2, LIGHT, MUTED, ORANGE, RED, RES, VIOLET, apply, plt
VIOLET_L = "#dcd6f7"

D = RES / "EXP40"
COM = {p.stem: json.loads(p.read_text()) for p in (D / "com").glob("*.json")}
PUBLISHED = {  # docs/lit/K3b_com_references.md: Wu 802.3ck Oct 2020 slide 14 (COM 2.95), Li Jul 2019 slide 6 (COM 2.7)
    "heck_28dB_0p575m_more_isi": 2.85, "heck_16dB_0p575m_more_isi": 5.75, "heck_28dB_0p575m": 3.07}
ROUTE_NAMES = {"switch": "switch spoke\n0.88 m", "fullmesh": "full mesh\n0.93 m",
               "torus": "torus\n0.62 m", "mesh": "mesh\n0.57 m"}
SCEN = [("sourced_high", "sourced unfavourable\ninputs", "#52514e"),
        ("sourced_high_svc", "sourced unfavourable +\nblind-mate connectors", MUTED),
        ("cfg_high", "routing screen's harsher\ninputs (slide 54)", LIGHT)]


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
    A = json.loads((D / "analysis.json").read_text())["corrected_tool"]
    rows = A["routes"]
    plt.rcParams.update({"font.size": 32, "axes.labelsize": 32, "xtick.labelsize": 32, "ytick.labelsize": 32})
    fig, ax = plt.subplots(figsize=(18, 6.4))
    routes = list(ROUTE_NAMES)
    h = 0.24
    for k, (key, label, col) in enumerate(SCEN):
        ys = np.arange(len(routes)) + (k - 1) * h * 1.1
        for y, r in zip(ys, routes):
            v = rows.get(f"r_{r}_{key}")
            if v is None:
                continue
            val = v["com_corrected_tool_db"]
            fail = val < 3.0
            ax.barh(y, val, height=h * 0.92, color=col,
                    edgecolor=RED if fail else "none", linewidth=3 if fail else 0, hatch="//" if fail else None)
            if fail:
                ax.text(3.12, y, f"← fails, {val:.1f} dB", color=RED, fontsize=28, va="center")
            ax.plot([v["com_synth_db"]] * 2, [y - h * 0.45, y + h * 0.45], color="black", lw=2.5)
    for key, label, col in SCEN:
        ax.barh([0], [0], color=col, label=label)
    ax.axvline(3.0, color=RED, ls=":", lw=3)
    ax.text(3.05, -0.55, "3 dB pass line", color=RED, fontsize=32, va="bottom")
    ax.axvline(0, color=INK2, lw=1.5)
    ax.set_yticks(range(len(routes)), [ROUTE_NAMES[r] for r in routes])
    ax.set_ylim(len(routes) - 0.5, -0.6)
    ax.set_xlabel("channel operating margin (dB)")
    ax.plot([], [], color="black", lw=2.5, label="raw (before synthesis correction)")
    ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), ncol=1, fontsize=28)
    save(fig, "exp40_route_com")


def fig_calibration():
    """Three public Intel channels: first tool, corrected tool, published MATLAB COM (all in dB)."""
    apply()
    A = json.loads((D / "analysis.json").read_text())
    first = A["first_tool"]["gate_T"]["channels"]
    fixed = A["corrected_tool"]["gate_T"]["channels"]
    fig, ax = plt.subplots(figsize=(14, 6.2))
    jobs = [j for j in PUBLISHED if j in first and j in fixed]
    x = np.arange(len(jobs))
    ax.bar(x - 0.27, [first[j]["tool"] for j in jobs], 0.25, color=LIGHT, label="open-source tool as installed")
    ax.bar(x, [fixed[j]["tool"] for j in jobs], 0.25, color=BLUE, label="after four corrections")
    ax.bar(x + 0.27, [PUBLISHED[j] for j in jobs], 0.25, color=ORANGE, label="published (standard's MATLAB tool)")
    names = {"heck_28dB_0p575m_more_isi": "28 dB loss,\nextra reflections", "heck_16dB_0p575m_more_isi":
             "16 dB loss,\nextra reflections", "heck_28dB_0p575m": "28 dB loss"}
    ax.set_xticks(x, [names[j] for j in jobs])
    ax.set_ylabel("channel operating margin (dB)")
    ax.axhline(3, color=RED, ls=":", lw=2.5)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=22)
    save(fig, "exp40_com_calibration")


def fig_switch_tray():
    """Fabric parts per chassis; family by colour (GDDR7 blue, custom violet), option by fill (light / full / hatched)."""
    apply()
    r = json.loads((D / "v55_rescore.json").read_text())
    fig, ax = plt.subplots(figsize=(13, 6.0))
    fams = [("gddr7/switch", "GDDR7 chassis", BLUE, BLUE_L), ("custom_dram/switch", "custom-DRAM chassis", VIOLET, VIOLET_L)]
    x = np.arange(len(fams))
    bars = [("v5.4", "one 1U switch tray (as before)", "light", ""),
            ("v5.5", "two 1U switch trays,\nwhole switch chips", "full", ""),
            ("v5.5", "direct torus, no switch", "hatch", "torus")]
    for k, (v, lab, kind, alt) in enumerate(bars):
        for xi, (f, _, col, col_l) in zip(x + (k - 1) * 0.27, fams):
            rr = r[f.replace("switch", "torus2d") if alt else f]
            vv = rr[v]["fabric_usd"] / 1e3
            face = {"light": col_l, "full": col, "hatch": "white"}[kind]
            ax.bar(xi, vv, 0.25, color=face, edgecolor=col, linewidth=2, hatch="//" if kind == "hatch" else None)
            ax.text(xi, vv + 1, f"${vv:.0f}k", ha="center", va="bottom", fontsize=22, color=INK2)
            if kind == "full":   # score change from the split tray (evaluator v5.5 vs v5.4)
                d = (rr["v5.5"]["combined_score"] / rr["v5.4"]["combined_score"] - 1) * 100
                ax.text(xi, vv + 9, f"score {d:+.1f} %".replace("-", "−"), ha="center", va="bottom", fontsize=24, color=RED)
        ax.bar([0], [0], 0, color={"light": LIGHT, "full": INK2, "hatch": "white"}[kind], edgecolor=INK2,
               hatch="//" if kind == "hatch" else None, label=lab)
    ax.set_xticks(x, [n for _, n, _, _ in fams])
    ax.set_ylabel("fabric parts ($k)")
    ax.set_ylim(0, 95)
    ax.legend(loc="upper left", bbox_to_anchor=(1.01, 1.0), fontsize=22)
    save(fig, "exp40_switch_tray")


if __name__ == "__main__":
    fig_calibration()
    fig_routes()
    fig_switch_tray()

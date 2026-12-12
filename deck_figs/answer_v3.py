"""Answer slide figure (Phase 7 synthesis, 12 Dec): the best design of each memory family on real traffic, tokens per
four-year $ with the HGX B300 = 1, for DeepSeek-R1 (results/PHASE7/rack_carryover.json, EXP44 hook) and Qwen3-235B
(results/EXP45/{,armB_,armC_}<family>.json, qualifying traces only: solid bar to the lowest qualifying value, hatched to
the highest). Families without a qualifying Qwen3 replay are labelled. [sim, AISim × model]
Run: python3 -B deck_figs/answer_v3.py
"""
import json

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, RES, apply, plt, save

R1 = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())["designs"]
FAMS = [("hbm3e", "HBM3E per chip", HBM, HBM), ("hbm4", "HBM4 per chip", HBM_L, HBM), ("gddr7_fanout", "GDDR7 via chiplets", BLUE, BLUE),
        ("gddr7", "GDDR7 on the chip", BLUE_L, BLUE)]


def qwen(fam):
    vals = []
    for pre in ("", "armB_", "armC_"):
        p = RES / "EXP45" / f"{pre}{fam}.json"
        if p.exists():
            v = json.loads(p.read_text()).get("corrected_qwen3")
            if v:
                vals.append(v)
    return vals, any((RES / "EXP45" / f"{pre}{fam}.json").exists() for pre in ("", "armB_", "armC_"))


def main(name="answer_v3"):
    apply()
    fig, ax = plt.subplots(figsize=(16.0, 5.4))
    w = 0.17
    groups = ["DeepSeek-R1 traffic", "Qwen3-235B traffic"]
    for gi, g in enumerate(groups):
        for j, (k, lab, col, edge) in enumerate(FAMS):
            x = gi * 1.15 + (j - 2) * w
            if gi == 0:
                lo = hi = R1[k]["over_b300_r1_traffic"] if k in R1 else None
                ran = True
            else:
                vs, ran = qwen(k)
                lo, hi = (min(vs), max(vs)) if vs else (None, None)
            if lo:
                ax.bar(x, lo, w * 0.9, color=col, edgecolor=edge, linewidth=2)
                if hi > lo + 1e-3:
                    ax.bar(x, hi - lo, w * 0.9, bottom=lo, color="none", edgecolor=edge, hatch="//", linewidth=2)
                txt = f"{lo:.2f}" if hi <= lo + 1e-3 else f"{lo:.2f}–\n{hi:.2f}"
                ax.text(x, hi + 0.02, txt, ha="center", va="bottom", fontsize=18, color=INK)
            else:
                ax.text(x, 0.04, "not\nsteady" if ran else "not\nrun", ha="center", va="bottom", fontsize=17, color=INK2)
    xb = 2 * 1.15 - 0.25
    ax.bar(xb, 1.0, w * 1.2, color=ORANGE, edgecolor=ORANGE)
    ax.text(xb, 1.02, "1.00", ha="center", va="bottom", fontsize=18, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks([0, 1.15, xb], groups + ["HGX B300"], fontsize=22)
    ax.tick_params(axis="x", length=0)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=c, edgecolor=e, linewidth=2, label=l) for _, l, c, e in FAMS],
              loc="upper left", fontsize=19, ncol=4, frameon=False, handlelength=1.2, columnspacing=1.2)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 1.55)
    ax.set_xlim(-0.55, xb + 0.25)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0, 1.25])
    save(fig, name)


if __name__ == "__main__":
    main()

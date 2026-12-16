"""Slide 'packaging' figure (15 Dec, research; EXP73 stage 1, Kamil's direction 2). Left: box height in rack units per design,
air and liquid, with the B300 boxes (DGX B300 10U air; 4U liquid HGX B300). Right: decode tokens per rack at fixed rack power
(135 kW liquid), B300 rack = 1 (its bar shown), geometric mean over the four search workloads, drafts on both sides.
Colour = memory family (B300 orange, HBM3E plum, HBM4 light plum, GDDR7 blue, CXL near-memory LPDDR5X grey); fill style =
packaging (solid liquid, hatched air) on the left and quantity (solid tokens, hatched tokens per four-year $) on the right.
Drawn 15.6 x 5.6 in at 200 dpi for display at 1560 x 560 px (1 in = 100 px): 20 pt text = 28 px on the slide.
Data: results/EXP73/stage1.json [model]. Run: python3 -B deck_figs/exp73_packaging.py
"""
import json
import math

from matplotlib.patches import Patch

from style import BLUE, BLUE_L, GRID, HBM, HBM_L, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, RES, SURFACE, apply, plt, save

FS = 20          # smallest text, pt (= 28 px displayed)
FL = 21          # axis labels
BASIS = "Geometric mean of DeepSeek-R1, Qwen3-235B, Llama-70B and DeepSeek-V3.2 at 128k; modelled; drafts on both sides"
NAMES = [("hbm3e_torus9_330", "HBM3E, 9 chips"), ("hbm3e_mesh8_330", "HBM3E, 8 chips"), ("hbm4_torus", "HBM4, 9 chips"),
         ("gddr7_chiplets", "GDDR7 chiplets"), ("cxl_box_armC", "CXL LPDDR5X box")]
# family: (solid face, edge, pale face for hatched bars)
FAM = {"b300": (ORANGE, ORANGE, ORANGE_L), "hbm3e": (HBM, HBM, SURFACE), "hbm4": (HBM_L, HBM, HBM_L),
       "gddr7": (BLUE, BLUE, BLUE_L), "cxl": (MUTED, INK2, "#ecebe6")}
FAMS = ["b300", "hbm3e", "hbm3e", "hbm4", "gddr7", "cxl"]


def bar(axis, y, v, h, fam, hatched):
    face, edge, pale = FAM[fam]
    if hatched:
        axis.barh(y, v, h, color=pale, edgecolor=edge, hatch="//", linewidth=1.8)
    else:
        axis.barh(y, v, h, color=face, edgecolor=edge, linewidth=1.8)


def main():
    apply()
    plt.rcParams["hatch.linewidth"] = 2.0
    d = json.loads((RES / "EXP73/stage1.json").read_text())
    D, R = d["designs"], d["reference"]
    gm = lambda dct: math.exp(sum(math.log(x) for x in dct.values() if x) / len([x for x in dct.values() if x]))
    air_case = [None] + ["air|mid" if "air|mid" in D[k]["cases"] else "air|low" for k, _ in NAMES]
    air = [R["b300_air|mid"]["u"]] + [D[k]["cases"][c]["height_u"] for (k, _), c in zip(NAMES, air_case[1:])]
    liq = [R["b300_liquid|mid"]["u"]] + [D[k]["cases"]["liquid|mid"]["height_u"] for k, _ in NAMES]
    # 16 Dec (report round 6): B300 at the monotone GPU-favourable reference (results/EXP73/round6_readings.json)
    R6 = json.loads((RES / "EXP73/round6_readings.json").read_text())["b300_racks"]
    tok = [1.0] + [R6[f"{k}|gpu_fav_monotone"]["per_rack_gm"] for k, _ in NAMES]
    usd = [1.0] + [R6[f"{k}|gpu_fav_monotone"]["per_rack_four_year_usd_gm"] for k, _ in NAMES]
    nl = [R["b300_liquid|mid"]["boxes"]] + [D[k]["cases"]["liquid|mid"]["boxes_per_rack"] for k, _ in NAMES]
    labels = ["HGX B300"] + [n for _, n in NAMES]
    ys = list(range(len(labels)))

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(15.6, 5.6), sharey=True)
    h = 0.4
    for i in ys:
        bar(ax, i - h / 2, liq[i], h * 0.92, FAMS[i], False)
        bar(ax, i + h / 2, air[i], h * 0.92, FAMS[i], True)
        ax.text(liq[i] + 0.25, i - h / 2, f"{liq[i]:g}", va="center", fontsize=FS, color=INK)
        star = "*" if air_case[i] == "air|low" else ""
        ax.text(air[i] + 0.25, i + h / 2, f"{air[i]:g}{star}", va="center", fontsize=FS, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=FS, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.invert_yaxis()
    ax.set_xlim(0, 17)
    ax.set_xticks([0, 4, 8, 12])
    ax.set_xlabel("box height (rack units)", fontsize=FL)
    ax.tick_params(axis="x", labelsize=FS)
    ax.xaxis.grid(True)
    ax.legend(handles=[Patch(facecolor=INK2, edgecolor=INK2, label="liquid"),
                       Patch(facecolor="#ecebe6", edgecolor=INK2, hatch="//", label="air (* only at the 1.4 kW air limit)")],
              loc="lower left", bbox_to_anchor=(-0.02, 0.985), ncol=2, fontsize=FS, handlelength=1.4, columnspacing=1.2,
              borderaxespad=0.0)

    for i in ys:
        bar(bx, i - h / 2, tok[i], h * 0.92, FAMS[i], False)
        bar(bx, i + h / 2, usd[i], h * 0.92, FAMS[i], True)
        bx.text(tok[i] + 0.02, i - h / 2, f"{nl[i]} boxes", va="center", fontsize=FS, color=INK)
    bx.axvline(1.0, color=INK2, linewidth=2)
    bx.set_xlim(0, 1.32)
    bx.set_xlabel("per liquid rack at 135 kW (B300 rack = 1)", fontsize=FL)
    bx.tick_params(axis="x", labelsize=FS)
    bx.tick_params(axis="y", length=0)
    bx.xaxis.grid(True)
    bx.legend(handles=[Patch(facecolor=INK2, edgecolor=INK2, label="tokens"),
                       Patch(facecolor="#ecebe6", edgecolor=INK2, hatch="//", label="tokens per four-year $")],
              loc="lower left", bbox_to_anchor=(-0.02, 0.985), ncol=2, fontsize=FS, handlelength=1.4, columnspacing=1.2,
              borderaxespad=0.0)
    fig.text(0.006, 0.975, BASIS, fontsize=FS, color=INK2, ha="left", va="top")
    fig.subplots_adjust(left=0.165, right=0.99, top=0.80, bottom=0.145, wspace=0.05)
    save(fig, "exp73_packaging", tight=False)


if __name__ == "__main__":
    main()

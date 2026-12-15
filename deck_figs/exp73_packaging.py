"""Slide 'packaging' figure (15 Dec, research; EXP73 stage 1, Kamil's direction 2). Left: box height in rack units per design,
air and liquid, with the B300 boxes (DGX B300 10U air; 4U liquid HGX B300). Right: decode tokens per rack at fixed rack power
(45 kW air, 135 kW liquid), B300 rack = 1 (its bar shown), geometric mean over the four search workloads, drafts on both sides.
Data: results/EXP73/stage1.json [model]. Run: python3 -B deck_figs/exp73_packaging.py
"""
import json

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, ORANGE, ORANGE_L, RES, apply, plt, save

FS = 26
NAMES = [("hbm3e_torus9_330", "HBM3E\n9 chips"), ("hbm3e_mesh8_330", "HBM3E\n8 chips"), ("hbm4_torus", "HBM4\n9 chips"),
         ("gddr7_chiplets", "GDDR7\nchiplets"), ("cxl_box_armC", "CXL\nbox")]


def main():
    apply()
    d = json.loads((RES / "EXP73/stage1.json").read_text())
    D, R = d["designs"], d["reference"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(19.0, 8.4), gridspec_kw=dict(width_ratios=[1.0, 1.0]))
    w = 0.38
    xs = range(len(NAMES) + 1)
    import math
    gm = lambda dct: math.exp(sum(math.log(x) for x in dct.values() if x) / len([x for x in dct.values() if x]))
    air = [R["b300_air|mid"]["u"]] + [D[k]["cases"].get("air|mid", D[k]["cases"]["air|low"])["height_u"] for k, _ in NAMES]
    liq = [R["b300_liquid|mid"]["u"]] + [D[k]["cases"]["liquid|mid"]["height_u"] for k, _ in NAMES]
    labels = ["HGX\nB300"] + [n for _, n in NAMES]
    xs = range(len(labels))
    for i in xs:
        ca, cl = (ORANGE_L, ORANGE) if i == 0 else (BLUE_L, BLUE)
        ax.bar(i - w / 2, air[i], w * 0.92, color=ca)
        ax.bar(i + w / 2, liq[i], w * 0.92, color=cl)
        ax.text(i - w / 2, air[i] + 0.2, f"{air[i]:g}", ha="center", fontsize=FS - 5, color=INK)
        ax.text(i + w / 2, liq[i] + 0.2, f"{liq[i]:g}", ha="center", fontsize=FS - 5, color=INK)
    ax.set_xticks(list(xs))
    ax.set_xticklabels(labels, fontsize=FS - 7)
    ax.set_ylabel("box height (rack units)", fontsize=FS)
    ax.set_ylim(0, 19)
    ax.yaxis.grid(True)
    ax.bar([0], [0], color=BLUE_L, label="air (HBM, GDDR7: only at 1.4 kW air limit)")
    ax.bar([0], [0], color=BLUE, label="liquid")
    ax.legend(loc="upper left", fontsize=FS - 8, ncol=1)
    ax.set_title("Height of one box", fontsize=FS - 3, loc="left", color=INK2)

    tok = [1.0] + [D[k]["cases"]["liquid|mid"]["per_rack_gm"] for k, _ in NAMES]
    usd = [1.0] + [gm(D[k]["cases"]["liquid|mid"]["per_rack_four_year_usd_vs_b300"]) for k, _ in NAMES]
    nl = [R["b300_liquid|mid"]["boxes"]] + [D[k]["cases"]["liquid|mid"]["boxes_per_rack"] for k, _ in NAMES]
    for i in xs:
        c1, c2 = (ORANGE, ORANGE_L) if i == 0 else (BLUE, BLUE_L)
        bx.bar(i - w / 2, tok[i], w * 0.92, color=c1)
        bx.bar(i + w / 2, usd[i], w * 0.92, color=c2)
        bx.text(i - w / 2, tok[i] + 0.02, f"{nl[i]}", ha="center", fontsize=FS - 7, color=INK2)
    bx.set_xticks(list(xs))
    bx.set_xticklabels(labels, fontsize=FS - 7)
    bx.set_ylabel("per liquid rack at 135 kW\n(B300 rack = 1)", fontsize=FS - 2)
    bx.set_ylim(0, 1.3)
    bx.yaxis.grid(True)
    bx.bar([0], [0], color=BLUE, label="tokens per rack (number: boxes)")
    bx.bar([0], [0], color=BLUE_L, label="tokens per four-year $")
    bx.legend(loc="upper right", fontsize=FS - 8)
    bx.set_title("Rack at the same power", fontsize=FS - 3, loc="left", color=INK2)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.92, bottom=0.17, wspace=0.28)
    save(fig, "exp73_packaging", tight=False)


if __name__ == "__main__":
    main()

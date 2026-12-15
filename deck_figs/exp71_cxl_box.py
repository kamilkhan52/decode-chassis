"""Slide 'cxl_box' figure (15 Dec, research; EXP71, Kamil's direction 1): a CPU-less box of CXL near-memory-processing devices
(LPDDR5X behind each device's controller). Left: best design of each input arm, tokens per four-year $ with HGX B300 = 1 and
its bar shown (bars: drafts on both sides; black ticks: no drafts). Right: the same "no host CPU in the box" change applied to
the HBM3E 9-chip torus (330 FLOP/byte) and the GDDR7-via-chiplets leader (low / mid / high shared front end).
Data: results/EXP71/analysis.json, extras.json [model]. Run: python3 -B deck_figs/exp71_cxl_box.py
"""
import json

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, ORANGE, RED, RES, apply, plt, save

FS = 26


def main():
    apply()
    a = json.loads((RES / "EXP71/analysis.json").read_text())
    e = json.loads((RES / "EXP71/extras.json").read_text())["no_host"]
    sc = lambda arm, k: a[arm][k]["best"][k]["combined_score"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(19.0, 8.6), gridspec_kw=dict(width_ratios=[1.25, 1.0], wspace=0.28))
    rows = [("HGX\nB300", 1.0, None, ORANGE),
            ("hosts in\nbox, Ether-\nnet switch", sc("as_is", "v58"), sc("as_is", "v57"), BLUE_L),
            ("no host\nCPU", sc("cpuless", "v58"), sc("cpuless", "v57"), BLUE_L),
            ("no host\n+ CXL\nswitch", sc("cpuless_cxl", "v58"), sc("cpuless_cxl", "v57"), BLUE),
            ("no host\n+ direct\nlinks", sc("cpuless_direct", "v58"), sc("cpuless_direct", "v57"), BLUE_L)]
    for i, (lab, v, old, col) in enumerate(rows):
        ax.bar(i, v, 0.64, color=col)
        ax.text(i, v + 0.03, f"{v:.2f}", ha="center", fontsize=FS, color=INK, weight="bold")
        if old is not None:
            ax.plot([i - 0.3, i + 0.3], [old, old], color=INK, lw=4)
    ax.axhline(0.5, color=RED, lw=2.5, ls="--")
    ax.text(0.62, 0.62, "below 0.5: refuted (rule set before the run)", ha="left", va="bottom", fontsize=FS - 6, color=RED)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], fontsize=FS - 5)
    ax.set_ylim(0, 1.45)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2])
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=FS)
    ax.yaxis.grid(True)
    ax.set_title("CXL near-memory box, best design (32 LPDDR5X devices)", fontsize=FS - 3, loc="left", color=INK2)

    groups = [("HBM3E\n9 chips, torus", "hbm3e_torus9_330", HBM, HBM_L), ("GDDR7 via\nchiplets", "gddr7_chiplets", BLUE, BLUE_L)]
    w = 0.36
    for g, (lab, key, dark, light) in enumerate(groups):
        d = e[key]
        base, mid = d["with_host"]["v58"][0], d["cpuless_mid"]["v58"][0]
        lo, hi = d["cpuless_high"]["v58"][0], d["cpuless_low"]["v58"][0]
        bx.bar(g - w / 2, base, w * 0.92, color=light)
        bx.bar(g + w / 2, mid, w * 0.92, color=dark)
        bx.plot([g + w + 0.03, g + w + 0.03], [lo, hi], color=INK, lw=3.5)
        bx.text(g - w / 2, base - 0.09, f"{base:.2f}", ha="center", fontsize=FS - 2, color=INK, weight="bold")
        bx.text(g + w / 2, mid - 0.09, f"{mid:.2f}", ha="center", fontsize=FS - 2, color="white", weight="bold")
    bx.axhline(1.0, color=ORANGE, lw=3)
    bx.text(1.55, 1.02, "HGX B300", ha="right", va="bottom", fontsize=FS - 5, color=ORANGE)
    bx.set_xticks([0, 1])
    bx.set_xticklabels([g[0] for g in groups], fontsize=FS - 4)
    bx.set_xlim(-0.6, 1.6)
    bx.set_ylim(0, 1.45)
    bx.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.2])
    bx.yaxis.grid(True)
    bx.set_title("No host CPU on the best HBM and GDDR7 designs", fontsize=FS - 5, loc="left", color=INK2)
    bx.bar([0], [0], color=HBM_L, label="host CPUs in each box")
    bx.bar([0], [0], color=HBM, label="one front-end server per 4 boxes\n(line: per 8 boxes … a server per box)")
    bx.legend(loc="upper left", fontsize=FS - 8, frameon=False)
    ax.plot([0.55, 0.85], [1.3, 1.3], color=INK, lw=4)
    ax.text(0.95, 1.3, "black tick: without draft tokens", va="center", fontsize=FS - 6, color=INK2)
    fig.subplots_adjust(left=0.09, right=0.99, top=0.92, bottom=0.2, wspace=0.28)
    save(fig, "exp71_cxl_box", tight=False)


if __name__ == "__main__":
    main()

"""Slide 'cxl_box' figure (15 Dec, research; EXP71, Kamil's direction 1): a CPU-less box of CXL near-memory-processing devices
(LPDDR5X behind each device's controller). Left: best design of each input arm, tokens per four-year $ with HGX B300 = 1 and
its bar shown (bars: drafts on both sides; black ticks: no drafts). Right: the same "no host CPU in the box" change applied to
the HBM3E 9-chip torus (330 FLOP/byte) and the GDDR7-via-chiplets leader, B300 bar shown. The HBM3E no-host bar is the all-mid
shared front end (extras.json); its whisker and value label are the fresh review's range ("about parity", review_2026-12-15.md section 3), and the
annotation gives the review's real-PCIe-root re-score. The GDDR7 pair is the first reading (not re-scored by the review).
Drawn 15.6 x 5.7 in for display at 1560 x 570 px (0.5 scale): 19 pt = 26 px displayed, nothing smaller.
Data: results/EXP71/analysis.json, extras.json, review_2026-12-15.md [model]. Run: python3 -B deck_figs/exp71_cxl_box.py
"""
import json
import re

from style import BLUE_L, BLUE, HBM, HBM_L, INK, INK2, ORANGE, RED, RES, SURFACE, TEAL, apply, plt, save

FS = 21        # main text (29 px displayed)
FS_S = 19      # smallest text (26 px displayed)
TEAL_L = "#bfe0dd"


def reviewed():
    """Reviewed numbers for the HBM3E torus without host (fresh review, section 3)."""
    t = (RES / "EXP71/review_2026-12-15.md").read_text()
    lo, hi = map(float, re.search(r"about parity \((\d\.\d+)–(\d\.\d+)\)", t).groups())
    root = float(re.search(r"front-end server \(\$11\.3k, 460 W\): \*\*(\d\.\d+)\*\*", t).group(1))
    return lo, hi, root


def main():
    apply()
    a = json.loads((RES / "EXP71/analysis.json").read_text())
    e = json.loads((RES / "EXP71/extras.json").read_text())["no_host"]
    lo, hi, root = reviewed()
    sc = lambda arm, k: a[arm][k]["best"][k]["combined_score"]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(15.6, 5.7), gridspec_kw=dict(width_ratios=[1.0, 1.0]))

    # Left: CXL near-memory box arms
    rows = [("HGX\nB300", 1.0, None, ORANGE),
            ("hosts,\nEthernet\nswitch", sc("as_is", "v58"), sc("as_is", "v57"), TEAL_L),
            ("no host\nCPU", sc("cpuless", "v58"), sc("cpuless", "v57"), TEAL_L),
            ("no host,\nCXL\nswitch", sc("cpuless_cxl", "v58"), sc("cpuless_cxl", "v57"), TEAL),
            ("no host,\ndirect\nlinks", sc("cpuless_direct", "v58"), sc("cpuless_direct", "v57"), TEAL_L)]
    for i, (lab, v, old, col) in enumerate(rows):
        ax.bar(i, v, 0.66, color=col)
        ax.text(i, v + 0.03, f"{v:.2f}", ha="center", fontsize=FS, color=INK, weight="bold")
        if old is not None:
            ax.plot([i - 0.31, i + 0.31], [old, old], color=INK, lw=4)
    ax.axhline(0.5, color=RED, lw=2.5, ls="--")
    ax.text(1.55, 0.64, "below 0.5: refuted\n(rule set before the run)", ha="left", va="bottom", fontsize=FS_S, color=RED,
            linespacing=1.1)
    ax.plot([1.0, 1.4], [1.33, 1.33], color=INK, lw=4)
    ax.text(1.5, 1.33, "black tick: no draft tokens\n(bars: drafts on both sides)", va="center", fontsize=FS_S, color=INK2,
            linespacing=1.1)
    ax.set_xticks(range(len(rows)))
    ax.set_xticklabels([r[0] for r in rows], fontsize=FS_S, linespacing=1.05)
    ax.set_xlim(-0.5, len(rows) - 0.5)
    ax.set_ylim(0, 1.55)
    ax.set_yticks([0, 0.5, 1.0])
    ax.tick_params(axis="y", labelsize=FS)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=FS)
    ax.yaxis.grid(True)
    ax.set_title("CXL near-memory box (LPDDR5X), best design", fontsize=FS, loc="left", color=INK2)

    # Right: no host CPU on the best HBM3E and GDDR7 designs
    h, g = e["hbm3e_torus9_330"], e["gddr7_chiplets"]
    mid = h["cpuless_mid"]["v58"][0]
    assert f"{mid:.2f}" == f"{hi:.2f}", (mid, hi)   # bar top = reviewed upper end
    bars = [("HGX\nB300", 1.0, ORANGE), ("HBM3E\nhosts", h["with_host"]["v58"][0], HBM_L), ("HBM3E\nno host", mid, HBM),
            ("GDDR7\nhosts", g["with_host"]["v58"][0], BLUE_L), ("GDDR7\nno host", g["cpuless_mid"]["v58"][0], BLUE)]
    for i, (lab, v, col) in enumerate(bars):
        bx.bar(i, v, 0.66, color=col)
        lab_v = f"{lo:.2f}–{hi:.2f}" if i == 2 else f"{v:.2f}"   # the reviewed range, not the 1.03 top, on the HBM3E bar
        bx.text(i, v + 0.03, lab_v, ha="center", fontsize=FS if i != 2 else FS_S, color=INK if i != 2 else HBM,
                weight="bold", bbox=dict(facecolor=SURFACE, edgecolor="none", pad=0.5), zorder=4)
    xw = 2 + 0.42                                   # whisker just right of the HBM3E no-host bar
    bx.plot([xw, xw], [lo, hi], color=INK, lw=4)
    for y in (lo, hi):
        bx.plot([xw - 0.08, xw + 0.08], [y, y], color=INK, lw=4)
    bx.axhline(1.0, color=INK2, lw=1.5)
    bx.text(4.45, 1.53, f"HBM3E, no host: about parity (reviewed)\nwhisker: lean-host B300 … all-mid host\n"
            f"real PCIe root in the box: {root:.2f}", ha="right", va="top", fontsize=FS_S, color=HBM, linespacing=1.1)
    bx.set_xticks(range(len(bars)))
    bx.set_xticklabels([b[0] for b in bars], fontsize=FS_S, linespacing=1.05)
    bx.set_xlim(-0.5, len(bars) - 0.5)
    bx.set_ylim(0, 1.55)
    bx.set_yticks([0, 0.5, 1.0])
    bx.tick_params(axis="y", labelsize=FS)
    bx.yaxis.grid(True)
    bx.set_title("Best HBM3E and GDDR7 designs, no host CPU", fontsize=FS, loc="left", color=INK2)
    fig.subplots_adjust(left=0.085, right=0.995, top=0.92, bottom=0.2, wspace=0.12)
    save(fig, "exp71_cxl_box", tight=False)


if __name__ == "__main__":
    main()

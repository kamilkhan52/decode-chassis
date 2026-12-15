"""Slide 'packaging_nvl72' figure (15 Dec, research; EXP73 stage 2(a)). One 135 kW liquid rack of each chassis leader (4U boxes,
stage-1 packaging) against one GB300 NVL72 rack. Left: decode tokens/s per rack. Right: tokens/s per $1M of four-year cost
(purchase + rack + 4 years of power at $6,297/kW), with the range from the chassis-unfavourable to the GPU-unfavourable corner.
Geometric mean over the four search workloads, drafts on both sides. Data: results/EXP73/stage2_nvl72.json [model + measured].
Run: python3 -B deck_figs/exp73_nvl72.py
"""
import json

from style import BLUE, BLUE_L, INK, INK2, ORANGE, RES, apply, plt, save

FS = 26
NAMES = [("hbm3e_torus9_330", "HBM3E\n9 chips"), ("hbm3e_mesh8_330", "HBM3E\n8 chips"), ("hbm4_torus", "HBM4\n9 chips"),
         ("gddr7_chiplets", "GDDR7\nchiplets"), ("cxl_box_armC", "CXL\nbox")]


def main():
    apply()
    D = json.loads((RES / "EXP73/stage2_nvl72.json").read_text())["designs"]
    m0 = D[NAMES[0][0]]["mid"]
    labels = ["GB300\nNVL72"] + [n for _, n in NAMES]
    tok = [m0["nvl72_tok_s_rack_gm"] / 1e3] + [D[k]["mid"]["chassis_tok_s_rack_gm"] / 1e3 for k, _ in NAMES]
    ratio_tok = [None] + [D[k]["mid"]["per_rack_gm"] for k, _ in NAMES]
    boxes = [None] + [D[k]["mid"]["boxes"] for k, _ in NAMES]

    def per_musd(r, who):
        return (r[f"{who}_tok_s_rack_gm"]) / ((r["chassis_rack_four_year_usd"] if who == "chassis" else r["nvl72_four_year_usd"]) / 1e6) / 1e3
    usd = [per_musd(m0, "nvl72")] + [per_musd(D[k]["mid"], "chassis") for k, _ in NAMES]
    lo = [per_musd(m0, "nvl72")] + [usd[i + 1] * D[k]["chassis_unfavourable"]["per_four_year_usd_gm"] / D[k]["mid"]["per_four_year_usd_gm"]
                                   for i, (k, _) in enumerate(NAMES)]
    hi = [per_musd(m0, "nvl72")] + [usd[i + 1] * D[k]["gpu_unfavourable"]["per_four_year_usd_gm"] / D[k]["mid"]["per_four_year_usd_gm"]
                                   for i, (k, _) in enumerate(NAMES)]
    ratio_usd = [None] + [D[k]["mid"]["per_four_year_usd_gm"] for k, _ in NAMES]
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(19.0, 8.4))
    xs = list(range(len(labels)))
    for i in xs:
        ax.bar(i, tok[i], 0.7, color=ORANGE if i == 0 else BLUE)
        t = f"{tok[i]:.0f}k" if i == 0 else f"{ratio_tok[i]:.2f}×\n{boxes[i]} boxes"
        ax.text(i, tok[i] + 4, t, ha="center", va="bottom", fontsize=FS - 8, color=INK)
    ax.set_xticks(xs)
    ax.set_xticklabels(labels, fontsize=FS - 8)
    ax.set_ylabel("decode tokens/s per rack (thousands)", fontsize=FS - 4)
    ax.set_ylim(0, max(tok) * 1.25)
    ax.yaxis.grid(True)
    ax.set_title("Tokens per 135 kW rack", fontsize=FS - 3, loc="left", color=INK2)
    for i in xs:
        bx.bar(i, usd[i], 0.7, color=ORANGE if i == 0 else BLUE_L, edgecolor=ORANGE if i == 0 else BLUE, linewidth=1.5)
        if i:
            bx.errorbar(i, usd[i], yerr=[[usd[i] - lo[i]], [hi[i] - usd[i]]], color=INK, capsize=8, linewidth=2)
            mp = usd[i] * D[NAMES[i - 1][0]]["gpu_unfavourable_midpack"]["per_four_year_usd_gm"] / D[NAMES[i - 1][0]]["mid"]["per_four_year_usd_gm"]
            bx.plot([i], [mp], marker="D", color=INK, markersize=11, markerfacecolor="white", markeredgewidth=2)
            bx.text(i, hi[i] + 1.5, f"{ratio_usd[i]:.2f}×", ha="center", va="bottom", fontsize=FS - 8, color=INK)
        else:
            bx.text(i, usd[i] + 2, f"{usd[i]:.0f}k", ha="center", va="bottom", fontsize=FS - 8, color=INK)
    bx.axhline(usd[0], color=ORANGE, linewidth=1.5, linestyle="--")
    bx.set_xticks(xs)
    bx.set_xticklabels(labels, fontsize=FS - 8)
    bx.set_ylabel("tokens/s per $1M of four-year cost\n(thousands)", fontsize=FS - 4)
    bx.set_ylim(0, max(hi) * 1.2)
    bx.yaxis.grid(True)
    bx.set_title("Per four-year dollar (whisker: either unfavourable corner;\n◇ GPU-unfavourable with mid packaging; drawn to NVL72 at mid)", fontsize=FS - 7, loc="left", color=INK2)
    fig.subplots_adjust(left=0.07, right=0.99, top=0.88, bottom=0.17, wspace=0.28)
    save(fig, "exp73_nvl72", tight=False)


if __name__ == "__main__":
    main()

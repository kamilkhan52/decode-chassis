"""Slide 'packaging_nvl72' figure (15 Dec, research; EXP73 stage 2(a)). One 135 kW liquid rack of each chassis leader (4U boxes,
stage-1 packaging) against one GB300 NVL72 rack. Left: decode tokens/s per rack. Right: tokens/s per $1M of four-year cost
(purchase + rack + 4 years of power at $6,297/kW), with the range from the chassis-unfavourable to the GPU-unfavourable corner.
Geometric mean over the four search workloads, drafts on both sides. Data: results/EXP73/stage2_nvl72.json [model + measured].
Colour = memory family (NVL72 orange, HBM3E plum, HBM4 light plum, GDDR7 blue, CXL near-memory LPDDR5X grey); fill style =
quantity (solid tokens per rack, hatched tokens per four-year $). Drawn 15.6 x 5.6 in at 200 dpi for display at 1560 x 560 px
(1 in = 100 px): 20 pt text = 28 px on the slide.
Run: python3 -B deck_figs/exp73_nvl72.py
"""
import json

from matplotlib.lines import Line2D

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, MUTED, ORANGE, ORANGE_L, RES, SURFACE, apply, plt, save

FS = 20          # smallest text, pt (= 28 px displayed)
FL = 21          # axis labels
BASIS = "Geometric mean of DeepSeek-R1, Qwen3-235B, Llama-70B and DeepSeek-V3.2 at 128k; modelled; drafts on both sides"
NAMES = [("hbm3e_torus9_330", "HBM3E, 9 chips"), ("hbm3e_mesh8_330", "HBM3E, 8 chips"), ("hbm4_torus", "HBM4, 9 chips"),
         ("gddr7_chiplets", "GDDR7 chiplets"), ("cxl_box_armC", "CXL LPDDR5X box")]
FAM = {"gpu": (ORANGE, ORANGE, ORANGE_L), "hbm3e": (HBM, HBM, SURFACE), "hbm4": (HBM_L, HBM, HBM_L),
       "gddr7": (BLUE, BLUE, BLUE_L), "cxl": (MUTED, INK2, "#ecebe6")}
FAMS = ["gpu", "hbm3e", "hbm3e", "hbm4", "gddr7", "cxl"]


def main():
    apply()
    plt.rcParams["hatch.linewidth"] = 2.0
    D = json.loads((RES / "EXP73/stage2_nvl72.json").read_text())["designs"]
    # 16 Dec (report round 6): GPU-favourable B300 reference on the monotone envelope; the NVL72 is 72 x the B300 per GPU x a fixed
    # GB300 / B300 ratio, so its tokens rise by 1 / k and every ratio falls by k (results/EXP73/round6_readings.json)
    R6 = json.loads((RES / "EXP73/round6_readings.json").read_text())["nvl72"]
    for k_, _ in NAMES:
        D[k_]["mid"] = dict(D[k_]["mid"], per_rack_gm=R6[f"{k_}|mid|gpu_fav_monotone"]["per_rack_gm"],
                            per_four_year_usd_gm=R6[f"{k_}|mid|gpu_fav_monotone"]["per_four_year_usd_gm"])
    kk = R6[f"{NAMES[0][0]}|mid|gpu_fav_monotone"]["per_four_year_usd_gm"] / R6[f"{NAMES[0][0]}|mid|gpu_fav"]["per_four_year_usd_gm"]
    m0 = dict(D[NAMES[0][0]]["mid"])
    m0["nvl72_tok_s_rack_gm"] = m0["nvl72_tok_s_rack_gm"] / kk
    labels = ["GB300 NVL72"] + [n for _, n in NAMES]
    tok = [m0["nvl72_tok_s_rack_gm"] / 1e3] + [D[k]["mid"]["chassis_tok_s_rack_gm"] / 1e3 for k, _ in NAMES]
    ratio_tok = [None] + [D[k]["mid"]["per_rack_gm"] for k, _ in NAMES]
    boxes = [None] + [D[k]["mid"]["boxes"] for k, _ in NAMES]

    def per_musd(r, who):
        return (r[f"{who}_tok_s_rack_gm"]) / ((r["chassis_rack_four_year_usd"] if who == "chassis" else r["nvl72_four_year_usd"]) / 1e6) / 1e3
    usd = [per_musd(m0, "nvl72")] + [per_musd(D[k]["mid"], "chassis") for k, _ in NAMES]
    cr = lambda k, c: R6[f"{k}|{c}|gpu_fav_monotone"]["per_four_year_usd_gm"] / R6[f"{k}|mid|gpu_fav_monotone"]["per_four_year_usd_gm"]
    lo = [per_musd(m0, "nvl72")] + [usd[i + 1] * cr(k, "chassis_unfavourable") for i, (k, _) in enumerate(NAMES)]
    hi = [per_musd(m0, "nvl72")] + [usd[i + 1] * cr(k, "gpu_unfavourable") for i, (k, _) in enumerate(NAMES)]
    ratio_usd = [None] + [D[k]["mid"]["per_four_year_usd_gm"] for k, _ in NAMES]

    fig, (ax, bx) = plt.subplots(1, 2, figsize=(15.6, 5.6), sharey=True)
    ys = list(range(len(labels)))
    hb = 0.66
    for i in ys:
        face, edge, pale = FAM[FAMS[i]]
        ax.barh(i, tok[i], hb, color=face, edgecolor=edge, linewidth=1.8)
        t = f"{tok[i]:.0f}k, 1 rack" if i == 0 else f"{ratio_tok[i]:.2f}×, {boxes[i]} boxes"
        ax.text(tok[i] + 8, i, t, va="center", fontsize=FS, color=INK)
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=FS, color=INK)
    ax.tick_params(axis="y", length=0)
    ax.invert_yaxis()
    ax.set_xlim(0, max(tok) * 1.42)
    ax.set_xlabel("decode tokens/s per 135 kW rack (thousands)", fontsize=FL)
    ax.tick_params(axis="x", labelsize=FS)
    ax.xaxis.grid(True)

    for i in ys:
        face, edge, pale = FAM[FAMS[i]]
        bx.barh(i, usd[i], hb, color=pale, edgecolor=edge, hatch="//", linewidth=1.8)
        if i:
            bx.errorbar(usd[i], i, xerr=[[usd[i] - lo[i]], [hi[i] - usd[i]]], color=INK, capsize=9, linewidth=2.5,
                        capthick=2.5)
            mp = usd[i] * cr(NAMES[i - 1][0], "gpu_unfavourable_midpack")
            bx.plot([mp], [i], marker="D", color=INK, markersize=12, markerfacecolor="white", markeredgewidth=2.5)
            bx.text(hi[i] + 2.5, i, f"{ratio_usd[i]:.2f}×", va="center", fontsize=FS, color=INK, zorder=5,
                    bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1.0))
        else:
            bx.text(usd[i] + 2.5, i, f"{usd[i]:.0f}k", va="center", fontsize=FS, color=INK)
    bx.axvline(usd[0], color=ORANGE, linewidth=2, linestyle="--", zorder=1)
    bx.set_xlim(0, max(hi) * 1.22)
    bx.set_xlabel("tokens/s per $1M of four-year cost (thousands)", fontsize=FL)
    bx.tick_params(axis="x", labelsize=FS)
    bx.tick_params(axis="y", length=0)
    bx.xaxis.grid(True)

    key = [Line2D([0], [0], color=INK, linewidth=2.5, marker="|", markersize=16, markeredgewidth=2.5,
                  label="whiskers: every price against the chassis … every price for it"),
           Line2D([0], [0], color=INK, linestyle="none", marker="D", markersize=12, markerfacecolor="white",
                  markeredgewidth=2.5, label="prices for the chassis, central packaging")]
    fig.legend(handles=key, loc="upper left", bbox_to_anchor=(0.0, 0.905), ncol=2, fontsize=FS, handlelength=1.6,
               columnspacing=1.4, handletextpad=0.5, borderaxespad=0.0)
    fig.text(0.006, 0.975, BASIS, fontsize=FS, color=INK2, ha="left", va="top")
    fig.subplots_adjust(left=0.165, right=0.99, top=0.80, bottom=0.145, wspace=0.05)
    save(fig, "exp73_nvl72", tight=False)


if __name__ == "__main__":
    main()

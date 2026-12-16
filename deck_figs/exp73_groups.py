"""Slide 'packaging_groups' figure (15 Dec, research; EXP73 stage 2(b) part 1). Decode tokens/s per $1M of four-year cost
(geometric mean over the four search workloads, drafts on both sides, evaluator basis before packaging) against the number of
4U boxes wired into one direct fabric, for the HBM3E 9-chip torus and the 8-chip full mesh; solid: a host per box (primary),
dashed: one host per group. HGX B300 as the reference line. Data: results/EXP73/stage2_groups.json, stage1.json [model].
Both designs are HBM3E, so both lines are plum (memory family colour); torus = circles, mesh = squares; lines are labelled
at their right ends instead of a legend. Drawn 15.6 x 5.6 in at 200 dpi for display at 1560 x 560 px (1 in = 100 px):
20 pt text = 28 px on the slide.
Run: python3 -B deck_figs/exp73_groups.py
"""
import json
import math
import sys

from style import HBM, INK, INK2, ORANGE, RES, REPO, apply, plt, save

sys.path[:0] = [str(REPO), str(REPO / "tools")]
FS = 20          # smallest text, pt (= 28 px displayed)
FL = 21          # axis labels
BASIS = "Geometric mean of DeepSeek-R1, Qwen3-235B, Llama-70B and DeepSeek-V3.2 at 128k; modelled; drafts on both sides"
SUB = "4U liquid boxes wired into one direct fabric; numbers: per four-year $ ÷ B300; mesh boxes are not linked to each other"


def main():
    from run_exp02 import GPU_PRICE
    from search import evaluator as E
    apply()
    G = json.loads((RES / "EXP73/stage2_groups.json").read_text())
    S1 = json.loads((RES / "EXP73/stage1.json").read_text())
    W = S1["designs"]["hbm3e_torus9_330"]["workloads"]
    b300 = math.exp(sum(math.log(w["tok_s_b300"]) for w in W.values()) / 4) / ((GPU_PRICE["mid"] + E.GPU_KW * (3364 + 2933)) / 1e6)
    # 16 Dec (report round 6): B300 on the monotone GPU-favourable reference: its tokens rise by 1 / kk, every ratio falls by kk
    R6 = json.loads((RES / "EXP73/round6_readings.json").read_text())["nvl72"]
    kk = R6["hbm3e_torus9_330|mid|gpu_fav_monotone"]["per_four_year_usd_gm"] / R6["hbm3e_torus9_330|mid|gpu_fav"]["per_four_year_usd_gm"]
    b300 = b300 / kk
    for key in ("designs", "designs_one_host"):
        for name in G[key]:
            for n in G[key][name]:
                if isinstance(G[key][name][n], dict) and "per_four_year_usd_gm" in G[key][name][n]:
                    G[key][name][n]["per_four_year_usd_gm"] *= kk
    fig, ax = plt.subplots(figsize=(15.6, 5.6))
    ax.axhline(b300 / 1e3, color=ORANGE, linewidth=3)
    ax.text(0.75, b300 / 1e3 + 0.5, "HGX B300 = 1", color=ORANGE, fontsize=FS, va="bottom", ha="left")
    prim, ends = {}, []
    for name, short, mk in (("hbm3e_torus9_330", "torus", "o"), ("hbm3e_mesh8_330", "mesh", "s")):
        for key, ls, lab in (("designs", "-", "host per box"), ("designs_one_host", "--", "one host per group")):
            R = G[key][name]
            ns = sorted(int(n) for n in R if "per_four_year_usd_gm" in R[n])
            ys = [R[str(n)]["per_four_year_usd_gm"] * b300 / 1e3 for n in ns]
            ax.plot(ns, ys, ls, color=HBM, linewidth=3.5 if ls == "-" else 2.5, marker=mk,
                    markersize=12 if ls == "-" else 8, markerfacecolor=HBM if mk == "o" else "white", markeredgewidth=2.5)
            end = "" if ls == "-" else f" ({R[str(ns[-1])]['per_four_year_usd_gm']:.2f}×)"
            ends.append([ys[-1], f"{short}, {lab}{end}", ns[-1]])
            if ls == "-":
                prim[name] = {n: (y, R[str(n)]["per_four_year_usd_gm"]) for n, y in zip(ns, ys)}
    a, b = prim["hbm3e_torus9_330"], prim["hbm3e_mesh8_330"]
    for n in a:
        for me, other in ((a, b), (b, a)):
            y, r = me[n]
            up = y >= other[n][0]
            ax.text(n, y + (1.0 if up else -1.0), f"{r:.2f}×", ha="center", va="bottom" if up else "top", fontsize=FS, color=INK)
    ax.set_xticks([1, 2, 3, 4])
    ax.set_xticklabels(["1 box (8–9 chips)", "2 boxes (16–18)", "3 boxes (24–27)", "4 boxes (32–36)"], fontsize=FS)
    ax.set_xlim(0.7, 4.25)
    allmax = max(max(e[0] for e in ends), b300 / 1e3)
    lo_y, hi_y = 66, allmax * 1.04   # 15 Dec basis fix: the shared-host mesh line rises above the B300
    ax.set_ylim(lo_y, hi_y)
    ax.set_ylabel("tokens/s per $1M of\nfour-year cost (thousands)", fontsize=FL)
    ax.tick_params(axis="y", labelsize=FS)
    ax.yaxis.grid(True)
    # direct labels at the right ends, spread so that neighbours keep at least one text line apart
    fig.subplots_adjust(left=0.115, right=0.685, top=0.84, bottom=0.12)
    per_in = (hi_y - lo_y) / (ax.get_position().height * 5.6)
    gap = 0.36 * per_in
    ends.sort(key=lambda e: e[0])
    pos = [e[0] for e in ends]
    for i in range(1, len(pos)):
        pos[i] = max(pos[i], pos[i - 1] + gap)
    shift = max(0.0, pos[-1] - (hi_y - 0.2 * per_in))
    pos = [p - shift for p in pos]
    for (y, lab, n), p in zip(ends, pos):
        ax.annotate(lab, xy=(n, y), xytext=(4.38, p), textcoords="data", fontsize=FS, color=INK, va="center", ha="left",
                    annotation_clip=False, arrowprops=dict(arrowstyle="-", color=INK2, linewidth=1.2, shrinkA=2, shrinkB=6))
    fig.text(0.006, 0.975, BASIS, fontsize=FS, color=INK2, ha="left", va="top")
    fig.text(0.006, 0.905, SUB, fontsize=FS, color=INK2, ha="left", va="top")
    save(fig, "exp73_groups", tight=False)


if __name__ == "__main__":
    main()

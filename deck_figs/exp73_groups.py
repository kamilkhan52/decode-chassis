"""Slide 'packaging_groups' figure (15 Dec, research; EXP73 stage 2(b) part 1). Decode tokens/s per $1M of four-year cost
(geometric mean over the four search workloads, drafts on both sides, evaluator basis before packaging) against the number of
4U boxes wired into one direct fabric, for the HBM3E 9-chip torus and the 8-chip full mesh; solid: a host per box (primary),
dashed: one host per group. HGX B300 as the reference line. Data: results/EXP73/stage2_groups.json, stage1.json [model].
Run: python3 -B deck_figs/exp73_groups.py
"""
import json
import math
import sys

from style import BLUE, HBM, INK, INK2, ORANGE, RES, REPO, apply, plt, save

sys.path[:0] = [str(REPO), str(REPO / "tools")]
FS = 26


def main():
    from run_exp02 import GPU_PRICE
    from search import evaluator as E
    apply()
    G = json.loads((RES / "EXP73/stage2_groups.json").read_text())
    S1 = json.loads((RES / "EXP73/stage1.json").read_text())
    W = S1["designs"]["hbm3e_torus9_330"]["workloads"]
    b300 = math.exp(sum(math.log(w["tok_s_b300"]) for w in W.values()) / 4) / ((GPU_PRICE["mid"] + E.GPU_KW * (3364 + 2933)) / 1e6)
    fig, ax = plt.subplots(figsize=(19.0, 8.4))
    ax.axhline(b300 / 1e3, color=ORANGE, linewidth=3)
    ax.text(4.55, b300 / 1e3 + 0.6, "HGX B300", color=ORANGE, fontsize=FS - 4, va="bottom", ha="right")
    prim = {}
    for name, label, col in (("hbm3e_torus9_330", "HBM3E torus, 9 chips per box", HBM), ("hbm3e_mesh8_330", "HBM3E full mesh, 8 per box", BLUE)):
        for key, ls, lab in (("designs", "-", "host and enclosure per box"), ("designs_one_host", "--", "one host and enclosure per group")):
            R = G[key][name]
            ns = sorted(int(n) for n in R if "per_four_year_usd_gm" in R[n])
            ys = [R[str(n)]["per_four_year_usd_gm"] * b300 / 1e3 for n in ns]
            ax.plot(ns, ys, ls, color=col, linewidth=3.5 if ls == "-" else 2.2, marker="o" if ls == "-" else None,
                    markersize=11, label=f"{label}: {lab}")
            if ls == "-":
                prim[name] = {n: (y, R[str(n)]["per_four_year_usd_gm"]) for n, y in zip(ns, ys)}
    a, b = prim["hbm3e_torus9_330"], prim["hbm3e_mesh8_330"]
    for n in a:
        for me, other in ((a, b), (b, a)):
            y, r = me[n]
            up = y >= other[n][0]
            ax.text(n + 0.06, y + (0.7 if up else -0.7), f"{r:.2f}×", ha="left", va="bottom" if up else "top", fontsize=FS - 8, color=INK)
    ax.set_xticks([1, 2, 3, 4])
    ax.set_xticklabels(["1 box\n(8–9 chips)", "2 boxes\n(16–18)", "3 boxes\n(24–27)", "4 boxes\n(32–36)"], fontsize=FS - 7)
    ax.set_xlim(0.7, 4.6)
    ax.set_ylabel("decode tokens/s per $1M\nof four-year cost (thousands)", fontsize=FS - 3)
    ax.set_ylim(60, b300 / 1e3 * 1.08)
    ax.yaxis.grid(True)
    ax.legend(loc="lower left", fontsize=FS - 10, ncol=2)
    ax.set_title("4U liquid boxes wired into one direct fabric (labels: per four-year $ ÷ B300; mesh boxes are not linked to each other)",
                 fontsize=FS - 7, loc="left", color=INK2)
    fig.subplots_adjust(left=0.1, right=0.9, top=0.92, bottom=0.17)
    save(fig, "exp73_groups", tight=False)


if __name__ == "__main__":
    main()

"""EXP54 part A figure (12 Dec): the best known design at each compute-per-byte value, re-scored with speculative decoding on
both sides (alpha 0.6) on Qwen3-235B traffic, tokens per four-year $ with the HGX B300 = 1, the lower of the chat and coding
windows (proxy: steady x the family seed's measured traffic adjustment) [model x sim proxy]
(results/EXP54/partA_summary.json, best_by_flop_per_byte). Run: python3 -B deck_figs/exp54_redesign.py
"""
import json

from style import HBM, HBM_L, INK, LIGHT, ORANGE, RES, apply, plt, save


def main(name="exp54_redesign"):
    apply()
    s = json.loads((RES / "EXP54" / "partA_summary.json").read_text())["best_by_flop_per_byte"]
    fbs = sorted({float(k.split("|")[1]) for k in s if k.split("|")[0] in ("hbm4", "hbm3e")})
    fig, ax = plt.subplots(figsize=(16.0, 5.4))
    w = 0.38
    for j, (fam, lab, col) in enumerate((("hbm4", "HBM4 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM))):
        for i, fb in enumerate(fbs):
            v = s.get(f"{fam}|{fb}")
            if not v:
                ax.text(i + (j - 0.5) * w, 0.03, "none", ha="center", va="bottom", fontsize=19, color=INK, rotation=90)
                continue
            y = min(v["proxy_chat"], v["proxy_coding"])
            x = i + (j - 0.5) * w
            ax.bar(x, y, w * 0.92, color=col, edgecolor=HBM, linewidth=2, label=lab if i == 0 or (fam == "hbm3e" and fb == 150) else None)
            ax.text(x, y + 0.02, f"{y:.2f}", ha="center", va="bottom", fontsize=19, color=INK, rotation=90)
    n = len(fbs)
    ax.bar(n + 0.2, 1.0, 0.5, color=ORANGE)
    ax.text(n + 0.2, 1.03, "1.00", ha="center", va="bottom", fontsize=18, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n + 0.2], [f"{int(f)}" for f in fbs] + ["HGX\nB300"], fontsize=19)
    ax.set_xlabel("chip compute per byte of memory bandwidth (FLOP/byte)", fontsize=21)
    ax.set_ylabel("tokens per four-year $ (B300 = 1),\nlower of chat and coding", fontsize=21)
    ax.set_ylim(0, 1.35)
    ax.legend(loc="upper right", fontsize=19, frameon=False, ncol=2)
    save(fig, name)


if __name__ == "__main__":
    main()

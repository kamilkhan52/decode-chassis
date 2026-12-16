"""Slide 'cxl_tier' figure (15 Dec, research; EXP72, Kamil's direction 1 variant c): one HGX B300 plus N boxes that hold the KV
cache and run decode attention. Per workload, tokens per four-year $ of the whole system with the B300 alone = 1 (its bar shown):
the EXP21 box (host CPUs, Ethernet-class switch, 800G network), the CPU-less box with a CXL switch (same network), and the same box
reached over each GPU's PCIe 6 x16. Bars: central setting (network at 80 % of line rate, 70 % on the harsher arm; optimistic);
black ticks: central_neteq (network at the GPU's own fitted collective efficiency, 17.6 %; the fair case). Both efficiencies are
read from model/split_decode.py and tools/exp72_cxl_kv_tier.py, not typed in.
Drawn 15.6 x 5.7 in for display at 1560 x 570 px (0.5 scale): 19 pt = 26 px displayed, nothing smaller.
Data: results/EXP72/analysis.json, drafts/summary.json (last group: Llama with draft tokens on both sides) [model]. Run: python3 -B deck_figs/exp72_cxl_tier.py
"""
import json
import sys

from style import INK, INK2, ORANGE, REPO, RES, SURFACE, TEAL, apply, plt, save

FS = 21        # main text (29 px displayed)
FS_S = 19      # smallest text (26 px displayed)
WL = [("deepseek_v3_8k", "DeepSeek\nR1 8k"), ("deepseek_v32_32k", "DeepSeek\nV3.2 32k"),
      ("deepseek_v32_128k", "DeepSeek\nV3.2 128k"), ("qwen3_235b_8k", "Qwen3\n235B 8k"), ("llama31_70b_8k", "Llama\n70B 8k"),
      ("llama_drafts", "Llama 70B\n8k, drafts\nboth sides")]
# All box arms are the CXL near-memory box family (teal); the arms differ by fill only (r42 colour rule):
# white + teal edge = host CPUs in the box; solid = CPU-less, CXL switch; hatched = CPU-less over PCIe 6;
# cross-hatched = the same with harsher prices.
ARMS = [("exp21_now", "box with host CPUs, 800G network", dict(color="white", edgecolor=TEAL, linewidth=3)),
        ("cpuless_cxl_box", "CPU-less box, CXL switch, 800G network", dict(color=TEAL)),
        ("cxl_attach", "CPU-less box over each GPU's PCIe 6 link",
         dict(color="white", edgecolor=TEAL, linewidth=3, hatch="////")),
        ("cxl_attach_review", "same, harsher link and host prices",
         dict(color="white", edgecolor=TEAL, linewidth=3, hatch="xxx"))]


def efficiencies():
    """Network efficiency of the bars (central) and ticks (central_neteq), from the model code the run used."""
    sys.path[:0] = [str(REPO), str(REPO / "tools")]
    import model.split_decode as SD
    import exp72_cxl_kv_tier as T
    bar, tick = SD.SETTINGS["central"].eta_net, SD.SETTINGS["central_neteq"].eta_net
    T.setup("cxl_attach_review")
    harsh = SD.SETTINGS["central"].eta_net
    return bar, harsh, tick


def main():
    eta_bar, eta_harsh, eta_tick = efficiencies()
    apply()
    a = json.loads((RES / "EXP72/analysis.json").read_text())["arms"]
    dr = json.loads((RES / "EXP72/drafts/summary.json").read_text())   # Llama with drafts on both sides (review check)
    for arm in dr:
        a[arm]["llama_drafts"] = dr[arm]
    fig, ax = plt.subplots(figsize=(15.6, 5.7))
    w = 0.16
    for i, (k, lab) in enumerate(WL):
        ax.bar(i - 2.0 * w, 1.0, w * 0.92, color=ORANGE, label="HGX B300 alone" if i == 0 else None)
        for j, (arm, alab, sty) in enumerate(ARMS):
            s = a[arm][k]
            v, t = s["central"]["ratio_4yr"], s["central_neteq"]["ratio_4yr"]
            x = i + (j - 1.0) * w
            if arm == "cxl_attach_review":
                alab = f"{alab}\n(link at {eta_harsh:.0%} of line rate)".replace("%", " %")
            ax.bar(x, v, w * 0.92 - (0.012 if "edgecolor" in sty else 0), label=alab if i == 0 else None, **sty)
            ax.plot([x - w * 0.46, x + w * 0.46], [t, t], color=INK, lw=4)
            if arm == "cxl_attach":   # label only the PCIe arm (all values in the slide's alt text)
                ax.text(x, v + 0.03, f"{v:.2f}", ha="center", fontsize=FS_S, color=INK, weight="bold",
                        bbox=dict(facecolor=SURFACE, edgecolor="none", pad=0.5), zorder=4)
    ax.axhline(1.0, color=INK2, lw=1.5, zorder=1)
    ax.set_xticks(range(len(WL)))
    ax.set_xticklabels([w_[1] for w_ in WL], fontsize=FS_S, linespacing=1.05)
    ax.set_xlim(-0.5, len(WL) - 0.5)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 alone = 1)", fontsize=FS)
    ax.tick_params(axis="y", labelsize=FS)
    top = max(max(a[arm][k]["central"]["ratio_4yr"] for arm, _, _ in ARMS) for k, _ in WL)
    ax.set_ylim(0, top + 0.15)
    ax.yaxis.grid(True)
    h, l = ax.get_legend_handles_labels()
    h.append(plt.Line2D([], [], color=INK, lw=4))
    l.append(f"black tick: network at the efficiency GPU\ncollectives actually reach, {eta_tick:.1%} (fair case)"
             .replace("%", " %"))
    ax.legend(h, l, loc="upper left", bbox_to_anchor=(1.01, 1.02), fontsize=FS_S, handlelength=1.4, labelspacing=0.45,
              borderaxespad=0, title=f"bars: network at {eta_bar:.0%} of line rate (optimistic)".replace("%", " %"),
              title_fontsize=FS_S, alignment="left")
    fig.subplots_adjust(left=0.075, right=0.6, top=0.97, bottom=0.17)
    save(fig, "exp72_cxl_tier", tight=False)


if __name__ == "__main__":
    main()

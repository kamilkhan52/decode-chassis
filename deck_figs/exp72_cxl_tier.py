"""Slide 'cxl_tier' figure (15 Dec, research; EXP72, Kamil's direction 1 variant c): one HGX B300 plus N boxes that hold the KV
cache and run decode attention. Per workload, tokens per four-year $ of the whole system with the B300 alone = 1 (its bar shown):
the EXP21 box (host CPUs, Ethernet-class switch, 800G network), the CPU-less box with a CXL switch (same network), and the same box
reached over each GPU's PCIe 6 x16. Bars: central setting; black ticks: network at the GPU's own collective efficiency.
Data: results/EXP72/analysis.json, drafts/summary.json (last group: Llama with draft tokens on both sides) [model]. Run: python3 -B deck_figs/exp72_cxl_tier.py
"""
import json

from style import BLUE, BLUE_L, INK, INK2, ORANGE, RES, VIOLET, apply, plt, save

FS = 26
WL = [("deepseek_v3_8k", "DeepSeek-R1\n8k context"), ("deepseek_v32_32k", "DeepSeek-V3.2\n32k"),
      ("deepseek_v32_128k", "DeepSeek-V3.2\n128k"), ("qwen3_235b_8k", "Qwen3-235B\n8k"), ("llama31_70b_8k", "Llama-3.1-70B\n8k")]
ARMS = [("exp21_now", "box with host CPUs, 800G network (6 Dec)", BLUE_L),
        ("cpuless_cxl_box", "CPU-less box, CXL switch inside, 800G network", BLUE),
        ("cxl_attach", "CPU-less box over each GPU's PCIe 6 link", VIOLET),
        ("cxl_attach_review", "same, harsher link and host prices", "#b3a8ee")]


def main():
    apply()
    a = json.loads((RES / "EXP72/analysis.json").read_text())["arms"]
    dr = json.loads((RES / "EXP72/drafts/summary.json").read_text())   # Llama with drafts on both sides (review check)
    for arm in dr:
        a[arm]["llama_drafts"] = dr[arm]
    WL.append(("llama_drafts", "Llama-3.1-70B 8k,\ndrafts both sides"))
    fig, ax = plt.subplots(figsize=(19.0, 8.6))
    w = 0.16
    for i, (k, lab) in enumerate(WL):
        ax.bar(i - 2.0 * w, 1.0, w * 0.92, color=ORANGE, label="HGX B300 alone" if i == 0 else None)
        for j, (arm, alab, col) in enumerate(ARMS):
            s = a[arm][k]
            v, t = s["central"]["ratio_4yr"], s["central_neteq"]["ratio_4yr"]
            x = i + (j - 1.0) * w
            ax.bar(x, v, w * 0.92, color=col, label=alab if i == 0 else None)
            ax.plot([x - w * 0.42, x + w * 0.42], [t, t], color=INK, lw=4)
            if arm == "cxl_attach":   # label only the PCIe arm (all values in the slide's alt text)
                ax.text(x, v + 0.03, f"{v:.2f}", ha="center", fontsize=FS - 4, color=INK, weight="bold")
    ax.set_xticks(range(len(WL)))
    ax.set_xticklabels([w_[1] for w_ in WL], fontsize=FS - 5)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 alone = 1)", fontsize=FS)
    top = max(max(a[arm][k]["central"]["ratio_4yr"] for arm, _, _ in ARMS) for k, _ in WL)
    ax.set_ylim(0, max(1.6, top + 0.55))
    ax.yaxis.grid(True)
    ax.legend(loc="upper left", fontsize=FS - 8, ncol=2)
    ax.plot([2.9, 3.1], [ax.get_ylim()[1] * 0.80] * 2, color=INK, lw=4)
    ax.text(3.15, ax.get_ylim()[1] * 0.80, "black tick: network as efficient as\nthe GPU's own collectives", va="center",
            fontsize=FS - 8, color=INK2)
    fig.subplots_adjust(left=0.09, right=0.99, top=0.97, bottom=0.17)
    save(fig, "exp72_cxl_tier", tight=False)


if __name__ == "__main__":
    main()

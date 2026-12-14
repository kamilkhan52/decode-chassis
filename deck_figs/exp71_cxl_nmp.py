"""Slide 'cxl_nmp' figure (13 Dec, research; EXP71): a CPU-less chassis of CXL near-memory devices (LPDDR5X behind each device's
controller) against the HGX B300 = 1 (bar shown), decode tokens per four-year $ over the four search workloads with drafts on
both sides; best design of each arm of box and fabric inputs, the 512 GB device class (CXL-PNM / KARAT) under the best arm, and
for comparison the HBM3E 9-chip torus with its own host and with a front-end server shared by four boxes.
Black ticks: the same arm's best without drafts. Data: results/EXP71/analysis.json, extras.json [model].
Run: python3 -B deck_figs/exp71_cxl_nmp.py
"""
import json

from style import HBM, INK, INK2, ORANGE, RES, TEAL, apply, plt, save

FS = 26
CXL_C, CXL_L = TEAL, "#9fd1cd"


def main():
    apply()
    a = json.loads((RES / "EXP71/analysis.json").read_text())
    e = json.loads((RES / "EXP71/extras.json").read_text())
    b = lambda arm, key: a[arm][key]["best"][key]["combined_score"]          # noqa: E731
    h = e["no_host"]["hbm3e_torus9_330"]
    rows = [("HGX B300", 1.0, None, ORANGE),
            ("host in box,\n112G switch", b("as_is", "v58"), b("as_is", "v57"), CXL_L),
            ("no host\nin box", b("cpuless", "v58"), b("cpuless", "v57"), CXL_L),
            ("no host,\nCXL switch", b("cpuless_cxl", "v58"), b("cpuless_cxl", "v57"), CXL_C),
            ("no host,\ndirect links", b("cpuless_direct", "v58"), b("cpuless_direct", "v57"), CXL_L),
            ("512 GB\ndevices,\nCXL switch", a["cpuless_cxl"]["v58"]["best_512gb_device"]["combined_score"],
             a["cpuless_cxl"]["v57"]["best_512gb_device"]["combined_score"], CXL_L),
            ("HBM3E torus,\nown host", h["with_host"]["v58"][0], None, HBM),
            ("HBM3E torus,\nshared\nfront end", h["cpuless_mid"]["v58"][0], None, HBM)]
    fig, ax = plt.subplots(figsize=(18.6, 8.6))
    for i, (lab, v, old, col) in enumerate(rows):
        x = i + (0.5 if i >= 6 else 0) + (0.25 if i >= 1 else 0)
        ax.bar(x, v, 0.66, color=col)
        ax.text(x, v + 0.025, f"{v:.2f}", ha="center", fontsize=FS + 2, color=INK, weight="bold")
        if old is not None:
            ax.plot([x - 0.33, x + 0.33], [old, old], color=INK, lw=4)
        rows[i] = (lab, v, old, col, x)
    ax.axhline(1.0, color=INK2, lw=2)
    ax.set_xticks([r[4] for r in rows])
    ax.set_xticklabels([r[0] for r in rows], fontsize=FS - 5)
    ax.set_ylim(0, 1.22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=FS)
    ax.yaxis.grid(True)
    ax.text(3.25, 1.12, "boxes of CXL near-memory devices (LPDDR5X)", ha="center", fontsize=FS - 3, color=TEAL)
    ax.text(7.0, 1.12, "for comparison", ha="center", fontsize=FS - 3, color=HBM)
    ax.plot([1.3, 1.7], [0.93, 0.93], color=INK, lw=4)
    ax.text(1.8, 0.93, "black tick: without draft tokens", va="center", fontsize=FS - 5, color=INK2)
    save(fig, "exp71_cxl_nmp")


if __name__ == "__main__":
    main()

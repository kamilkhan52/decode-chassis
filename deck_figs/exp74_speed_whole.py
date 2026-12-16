"""EXP74 figure (15 Dec): per-user speed and whole-request cost on the speculation basis (drafts on both sides).
Left: four-workload tokens per four-year $ with the HGX B300 at the same per-user speed = 1, for the search's HBM3E leaders, its
HBM4 leader and the GDDR7-via-chiplets seed at 20 / 35 / 50 / 75 tok/s per user; solid to the GPU-favourable reference after the
review (monotone envelope over speed; 20 tok/s strict, factor read at the slowest measured run; 75 tok/s straight-line frontier),
hatched to the central reading (Qwen3 x1.33, Llama calibrated on Llama); at 75 a whisker to the reading with R1's factor
interpolated between measured runs. results/EXP74/readings.json.
Right: decode-only and whole-request (prefill on B300 GPUs, both sides) tokens per four-year $, B300 = 1, best design per model;
solid to the GPU-favourable reading, hatched to the other; whisker over prefill efficiency 1.3-3.0 PFLOP/s per GPU.
results/EXP74/whole_request.json.  [model]  Run: python3 -B deck_figs/exp74_speed_whole.py
"""
import json

from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from style import BLUE, BLUE_L, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, ORANGE_L, RES, SURFACE, apply, plt, save

# Colour = memory family (HBM3E dark plum, HBM4 light plum, GDDR7 blue); variants of one family differ by fill style:
# the HBM3E torus is dark plum with a white cross-hatch ("xx" drawn in white over the fill, plum outline).
DES = [("hbm3e_mesh8_330", "HBM3E, 8 chips, full mesh", HBM, HBM, None),
       ("hbm3e_torus9_330", "HBM3E, 9-chip torus", HBM, HBM, "xx"),
       ("hbm4_torus9_210", "HBM4, 9-chip torus", HBM_L, HBM, None),
       ("seed_gddr7_fanout", "GDDR7 via chiplets", BLUE_L, BLUE, None)]
SPEEDS = [("20", "20"), ("35", "35"), ("50", "50"), ("75", "75")]


def hbar(ax, x, lo, hi, w, fc, ec, hatch=None, hatch_white=False):
    if hatch and hatch_white:
        # matplotlib 3.9 draws the hatch in the edge colour: draw the white hatch first, then the outline on top
        ax.bar(x, lo, w, color=fc, edgecolor="white", linewidth=0, hatch=hatch)
        ax.bar(x, lo, w, fill=False, edgecolor=ec, linewidth=2)
    else:
        ax.bar(x, lo, w, color=fc, edgecolor=ec, linewidth=2, hatch=hatch)
    if hi > lo:
        ax.bar(x, hi - lo, w, bottom=lo, color=SURFACE, edgecolor=ec, linewidth=2, hatch="//")


def main(name="exp74_speed_whole"):
    apply()
    plt.rcParams["hatch.linewidth"] = 2.5
    s = json.loads((RES / "EXP74" / "readings.json").read_text())
    wr = json.loads((RES / "EXP74" / "whole_request.json").read_text())["cases"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(17.5, 6.6), gridspec_kw=dict(width_ratios=[1.15, 1]))
    w = 0.16
    for gi, (k, lab) in enumerate(SPEEDS):
        for j, (dn, dl, fc, ec, ht) in enumerate(DES):
            r = s["designs"][dn]
            lo, hi = r[f"u{k}|gpu_favourable|monotone"]["score"], r[f"u{k}|central|monotone"]["score"]
            x = gi + (j - 2) * w
            hbar(a, x, lo, hi, w * 0.92, fc, ec, hatch=ht, hatch_white=True)
            top = hi
            if k == "75":
                alt = r["u75|gpu_favourable|interp75_monotone"]["score"]
                a.plot([x, x], [lo, alt], color=INK, lw=2.5)
                a.plot([x - w * 0.3, x + w * 0.3], [alt, alt], color=INK, lw=2.5)
            if j < 2:
                a.text(x, top + 0.02, f"{lo:.2f}", ha="center", va="bottom", fontsize=19, color=INK, rotation=90)
        x = gi + 2 * w
        a.bar(x, 1.0, w * 0.92, color=ORANGE_L, edgecolor=ORANGE, linewidth=2)
    a.axhline(1.0, color=INK2, lw=1.5, zorder=0)
    a.set_xticks(range(len(SPEEDS)), [f"{l} tok/s" for _, l in SPEEDS], fontsize=23)
    a.set_xlabel("per-user speed (tokens/s per user)", fontsize=22)
    a.set_ylabel("tokens per four-year $\n(HGX B300 at that speed = 1)", fontsize=22)
    a.set_ylim(0, 1.45)
    a.set_yticks([0, 0.5, 1.0, 1.5])
    a.tick_params(labelsize=20)
    a.set_title("Per-user speed: four models", fontsize=24, color=INK, loc="left")
    hl = [(Patch(facecolor=fc, edgecolor="white", linewidth=0, hatch=ht), Patch(fill=False, edgecolor=ec, linewidth=2))
          if ht else Patch(facecolor=fc, edgecolor=ec, linewidth=2) for _, _, fc, ec, ht in DES]
    hlab = [dl for _, dl, _, _, _ in DES]

    # Right panel: decode only vs whole request
    G = [("R1", "R1", None),
         ("qwen3_chat", "Qwen3\nchat", ("gpu_favourable", "primary", "hbm3e_mesh8_330")),
         ("qwen3_coding", "Qwen3\ncoding", ("gpu_favourable", "primary", "hbm3e_mesh8_330")),
         ("llama_coding", "Llama\ncoding", ("bound", "central", "seed_hbm3e"))]
    for gi, (c, lab, spec) in enumerate(G):
        if spec is None:
            v = wr["r1_mooncake"]["designs"]["hbm3e"]
            dec = (v["decode_only"], v["decode_only"])
            whl = (v["whole_high_eff"], v["whole_high_eff"], v["whole_low_eff"])
        else:
            lo_k, hi_k, dn = spec
            vl, vh = wr[c]["readings"][lo_k]["designs"][dn], wr[c]["readings"][hi_k]["designs"][dn]
            dec = (vl["decode_only"], vh["decode_only"])
            whl = (vl["whole_high_eff"], vh["whole_high_eff"], max(vl["whole_low_eff"], vh["whole_low_eff"],
                                                                    vl["whole_high_eff"], vh["whole_high_eff"]))
            wlo = min(vl["whole_low_eff"], vh["whole_low_eff"], vl["whole_high_eff"], vh["whole_high_eff"])
        x0, x1, x2 = gi - 0.25, gi, gi + 0.25
        hbar(b, x0, min(dec), max(dec), 0.23, HBM, HBM)
        b.text(x0, max(dec) + 0.02, f"{dec[0]:.2f}", ha="center", va="bottom", fontsize=19, color=INK, rotation=90)
        hbar(b, x1, min(whl[0], whl[1]), max(whl[0], whl[1]), 0.23, SURFACE, HBM, hatch="..")
        if spec is None:
            wlo, whi = min(whl), max(whl)
        else:
            whi = whl[2]
        b.errorbar(x1, whl[0], yerr=[[max(0, whl[0] - wlo)], [max(0, whi - whl[0])]], color=INK2, capsize=5, lw=2)
        b.text(x1, max(whi, max(whl[0], whl[1])) + 0.02, f"{whl[0]:.2f}", ha="center", va="bottom", fontsize=17, color=INK,
               rotation=90)
        b.bar(x2, 1.0, 0.23, color=ORANGE_L, edgecolor=ORANGE, linewidth=2)
    b.axhline(1.0, color=INK2, lw=1.5, zorder=0)
    b.set_xticks(range(len(G)), [g[1] for g in G], fontsize=19)
    b.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    b.set_ylim(0, 1.95)
    b.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    b.tick_params(axis="y", labelsize=20)
    b.text(0.02, 0.97, "whisker: GPU prefill 1.3–3.0 PFLOP/s", transform=b.transAxes, ha="left", va="top",
           fontsize=17, color=INK2)
    b.set_title("Decode only vs whole request (best HBM3E)", fontsize=24, color=INK, loc="left")
    hl += [Patch(facecolor=ORANGE_L, edgecolor=ORANGE, linewidth=2),
           Patch(facecolor=SURFACE, edgecolor=INK2, linewidth=2, hatch="//"),
           Line2D([0], [0], color=INK, lw=2.5),
           Patch(facecolor=HBM, edgecolor=HBM, linewidth=2),
           Patch(facecolor=SURFACE, edgecolor=HBM, linewidth=2, hatch="..")]
    hlab += ["HGX B300", "hatched: to the central B300 reading", "left, 75: B300 factor interpolated between runs",
             "right: decode only", "right: whole request (decode + GPU prefill)"]
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.36, wspace=0.28)
    fig.legend(hl, hlab, handler_map={tuple: HandlerTuple(ndivide=1)}, loc="lower center", ncol=3, fontsize=19, frameon=False, handlelength=1.1, columnspacing=1.2)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()

"""fig_anchors (slide 21, outside): two outside anchors, small figure beside the evidence cards.

Top: RTX PRO 6000 (an off-the-shelf GDDR7 card, PCIe only) vs HGX B300, measured by SemiAnalysis InferenceX, Qwen3.5-397B
FP4, SGLang, 8k in / 1k out, aggregated serving, no MTP: output tok/s per GPU vs tok/s per user, Pareto frontier over the
layouts in the file [benchmark]. results/anchors/qwen35_rtx6000pro_vs_b300.csv (fields hw, tp, ep, conc, tok_s_user,
out_tok_s_per_gpu, date, image); raw: data/external/inferencex_2026-12-04/bench_Qwen3.5-397B-A17B.json;
docs/anchor_rtx_pro_6000.md (table and "about 16x").
Bottom: Tenstorrent Galaxy (32 Wormhole chips, Ethernet mesh), Llama-3.3-70B, time per token: measured 14.0 ms
[measured, vendor-published: tt-metal PERF.md, via docs/lit/F_chassis_overheads.md row L12] vs our step model at the
design case (20 µs per layer) and GPU-equal overheads (53 µs) [model], both parsed from docs/anchor_tenstorrent_galaxy.md
(table column "Interpolated to 0.78 B").
Usage: cd deck_figs && python3 -B fam_c_anchors.py
"""
import csv
import re

from style import apply, save, BLUE, ORANGE, INK, INK2, MUTED, GRID, SURFACE, LIGHT, RES, REPO
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

rows = list(csv.DictReader(open(RES / "anchors" / "qwen35_rtx6000pro_vs_b300.csv")))


def pareto(hw):
    pts = sorted(((float(r["tok_s_user"]), float(r["out_tok_s_per_gpu"])) for r in rows if r["hw"] == hw), reverse=True)
    out, best = [], -1
    for u, g in pts:              # walking from fastest per-user speed down: keep points that raise per-GPU output
        if g > best:
            out.append((u, g))
            best = g
    return sorted(out)


b3, rtx = pareto("b300"), pareto("rtx6000pro")
dates = {hw: sorted({r["date"] for r in rows if r["hw"] == hw}) for hw in ("b300", "rtx6000pro")}
# the doc's comparison points: B300 TP2 EP2 conc 128 (27.7 tok/s/user, 1,685) vs RTX TP4 conc 16 (28.8, 108)
pb = max(b3, key=lambda p: p[1])
pr = [p for p in rtx if 28 <= p[0] <= 30][0]
gap = pb[1] / pr[1]
assert round(pb[0], 1) == 27.7 and round(pb[1]) == 1685 and round(pr[0], 1) == 28.9 and round(pr[1]) == 108, (pb, pr)
assert 15 <= gap <= 16.5, gap                       # doc: "about 16x the output per GPU"

doc = (REPO / "docs" / "anchor_tenstorrent_galaxy.md").read_text()
eq = float(re.search(r"\| GPU-equal overheads \(53 µs per layer, 1× collectives\) \|[^|]*\|[^|]*\| \*\*≈ ([0-9.]+) ms", doc).group(1))
de = float(re.search(r"\| Design case \(20 µs per layer\) \|[^|]*\|[^|]*\| \*\*≈ ([0-9.]+) ms", doc).group(1))
meas = float(re.search(r"\| \*\*Measured\*\* \|[^|]*\|[^|]*\| \*\*([0-9.]+) ms", doc).group(1))
assert (de, meas, eq) == (12.8, 14.0, 15.7), (de, meas, eq)

apply()
fig, (a1, a2) = plt.subplots(2, 1, figsize=(9.5, 6.8), gridspec_kw=dict(height_ratios=[2.3, 1.1]))
# --- top: per-GPU output vs per-user speed
a1.set_yscale("log")
for pts, col, lab in ((b3, ORANGE, "HGX B300"), (rtx, INK2, "RTX PRO 6000")):
    a1.plot([p[0] for p in pts], [p[1] for p in pts], color=col, lw=3.5, zorder=2)
    a1.scatter([p[0] for p in pts], [p[1] for p in pts], s=150, color=col, edgecolors=SURFACE, linewidths=2, zorder=3)
a1.text(95, 950, "HGX B300", color=ORANGE, fontsize=25, ha="left", va="bottom")
a1.text(92, 19, "RTX PRO 6000\n(GDDR7, PCIe)", color=INK2, fontsize=24, ha="left", va="center", linespacing=1.0)
a1.annotate("", xy=(pb[0] - 1, pb[1] * 0.9), xytext=(pb[0] - 1, pr[1] * 1.12),
            arrowprops=dict(arrowstyle="<|-|>", color=INK, lw=2, mutation_scale=20))
a1.text(pb[0] + 3, (pb[1] * pr[1]) ** 0.5, f"{gap:.0f}× per GPU", fontsize=25, color=INK, ha="left", va="center")
a1.set_xlim(0, 190)
a1.set_ylim(10, 3000)
a1.yaxis.set_major_locator(FixedLocator([10, 100, 1000]))
a1.yaxis.set_minor_locator(NullLocator())
a1.set_yticklabels(["10", "100", "1,000"])
a1.set_xticks([25, 50, 100, 150])
a1.grid(axis="y", color=GRID, lw=1)
a1.set_ylabel("Output tok/s\nper GPU (log)", fontsize=24)
a1.set_xlabel("Tok/s per user (Qwen3.5-397B, measured)", fontsize=24, labelpad=4)
# --- bottom: Galaxy time per token
vals = [(de, "model,\n20 µs per layer", BLUE, "o"), (meas, "measured", INK, "D"), (eq, "model,\nGPU-equal", BLUE, "o")]
a2.plot([de, eq], [0, 0], color=LIGHT, lw=3, zorder=1)
for v, lab, col, mk in vals:
    a2.scatter(v, 0, s=230 if mk == "D" else 200, color=col, marker=mk, edgecolors=SURFACE, linewidths=2, zorder=3)
    a2.text(v, 0.28, f"{v:.1f}", ha="center", va="bottom", fontsize=24, color=col)
    a2.text(v, -0.28, lab, ha="center", va="top", fontsize=24, color=col, linespacing=1.0)
a2.set_ylim(-2.25, 1.05)
a2.set_xlim(11.6, 16.9)
a2.set_yticks([])
a2.spines["left"].set_visible(False)
a2.set_xticks([12, 13, 14, 15, 16])
a2.set_xlabel("Galaxy, 32 chips, Llama-70B: ms per token", fontsize=24, labelpad=4)
fig.tight_layout(h_pad=0.6)
save(fig, "fig_anchors", tight=False)
print("B300 pareto", b3, "\nRTX pareto", rtx, "\ngap", round(gap, 2), "dates", dates, "\nGalaxy", de, meas, eq)

"""fig_headline_scatter (slide `headline`; file name kept): DeepSeek-R1 at 35 tok/s per user, grouped bars by setting of
thousand tokens/s per $1M purchase price and thousand tokens/s per box, HGX B300 bar on top, support-bar lines at 1.5× and
0.5× the B300; ratios as labels only (Kamil 6 Dec, no ratio axes). Was a ratio scatter until 13 Dec.

Data: results/EXP06/run/analysis.csv (experiment 6, symmetric recalibration) rows model=deepseek_v3, tok_s_user=35,
fields per_usd, throughput (as fitted), symmetric_per_usd, symmetric_throughput (shared speed-up) [model];
launch-day attention range: results/EXP07/analysis.json part_a (gpu_equal_overheads) interpolated at eta 0.078 and 0.201,
the ends of the at-launch range in experiments/EXP07_mla_kernel_maturity.md ("defensible at-launch range") [model from
measured]. Support bar (EXP02 prereg): >= 1.5x per $ and >= 0.5x throughput.
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_headline_scatter.py
"""
import json

import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

from fam_b_common import SETTING_NAMES, close, exp06, exp06_case
from style import BLUE, BLUE_L, GRID, INK, INK2, MUTED, ORANGE, RED, RES, SURFACE, apply, save

S = {k: exp06("deepseek_v3", 35, k) for k in SETTING_NAMES}
ge = S["gpu_equal_overheads"]
# INVENTORY §2 EXP06 (35 tok/s/user; per $ as fitted / throughput / shared per $ (throughput)).
close(ge["per_usd"], 1.01, 0.006, "GPU-equal per $")
close(ge["throughput"], 0.33, 0.006, "GPU-equal throughput")
close(ge["symmetric_per_usd"], 1.57, 0.006, "GPU-equal shared per $")
close(ge["symmetric_throughput"], 0.51, 0.006, "GPU-equal shared throughput")
for k, (pu, th) in {"optimistic_overheads": (1.23, 0.40), "base": (1.08, 0.35), "reference": (0.89, 0.34),
                    "sober": (0.79, 0.30), "as_measured_rtx_pro": (0.43, 0.17), "reference_alpha_low": (0.74, None),
                    "reference_alpha_high": (1.09, None)}.items():
    close(S[k]["per_usd"], pu, 0.006, f"{k} per $")
    if th is not None:
        close(S[k]["throughput"], th, 0.006, f"{k} throughput")
# shared-error readings inside the support region (brief §E9): design case 1.68x at 0.54x, optimistic 1.90x at 0.61x.
for k, (pu, th) in {"base": (1.68, 0.54), "optimistic_overheads": (1.90, 0.61)}.items():
    close(S[k]["symmetric_per_usd"], pu, 0.006, f"{k} shared per $")
    close(S[k]["symmetric_throughput"], th, 0.006, f"{k} shared throughput")

pa = [r for r in json.loads((RES / "EXP07" / "analysis.json").read_text())["part_a"]
      if r["setting"] == "gpu_equal_overheads"]


def at_eta(eta, key):
    pts = sorted((r["eta_attn"], r[key]) for r in pa)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= eta <= x1:
            return y0 + (eta - x0) / (x1 - x0) * (y1 - y0)
    raise ValueError(eta)


# draft (MTP) acceptance of the two acceptance variants, parsed from tools/exp04_slide.py setting labels.
import re
ACC = {k: v for k, v in re.findall(r'"(reference_alpha_(?:low|high))": "Reference, MTP acceptance ([0-9.]+)"',
                                    (RES.parent / "tools" / "exp04_slide.py").read_text())}
assert ACC == {"reference_alpha_low": "0.62", "reference_alpha_high": "0.79"}, ACC

launch = [(at_eta(e, "throughput"), at_eta(e, "per_usd")) for e in (0.078, 0.201)]
close(launch[0][1], 0.45, 0.006, "launch-day low per $")
close(launch[1][1], 0.78, 0.006, "launch-day high per $")

# Absolute basis (Kamil 6 Dec, no ratio axes; r37 visual A major 1, minor 8): every setting's case file uses the same
# B300 reference (asserted), so chassis = ratio × B300 on both axes; the launch-day range uses EXP07's part_a ratios,
# whose B300 is the same (its fitted-efficiency point equals the GPU-equal setting).
CASES = {k: exp06_case("deepseek_v3", 35, k) for k in SETTING_NAMES}
B_TOK = CASES["gpu_equal_overheads"]["gpu_tok_s"]                 # tokens/s per box
B_USD = CASES["gpu_equal_overheads"]["gpu_tok_s_per_kusd"]        # tokens/s per $1,000 = thousand tokens/s per $1M
for k, c in CASES.items():
    close(c["gpu_tok_s"], B_TOK, 1e-6, f"{k} B300 tokens/s")
    close(c["gpu_tok_s_per_kusd"], B_USD, 1e-9, f"{k} B300 per $")
    close(c["best"]["tok_s_per_kusd"] / B_USD, S[k]["per_usd"], 0.0006, f"{k} case vs csv per $")
    close(c["best"]["tok_s"] / B_TOK, S[k]["throughput"], 0.0006, f"{k} case vs csv throughput")
close(at_eta(0.318, "per_usd"), ge["per_usd"], 0.006, "EXP07 part_a at fitted eta vs GPU-equal")

SHARED = ("optimistic_overheads", "base", "gpu_equal_overheads")   # the readings that reach the support region
order = ["optimistic_overheads", "base", "gpu_equal_overheads", "reference_alpha_high", "reference", "sober",
         "reference_alpha_low", "as_measured_rtx_pro"]
names = {"gpu_equal_overheads": "GPU-equal (headline)",
         "reference_alpha_high": f"Reference, draft acceptance {ACC['reference_alpha_high']}",
         "reference_alpha_low": f"Reference, draft acceptance {ACC['reference_alpha_low']}",
         "reference": f"Reference (draft acceptance {S['reference'].get('alpha', '') or 'fitted'})"}
names["reference"] = "Reference"
rows = [("HGX B300", "b300", None)] + [(names.get(k, SETTING_NAMES[k]), "set", k) for k in order] + \
       [("GPU-equal, launch-day kernels", "launch", None)]

apply()
fig, axes = plt.subplots(1, 2, figsize=(18, 8.0), sharey=True, gridspec_kw=dict(wspace=0.08))
H = 0.38
BB = dict(fc=SURFACE, ec="none", pad=0.3)
for ax, (metric, B, key, skey, lkey, title, bar_x) in zip(axes, (
        ("usd", B_USD, "per_usd", "symmetric_per_usd", "per_usd", "Thousand tokens/s per $1M purchase price", 1.5),
        ("tok", B_TOK / 1e3, "throughput", "symmetric_throughput", "throughput", "Thousand tokens/s per box", 0.5))):
    ax.grid(axis="x", color=GRID, lw=1, zorder=0)
    vmax = 0
    for y, (name, kind, k) in enumerate(rows):
        if kind == "b300":
            ax.barh(y, B, H * 2 * 0.9, color=ORANGE, zorder=3)
            ax.text(B * 1.02 + 0.5, y, f"{B:.0f}", va="center", ha="left", fontsize=24, color=INK, bbox=BB, zorder=5)
            vmax = max(vmax, B)
            continue
        if kind == "launch":
            lo, hi = (B * at_eta(e, lkey) for e in (0.078, 0.201))
            ax.barh(y, hi - lo, H * 2 * 0.9, left=lo, color=RED, alpha=0.85, zorder=3)
            ax.text(hi + B * 0.02, y, f"{lo / B:.2f}–{hi / B:.2f}×", va="center", ha="left", fontsize=24,
                    color=RED, bbox=BB, zorder=5)
            continue
        r = S[k]
        two = k in SHARED
        fit = B * r[key]
        yf = y - H / 2 if two else y
        hd = k == "gpu_equal_overheads"
        ax.barh(yf, fit, H * 0.92 if two else H * 2 * 0.9, color=BLUE if hd else BLUE_L, edgecolor=BLUE, lw=1.6,
                zorder=3)
        ax.text(fit + B * 0.02, yf - (0.06 if two else 0), f"{r[key]:.2f}×", va="center", ha="left", fontsize=24, color=INK,
                weight="bold" if hd else "normal", bbox=BB, zorder=5)
        vmax = max(vmax, fit)
        if two:
            sh = B * r[skey]
            ax.barh(y + H / 2, sh, H * 0.92, color=SURFACE, edgecolor=BLUE, hatch="//", lw=2.2, zorder=3)
            ax.text(sh + B * 0.02, y + H / 2 + 0.05, f"{r[skey]:.2f}×", va="center", ha="left", fontsize=24, color=BLUE,
                    bbox=BB, zorder=5)
            vmax = max(vmax, sh)
    ax.axvline(B * bar_x, color=RED, lw=2.4, ls=(0, (5, 3)), zorder=4)
    ax.text(B * bar_x, -0.78, f"support bar {bar_x:g} × B300", color=RED, fontsize=24, ha="center", va="center",
            bbox=BB, zorder=6)
    ax.set_xlim(0, max(vmax, B * bar_x) * 1.25)
    ax.set_xlabel(title, fontsize=26)
    ax.tick_params(axis="y", length=0)
axes[0].set_yticks(range(len(rows)), [r[0] for r in rows])
axes[0].tick_params(axis="y", labelsize=24, labelcolor=INK)
for t, (_, kind, k) in zip(axes[0].get_yticklabels(), rows):
    t.set_color({"b300": ORANGE, "launch": RED}.get(kind, INK))
    if k == "gpu_equal_overheads":
        t.set_fontweight("bold")
axes[0].set_ylim(len(rows) - 0.5, -1.05)
axes[1].spines["left"].set_visible(False)
handles = [Rectangle((0, 0), 1, 1, fc=BLUE_L, ec=BLUE, label="Chassis, as fitted"),
           Rectangle((0, 0), 1, 1, fc=SURFACE, ec=BLUE, hatch="//", label="Chassis, shared speed-up"),
           Rectangle((0, 0), 1, 1, fc=RED, alpha=0.85, label="Launch-day range")]
fig.legend(handles=handles, loc="upper right", ncol=3, fontsize=24, bbox_to_anchor=(0.995, 1.0), handlelength=1.4,
           columnspacing=1.4)
fig.text(0.005, 0.985, "Labels: chassis ÷ HGX B300", ha="left", va="top", fontsize=24, color=INK2)
fig.subplots_adjust(left=0.3, right=0.99, top=0.88, bottom=0.12)
save(fig, "fig_headline_scatter", tight=False)

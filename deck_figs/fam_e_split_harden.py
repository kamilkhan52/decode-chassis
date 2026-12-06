"""fig_split_harden.png (EXP22): experts on a GDDR7 chassis beside the B300 fail the robustness gate.

Per workload, (B300 + expert chassis) ÷ B300 alone, decode tokens per four-year $ at 35 tok/s per user, for the
corrected central model, serial batches (no two-batch overlap, the worst preregistered single stress), the central
model against the stronger B300 reference (measured frontier), and the combined timing + routing stress.
Data: results/EXP22/audit.json -> workloads[i].settings[<setting>].best_ratio_4yr / best_ratio_stronger_b300.
"""
from fam_e_common import close, load
from style import BLUE, BLUE_L, INK, INK2, MUTED, GRID, RED, SURFACE, apply, plt, save
from matplotlib.ticker import FuncFormatter

apply()
audit = load("EXP22/audit.json")
assert audit["target_tok_s_per_user"] == 35, audit["target_tok_s_per_user"]
NAMES = {("deepseek_v3", 8192): "DeepSeek-R1, 8k", ("deepseek_v32", 32768): "DeepSeek-V3.2, 32k",
         ("deepseek_v32", 131072): "DeepSeek-V3.2, 128k", ("qwen3_235b", 8192): "Qwen3-235B, 8k"}
TRACKS = [  # setting, field, legend label, marker, face, edge
    ("central22", "best_ratio_4yr", "central", "o", BLUE, "white"),
    ("s1_no_pingpong", "best_ratio_4yr", "serial batches", "s", "white", BLUE),
    ("central22", "best_ratio_stronger_b300", "stronger B300", "D", "white", INK),
    ("adv22", "best_ratio_4yr", "timing + routing stress", "X", RED, "white"),
]
EXPECT = {"central22/best_ratio_4yr": (1.230, 1.212, 1.067, 1.458),
          "s1_no_pingpong/best_ratio_4yr": (0.843, 0.891, 0.879, 0.977),
          "central22/best_ratio_stronger_b300": (0.796, 0.784, 0.690, 0.943),
          "adv22/best_ratio_4yr": (0.659, 0.720, 0.731, 0.574)}
BAR = 1.10
close(audit["admission_ratio"], BAR, 1e-9, "EXP22 preregistered bar")

fig, ax = plt.subplots(figsize=(17, 6.0))
rows = audit["workloads"]
for i, w in enumerate(rows):
    s = w["settings"]
    vals = []
    for setting, field, *_ in TRACKS:
        v = s[setting][field]
        close(v, EXPECT[f"{setting}/{field}"][i], 0.0015, f"{w['model']} {w['isl']} {setting} {field}")
        vals.append(v)
    ax.plot([min(vals), max(vals)], [i, i], color=BLUE_L, linewidth=14, solid_capstyle="round", zorder=1)
    for (setting, field, label, mk, face, edge), v in zip(TRACKS, vals):
        ms = 22 if mk == "o" else 19
        ax.plot(v, i, marker=mk, linestyle="none", markersize=ms, markerfacecolor=face,
                markeredgecolor=edge if mk != "s" else BLUE, markeredgewidth=3.0 if face == "white" else 2.0,
                zorder=3 if mk != "o" else 4, label=label if i == 0 else None)
    ax.text(vals[0] + 0.025, i, f"{vals[0]:.2f}×", va="center", ha="left", color=INK, fontsize=26, zorder=5,
            bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))
    ax.text(min(vals) - 0.03, i, f"{min(vals):.2f}×", va="center", ha="right", color=INK2, fontsize=26)

ax.axvline(1.0, color=INK2, linewidth=2.6, zorder=2)
ax.axvline(BAR, color=RED, linewidth=2.6, linestyle=(0, (5, 3)), zorder=2)
ax.text(1.0 - 0.01, -0.62, "parity", ha="right", va="center", color=INK2, fontsize=26)
ax.text(BAR + 0.01, -0.62, f"preregistered bar {BAR:.2f}×", ha="left", va="center", color=RED, fontsize=26)
ax.set_yticks(range(len(rows)), [NAMES[(w["model"], w["isl"])] for w in rows])
ax.set_ylim(len(rows) - 0.5, -0.85)
ax.set_xlim(0.40, 1.62)
ax.set_xticks([0.5, 0.75, 1.0, 1.25, 1.5])
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
ax.grid(axis="x", color=GRID)
ax.spines["left"].set_visible(False)
ax.tick_params(axis="y", length=0, pad=10, labelsize=27, labelcolor=INK)
ax.set_xlabel("(B300 + expert chassis) ÷ B300 alone, tokens per four-year $ at 35 tok/s per user", fontsize=26)
fig.legend(loc="upper center", ncol=4, bbox_to_anchor=(0.55, 1.0), fontsize=26, handletextpad=0.2,
           columnspacing=1.2)
fig.tight_layout(rect=(0, 0, 1, 0.89))
save(fig, "fig_split_harden", tight=False)

"""fig_split_harden.png (EXP22): experts on a GDDR7 chassis beside the B300 fail the robustness gate.

Rebuilt 6 Dec 2026 as absolute bars (Kamil: no ratio axes). Per workload, decode tokens/s per $1,000 of four-year cost
(purchase + power) at 35 tok/s per user, for:
  B300 alone (fitted model)       cases/<w>_35_central22.json  b300.per_4yr_usd
  stronger B300 alone             audit.json settings.central22.strong_b300_tok_s ÷ B300 four-year cost
                                  (cost = b300.tok_s / b300.per_4yr_usd of the central case; audit_exp22.py does the same)
  B300 + chassis, central         cases/<w>_35_central22.json  best.per_4yr_usd
  B300 + chassis, serial batches  cases/<w>_35_s1_no_pingpong.json  best.per_4yr_usd
  (combined stress, cases/<w>_35_adv22.json, is checked but not drawn: it speeds up the B300 too; values in the notes)
Pass mark: 1.10 × the fitted B300 alone (audit.json admission_ratio), a dashed tick over the two chassis bars.
Every ratio implied by the bars is checked against audit.json (best_ratio_4yr, best_ratio_stronger_b300).
"""
import json

from fam_e_common import close, load
from style import BLUE, BLUE_L, INK, GRID, ORANGE, RES, SURFACE, apply, plt, save
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

apply()
audit = load("EXP22/audit.json")
assert audit["target_tok_s_per_user"] == 35, audit["target_tok_s_per_user"]
BAR = close(audit["admission_ratio"], 1.10, 1e-9, "EXP22 preregistered bar")
KEYS = {("deepseek_v3", 8192): ("deepseek_v3_8k", "DeepSeek-R1\n8k context"),
        ("deepseek_v32", 32768): ("deepseek_v32_32k", "DeepSeek-V3.2\n32k context"),
        ("deepseek_v32", 131072): ("deepseek_v32_128k", "DeepSeek-V3.2\n128k context"),
        ("qwen3_235b", 8192): ("qwen3_235b_8k", "Qwen3-235B\n8k context")}
# ratios the research hand-off quotes (PENDING_FROM_RESEARCH / EXP22 note); the bars must reproduce them
EXPECT = {"central": (1.230, 1.212, 1.067, 1.458), "serial": (0.843, 0.891, 0.879, 0.977),
          "stronger": (0.796, 0.784, 0.690, 0.943), "combined": (0.659, 0.720, 0.731, 0.574)}


def case(stem, setting):
    return json.loads((RES / "EXP22" / "cases" / f"{stem}_35_{setting}.json").read_text())


rows = []
for i, w in enumerate(audit["workloads"]):
    stem, label = KEYS[(w["model"], w["isl"])]
    c, s1, adv = case(stem, "central22"), case(stem, "s1_no_pingpong"), case(stem, "adv22")
    assert s1["b300"]["per_4yr_usd"] == c["b300"]["per_4yr_usd"], stem   # serial stress leaves the B300 unchanged
    b300 = c["b300"]["per_4yr_usd"] * 1e3
    cost4 = c["b300"]["tok_s"] / c["b300"]["per_4yr_usd"]
    strong = w["settings"]["central22"]["strong_b300_tok_s"] / cost4 * 1e3
    r = dict(label=label, b300=b300, strong=strong, central=c["best"]["per_4yr_usd"] * 1e3,
             serial=s1["best"]["per_4yr_usd"] * 1e3, combined=adv["best"]["per_4yr_usd"] * 1e3,
             combined_b300=adv["b300"]["per_4yr_usd"] * 1e3)
    st = w["settings"]
    close(r["central"] / b300, st["central22"]["best_ratio_4yr"], 1e-9, f"{stem} central")
    close(r["serial"] / b300, st["s1_no_pingpong"]["best_ratio_4yr"], 1e-9, f"{stem} serial")
    close(r["central"] / strong, st["central22"]["best_ratio_stronger_b300"], 1e-9, f"{stem} stronger")
    close(r["combined"] / r["combined_b300"], st["adv22"]["best_ratio_4yr"], 1e-9, f"{stem} combined")
    for k in EXPECT:
        v = {"central": r["central"] / b300, "serial": r["serial"] / b300, "stronger": r["central"] / strong,
             "combined": r["combined"] / r["combined_b300"]}[k]
        close(v, EXPECT[k][i], 0.0015, f"{stem} {k}")
    rows.append(r)

# bar slots inside one workload group: two B300 bars, a gap, two B300 + chassis bars. The combined stress is checked
# above but not drawn (round-16 review: it also speeds up the B300, so its bar read against the wrong reference); it
# stays in the slide notes.
W = 0.16
SLOTS = {"b300": -0.37, "strong": -0.19, "central": 0.05, "serial": 0.23}
STYLE = {"b300": dict(color=SURFACE, edgecolor=ORANGE, linewidth=2.5, hatch="//"),   # modelled B300: hatched, as slide 21
         "strong": dict(color=ORANGE, edgecolor=ORANGE, linewidth=2.5),
         "central": dict(color=BLUE, edgecolor=BLUE, linewidth=2.5),
         "serial": dict(color=BLUE_L, edgecolor=BLUE, linewidth=2.5)}
GAP = 1.0    # distance between workload groups
DASH = (0, (2.2, 1.4))

fig, ax = plt.subplots(figsize=(17, 5.6))
top = max(max(r[k] for k in SLOTS) for r in rows)
LBL = top * 0.085   # height of a value label in data units (checked on the render)
for g, r in enumerate(rows):
    x0 = g * GAP
    mark = BAR * r["b300"]
    # pass mark: 1.10 × B300 alone (our model), a dashed tick across the two B300 + expert chassis bars
    ax.plot([x0 + SLOTS["central"] - W / 2 - 0.02, x0 + SLOTS["serial"] + W / 2 + 0.02], [mark] * 2,
            color=INK, linewidth=3.5, linestyle=DASH, zorder=3, solid_capstyle="butt")
    for k, dx in SLOTS.items():
        ax.bar(x0 + dx, r[k], width=W, zorder=2, **STYLE[k])
        y = r[k] + top * 0.015
        if k in ("central", "serial") and y < mark + top * 0.01 and y + LBL > mark - top * 0.01:
            # a label above the bar would touch the dashed tick: put it inside the top of the bar instead
            ax.text(x0 + dx, r[k] - top * 0.02, f"{r[k]:.0f}", ha="center", va="top", fontsize=20,
                    color="white" if k == "central" else INK, zorder=4)
        else:
            ax.text(x0 + dx, y, f"{r[k]:.0f}", ha="center", va="bottom", fontsize=20, color=INK, zorder=4)

ax.set_xticks([g * GAP - 0.07 for g in range(len(rows))], [r["label"] for r in rows], fontsize=24,
              linespacing=1.0)
ax.tick_params(axis="x", length=0, pad=8, labelcolor=INK)
ax.set_xlim(-0.52, (len(rows) - 1) * GAP + 0.38)
ax.set_ylim(0, top * 1.12)
ax.set_ylabel("Tokens/s per $1,000\nof four-year cost", fontsize=26, linespacing=1.05)
ax.grid(axis="y", color=GRID)
ax.spines["bottom"].set_color("#c3c2b7")

handles = [Patch(facecolor=SURFACE, edgecolor=ORANGE, linewidth=2.5, hatch="//", label="B300 alone (our model)"),
           Patch(facecolor=ORANGE, edgecolor=ORANGE, label="stronger B300 alone"),
           Patch(facecolor=BLUE, edgecolor=BLUE, label="B300 + expert chassis"),
           Patch(facecolor=BLUE_L, edgecolor=BLUE, linewidth=2.5, label="… with serial batches"),
           Line2D([], [], color=INK, linewidth=3.5, linestyle=DASH, label="pass mark:\n1.10× B300 alone")]
fig.legend(handles=handles, loc="center left", bbox_to_anchor=(0.715, 0.52), fontsize=22, handlelength=1.5,
           handletextpad=0.5, labelspacing=0.6)
fig.tight_layout(rect=(0, 0, 0.72, 1))
save(fig, "fig_split_harden", tight=False)

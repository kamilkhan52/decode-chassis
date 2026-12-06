"""fig_llmcompass_area.png (EXP26): LLMCompass whole-die area estimate vs measured die area.

Per die, one row: measured area (black tick) with the preregistered +/-20 % admission band shaded around it, and
the unedited LLMCompass central estimate (bar) with the range of its sensitivity cases as a whisker (H100: 6 nm
table, interface x0.75/x1.25; B300: also a Hopper-sized 16x32 array). A100 and MI210 are the build control
(the paper's Figure 6 data path; whole outline from the paper's real-hardware CSV; no sensitivity cases).
Data: results/EXP26/analysis.json -> figure6_build_control[die].{real_whole_outline_mm2, sim_total_mm2,
error_vs_whole_outline}, results[die][case].{package_silicon_mm2, error}, targets[die].measured_mm2, gate_abs_error.
"""
from fam_e_common import close, load
from style import BLUE, GRID, INK, INK2, RED, SURFACE, apply, plt, save
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

apply()
d = load("EXP26/analysis.json")
GATE = close(d["gate_abs_error"], 0.20, 1e-9, "gate")
assert d["area_admission"]["admitted"] is False
fc, R = d["figure6_build_control"], d["results"]

rows = []  # (label, measured, central, lo, hi, error)
for key, lab, m, s, e in [("A100", "A100 (tool’s own check)", 822.7, 826.8, 0.005),
                          ("MI210", "MI210 (tool’s own check)", 720.0, 666.2, -0.075)]:
    b = fc[key]
    close(b["real_whole_outline_mm2"], m, 0.06, f"{key} measured"); close(b["sim_total_mm2"], s, 0.06, f"{key} sim")
    close(b["error_vs_whole_outline"], e, 0.0006, f"{key} error")
    rows.append((lab, b["real_whole_outline_mm2"], b["sim_total_mm2"], None, None, b["error_vs_whole_outline"]))
for key, lab, m, s, e, lo, hi in [("H100", "H100 (one die)", 814.0, 768.1, -0.056, 736.5, 894.6),
                                  ("B300", "B300 (two dies)", 1600.0, 1077.1, -0.327, 1017.0, 1245.9)]:
    meas = close(d["targets"][key]["measured_mm2"], m, 1e-9, f"{key} measured")
    c = R[key]["central"]
    close(c["package_silicon_mm2"], s, 0.06, f"{key} central"); close(c["error"], e, 0.0006, f"{key} error")
    cases = [v["package_silicon_mm2"] for v in R[key].values()]
    close(min(cases), lo, 0.06, f"{key} low case"); close(max(cases), hi, 0.06, f"{key} high case")
    assert all(v["within_gate"] == (key == "H100") for v in R[key].values()), key
    rows.append((lab, meas, c["package_silicon_mm2"], min(cases), max(cases), c["error"]))

fig, ax = plt.subplots(figsize=(17, 6.0))
H = 0.5
for i, (lab, meas, sim, lo, hi, err) in enumerate(rows):
    ax.fill_between([meas * (1 - GATE), meas * (1 + GATE)], i - 0.42, i + 0.42, color="#eaf3e4", zorder=0)
    ax.barh(i, sim, height=H, color=BLUE, zorder=2)
    ax.plot([meas, meas], [i - 0.42, i + 0.42], color=INK, linewidth=4.5, zorder=4)
    if lo is not None:
        ax.plot([lo, hi], [i, i], color=INK, linewidth=2.5, zorder=3)
        for x in (lo, hi):
            ax.plot([x, x], [i - 0.14, i + 0.14], color=INK, linewidth=2.5, zorder=3)
    inside = abs(err) <= GATE
    ax.text(sim / 2, i, f"{sim:,.0f}", ha="center", va="center", fontsize=25, color="white", fontweight="bold",
            zorder=5)
    xr = 2250
    ax.text(xr, i, f"{err * 100:+.1f}%".replace("-", "−"), ha="right", va="center", fontsize=27,
            fontweight="bold", color=INK2 if inside else RED,
            bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1), zorder=5)
    ax.text(xr + 25, i, f"vs {meas:,.0f} measured", ha="left", va="center", fontsize=24, color=INK2)
ax.set_yticks(range(len(rows)))
ax.set_yticklabels([r[0] for r in rows], fontsize=26, color=INK)
ax.tick_params(axis="y", length=0)
ax.set_ylim(len(rows) - 0.5, -0.5)
ax.set_xlim(0, 2990)
ax.set_xticks(range(0, 2001, 400))
ax.set_xlabel("Compute silicon per GPU, excluding HBM (mm²)", fontsize=26)
ax.spines["left"].set_visible(False)
ax.grid(axis="x", color=GRID)
handles = [Patch(color=BLUE, label="LLMCompass central"),
           Line2D([], [], color=INK, linewidth=2.5, label="sensitivity range"),
           Line2D([], [], color=INK, linewidth=4.5, label="measured"),
           Patch(color="#eaf3e4", label=f"±{GATE * 100:.0f}% admission band")]
fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1.0), ncol=4, fontsize=24,
           handlelength=1.3, columnspacing=1.4, handletextpad=0.4)
fig.subplots_adjust(left=0.245, right=0.985, bottom=0.15, top=0.88)
save(fig, "fig_llmcompass_area", tight=False)

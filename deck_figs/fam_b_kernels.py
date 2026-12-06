"""fig_kernels (slide `kernels`): DeepSeek-R1 chassis ÷ HGX B300 tokens/s per purchase $ against the chassis's attention
efficiency, with the efficiencies that measured kernels imply marked.

Data (GPU-equal overheads, 35 tok/s per user, MTP both sides):
- curve: results/EXP07/analysis.json `part_a` rows setting=gpu_equal_overheads (eta_attn, per_usd, throughput) [model];
- measured kernel points: eta = R x 0.318 (EXP01's fitted attention efficiency), R from results/EXP07/analysis.json
  `devices[].R_headline` / `R_chassis_cells` (our plain Triton kernel, H100 NVL and L40S) [measured]; the H100 FlashInfer fa2
  and "other frameworks" rows come from the at-launch table in experiments/EXP07_mla_kernel_maturity.md (parsed);
  SGLang's public Triton kernel from results/EXP07/sglang_followup.json (eta, per_usd_gpu_equal, computed exactly) [measured].
Per $ at each eta is read off the part_a curve by linear interpolation, as the EXP07 note does.
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_kernels.py
"""
import json
import re

import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

from fam_b_common import close
from style import BLUE, GRID, INK2, RED, REPO, RES, SURFACE, apply, save

E7 = json.loads((RES / "EXP07" / "analysis.json").read_text())
SG = json.loads((RES / "EXP07" / "sglang_followup.json").read_text())
pa = sorted((r for r in E7["part_a"] if r["setting"] == "gpu_equal_overheads"), key=lambda r: r["eta_attn"])
ETA_FIT = 0.318
dev = {d["device"]: d for d in E7["devices"]}


def interp(eta, key):
    for a, b in zip(pa, pa[1:]):
        if a["eta_attn"] <= eta <= b["eta_attn"]:
            return a[key] + (eta - a["eta_attn"]) / (b["eta_attn"] - a["eta_attn"]) * (b[key] - a[key])
    raise ValueError(eta)


def crossing(key, level):
    for a, b in zip(pa, pa[1:]):
        if a[key] < level <= b[key]:
            return a["eta_attn"] + (level - a[key]) / (b[key] - a[key]) * (b["eta_attn"] - a["eta_attn"])
    raise ValueError(level)


# at-launch table of the EXP07 note: "| <source> | <eta> | <per $>× (<thr>×); ref ... |"
note = (REPO / "experiments" / "EXP07_mla_kernel_maturity.md").read_text()
table = {m.group(1).strip(): float(m.group(2))
         for m in re.finditer(r"^\s*\|\s*([^|]+?)\s*\|\s*(0\.\d+)\s*\|\s*(\d\.\d+)×", note, re.M)}
eta_h100 = round(dev["NVIDIA H100 NVL"]["R_headline"] * ETA_FIT, 3)
eta_l40s = round(dev["NVIDIA L40S"]["R_headline"] * ETA_FIT, 3)
eta_l40s_ch = round(dev["NVIDIA L40S"]["R_chassis_cells"] * ETA_FIT, 3)
eta_fa2 = table["H100, FlashInfer's portable fa2 kernel"]
eta_other = table["Other public frameworks' fitted value (EXP06)"]
eta_sgl = SG["NVIDIA_H100_NVL"]["eta"]
# cross-checks: json-derived etas equal the note's table; INVENTORY §2 EXP07 values.
close(eta_h100, table["H100, our plain Triton kernel (preregistered rule)"], 1e-9, "H100 plain eta")
close(eta_l40s, table["L40S, our plain Triton kernel"], 1e-9, "L40S plain eta")
close(eta_l40s_ch, table["L40S, our plain kernel at chassis batches"], 1e-9, "L40S chassis-batch eta")
close(dev["NVIDIA H100 NVL"]["R_headline"], 0.246, 1e-9, "R_H100")
close(dev["NVIDIA L40S"]["R_headline"], 0.51, 0.005, "R_L40S")
close(SG["NVIDIA_H100_NVL"]["R_sgl"], 0.149, 1e-9, "R_sgl H100")
for eta, v in [(0.078, 0.45), (0.10, 0.53), (0.18, 0.73), (0.25, 0.89), (0.318, 1.01), (0.40, 1.15), (0.60, 1.42),
               (0.80, 1.60)]:
    close(interp(eta, "per_usd"), v, 0.006, f"part_a per $ at {eta}")
close(interp(0.80, "throughput"), 0.52, 0.006, "throughput at 0.8")
lo_launch, hi_launch = interp(eta_h100, "per_usd"), interp(eta_l40s_ch, "per_usd")
close(lo_launch, 0.45, 0.006, "at-launch low")
close(hi_launch, 0.78, 0.006, "at-launch high")
close(SG["NVIDIA_H100_NVL"]["per_usd_gpu_equal"][0], 0.31, 0.006, "SGLang H100 per $")
eta_bar = max(crossing("per_usd", 1.5), crossing("throughput", 0.5))   # both halves of the support bar
close(eta_bar, 0.75, 0.015, "support bar crossing eta")
close(eta_bar / ETA_FIT, 2.3, 0.06, "crossing ÷ fitted eta")

apply()
fig, ax = plt.subplots(figsize=(17, 6.0))
ax.axvspan(eta_h100, eta_l40s_ch, color="#fbe3e2", lw=0, zorder=0)
ax.axhline(1.0, color=INK2, lw=2.0, zorder=1)
ax.axhline(1.5, color=RED, lw=2.2, ls=(0, (5, 3)), zorder=1)
ax.text(0.042, 1.53, "support bar 1.5× (with ≥ 0.5× throughput)", color=RED, fontsize=24, ha="left", va="bottom")
ax.text(0.042, 1.02, "parity", color=INK2, fontsize=24, ha="left", va="bottom")
ax.plot([r["eta_attn"] for r in pa], [r["per_usd"] for r in pa], color=BLUE, lw=3.5, zorder=2)

# measured-kernel points on the curve
pts = [eta_h100, eta_l40s, eta_fa2, eta_other, eta_l40s_ch]
ax.scatter(pts, [interp(e, "per_usd") for e in pts], s=200, color=RED, edgecolors=SURFACE, linewidths=2, zorder=4)
ax.scatter([eta_sgl], [SG["NVIDIA_H100_NVL"]["per_usd_gpu_equal"][0]], s=200, facecolors=SURFACE, edgecolors=RED,
           linewidths=2.6, zorder=4)
ax.scatter([ETA_FIT], [interp(ETA_FIT, "per_usd")], s=480, color=BLUE, edgecolors=SURFACE, linewidths=2.5, zorder=5)
ax.scatter([eta_bar], [interp(eta_bar, "per_usd")], s=200, color=SURFACE, edgecolors=BLUE, linewidths=2.6, zorder=5)

ax.text((eta_h100 * eta_l40s_ch) ** 0.5, 1.30, f"At launch, from measured\nkernels: {lo_launch:.2f}–{hi_launch:.2f}×",
        color=RED, fontsize=26, ha="center", va="center", fontweight="bold")
ax.annotate(f"our plain kernel, H100: {lo_launch:.2f}×", (eta_h100, lo_launch), xytext=(eta_h100 * 1.06, 0.30),
            fontsize=24, color=RED, ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=RED, lw=1.3, shrinkA=2, shrinkB=8))
ax.annotate(f"SGLang's public kernel,\nH100: {SG['NVIDIA_H100_NVL']['per_usd_gpu_equal'][0]:.2f}×",
            (eta_sgl, SG["NVIDIA_H100_NVL"]["per_usd_gpu_equal"][0]), xytext=(0.043, 0.62), fontsize=24, color=RED,
            ha="left", va="center", arrowprops=dict(arrowstyle="-", color=RED, lw=1.3, shrinkA=2, shrinkB=8))
ax.annotate(f"L40S, chassis batches: {hi_launch:.2f}×", (eta_l40s_ch, hi_launch), xytext=(0.215, 0.56), fontsize=24,
            color=RED, ha="left", va="center",
            arrowprops=dict(arrowstyle="-", color=RED, lw=1.3, shrinkA=2, shrinkB=8))
ax.annotate(f"As fitted, about TensorRT-LLM\ngrade: {interp(ETA_FIT, 'per_usd'):.2f}× (central)",
            (ETA_FIT, interp(ETA_FIT, "per_usd")), xytext=(0.34, 0.80), fontsize=24, color=BLUE, ha="left",
            va="center", fontweight="bold", arrowprops=dict(arrowstyle="-", color=BLUE, lw=1.3, shrinkA=2, shrinkB=12))
ax.annotate(f"support bar met at {eta_bar:.2f},\n{eta_bar / ETA_FIT:.1f}× the fitted {ETA_FIT}", (eta_bar, interp(eta_bar, "per_usd")),
            xytext=(0.56, 1.80), fontsize=24, color=BLUE, ha="right", va="center",
            arrowprops=dict(arrowstyle="-", color=BLUE, lw=1.3, shrinkA=2, shrinkB=8))

ax.set_xscale("log")
ax.set_xlim(0.04, 0.9)
ax.set_ylim(0.2, 1.95)
ticks = [0.05, 0.1, 0.2, 0.3, 0.5, 0.8]
ax.xaxis.set_major_locator(FixedLocator(ticks))
ax.xaxis.set_minor_locator(NullLocator())
ax.xaxis.set_major_formatter(lambda v, _: f"{v:g}")
ax.set_yticks([0.5, 1.0, 1.5], ["0.5×", "1.0×", "1.5×"])
ax.grid(axis="y", color=GRID, lw=1)
ax.set_xlabel("Chassis attention efficiency, fraction of FP8 peak (log scale)")
ax.set_ylabel("Tokens/s per purchase $,\nchassis ÷ HGX B300")
save(fig, "fig_kernels")

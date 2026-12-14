"""fig_kernels (slide `kernels`): DeepSeek-R1 tokens/s per $1M of purchase price, HGX B300 and the chassis at the attention
efficiency each measured launch-day kernel implies, the mature (fitted) efficiency and the one the support bar needs.
Bars, not a ratio axis (Kamil 6 Dec); chassis ÷ B300 in brackets. B300 reference: results/EXP06/run/cases/
deepseek_v3_fp4_35_gpu_equal_overheads.json (gpu_tok_s_per_kusd), the same B300 EXP07's part_a ratios use.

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

from fam_b_common import close, exp06, exp06_case
from style import BLUE, GRID, INK, INK2, ORANGE, RED, REPO, RES, SURFACE, apply, save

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

# absolute basis (Kamil 6 Dec, no ratio axes): the B300 reference is EXP06's at 35 tok/s per user, GPU-equal; part_a's
# ratios use the same B300 (its 0.318 row is EXP06's design at the fitted efficiency), so chassis = ratio × B300.
B6 = exp06_case("deepseek_v3", 35, "gpu_equal_overheads")
r6 = exp06("deepseek_v3", 35, "gpu_equal_overheads")
close(interp(ETA_FIT, "per_usd"), r6["per_usd"], 0.006, "part_a at fitted eta vs EXP06")
close(B6["best"]["tok_s_per_kusd"] / B6["gpu_tok_s_per_kusd"], r6["per_usd"], 0.0006, "EXP06 case vs csv")
B300 = B6["gpu_tok_s_per_kusd"]          # tokens/s per $1,000 = thousand tokens/s per $1M
sgl = SG["NVIDIA_H100_NVL"]["per_usd_gpu_equal"][0]
# (label, efficiency, ratio, kind)
rows = [("HGX B300", None, 1.0, "b300"),
        ("SGLang's public kernel, H100", eta_sgl, sgl, "launch"),
        ("Our plain kernel, H100", eta_h100, lo_launch, "launch"),
        ("Our plain kernel, L40S", eta_l40s, interp(eta_l40s, "per_usd"), "launch"),
        ("FlashInfer's portable fa2, H100", eta_fa2, interp(eta_fa2, "per_usd"), "launch"),
        ("Other frameworks' fitted value", eta_other, interp(eta_other, "per_usd"), "launch"),
        ("Our plain kernel, L40S, chassis batches", eta_l40s_ch, hi_launch, "launch"),
        ("Mature (TensorRT-LLM grade), as fitted", ETA_FIT, interp(ETA_FIT, "per_usd"), "fit"),
        ("Needed for the support bar", eta_bar, interp(eta_bar, "per_usd"), "need")]

apply()
fig, ax = plt.subplots(figsize=(17, 7.4))
n = len(rows)
ys = list(range(n))
for yv, (name, eta, r, kind) in zip(ys, rows):
    v = r * B300
    if kind == "need":
        ax.barh(yv, v, height=0.66, color=SURFACE, edgecolor=BLUE, hatch="//", lw=2.6, zorder=3)
    else:
        ax.barh(yv, v, height=0.66, color={"b300": ORANGE, "launch": RED, "fit": BLUE}[kind], zorder=3)
    lab = f"{v:.0f}" if kind == "b300" else f"{v:.0f}  ({r:.2f}×)"
    ax.text(v + 2, yv, lab, va="center", ha="left", fontsize=24, color=INK, zorder=5,
            weight="bold" if kind != "launch" else "normal")
names = [name if eta is None else f"{name}  ({eta * 100:.0f} %)" for name, eta, r, kind in rows]
ax.set_yticks(ys, names)
ax.tick_params(axis="y", length=0, labelsize=24, labelcolor=INK)
for t, (_, _, _, kind) in zip(ax.get_yticklabels(), rows):
    t.set_color({"b300": ORANGE, "launch": RED, "fit": BLUE, "need": BLUE}[kind])
ax.set_ylim(n - 0.5, -0.6)
ax.set_xlim(0, max(r for _, _, r, _ in rows) * B300 * 1.3)
ax.grid(axis="x", color=GRID, lw=1)
ax.set_xlabel("Thousand tokens/s per $1M purchase price")
ax.text(ax.get_xlim()[1] * 0.995, 0.58, "DeepSeek-R1, 35 tok/s per user\n% = attention efficiency,\n"
        "share of FP8 peak\n× = chassis ÷ HGX B300", ha="right", va="top", fontsize=24, color=INK2, linespacing=1.2)
save(fig, "fig_kernels")

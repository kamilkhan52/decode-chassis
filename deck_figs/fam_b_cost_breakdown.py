"""fig_cost_breakdown (slide `cost`): what the best hand-designed chassis costs, item by item, against the HGX B300's price.

Data: results/EXP06/run/cases/deepseek_v3_fp4_35_gpu_equal_overheads.json (experiment 6, headline case) `best`:
usd_fabric, usd_chips, usd_memory, usd_host, usd_power_cooling, usd_mechanical, usd_boards, price_usd; the OEM margin is
price_usd minus the sum of the parts (model/chassis.py: price = BOM x (1 + oem_margin), mid 0.13) [model, inputs
data/chassis_inputs_v3.yaml, mostly estimate]. B300 price: same file `gpu_price_usd` ($425k, the GPU-favourable mid used in
every ratio); street range from the vault note assets/prices_notes.md row "HGX B300 8-GPU, server only" [vendor/retail].
Run: cd ~/decode-chassis/deck_figs && python3 -B fam_b_cost_breakdown.py
"""
import re
from pathlib import Path

import matplotlib.pyplot as plt

from fam_b_common import close, exp06_case
from style import BLUE, BLUE_L, GRID, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, apply, save

case = exp06_case()
b = case["best"]
parts = [  # (label, $)
    ("Scale-up fabric (switch ports)", b["usd_fabric"]),
    ("Host server (CPUs, NICs)", b["usd_host"]),
    (f"{b['chips']} compute chips", b["usd_chips"]),
    (f"GDDR7 memory ({b['mem_tb']:.2f} TB)", b["usd_memory"]),
    ("OEM margin (13 %)", b["price_usd"] - sum(b[k] for k in ("usd_fabric", "usd_host", "usd_chips", "usd_memory",
                                                                  "usd_power_cooling", "usd_mechanical", "usd_boards"))),
    ("Power supplies and cooling", b["usd_power_cooling"]),
    ("Enclosure and cabling", b["usd_mechanical"]),
    ("Boards and voltage regulators", b["usd_boards"]),
]
parts.sort(key=lambda p: -p[1])
total = b["price_usd"]
gpu = case["gpu_price_usd"]
row = next(l for l in (Path.home() / "hermes-memories/20_Research/Decode_Chassis/assets/prices_notes.md").read_text()
           .splitlines() if l.startswith("| HGX B300 8-GPU, server only"))
street_lo, _, street_hi = [float(x) * 1e3 for x in re.findall(r"\|\s*(\d+)\s*K\s*", row)[:3]]
# INVENTORY: best design 24 x 16 GDDR7 x 3 GB (EXP04 ~$136k, +1 % from the PHY-area correction in EXP06); B300 $425k mid,
# street $420-650k; "the fabric, not the memory, is the biggest single item".
assert (b["chips"], b["units"], b["cap_gb"], b["mem"]) == (24, 16, 3, "gddr7")
close(total / 1e3, 136 * 1.01, 1.5, "chassis price $k")
close(gpu, 425e3, 1, "B300 price")
assert (street_lo, street_hi) == (420e3, 650e3), (street_lo, street_hi)
assert parts[0][0].startswith("Scale-up fabric") and parts[0][1] > b["usd_memory"]
close(parts[0][1], 53376, 1, "fabric $")
close(sum(v for _, v in parts), total, 1, "parts sum to price")

apply()
fig, (ax, bx) = plt.subplots(1, 2, figsize=(17, 6.2), gridspec_kw=dict(width_ratios=[1.3, 1]))
# left: items of the chassis price
ys = range(len(parts))
cols = [BLUE if i == 0 else BLUE_L for i in ys]
ax.barh(list(ys), [v / 1e3 for _, v in parts], color=cols, height=0.68, edgecolor=[BLUE] * len(parts), linewidth=1.2)
for y, (lab, v) in zip(ys, parts):
    ax.text(v / 1e3 + 1.2, y, f"${v / 1e3:.0f}k · {100 * v / total:.0f} %", va="center", ha="left", fontsize=24,
            color=BLUE if y == 0 else INK2, fontweight="bold" if y == 0 else "normal")
ax.set_yticks(list(ys), [p[0] for p in parts])
ax.tick_params(axis="y", length=0, labelcolor=INK, labelsize=24)
ax.invert_yaxis()
ax.set_xlim(0, 80)
ax.set_xticks([0, 20, 40, 60], ["$0", "$20k", "$40k", "$60k"])
ax.grid(axis="x", color=GRID, lw=1)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Purchase price of each item, US $")

# right: totals
bx.bar([0], [total / 1e3], color=BLUE_L, width=0.6, edgecolor=BLUE, linewidth=1.2)
bx.bar([0], [b["usd_fabric"] / 1e3], color=BLUE, width=0.6)
bx.bar([1], [gpu / 1e3], color=ORANGE, width=0.6)
bx.plot([1, 1], [street_lo / 1e3, street_hi / 1e3], color=INK2, lw=2.4, solid_capstyle="butt")
bx.plot([0.93, 1.07], [street_hi / 1e3] * 2, color=INK2, lw=2.4)
bx.text(1.1, (street_lo + street_hi) / 2e3, f"street price\n${street_lo / 1e3:.0f}–{street_hi / 1e3:.0f}k", fontsize=24, color=INK2,
        ha="left", va="center")
bx.text(0, total / 1e3 + 12, f"${total / 1e3:.0f}k", ha="center", va="bottom", fontsize=26, color=BLUE,
        fontweight="bold")
bx.text(0, b["usd_fabric"] / 1e3 / 2, "fabric", ha="center", va="center", fontsize=24, color="white",
        fontweight="bold")
bx.text(1, gpu / 1e3 / 2, f"${gpu / 1e3:.0f}k", ha="center", va="center", fontsize=26,
        color="white", fontweight="bold")
bx.set_xticks([0, 1], ["Chassis", "HGX B300"])
bx.tick_params(axis="x", length=0, labelsize=26, labelcolor=INK)
bx.set_xlim(-0.5, 2.1)
bx.set_ylim(0, 800)
bx.set_yticks([0, 200, 400, 600], ["$0", "$200k", "$400k", "$600k"])
bx.grid(axis="y", color=GRID, lw=1)
bx.text(-0.45, 800, "Whole-box purchase price", fontsize=24, color=INK2, ha="left", va="top")
fig.subplots_adjust(left=0.265, right=0.985, bottom=0.15, top=0.96, wspace=0.24)
save(fig, "fig_cost_breakdown", tight=False)

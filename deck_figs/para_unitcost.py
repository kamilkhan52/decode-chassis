"""para_unitcost.png: what an HBM accelerator costs its owner per TB/s of HBM bandwidth (paradigm section, 13 Dec 2026).

Horizontal bars in one real unit, US dollars per TB/s of HBM bandwidth per chip (no ratio axis). Each row names its basis:
  * B300-class GPU, priced from the GB300 estimate (same Blackwell Ultra GPU), price paid to NVIDIA: $38-49k per GPU [analyst estimate, Epoch AI, ref 33] / 8 TB/s (the same Blackwell
    Ultra GPU as B300) -> bar to the midpoint, whisker over the range; NVIDIA's company gross margin 74.8 % [vendor filing];
  * merchant HBM accelerators (AMD MI300X / MI325X / MI355X, Intel Gaudi 2 / 3), public prices per TB/s: median $2,500,
    band $1,667-4,223 (results/EXP67/merchant_price.json per_tbs_band) [public prices];
  * Ironwood, price to Google: $12k (range 9.8-14.7k) and build cost 4.6-5.5k [analyst estimate, Epoch, ref 33] / 7.37 TB/s;
  * Trainium2, unit cost to Amazon: ~$4k [analyst estimate, SemiAnalysis via Epoch, ref 33] / 2.9 TB/s;
  * ours, price at the seller's margin 0.5 (price = 2 x build cost): HBM3E $10,201 and build $5,101 per accelerator
    (results/EXP67/merchant_price.json families.hbm3e) / 8.19 TB/s; HBM4 9 x 6 $13,376 (deck_figs/para_ours.py, the
    EXP67 method: chips + in-package memory per chip; no result file holds it) / 12.29 TB/s [model].
Vendor values from data/accelerators_public.yaml (nvidia.*, ironwood.*, trainium2.*). Colours: GPU orange, merchant grey,
other vendors teal, ours plum; the darker inner segment is build cost where one is known.
Run from the repo root: python3 -B deck_figs/para_unitcost.py
"""
import yaml

from fam_e_common import close, load
from para_ours import ours
from style import HBM, HBM_L, INK, INK2, MUTED, ORANGE, REPO, TEAL, apply, plt, save

Y = yaml.safe_load((REPO / "data/accelerators_public.yaml").read_text())


def v(sec, key):
    return Y[sec][key]["value"]


def tag(sec, key):
    return Y[sec][key]["tag"]


O = ours()
h3, h4 = O["hbm3e"], O["hbm4"]
m = load("EXP67/merchant_price.json")
band = m["per_tbs_band"]
f3 = m["families"]["hbm3e"]
close(h3["accel_usd"], f3["accel_price_at_m05_usd"], 1.0, "HBM3E accelerator price")
close(h3["accel_build_usd"], f3["accel_build_cost_usd"], 0.5, "HBM3E build cost")
assert (h4["chips"], h4["units"]) == (9, 6)
close(h4["accel_usd"], 13376, 1.0, "HBM4 9x6 accelerator price at margin 0.5")
assert tag("nvidia", "gb300_gpu_price_usd") == tag("ironwood", "unit_price_usd") == tag("trainium2", "unit_cost_usd") \
    == "analyst estimate"

gb_lo, gb_hi = v("nvidia", "gb300_gpu_price_usd")
gb_tbs = v("nvidia", "gb300_gpu_hbm_tbs")
assert gb_tbs == v("b300_gpu", "hbm_tbs")
iw_tbs = v("ironwood", "hbm_tbs")
iw_lo, iw_hi = v("ironwood", "unit_price_range_usd")
iwb_lo, iwb_hi = v("ironwood", "build_cost_range_usd")
t2 = v("trainium2", "unit_cost_usd") / v("trainium2", "hbm_tbs")
margin = v("nvidia", "gross_margin_pct")

import statistics                                                                      # noqa: E402
prod = m["per_tbs_by_product"]
mids = [r["mid"] for r in prod.values() if "mid" in r]
assert all(k.startswith("AMD") for k, r in prod.items() if "mid" in r)                 # Intel rows carry a high only
assert statistics.median(mids) == band["mid"] and max(r["high"] for r in prod.values()) == band["high"]
rows = [  # name, basis, colour, value, (lo, hi) or None, build (value or (lo, hi)) or None
    ("B300-class GPU", "GB300 price paid to NVIDIA", ORANGE, (gb_lo + gb_hi) / 2 / gb_tbs, (gb_lo / gb_tbs, gb_hi / gb_tbs), None),
    ("Merchant HBM chips", "AMD median; band incl. Intel", "#8f8d86", band["mid"], (band["low"], band["high"]), None),
    ("Ironwood", "price to Google", TEAL, v("ironwood", "unit_price_usd") / iw_tbs, (iw_lo / iw_tbs, iw_hi / iw_tbs),
     (iwb_lo / iw_tbs, iwb_hi / iw_tbs)),
    ("Trainium2", "unit cost to Amazon", TEAL, t2, None, None),
    ("Ours, HBM3E", "builder’s margin 0.5", HBM, h3["accel_usd"] / h3["tbs"], None, h3["accel_build_usd"] / h3["tbs"]),
    ("Ours, HBM4 9 × 6", "builder’s margin 0.5", HBM_L, h4["accel_usd"] / h4["tbs"], None, h4["accel_build_usd"] / h4["tbs"]),
]
gb_mid = rows[0][3]
fr = {r[0]: r[3] / gb_mid for r in rows[2:]}
assert 0.25 <= round(fr["Trainium2"], 2) and round(fr["Ironwood"], 2) <= 0.30, fr   # owners pay 25-30 %
assert 0.20 <= round(fr["Ours, HBM4 9 × 6"], 2) and round(fr["Ours, HBM3E"], 2) <= 0.23, fr   # ours 20-23 %
for r in rows:
    print(f"{r[0]:18s} ${r[3]:7,.0f}/TB/s  range {r[4]}  build {r[5]}  vs GB300 mid {r[3] / gb_mid:.2f}")

apply()
FW, FH = 17.0, 5.6
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0.255, 0.15, 0.72, 0.83])
n = len(rows)
ys = [n - 1 - i for i in range(n)]
DARK = {ORANGE: "#b5481f", "#8f8d86": "#5f5d57", TEAL: "#145e59", HBM: "#6e2460", HBM_L: "#c98bbb"}
# r37 G5: HBM4 light plum with a plum edge (HBM3E dark plum); its build segment a mid plum, labels in the dark plum
EDGE = {HBM_L: HBM}
TXT = {HBM_L: "#6e2460"}
for (name, basis, col, val, rng, build), y in zip(rows, ys):
    ax.barh(y, val, height=0.58, color=col, edgecolor=EDGE.get(col, "none"), lw=2 if col in EDGE else 0, zorder=3)
    if build is not None:
        b = build if not isinstance(build, tuple) else sum(build) / 2
        ax.barh(y, b, height=0.58, color=DARK[col], edgecolor=EDGE.get(col, "none"), lw=2 if col in EDGE else 0, zorder=4)
        btxt = f"\\${b:,.0f}" if not isinstance(build, tuple) else f"\\${build[0]:,.0f}–{build[1]:,.0f}"
        ax.text(b / 2, y, "build", ha="center", va="center", fontsize=20, color=TXT.get(col, "white"), zorder=5)
    if rng is not None:
        ax.plot([rng[0], rng[1]], [y, y], color=INK, lw=2.2, zorder=6)
        for xr in rng:
            ax.plot([xr, xr], [y - 0.17, y + 0.17], color=INK, lw=2.2, zorder=6)
    x_lab = (rng[1] if rng else val) + 120
    lab = f"\\${val:,.0f}"
    if name != rows[0][0]:                              # share of the GPU midpoint, as in the headline
        lab += f" = {100 * val / gb_mid:.0f} % of GPU"
    if rng:
        lab += f"  ({rng[0]:,.0f}–{rng[1]:,.0f})"
    if build is not None:
        lab += f"; build {btxt}"
    ax.text(x_lab, y, lab, ha="left", va="center", fontsize=22, color=INK, zorder=6)
    # r37 visual A m4: more gap between the row name and its sub-line
    ax.text(-0.012, y + 0.2, name, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=24,
            color=TXT.get(col, DARK.get(col, col)) if col != "#8f8d86" else INK2, fontweight="bold")
    ax.text(-0.012, y - 0.26, basis, transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=20,
            color=INK2)
ax.set_yticks([])
ax.set_ylim(-0.55, n - 0.45)
ax.set_xlim(0, 9000)
ax.set_xticks([0, 2000, 4000, 6000])
ax.set_xticklabels(["\\$0", "\\$2,000", "\\$4,000", "\\$6,000"])
ax.set_xlabel("US dollars per TB/s of HBM bandwidth, per chip", fontsize=24)
ax.grid(axis="x", color="#e1e0d9", lw=1.0, zorder=0)
ax.spines["left"].set_color("#9a988f")
ax.axhline((ys[3] + ys[4]) / 2, color="#c9c8bf", lw=1.4, ls=(0, (4, 3)), zorder=1)
ax.text(8950, ys[0] - 0.45, f"NVIDIA gross margin {margin} %", ha="right", va="center",
        fontsize=20, color="#b5481f", zorder=7)
save(fig, "para_unitcost", tight=False)

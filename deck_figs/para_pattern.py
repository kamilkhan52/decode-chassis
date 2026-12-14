"""para_pattern.png: the shared shape of the custom accelerators, ours included (paradigm section, 13 Dec 2026).

One row per chip: B300 GPU, Trainium2, Ironwood, Maia 200, our HBM3E chip, our HBM4 chip. Two bar columns in real units
(HBM bandwidth per chip, TB/s; HBM capacity per chip, GB), then a strip of text columns: the chip-to-chip fabric, chips
per server / tray / box, and how many chips match one HGX B300's 64 TB/s (= 64 / per-chip TB/s, derived here).
Sources, read-only:
  * vendors: data/accelerators_public.yaml (b300_gpu, hgx_b300_server, trainium2, ironwood, maia200), sourced to
    docs/lit/L_custom_accelerator_paradigm.md [vendor spec; Trainium2 stacks and server layout analyst estimates];
  * ours: deck_figs/para_ours.py ours(), the evaluator's build of results/EXP43/v57_refine.json hbm3e.best (9 chips x
    8 HBM3E stacks x 24 GB) and of results/EXP54/partB.json q1_hbm4_9x6_175_torus (9 chips x 6 HBM4 stacks x 24 GB,
    12.29 TB/s per chip), each asserted equal to its file [model]. The 7-stack 168 GB HBM4 row of
    results/EXP67/merchant_price.json is a different chip and is not used.
No ratio axes: each bar column is one quantity in real units; the chips-to-match count is a text label.
Colours: B300 orange, other vendors' chips teal, our HBM designs plum (style.HBM).
Run from the repo root: python3 -B deck_figs/para_pattern.py
"""
import yaml

from fam_e_common import close
from para_ours import ours
from style import HBM, HBM_L, INK, INK2, ORANGE, REPO, TEAL, apply, plt, save

Y = yaml.safe_load((REPO / "data/accelerators_public.yaml").read_text())


def v(sec, key):
    return Y[sec][key]["value"]


O = ours()
h3, h4 = O["hbm3e"], O["hbm4"]
assert (h3["chips"], h3["units"], h3["unit_gb"]) == (9, 8, 24) and (h4["chips"], h4["units"], h4["unit_gb"]) == (9, 6, 24)
assert h3["fabric"].kind == h4["fabric"].kind == "torus2d" and h3["fabric"].shape == h4["fabric"].shape == (3, 3)
close(h4["tbs"], 12.29, 0.01, "HBM4 9x6 TB/s per chip (6 x 2.048)")
assert h4["gb"] == 144 and h3["gb"] == 192
R_, C_ = h3["fabric"].shape

# topology strings in the YAML must say what the strip says
assert v("b300_gpu", "topology") == "switched"
assert "4x4 2-D torus" in v("trainium2", "topology")
assert "3-D torus" in v("ironwood", "topology") and "optical circuit switches" in v("ironwood", "topology")
assert "fully connected quad" in v("maia200", "topology") and "two tiers of Ethernet switches" in v("maia200", "topology")

HGX = v("hgx_b300_server", "hbm_tbs_total")
close(HGX, v("hgx_b300_server", "gpus") * v("b300_gpu", "hbm_tbs"), 1e-9, "HGX 64 TB/s = 8 x 8")
close(h3["link_gbs"], h3["lanes"] * h3["lane_gbs"], 1e-9, "our link per chip = 64 lanes x 12.5 GB/s each way")
assert h3["link_gbs"] == h4["link_gbs"] == 800
close(v("b300_gpu", "scaleup_each_way_gbs") * 2 / 1e3, v("b300_gpu", "scaleup_tbs"), 1e-9, "NVLink 900 GB/s each way")
close(v("maia200", "scaleup_each_way_gbs") * 2 / 1e3, v("maia200", "scaleup_tbs"), 1e-9, "Maia 1.4 TB/s each way")
close(v("ironwood", "scaleup_each_way_gbs") * 2 / 1e3, v("ironwood", "scaleup_tbs"), 1e-9, "Ironwood 600 each way")
close(v("trainium2", "scaleup_each_way_gbs") * 2 / 1e3, v("trainium2", "scaleup_tbs"), 1e-9, "Trn2 640 each way")


def gbs(x, approx=False):
    s = f"{x / 1e3:.1f} TB/s" if x >= 1000 else f"{x:.0f} GB/s"
    return ("~" + s) if approx else s


assert v("trainium2", "chips_per_server") == 16 and v("trainium2", "chips_per_domain") == 64
assert v("ironwood", "chips_per_rack") == 64 and v("maia200", "chips_per_tray") == 4 and v("hgx_b300_server", "gpus") == 8
rows = [  # name, colour, TB/s, GB, fabric, link each way, directly wired group
    ("B300 GPU", ORANGE, v("b300_gpu", "hbm_tbs"), v("b300_gpu", "hbm_gb"), "switched\n(NVSwitch)",
     gbs(v("b300_gpu", "scaleup_each_way_gbs")), f"{v('hgx_b300_server', 'gpus')}, via a switch"),
    ("Trainium2", TEAL, v("trainium2", "hbm_tbs"), v("trainium2", "hbm_gb"), "direct 4×4 torus",
     gbs(v("trainium2", "scaleup_each_way_gbs"), True),
     f"{v('trainium2', 'chips_per_server')} direct\n({v('trainium2', 'chips_per_domain')} via rings)"),
    ("Ironwood", TEAL, v("ironwood", "hbm_tbs"), v("ironwood", "hbm_gb"), "direct 3-D torus\n+ optical switches",
     gbs(v("ironwood", "scaleup_each_way_gbs"), True),
     f"{v('ironwood', 'chips_per_rack')} direct (wrap\nvia optical switch)"),
    ("Maia 200", TEAL, v("maia200", "hbm_tbs"), v("maia200", "hbm_gb"), "direct quad\n+ Ethernet switches",
     gbs(v("maia200", "scaleup_each_way_gbs")), f"{v('maia200', 'chips_per_tray')} direct"),
    (f"Ours, HBM3E\n{h3['units']} stacks per chip", HBM, h3["tbs"], h3["gb"], f"direct {R_}×{C_} torus,\nno switch",
     gbs(h3["link_gbs"]), f"{h3['chips']} direct"),
    (f"Ours, HBM4\n{h4['units']} stacks per chip", HBM_L, h4["tbs"], h4["gb"], f"direct {R_}×{C_} torus,\nno switch",
     gbs(h4["link_gbs"]), f"{h4['chips']} direct"),
]
match = [HGX / r[2] for r in rows]
want = Y["chips_to_match_one_hgx_b300_bandwidth"]
close(match[1], want["trainium2"], 0.05, "Trainium2 chips to match")
close(match[2], want["ironwood"], 0.05, "Ironwood chips to match")
close(match[3], want["maia200"], 0.05, "Maia chips to match")
for r, m in zip(rows, match):
    print(f"{r[0]!r:28s} {r[2]:6.2f} TB/s {r[3]:5.0f} GB  link {r[5]:>10s}  match {m:5.1f}  {r[6]!r}")

apply()
FW, FH = 17.0, 5.75
fig = plt.figure(figsize=(FW, FH))
T = fig.add_axes([0, 0, 1, 1])
T.set_xlim(0, FW)
T.set_ylim(0, FH)
T.axis("off")
FS_H, FS, FS_V = 21, 23, 23
ROW0, STEP, SEP = 4.46, 0.69, 0.26
ys = [ROW0 - i * STEP - (SEP if i >= 4 else 0) - (0.11 if i == 5 else 0) for i in range(len(rows))]
COLS = dict(name=0.08, bw=(2.45, 5.0), cap=(5.4, 7.75), fab=8.05, link=11.1, box=12.75, match=14.8)

HY = 5.2
for key, text in (("name", "Chip"), ("bw", "Memory bandwidth\nper chip (TB/s)"), ("cap", "Memory capacity\nper chip (GB)"),
                  ("fab", "Chip-to-chip\nfabric"), ("link", "Link,\neach way"),
                  ("box", "Group size\n(how wired)"), ("match", "Chips to match\n64 TB/s of HBM")):
    x = COLS[key][0] if isinstance(COLS[key], tuple) else COLS[key]
    T.text(x, HY, text, ha="left", va="center", fontsize=FS_H, color=INK2, fontweight="bold", linespacing=1.0)
T.plot([0.05, FW - 0.05], [4.84, 4.84], color="#c9c8bf", lw=1.4)
ysep = (ys[3] + ys[4]) / 2
T.plot([0.05, FW - 0.05], [ysep, ysep], color="#c9c8bf", lw=1.4, ls=(0, (4, 3)))

BH = 0.44
bw_max = max(r[2] for r in rows) * 1.42
cap_max = max(r[3] for r in rows) * 1.32
for (name, col, tbs, gb, fab, link, per_box), m, y in zip(rows, match, ys):
    # r37 G5: HBM4 bars light plum with a plum edge (HBM3E dark plum); text stays in the dark plum for legibility
    tcol, ec, elw = (HBM, HBM, 2.2) if col == HBM_L else (col, "none", 0)
    if "\n" in name:                                    # our rows: name, then stacks per chip in a smaller line
        n1, n2 = name.split("\n")
        T.text(COLS["name"], y + 0.13, n1, ha="left", va="center", fontsize=FS + 1, color=tcol, fontweight="bold")
        T.text(COLS["name"], y - 0.17, n2, ha="left", va="center", fontsize=20, color=tcol)
    else:
        T.text(COLS["name"], y, name, ha="left", va="center", fontsize=FS + 1, color=col, fontweight="bold")
    for (x0, x1), val, vmax, fmt in ((COLS["bw"], tbs, bw_max, f"{tbs:.2f}".rstrip("0").rstrip(".")),
                                     (COLS["cap"], gb, cap_max, f"{gb:.0f}")):
        w = (x1 - x0) * val / vmax
        T.add_patch(plt.Rectangle((x0, y - BH / 2), w, BH, fc=col, ec=ec, lw=elw, zorder=3))
        T.text(x0 + w + 0.08, y, fmt, ha="left", va="center", fontsize=FS_V, color=INK, zorder=4)
    T.text(COLS["fab"], y, fab, ha="left", va="center", fontsize=FS - 1, color=INK, linespacing=1.0)
    T.text(COLS["link"], y, link, ha="left", va="center", fontsize=FS - 1, color=INK)
    T.text(COLS["box"], y, per_box, ha="left", va="center", fontsize=FS - 1, color=INK, linespacing=1.0)
    T.text(COLS["match"] + 0.95, y, f"{m:.1f}" if abs(m - round(m)) > 0.05 else f"{m:.0f}", ha="center",
           va="center", fontsize=FS + 1, color=tcol, fontweight="bold")
for (x0, _x1) in (COLS["bw"], COLS["cap"]):              # zero line of each bar column
    T.plot([x0, x0], [ys[-1] - 0.34, ys[0] + 0.34], color="#9a988f", lw=1.6, zorder=4)
T.text(COLS["fab"], ys[-1] - 0.47, "~ analyst estimate, or each way derived from a both-ways figure", ha="left",
       va="center", fontsize=20,
       color=INK2)

save(fig, "para_pattern", tight=False)

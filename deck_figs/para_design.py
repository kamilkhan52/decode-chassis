"""para_design.png: our two best accelerator packages drawn to scale, with a numbers card against the HGX B300.

Left: the HBM3E chip (results/EXP43/v57_refine.json hbm3e.best: two logic dies, 8 HBM3E stacks x 24 GB, 64 SerDes lanes)
and the HBM4 chip (results/EXP54/partB.json q1_hbm4_9x6_175_torus: one logic die, 6 HBM4 stacks x 24 GB, 64 lanes),
drawn at one scale in mm from the evaluator's own build (search/evaluator.py build_design, _in_package): logic silicon on
the package (die area plus die-to-die area for two dies), stack footprints (HBM3E 11 x 11 mm, HBM4 12.8 x 11 mm, the 11 mm
side against the logic), SerDes strips of lanes x 0.33 mm on the two free edges (the v5.7 joint-perimeter rule's mid
shoreline), and the interposer at 1.2 x the silicon it carries [model].
Right (r34): four small bar groups, the headline shown visually: box memory bandwidth (TB/s) and purchase price ($k,
[estimate]: ours at the seller's margin 0.5, the B300's the project's $425k), then what the chassis gives up: box memory (TB)
and compute per byte (FLOP per byte per chip; B300 562, the deck's canonical value, 4.5 PF / 8 TB/s = 562.5 truncated).
Accelerator selling price at the seller's margin 0.5 (chips + in-package memory per chip), reproducing
results/EXP67/merchant_price.json families.hbm3e.accel_price_at_m05_usd. B300 from data/specs.yaml and tools/run_exp02.py.
Run: python3 -B deck_figs/para_design.py
"""
from para_ours import b300, box, hbm_package, ours
from style import HBM, HBM_L, INK, INK2, ORANGE, apply, plt, save

O, G = ours(), b300()
A, B = O["hbm3e"], O["hbm4"]
assert (A["units"], A["logic_dies"], A["lanes"]) == (8, 2, 64) and (B["units"], B["logic_dies"], B["lanes"]) == (6, 1, 64)
for d in (A, B):                                        # SerDes shoreline per free edge: lanes / 2 x 0.33 mm
    d["serdes_side_mm"] = d["lanes"] / 2 * d["serdes_mm_per_lane"]
assert abs(A["accel_usd"] - 2 * A["accel_build_usd"]) < 1.0      # margin 0.5 = price is twice the build cost
B300_FPB = int(G["fpb"])                                        # 562 (r34 rule 3)
assert B300_FPB == 562
print(f"HBM3E: logic {A['logic_mm2_on_pkg']:.0f} mm2, interposer {A['package_mm2']:.0f}; "
      f"HBM4: logic {B['logic_mm2_on_pkg']:.0f}, interposer {B['package_mm2']:.0f}; SerDes per side "
      f"{A['serdes_side_mm']:.1f} mm; prices per chip ${A['accel_usd']:.0f} / ${B['accel_usd']:.0f}")

apply()
FW, FH = 17.0, 5.9
fig = plt.figure(figsize=(FW, FH))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, FW)
ax.set_ylim(0, FH)
ax.set_aspect("equal")
ax.axis("off")
EDGE_H, EDGE_O = "#7a2a68", "#b5481f"
S = 0.056                                               # inches per mm, both packages
YC = 3.33                                               # r37: 0.12 lower for the two-line HBM4 role
FS = 22


def k(v):
    return f"${v / 1e3:.1f}k" if v < 1e5 else f"${v / 1e3:.0f}k"


def package(d, cx, name, role, stack_name, fc):
    n = d["units"]
    st_w = d["stack_edge_mm"]                           # side against the logic
    st_h = d["stack_mm2"] / st_w                        # side away from it
    die_w = (n // 2) * st_w / d["logic_dies"]
    die_h = d["logic_mm2_on_pkg"] / d["logic_dies"] / die_w
    g = hbm_package(ax, cx, YC, S, dies=d["logic_dies"], die_w=die_w, die_h=die_h, n_stacks=n, st_w=st_w, st_h=st_h,
                    die_fc=HBM, die_ec=EDGE_H, st_fc=HBM_L, st_ec=EDGE_H, serdes=False)
    W, H = d["logic_dies"] * die_w, die_h + 2 * st_h
    assert abs(W * H - (d["logic_mm2_on_pkg"] + n * d["stack_mm2"])) < 1e-6
    assert abs(1.2 * W * H - d["package_mm2"]) < 1e-6
    sl = d["serdes_side_mm"]
    strips = []
    for side in (-1, 1):                                # SerDes strips: lanes/2 x 0.33 mm on each free edge
        xe = cx + side * W * S / 2
        x0 = xe - (1.3 * S if side > 0 else 0)
        box(ax, x0, YC - sl * S / 2, 1.3 * S, sl * S, "#1d1d1b", "none", lw=0, z=6)
        strips.append((x0 + 0.65 * S, YC))
    ax.text(cx, FH - 0.08, name, ha="center", va="top", fontsize=25, color=INK, fontweight="bold")
    ax.text(cx + (0.08 if cx < 3 else 0), FH - 0.55, role, ha="center", va="top", fontsize=18, color=INK2, linespacing=1.0)
    txt = [f"{n} {stack_name} stacks × {d['unit_gb']:.0f} GB",
           f"{d['logic_dies']} logic die{'s' if d['logic_dies'] > 1 else ''}, {d['logic_mm2_on_pkg']:.0f} mm²",
           f"interposer {d['package_mm2']:,.0f} mm²",
           f"{k(d['accel_usd'])} per chip [estimate]",
           f"box {d['kw']:.1f}–{d['kw_prov']:.1f} kW"]
    for i, t in enumerate(txt):
        ax.text(cx, 1.58 - i * 0.335, t, ha="center", va="center", fontsize=FS - 2,
                color=fc if i == 3 else INK2, fontweight="bold" if i == 3 else "normal")
    return g, strips


ga, sa = package(A, 2.05, "HBM3E design", "best on DeepSeek-R1,\nQwen3 coding", "HBM3E", HBM)
# r37 accuracy A M2: the HBM3E design leads 9 x 6 on every reading but Qwen3 chat, so not "best across models"
gb, sb = package(B, 6.2, "HBM4 9 × 6 design", "matches the B300 on Qwen3\nat one end; general across models", "HBM4", HBM)
xl, yl = 4.27, YC + 1.0                                # one "SerDes lanes" label, leaders to both chips' strips
ax.text(xl, yl, "SerDes lanes\n(chip-to-chip\nlinks)", ha="center", va="center", fontsize=19, color=INK2, linespacing=1.0,
        zorder=8)
for (x, y) in (sa[1], sb[0]):
    ax.plot([xl, x], [yl - 0.45, y], color=INK2, lw=1.3, zorder=8)
ax.plot([3.62, 3.62 + 10 * S], [YC - 1.1, YC - 1.1], color=INK, lw=3)
ax.text(3.62 + 10 * S / 2, YC - 1.3, "10 mm", ha="center", va="top", fontsize=19, color=INK)
ax.plot([8.4, 8.4], [0.2, FH - 0.2], color="#dcdad2", lw=1.5, zorder=0)

# ---- four bar groups: the headline (bandwidth, price) and what the chassis gives up (memory, compute per byte) ----------
groups = [
    ("box memory\nbandwidth, TB/s", (A["box_tbs"], B["box_tbs"], G["box_tbs"]), "{:.0f}"),
    ("purchase price,\n$k [estimate]", (A["price"] / 1e3, B["price"] / 1e3, G["price"] / 1e3), "{:.0f}"),
    ("box memory,\nTB", (A["box_gb"] / 1e3, B["box_gb"] / 1e3, G["box_tb"]), "{:.2g}"),
    ("FLOP per byte\n(per chip)", (A["fpb"], B["fpb"], B300_FPB), "{:.0f}"),
]
gx0, gw, bw, gap, base, hmax = 8.7, 2.07, 0.52, 0.14, 0.95, 3.25
# r37 G5 (supersedes r35's single plum): HBM3E dark plum, HBM4 light plum with a plum edge, as on every other slide
fills = [(HBM, EDGE_H), (HBM_L, EDGE_H), (ORANGE, EDGE_O)]
names = ("HBM3E", "HBM4", "B300")
for gi, (title, vals, fmt) in enumerate(groups):
    x0 = gx0 + gi * gw
    top = max(vals)
    ax.text(x0 + 1.5 * bw + 0.1, FH - 0.1, title, ha="center", va="top", fontsize=FS - 2, color=INK, linespacing=1.05)
    ax.plot([x0 - 0.05, x0 + 3 * bw + 2 * gap + 0.05], [base, base], color=INK2, lw=1.4)
    for bi, (v, (fc, ec)) in enumerate(zip(vals, fills)):
        x = x0 + bi * (bw + gap)
        hgt = hmax * v / top
        box(ax, x, base, bw, hgt, fc, ec, lw=1.4, z=3)
        ax.text(x + bw / 2, base + hgt + 0.06, fmt.format(v), ha="center", va="bottom", fontsize=FS - 3, color=INK)
        ax.text(x + bw / 2, base + 0.1, names[bi], ha="center", va="bottom", rotation=90, fontsize=19,
                color=EDGE_H if fc == HBM_L else "white",
                fontweight="bold", zorder=5)
ax.text(12.85, 0.55, "each group on its own scale; values on the bars", ha="center", va="center", fontsize=19,
        color=INK2)
ax.text(12.85, 0.22, "ours [model] · B300 [vendor spec], its price a project estimate", ha="center", va="center",
        fontsize=19, color=INK2)

save(fig, "para_design", tight=False)

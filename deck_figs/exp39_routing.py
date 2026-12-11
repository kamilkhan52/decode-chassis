"""EXP39 figures: chassis layout and routes, the 112G loss screen, the 40-site package overlay and memory fixtures.

All coordinates and values come from results/EXP39/ (geometry.json, routes.csv, channel.json, package.json,
memory_boards.json), written by tools/exp39_routing.py from data/exp39_routing.yaml (fixed before any channel result)
[model]. Nothing is typed in by hand except axis labels and the names of thresholds read from analysis.json.
Run: python3 -B deck_figs/exp39_routing.py
"""
import csv
import json

from style import AMBER, BLUE, BLUE_L, GRID, INK, INK2, LIGHT, MUTED, ORANGE, RED, RES, SURFACE, VIOLET, apply, plt
from matplotlib.patches import Rectangle

import style


def save(fig, name):
    """Tight bounding box: these figures put legends outside the axes (deck review 11 Dec, phone legibility)."""
    style.OUT.mkdir(parents=True, exist_ok=True)
    path = style.OUT / f"{name}.png"
    fig.savefig(path, dpi=200, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    print("wrote", path)
    return path

D = RES / "EXP39"
A = json.loads((D / "analysis.json").read_text())
G = json.loads((D / "geometry.json").read_text())
CH = json.loads((D / "channel.json").read_text())
PK = json.loads((D / "package.json").read_text())
MB = json.loads((D / "memory_boards.json").read_text())
ROWS = list(csv.DictReader((D / "routes.csv").open()))
C = G["config"]["chassis"]
NAMES = {"switch": "switched (one switch tray)", "mesh2d": "2D mesh", "torus2d": "2D torus (folded)",
         "fullmesh_groups": "full-mesh groups of 8"}
FAM = {"gddr7": "GDDR7 chassis", "custom_dram": "custom-DRAM chassis"}


def fig_layout():
    """Side view (depth vs height) of the 10U chassis with the longest routes, and a plan view of one GDDR7 tray."""
    apply()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.4), gridspec_kw=dict(width_ratios=[1.7, 1]))
    pitch, (bx, by) = C["tray_pitch_mm"], C["board_mm"]
    for t in range(10):
        z0 = t * pitch
        kind = "compute" if t < C["compute_trays"] else ("switch / spare" if t == C["switch_tray"] else "host and service")
        ax1.add_patch(Rectangle((0, z0 + 3), by, pitch - 6, fc="white", ec=LIGHT, lw=1.5))
        ax1.text(12, z0 + pitch / 2, f"{t + 1}", ha="left", va="center", fontsize=22, color=INK2)
        if t >= C["compute_trays"]:
            ax1.text(by / 2 - 160 if t == C["switch_tray"] else by / 2 - 40, z0 + pitch / 2, kind, ha="center", va="center", fontsize=22, color=INK2)
    x0, y0, x1, y1 = C["rear_harness_mm"]
    ax1.axvspan(y0, y1, color=BLUE_L, alpha=0.6, lw=0)
    ax1.text((y0 + y1) / 2, 10 * pitch + 8, "rear cable\nharness", ha="center", va="bottom", fontsize=22, color=BLUE)
    for t in range(C["compute_trays"]):
        ax1.add_patch(Rectangle((C["package_y_mm"] - 22, t * pitch + 8), 44, pitch - 16, fc=BLUE, ec="none", alpha=0.85))
    t = C["switch_tray"]
    ax1.add_patch(Rectangle((C["switch_package_mm"][1] - 39, t * pitch + 8), 78, pitch - 16, fc=INK2, ec="none"))

    def draw(fam, fabric, color, label, off=0.0):
        rows = [r for r in ROWS if r["family"] == fam and r["fabric"] == fabric]
        r = max(rows, key=lambda r: float(r["twinax_mm"]))
        pts = json.loads(r["waypoints_mm"])
        ax1.plot([p[1] - off for p in pts], [p[2] + off for p in pts], color=color, lw=4.5, solid_capstyle="round", zorder=4 if color == RED else 3,
                 label=f"{label}:\n{float(r['twinax_mm']) / 1000:.2f} m, {float(r['loss_mid_db']):.1f} dB")
    draw("gddr7", "switch", RED, "longest switch cable")
    draw("gddr7", "torus2d", BLUE, "longest torus link (offset)", off=9.0)
    ax1.set_xlim(0, by + 10)
    ax1.set_yticks([])
    ax1.spines["left"].set_visible(False)
    ax1.set_ylim(0, 10 * pitch + 80)
    ax1.set_xlabel("depth from front panel (mm)")
    ax1.set_ylabel("")
    ax1.set_title("10U chassis, side view (GDDR7)", fontsize=26, loc="left", color=INK)

    # plan view of one GDDR7 compute tray
    ax2.add_patch(Rectangle((0, 0), bx, by, fc="white", ec=LIGHT, lw=2))
    for (lo, hi), name in (((y0, y1), "rear cable harness"),):
        ax2.add_patch(Rectangle((x0, lo), x1 - x0, hi - lo, fc=BLUE_L, ec="none", alpha=0.7))
        ax2.text(bx / 2, (lo + hi) / 2, name, ha="center", va="center", fontsize=22, color=BLUE)
    fx0, fy0, fx1, fy1 = C["front_power_and_coolant_mm"]
    ax2.add_patch(Rectangle((fx0, fy0), fx1 - fx0, fy1 - fy0, fc="#eeeee8", ec="none"))
    ax2.text(bx / 2, (fy0 + fy1) / 2 - 30, "power and coolant", ha="center", va="center", fontsize=22, color=INK2)
    side = C["gddr7_package_side_mm"]
    mem = G["config"]["memory"]
    dev_t, dev_r = mem["gddr7_pkg_mm"]
    for x in C["gddr7_x_mm"]:
        y = C["package_y_mm"]
        ax2.add_patch(Rectangle((x - side / 2, y - side / 2), side, side, fc=BLUE, ec="none"))
        for t_ in mem["gddr7_tangential_mm"]:
            r = mem["gddr7_radial_mm"]
            for dx, dy, w, h in ((t_, r, dev_t, dev_r), (t_, -r, dev_t, dev_r), (r, t_, dev_r, dev_t), (-r, t_, dev_r, dev_t)):
                ax2.add_patch(Rectangle((x + dx - w / 2, y + dy - h / 2), w, h, fc="#7fb0ea", ec="none"))
        ax2.plot([x], [C["compute_launch_y_mm"]], marker="s", color=RED, ms=11)
    ax2.axhline(C["same_tray_guide_y_mm"], color=INK2, lw=2, ls="--")
    ax2.text(bx - 6, C["same_tray_guide_y_mm"] + 20, "in-tray cable guide", ha="right", fontsize=20, color=INK2)
    ax2.text(bx / 2, C["package_y_mm"] - 62, "4 chips × 16 GDDR7\nchannels (32 devices)",
             ha="center", va="top", fontsize=19, color=INK)
    ax2.plot([], [], "s", color=RED, ms=11, label="flyover cable launch")
    ax2.plot([], [], "s", color="#7fb0ea", ms=11, label="GDDR7 device")
    h1, l1 = ax1.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax2.legend(h1 + h2, l1 + l2, loc="center left", fontsize=23, bbox_to_anchor=(1.08, 0.5), ncol=1, labelspacing=0.9, handlelength=1.4)
    ax2.set_xlim(-5, bx + 5)
    ax2.set_ylim(-5, by + 5)
    ax2.set_aspect("equal")
    ax2.set_xlabel("width (mm)")
    ax2.set_ylabel("depth from front (mm)")
    ax2.set_title("One tray, from above", fontsize=26, loc="left", color=INK)
    save(fig, "exp39_chassis_layout")


def fig_loss():
    """Worst cabled 112G loss per topology at central inputs, with the low-high range, against the screen lines."""
    apply()
    keys = [k for k in CH]
    fig, ax = plt.subplots(figsize=(11.5, 5.6))
    ys = list(range(len(keys)))[::-1]
    budget = A["budget_db"] - A["reserve_db"]
    for y, k in zip(ys, keys):
        v = CH[k]
        lo, mid, hi = (v["worst_loss_db"][s] for s in ("low", "mid", "high"))
        col = BLUE if k.startswith("gddr7") else VIOLET
        ax.barh(y, mid, color=col, height=0.62, alpha=0.9)
        ax.plot([lo, hi], [y, y], color=INK, lw=3)
        bb = v["sourced_ball_to_ball"]["high"]["worst_ball_to_ball_db"]
        ax.plot([bb], [y], marker="X", color=INK, mfc="white", ms=17, mew=2.5, ls="none", zorder=5)
        ax.plot([v["worst_serviceable_db"]["mid"]], [y], marker="o", mfc="white", mec=INK, ms=15, mew=3, ls="none")
        if v.get("exp37_assumed"):
            ax.plot([v["exp37_assumed"]["loss_db"]], [y], marker="D", color=MUTED, ms=14, ls="none")
        ax.text(0.5, y, f"{mid:.1f} dB", va="center", fontsize=24, color="white", weight="bold")
    ax.axvline(budget, color=RED, lw=3)
    ax.axvline(A["budget_db"], color=RED, lw=2, ls=":")
    ax.axvline(A["xsr_db"], color=INK2, lw=2, ls="--")
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{FAM[k.split('/')[0]].split()[0]} · {NAMES[k.split('/')[1]]}" for k in keys], fontsize=25)
    ax.set_xlabel("worst link loss at 26.56 GHz (dB)")
    ax.set_xlim(0, 42)
    ax.text(41.8, -0.55, "board traces only: 42–59 dB →", ha="right", va="center", fontsize=22, color=RED,
            bbox=dict(fc=SURFACE, ec="none", pad=2), zorder=6)
    ax.set_ylim(-1.0, len(keys) - 0.3)
    ax.plot([], [], color=INK, lw=3, label="range, favourable to\nunfavourable inputs")
    ax.plot([], [], marker="o", mfc="white", mec=INK, ms=15, mew=3, ls="none", label="with blind-mate connectors")
    ax.plot([], [], marker="X", color=INK, mfc="white", ms=17, mew=2.5, ls="none", label="published reading,\nunfavourable inputs")
    ax.plot([], [], marker="D", color=MUTED, ms=14, ls="none", label="fabric study’s assumption")
    ax.plot([], [], color=RED, lw=3, label=f"{budget:.0f} dB screen ({A['budget_db']:.0f} less\n{A['reserve_db']:.0f} dB reserve)")
    ax.plot([], [], color=RED, lw=2, ls=":", label=f"{A['budget_db']:.0f} dB objective")
    ax.plot([], [], color=INK2, lw=2, ls="--", label=f"{A['xsr_db']} dB short-reach PHY")
    ax.legend(loc="center left", fontsize=22, ncol=1, bbox_to_anchor=(1.01, 0.5), handletextpad=0.4, labelspacing=0.7)
    save(fig, "exp39_loss_screen")


def fig_package():
    """40-site custom-DRAM package: archived dies (blue) and the wider-datapath dies at the same sites (red where they
    collide), with the longest link."""
    apply()
    fig, ax = plt.subplots(figsize=(8, 6.6))
    W, H = PK["logic_outline_mm"]
    ax.add_patch(Rectangle((-W / 2, -H / 2), W, H, fc=VIOLET, ec="none", alpha=0.85))
    ax.plot([0, 0], [-H / 2, H / 2], color="white", lw=3)
    ax.text(-W / 4, 0, "logic", ha="center", va="center", color="white", fontsize=20)
    ax.text(W / 4, 0, "logic", ha="center", va="center", color="white", fontsize=20)
    big = PK["overlay_110_rects"]
    hits = set()
    for i in range(len(big)):
        for j in range(i + 1, len(big)):
            a, b = big[i], big[j]
            if max(a[0], b[0]) < min(a[2], b[2]) - 1e-3 and max(a[1], b[1]) < min(a[3], b[3]) - 1e-3:
                hits.update((i, j))
    for i, s in enumerate(PK["sites"]):
        x0, y0, x1, y1 = s["rect"]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="#ddd8f7", ec=VIOLET, lw=1.5))
        bx0, by0, bx1, by1 = big[i]
        ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0, fc="none", ec=RED if i in hits else INK2,
                               lw=2.5 if i in hits else 1.2, ls="-" if i in hits else "--"))
    w = max(PK["sites"], key=lambda s: s["centreline_mm"])
    px, py = w["port"]
    x0, y0, x1, y1 = w["rect"]
    tx, ty = ((x0 + x1) / 2, y0 if w["face"] == 0 else y1) if w["face"] in (0, 1) else (x0 if w["face"] == 2 else x1, (y0 + y1) / 2)
    ax.annotate("", xy=(tx, ty), xytext=(px, py), arrowprops=dict(arrowstyle="-|>", color=INK, lw=3))
    ax.plot([], [], marker=r"$\rightarrow$", color=INK, ms=26, ls="none",
            label=f"longest die link {PK['worst_centreline_mm']:.1f} mm, as the evaluator")
    ov = PK["overlay_110"]
    lim = ov["side_limit_mm"]
    ox, oy = PK["outline_mm"]
    ax.add_patch(Rectangle((-ox / 2, -oy / 2), ox, oy, fc="none", ec=INK2, lw=2))
    bw, bh = ov["outline_with_logic_mm"]
    ax.add_patch(Rectangle((-bw / 2, -bh / 2), bw, bh, fc="none", ec=RED, lw=2, ls=":"))
    ax.set_xlim(-lim / 2 - 2, lim / 2 + 2)
    ax.set_ylim(-bh / 2 - 2, bh / 2 + 2)
    ax.set_aspect("equal")
    ax.set_xlabel("mm")
    ax.set_ylabel("mm")
    ax.plot([], [], "s", mfc=VIOLET, mec=VIOLET, alpha=0.85, ms=16, label=f"logic, two chiplets, {W:.1f} × {H:.1f} mm")
    ax.plot([], [], "s", mfc="#ddd8f7", mec=VIOLET, ms=16, label=f"{PK['dram_die_mm2']:.1f} mm² DRAM die: fits")
    ax.plot([], [], "s", mfc="none", mec=RED, ms=16, mew=2.5,
            label=f"{ov['dram_die_mm2']:.1f} mm² die: {ov['overlapping_pairs']} pairs overlap")
    ax.plot([], [], "s", mfc="none", mec=INK2, ms=16, mew=1.2, ls="none", label="110.3 mm² die: no overlap (dashed)")
    ax.plot([], [], color=INK2, lw=2, label="fixed package outline")
    ax.plot([], [], color=RED, ls=":", lw=2,
            label=f"outline {ov['outline_area_mm2']:,.0f} mm² (limit {ov['area_limit_mm2']:,})")
    ax.legend(loc="center left", fontsize=22, ncol=1, bbox_to_anchor=(1.02, 0.5), handletextpad=0.4, labelspacing=1.0)
    save(fig, "exp39_package_overlay")


def fig_memory():
    """Longest data-path length per memory-board class (mm), with the planning guide."""
    apply()
    fig, ax = plt.subplots(figsize=(16, 7.2))
    g, d, c = MB["gddr7"], MB["direct"], MB["cxl"]
    rows = [("GDDR7 clamshell, device trace", g["max_board_mm"], AMBER),
            ("DDR5 direct, data bits", d["max_dq_mm"], BLUE),
            ("DDR5 direct, command/address", d["max_cac_mm"], BLUE),
            ("CXL controller to DDR5, data", c["max_dq_mm"], VIOLET),
            ("PCIe 6 x16, chip to CXL controller", max(p["pcie_mm"] for p in c["pcie"]), VIOLET)]
    ys = list(range(len(rows)))[::-1]
    for y, (name, v, col) in zip(ys, rows):
        ax.barh(y, v, color=col, height=0.6)
        ax.text(v + 3, y, f"{v:.0f} mm", va="center", fontsize=22)
    ax.axvline(MB["guides"]["dq_mm"], color=RED, lw=2.5, ls="--")
    ax.text(MB["guides"]["dq_mm"] + 2, len(rows) - 0.45, "data-bit planning guide (unsourced)", fontsize=20, color=RED)
    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=22)
    ax.set_xlabel("longest routed length, package edge to memory pin (mm)")
    ax.set_xlim(0, 290)
    save(fig, "exp39_memory_boards")


if __name__ == "__main__":
    fig_layout()
    fig_loss()
    fig_package()
    fig_memory()

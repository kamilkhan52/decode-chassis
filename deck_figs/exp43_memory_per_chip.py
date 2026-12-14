"""EXP43 figures: memory per compute chip as the design variable.

exp43_per_chip: best legal design at each step of memory bandwidth per compute chip, for four memory attaches, as bars of
decode tokens per four-year dollar with the HGX B300 = 1 (the B300 bar is drawn). exp43_routes: the best design of each
attach, as scored and as it would score if evaluated the way the B300 is (no busiest-group charge, B300's memory
efficiency, then the GPU's measured uplift).

Reads results/EXP43/analysis.json (tools/exp43_analyze.py [model]). Run: python3 -B deck_figs/exp43_memory_per_chip.py
"""
import json

import numpy as np

from style import HBM, HBM_L, BLUE, BLUE_L, INK, INK2, LIGHT, ORANGE, RES, apply, plt, save

A = json.loads((RES / "EXP43" / "analysis.json").read_text())
GROUPS = [("gddr7", "GDDR7\non the chip", BLUE_L, BLUE), ("gddr7_fanout", "GDDR7\nvia chiplets", BLUE, BLUE),
          ("hbm3e", "HBM3E\nstacks", HBM, HBM), ("hbm4", "HBM4\nstacks", HBM_L, HBM)]   # r37 G5: HBM3E dark, HBM4 light


def fig_per_chip(name="exp43_per_chip"):
    apply()
    fig, ax = plt.subplots(figsize=(12.0, 4.37))
    # After review (evaluator v5.7, 11 Dec): each family's best, drawn as a dark tick on its best bar.
    V57 = json.loads((RES / "EXP43" / "v57_refine.json").read_text())
    S44 = json.loads((RES / "EXP44" / "analysis.json").read_text())["seeds"]
    after = {k: V57[k]["best"]["score"] for k in ("hbm3e", "hbm4", "gddr7_fanout")}
    after["gddr7"] = S44["gddr7"]["v57"]
    x, ticks, labels = 0.0, [], []
    for key, lab, face, edge in GROUPS:
        pts = A["curves"][key]
        xs = [x + i for i in range(len(pts))]
        ys = [p["score"] for p in pts]
        ax.bar(xs, ys, 0.78, color=face, edgecolor=edge, linewidth=2)
        # r37 visual B m5: one range label per group ("0.4 → 1.9"), so neighbouring groups' ends no longer read as one axis
        fmt = [f"{p['bw_per_chip_tbs']:.1f}" if p["bw_per_chip_tbs"] < 10 else f"{p['bw_per_chip_tbs']:.0f}" for p in pts]
        ticks.append((xs[0] + xs[-1]) / 2)
        labels.append(f"{fmt[0]} → {fmt[-1]}")
        i = int(np.argmax(ys))
        ax.text(xs[i], ys[i] + 0.025, f"{ys[i]:.2f}", ha="center", va="bottom", fontsize=20, color=INK)
        a = after[key]
        ax.plot([xs[i] - 0.5, xs[i] + 0.5], [a, a], color=INK, lw=4, zorder=5, solid_capstyle="butt")
        ax.text(xs[i] - 0.55, a, f"{a:.2f}", ha="right", va="center", fontsize=19, color=INK, zorder=6,
                bbox=dict(boxstyle="square,pad=0.08", fc="white", ec="none", alpha=0.85))
        ax.text((xs[0] + xs[-1]) / 2, 1.27, lab, ha="center", va="bottom", fontsize=21, color=INK2)
        x = xs[-1] + 1.9
    ax.bar([x], [1.0], 0.78, color=ORANGE, edgecolor=ORANGE, linewidth=2)
    ax.text(x, 1.025, "1.00", ha="center", va="bottom", fontsize=20, color=INK)
    ax.text(x, 1.27, "HGX\nB300", ha="center", va="bottom", fontsize=21, color=INK2)
    ticks.append(x)
    labels.append("8.0")
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(ticks, labels, fontsize=20)
    ax.tick_params(axis="x", length=0, pad=8)
    ax.set_xlabel("memory bandwidth per compute chip, TB/s", fontsize=21)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=21)
    ax.set_ylim(0, 1.75)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlim(-0.8, x + 1.0)
    save(fig, name)


def fig_routes(name="exp43_routes"):
    """r37 (visual B M1, m4): each family keeps its own colour (GDDR7 on the chip light blue, via chiplets blue, HBM3E
    dark plum, HBM4 light plum); the scoring basis is the fill style: solid = as scored, outline only = scored like the
    B300 model, hatched = plus the GPU's measured uplift. Full slide width, legend above the plot."""
    from matplotlib.patches import Patch
    from style import SURFACE
    apply()
    plt.rcParams["hatch.linewidth"] = 2.0
    rows = [("gddr7", "GDDR7 on the chip", BLUE_L, BLUE), ("gddr7_fanout", "GDDR7 via chiplets", BLUE, BLUE),
            ("hbm3e", "HBM3E stacks", HBM, HBM), ("hbm4", "HBM4 stacks", HBM_L, HBM)]
    fig = plt.figure(figsize=(16.0, 4.32))
    ax = fig.add_axes([0.105, 0.14, 0.885, 0.66])
    w = 0.27
    for i, (key, lab, face, edge) in enumerate(rows):
        r = A["routes"][key]
        s = r["sensitivities"]
        vals = [r["combined_score"], s["evaluated_as_b300_model"], s["evaluated_as_b300_measured"]]
        for j, v in enumerate(vals):
            x = i + (j - 1) * w
            if j == 0:
                ax.bar(x, v, w * 0.9, color=face, edgecolor=edge, linewidth=2, zorder=3)
            else:
                ax.bar(x, v, w * 0.9, color=SURFACE, edgecolor=edge, linewidth=2.5, hatch="//" if j == 2 else None,
                       zorder=3)
            ax.text(x, v + 0.04, f"{v:.2f}", ha="center", va="bottom", fontsize=20, color=INK, zorder=4,
                    bbox=dict(boxstyle="square,pad=0.05", fc=SURFACE, ec="none"))
    n = len(rows)
    ax.bar(n, 1.0, w * 0.9, color=ORANGE, edgecolor=ORANGE, linewidth=2, zorder=3)
    ax.text(n, 1.04, "1.00", ha="center", va="bottom", fontsize=20, color=INK, zorder=4)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=1)
    ax.set_xticks(list(range(n)) + [n], [lab for _, lab, _, _ in rows] + ["HGX B300"], fontsize=22)
    ax.tick_params(axis="x", length=0, pad=8)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=21)
    top = max(A["routes"][k]["sensitivities"]["evaluated_as_b300_measured"] for k, _, _, _ in rows)
    ax.set_ylim(0, top * 1.16)
    ax.set_yticks([0, 0.5, 1.0, 1.5, 2.0])
    ax.tick_params(axis="y", labelsize=20)
    ax.set_xlim(-0.55, n + 0.45)
    fig.legend(handles=[Patch(facecolor=INK2, edgecolor=INK2, label="as scored"),
                        Patch(facecolor=SURFACE, edgecolor=INK2, lw=2.5, label="outline: scored like the B300 model"),
                        Patch(facecolor=SURFACE, edgecolor=INK2, lw=2.5, hatch="//", label="hatched: plus the GPU's measured uplift")],
               loc="upper left", bbox_to_anchor=(0.095, 1.0), fontsize=20, ncol=3, frameon=False, handlelength=1.3,
               columnspacing=1.6)
    fig.text(0.99, 0.845, "first scoring (v5.6); after review HBM3E 0.91×, HBM4 0.98×", fontsize=20, color=INK2,
             ha="right", va="center")
    save(fig, name, tight=False)




def fig_attach(name="exp43_attach"):
    """Drawn to scale (mm): one compute chip with its memory under the three attaches. Device counts, die areas and
    bandwidths come from results/EXP43/analysis.json; edge per device and footprints from data/chassis_inputs_v3.yaml."""
    import math

    import yaml
    from matplotlib.patches import Rectangle
    from style import REPO, MUTED
    apply()
    I = yaml.safe_load((REPO / "data" / "chassis_inputs_v3.yaml").read_text())["memory"]
    R = A["routes"]
    panels = [("gddr7", "gddr7", "GDDR7 on the chip"), ("gddr7_fanout", "gddr7_fanout", "GDDR7 via chiplets"),
              ("hbm3e", "hbm3e", "HBM3E stacks on an interposer")]
    fig, axes = plt.subplots(1, 3, figsize=(15.0, 5.63))
    panel_info = []
    for ax, (rk, mk, title) in zip(axes, panels):
        r = R[rk]
        d = r["design"]
        u, side = d["units_per_chip"], math.sqrt(r["die_mm2"])
        two = d.get("logic_dies", 1) == 2
        w, h = (side * math.sqrt(2), side / math.sqrt(2)) if two else (side, side)
        ax.add_patch(Rectangle((-w / 2, -h / 2), w, h, facecolor=BLUE_L, edgecolor=BLUE, lw=2.5))
        if two:
            ax.plot([0, 0], [-h / 2, h / 2], color=BLUE, lw=2)
        if mk == "hbm3e":
            fp = math.sqrt(I[mk]["package"]["footprint_mm2_per_unit"])
            per = (u + 1) // 2
            for k in range(u):
                row, i = divmod(k, per)
                x = (i - (per - 1) / 2) * (fp + 1.5)
                y = (h / 2 + 2 + fp / 2) * (1 if row == 0 else -1)
                ax.add_patch(Rectangle((x - fp / 2, y - fp / 2), fp, fp, facecolor=HBM_L, edgecolor=HBM, lw=2))
            ext_w = max(w, per * (fp + 1.5)) / 2 + 3
            ext_h = h / 2 + fp + 5
            ax.add_patch(Rectangle((-ext_w, -ext_h), 2 * ext_w, 2 * ext_h, facecolor="none", edgecolor=MUTED, lw=2, ls="--"))
            lim = max(ext_w, ext_h) + 12
        else:
            dev_w, dev_h = 14.0, 12.0                       # GDDR7 package outline, as chassis_inputs board note
            if mk == "gddr7_fanout":                         # chiplets: 25 mm2 at aspect 2.5, short side to the die
                cw = 2 * I[mk]["shoreline_mm"]["mid"]
                ch = 2 * I[mk]["package"]["footprint_mm2_per_unit"] / cw
                n_c = u // 2
                per_side = [n_c // 4 + (1 if s < n_c % 4 else 0) for s in range(4)]
                for s, n in enumerate(per_side):
                    for i in range(n):
                        t = (i - (n - 1) / 2) * cw
                        cx, cy = [(t, h / 2 + ch / 2), (w / 2 + ch / 2, t), (t, -h / 2 - ch / 2), (-w / 2 - ch / 2, t)][s]
                        ww, hh = (cw, ch) if s % 2 == 0 else (ch, cw)
                        ax.add_patch(Rectangle((cx - ww / 2, cy - hh / 2), ww * 0.92, hh, facecolor="#9fc3ec", edgecolor=BLUE, lw=1.5))
                inner = max(w, h) / 2 + ch + 9
            else:
                inner = max(w, h) / 2 + 9
            inner = max(inner, 2 * (dev_w + 1.5))            # room for four devices per side in the first ring
            placed, ring = 0, 0
            while placed < u:
                rad = inner + ring * (dev_h + 3)
                cap = max(1, int((2 * rad) // (dev_w + 1.5)))
                n_ring = min(u - placed, 4 * cap)
                counts = [n_ring // 4 + (1 if s_ < n_ring % 4 else 0) for s_ in range(4)]
                for s_, n in enumerate(counts):
                    for i in range(n):
                        t = (i - (n - 1) / 2) * (dev_w + 1.5)
                        cx, cy = [(t, rad + dev_h / 2), (rad + dev_h / 2, t), (t, -rad - dev_h / 2), (-rad - dev_h / 2, t)][s_]
                        ww, hh = (dev_w, dev_h) if s_ % 2 == 0 else (dev_h, dev_w)
                        ax.add_patch(Rectangle((cx - ww / 2, cy - hh / 2), ww, hh, facecolor="#e6e5df", edgecolor=INK2, lw=1.5))
                placed += n_ring
                ring += 1
            lim = inner + ring * (dev_h + 3) + 4
        ax.set_aspect("equal")
        ax.axis("off")
        # 4 and 6 GB per GDDR7 unit are clamshell channels (two devices share an x32 channel; chassis_inputs_v3 note)
        if mk == "hbm3e":
            count = f"{u} stacks"
        elif d["capacity_gb_per_unit"] in (4, 6):
            count = f"{u} channels, {2 * u} devices"
        else:
            count = f"{u} devices"
        ax.set_title(f"{title}\n{count}\n{r['bw_per_chip_tbs']:.1f} TB/s · {u * d['capacity_gb_per_unit']:.0f} GB",
                     fontsize=22, color=INK, pad=12)
        panel_info.append((ax, lim, h, two))
    # One scale for all three panels (r25 visual M1): the widest package sets the limits
    L = max(lim for _, lim, _, _ in panel_info)
    for ax, lim, h, two in panel_info:
        ax.set_xlim(-L, L)
        ax.set_ylim(-L - 11, L)
        ax.annotate("two compute dies" if two else "compute die", xy=(0, -h / 4), xytext=(-L + 1, -L - 10),
                    ha="left", va="bottom", fontsize=22, color=INK,
                    arrowprops=dict(arrowstyle="-", color=INK, lw=1.5),
                    bbox=dict(boxstyle="square,pad=0.1", fc="white", ec="none"))
        ax.plot([L - 22, L - 2], [-L - 9, -L - 9], color=INK2, lw=3)
        ax.text(L - 12, -L - 7.5, "20 mm", ha="center", va="bottom", fontsize=22, color=INK2)
    save(fig, name)


def fig_replay(name="exp43_replay"):
    """Steady score against real-traffic replay (AISim, layout re-picked) for every replayed EXP43 design.
    Steady: results/EXP43/analysis.json (routes, routes_robust, best_with_chiplet_edge_as_navi31) [model];
    real traffic: results/EXP43/hook.json [<key>]["corrected"] [sim].
    r37 (visual B M1, m6): each family keeps its own colour (HBM3E dark plum, HBM4 light plum, GDDR7 chiplets blue);
    the basis is the fill style: outline only = steady, hatched = four-model blend, solid = DeepSeek-R1 real traffic."""
    from matplotlib.patches import Patch
    from style import SURFACE
    H = json.loads((RES / "EXP43" / "hook.json").read_text())
    R1 = json.loads((RES / "EXP43" / "r1_only.json").read_text())     # tools/exp43_r1_only.py (review finding 1)
    R, RR = A["routes"], A["routes_robust"]
    rows = [("hbm3e", "HBM3E\nbest", R["hbm3e"], HBM, HBM), ("hbm3e_robust", "HBM3E\nrobust", RR["hbm3e"], HBM, HBM),
            ("hbm4", "HBM4\nbest", R["hbm4"], HBM_L, HBM), ("hbm4_robust", "HBM4\nrobust", RR["hbm4"], HBM_L, HBM),
            ("gddr7_fanout", "chiplets\n64 dev.", R["gddr7_fanout"], BLUE, BLUE),
            ("gddr7_fanout_robust", "40 dev.\ninflated", RR["gddr7_fanout"], BLUE, BLUE),
            ("gddr7_fanout_edge_as_navi31", "chiplets\nAMD edge", R["gddr7_fanout"]["best_with_chiplet_edge_as_navi31"],
             BLUE, BLUE)]
    apply()
    plt.rcParams["hatch.linewidth"] = 1.8
    fig = plt.figure(figsize=(14.0, 5.0))
    ax = fig.add_axes([0.125, 0.2, 0.865, 0.66])
    w = 0.3
    for i, (k, lab, st, face, edge) in enumerate(rows):
        vals = (st["combined_score"], H[k]["corrected"], R1[k]["r1_real_traffic"])
        for j, v in enumerate(vals):
            x = i + (j - 1) * w
            if j == 2:
                ax.bar(x, v, w * 0.94, color=face, edgecolor=edge, linewidth=2, zorder=3)
            else:
                ax.bar(x, v, w * 0.94, facecolor=SURFACE, edgecolor=edge, linewidth=2.2, hatch="//" if j == 1 else None,
                       zorder=3)
        v = R1[k]["r1_real_traffic"]
        # centred on the solid bar; the label box masks the neighbouring hatched bar where it is taller
        ax.text(i + w, v + 0.025, f"{v:.2f}", ha="center", va="bottom", fontsize=20, color=INK, zorder=5,
                bbox=dict(boxstyle="square,pad=0.06", fc=SURFACE, ec="none"))
    n = len(rows)
    ax.bar(n, 1.0, w * 0.94, color=ORANGE, edgecolor=ORANGE, linewidth=2, zorder=3)
    ax.text(n, 1.02, "1.00", ha="center", va="bottom", fontsize=20, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(list(range(n)) + [n], [r[1] for r in rows] + ["HGX\nB300"], fontsize=20)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    fig.legend(handles=[Patch(facecolor=SURFACE, edgecolor=INK2, lw=2.2, label="outline: steady, four models"),
                       Patch(facecolor=SURFACE, edgecolor=INK2, lw=2.2, hatch="//", label="hatched: four-model blend, superseded"),
                       Patch(facecolor=INK2, edgecolor=INK2, label="solid: DeepSeek-R1, real traffic")],
               loc="upper center", bbox_to_anchor=(0.5, 1.0), fontsize=18, ncol=3, frameon=False, handlelength=1.1,
               columnspacing=0.9, handletextpad=0.5)
    save(fig, name, tight=False)


if __name__ == "__main__":
    fig_per_chip()
    fig_routes()
    fig_attach()
    fig_replay()

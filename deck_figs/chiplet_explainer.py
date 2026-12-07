"""fig_chiplet_explainer.png: explainer, why splitting the custom-memory logic die into chiplets helped, and where it stops.

Left and middle: top views, to scale in mm, of the two designs the search compared under the package rules (evaluator
v5.1, experiment 30): the best single logic die (36 memory dies × 20 chips, 250 FLOP/byte) and the 2×2 chiplet winner
(48 memory dies × 16 chips, 225 FLOP/byte). Every coordinate comes from the evaluator's own geometry
(search/device.py `_floorplan` / `_ports_floorplan_rect`, rule set "v5.1" as in experiment 30): the logic outline,
the DRAM die footprint and aspect, the ring slots, the port windows on each face, and a die-to-port assignment whose
longest route is asserted equal to the evaluator's worst centreline. Routes are drawn octilinear (45° then straight),
the metric the evaluator uses. The shaded band is the 21.92 mm reach (25 mm UCIe-S bump to bump less 2 × 1.54 mm
bump field; search/device.py REACH_BUMP_MM, data/tech_envelope.yaml constraint text, experiments/EXP29 C1).
Right: tokens per four-year $ normalised to HGX B300 = 1 (B300 bar drawn): evaluator scores (results/EXP31/analysis.json
rows[*].score, the same values as results/EXP30/analysis.json) and the real-traffic scores with each design's best
attention layout and the busiest group charged (results/EXP31/layouts.json corrected_best_layout) [model], [sim].
Run: python3 -B deck_figs/chiplet_explainer.py (a few seconds; reads code and results read-only).
"""
import json
import math
import sys

from style import BLUE, GRID, INK, INK2, MUTED, ORANGE, RED, REPO, RES, SURFACE, VIOLET, apply, plt, save
from matplotlib.patches import Polygon, Rectangle

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import search.device as dv  # noqa: E402   (geometry helpers only; evaluator.py and model/ are not imported)
import yaml  # noqa: E402


def close(value, expected, tol, what):
    if abs(value - expected) > tol:
        raise AssertionError(f"{what}: computed {value!r}, file gives {expected!r}")
    return value


E30 = json.loads((RES / "EXP30/analysis.json").read_text())["best_by_split"]
E31 = json.loads((RES / "EXP31/analysis.json").read_text())["rows"]
L31 = json.loads((RES / "EXP31/layouts.json").read_text())
_ENV = yaml.safe_load((REPO / "data/tech_envelope.yaml").read_text())
ENV = {e["name"]: e for sec, rows in _ENV.items() if sec != "meta" for e in rows}     # as search/evaluator.py envelope()
INP = yaml.safe_load((REPO / "data/chassis_inputs_v3.yaml").read_text())
SERDES_MM = INP["fabric"]["serdes_shoreline_mm"]["mid"]    # mm of logic edge per SerDes lane
D0 = INP["silicon"]["defect_per_cm2"]["mid"]               # defects per cm² (Poisson yield)
MAX_DIE = INP["silicon"]["max_die_mm2"]                    # 800 mm² single-die limit
LANES = 24                                                 # serdes_lanes of every EXP30 grid design (tools/exp30_split_grid.py)


def wafers_per_good_die(area):
    """model/chassis.py die cost: gross dies per 300 mm wafer, Poisson yield (as search/evaluator.py
    _die_cost_per_wafer_usd); checked against the chiplet cost ratio archived in results/EXP30."""
    r = 150.0
    dpw = math.pi * r * r / area - math.pi * 2 * r / math.sqrt(2 * area)
    return 1.0 / (dpw * math.exp(-area / 100 * D0))


def geometry(key):
    """Archived EXP30 best design for this split (results/EXP30/analysis.json) plus the DRAM die from device.py."""
    e = E30[key]
    p, fp = e["point"], e["floorplan"]
    dev = dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25, bandwidth_per_die_gbs=120.0,
               link_rate_gts=p["rate"])                    # the EXP30 grid's device (tools/exp30_split_grid.py)
    x = dv.memory_entry(dev, ENV)
    k = dv.SPLITS[key][0]
    f = dv.D2D_AREA_FRAC["mid"] if k > 1 else 0.0
    grow = e.get("chiplet_area_growth") or 1.0
    base = e["score"]["die_mm2"]
    outline_mm2 = base * (1 + f) * grow
    W, H = dv.split_outline(outline_mm2, key)
    aspect = fp["aspect"]
    dram = x["dram_die_mm2"]["mid"]
    w, L = math.sqrt(dram / aspect), math.sqrt(dram * aspect)
    res = LANES * SERDES_MM
    edge_need = p["units"] * x["edge_mm"] + res
    # the logic outline must match the archived package (W + 2 rings × (L + gap)); die_mm2 is archived to 0.1 mm²,
    # so take the exact outline from the archived package side
    ring = 2 * fp["rings"] * (L + dv.GAP_MM)
    close(W + ring, fp["outline_mm"][0], 0.01, f"{key} package side")
    W, H = fp["outline_mm"][0] - ring, fp["outline_mm"][1] - ring
    outline_mm2 = W * H
    return dict(p=p, fp=fp, W=W, H=H, w=w, L=L, link=x["edge_mm"], res=res, edge_need=edge_need, base=base,
                outline_mm2=outline_mm2, k=k, chiplet_mm2=outline_mm2 / k, f=f, grow=grow, score=e["score"])


def assign(g):
    """Mirror of _ports_floorplan_rect (segments off, as in v5.1) that also returns the die-to-port assignment."""
    W, H, units, w, L, le, res_e = g["W"], g["H"], g["p"]["units"], g["w"], g["L"], g["link"], g["res"]
    usable, reach = dv.USABLE_PERIMETER, dv.REACH_BUMP_MM
    faces_len = [W, W, H, H]
    n_face = dv._face_ports(units, faces_len)
    spare = [a * usable - n * le for a, n in zip(faces_len, n_face)]
    options = [[res_e / 2 if f < 2 else 0.0 for f in range(4)], [res_e / 4] * 4]
    if sum(spare) > 0 and min(spare) >= -1e-9:
        options.append([res_e * sp / sum(spare) for sp in spare])
    best = None
    for res in options:
        out, worst, rings, ok = [], 0.0, 0, True
        for f in range(4):
            a, n = faces_len[f], n_face[f]
            lo, hi = -a * usable / 2, a * usable / 2 - res[f]
            pitch = (hi - lo) / n
            if pitch + 1e-6 < le:
                ok = False
                break
            ports = [lo + (i + 0.5) * pitch for i in range(n)]
            slots, k = [], 0
            while True:
                r = dv.GAP_MM + k * (L + dv.GAP_MM)
                if r > reach + 1e-9:
                    break
                side = a + 2 * k * (L + dv.GAP_MM)
                for i in range(int(side // (w + dv.GAP_MM))):
                    xx = -side / 2 + (w + dv.GAP_MM) / 2 + i * (w + dv.GAP_MM)
                    if k == 0 and res[f] > 0 and xx + w / 2 > hi - 1e-9:
                        continue
                    slots.append((k, xx, r))
                k += 1
            cost = [[dv._octilinear(r, abs(xx - pp)) for (_, xx, r) in slots] for pp in ports]
            t = dv._bottleneck_match(cost, reach)
            if t is None:
                ok = False
                break
            # assignment at threshold t, preferring inner rings (augmenting paths, slots ordered inner first)
            order = sorted(range(len(slots)), key=lambda j: (slots[j][0], abs(slots[j][1])))
            match = {}

            def aug(i, seen):
                for j in order:
                    if cost[i][j] <= t + 1e-12 and j not in seen:
                        seen.add(j)
                        if j not in match or aug(match[j], seen):
                            match[j] = i
                            return True
                return False
            assert all(aug(i, set()) for i in range(n))
            pairs = [(ports[i], slots[j], cost[i][j]) for j, i in match.items()]
            out.append(dict(a=a, res=res[f], hi=hi, pairs=pairs))
            worst = max(worst, t)
            rings = max(rings, 1 + max(s[1][0] for s in pairs))
        if ok:
            cand = (rings, worst, out)
            if best is None or cand[:2] < best[:2]:
                best = cand
    close(best[1], g["fp"]["worst_centreline_mm"], 1e-3, "worst centreline")
    return best


def to_xy(face, W, H, u, v):
    """Face-local (u along the face, v outward from the die edge) to package coordinates; faces N, S, E, W."""
    if face == 0:
        return u, H / 2 + v
    if face == 1:
        return -u, -H / 2 - v
    if face == 2:
        return W / 2 + v, -u
    return -W / 2 - v, u


EXT = 48.0   # mm, half-extent of each drawing (both packages fit: 84.6 and 93.4 mm)


def draw(ax, g, title, col, light):
    W, H, w, L = g["W"], g["H"], g["w"], g["L"]
    rings, worst, faces = assign(g)
    R = dv.REACH_BUMP_MM
    # reach band: points within 21.92 mm (octilinear) of the logic outline
    c = R / math.sqrt(2)          # 45° corner of the octilinear ball: t(1 + (√2 − 1)) = R
    band = [(-W / 2, H / 2 + R), (W / 2, H / 2 + R), (W / 2 + c, H / 2 + c), (W / 2 + R, H / 2),
            (W / 2 + R, -H / 2), (W / 2 + c, -H / 2 - c), (W / 2, -H / 2 - R), (-W / 2, -H / 2 - R),
            (-W / 2 - c, -H / 2 - c), (-W / 2 - R, -H / 2), (-W / 2 - R, H / 2), (-W / 2 - c, H / 2 + c)]
    ax.add_patch(Polygon(band, closed=True, facecolor="#f3e9c9", edgecolor="#d9b44a", lw=1.6, ls=(0, (4, 3)),
                         zorder=0))
    ow, oh = g["fp"]["outline_mm"]
    ax.add_patch(Rectangle((-ow / 2, -oh / 2), ow, oh, fill=False, edgecolor=INK2, lw=1.6, zorder=1))
    longest = None
    for f, fd in enumerate(faces):
        for (pp, (k, xx, r), d) in fd["pairs"]:
            # DRAM die: tangential w, radial L, near edge at r from the logic edge
            corners = [to_xy(f, W, H, xx - w / 2, r), to_xy(f, W, H, xx + w / 2, r + L)]
            x0, x1 = sorted([corners[0][0], corners[1][0]])
            y0, y1 = sorted([corners[0][1], corners[1][1]])
            ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, facecolor="#dcd7f7", edgecolor=VIOLET, lw=1.2,
                                   zorder=2))
            dx = abs(xx - pp)
            m = min(dx, r)
            sgn = 1 if xx >= pp else -1
            pts = [(pp, 0.0), (pp + sgn * m, m), (xx, r)]
            xy = [to_xy(f, W, H, u, v) for u, v in pts]
            is_long = abs(d - worst) < 1e-6
            ax.plot([q[0] for q in xy], [q[1] for q in xy], color=RED if is_long else "#8a84b8",
                    lw=3.2 if is_long else 1.1, zorder=4 if is_long else 3, solid_capstyle="round")
            if is_long and longest is None:
                longest = xy[-1]
    # logic die or chiplets
    k = g["k"]
    if k == 1:
        ax.add_patch(Rectangle((-W / 2, -H / 2), W, H, facecolor=col, edgecolor="none", zorder=5))
    else:
        s = W / 2
        seam = 0.7      # drawn seam width (mm) so the cut is visible; the evaluator ignores the seam
        for i in (0, 1):
            for j in (0, 1):
                x0, y0 = -W / 2 + i * s, -H / 2 + j * s
                ax.add_patch(Rectangle((x0 + seam / 2, y0 + seam / 2), s - seam, s - seam, facecolor=col,
                                       edgecolor="none", zorder=5))
    # usable edge (85 % of each face, centred) as a dark line (orange is the GPU colour): where the memory ports sit
    for f in range(4):
        a = W if f < 2 else H
        u0, u1 = -a * dv.USABLE_PERIMETER / 2, a * dv.USABLE_PERIMETER / 2
        p0, p1 = to_xy(f, W, H, u0, 0.0), to_xy(f, W, H, u1, 0.0)
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="#1b2330", lw=4.5, zorder=6, solid_capstyle="butt")
    ax.set_xlim(-EXT, EXT)          # same extent on both drawings: same scale
    ax.set_ylim(-EXT, EXT)
    ax.set_aspect("equal")
    ax.axis("off")
    return worst, rings, longest


apply()
G1, G4 = geometry("1x1"), geometry("2x2")
assert E31["custom_1die_36x20"]["score"] == E30["1x1"]["score"]["combined_score"]
assert E31["custom_2x2_48x16"]["score"] == E30["2x2"]["score"]["combined_score"]
# the chiplet cost rule reproduces the archived ratio (search/evaluator.py _chiplet_cost_ratio)
close(4 * wafers_per_good_die(G4["chiplet_mm2"]) / wafers_per_good_die(G4["base"]), E30["2x2"]["chiplet_cost_ratio"],
      1e-4, "chiplet cost ratio")
usable_one_800 = 4 * math.sqrt(MAX_DIE) * dv.USABLE_PERIMETER
one_die_48 = (G4["edge_need"] / (4 * dv.USABLE_PERIMETER)) ** 2          # square die that 48 dies' edge would need
edge_2x2 = 2 * (G4["W"] + G4["H"]) * dv.USABLE_PERIMETER
edge_1 = 2 * (G1["W"] + G1["H"]) * dv.USABLE_PERIMETER
cost_vs_one = 4 * wafers_per_good_die(G4["chiplet_mm2"]) / wafers_per_good_die(one_die_48)

FH = 4.95                                   # shown at 1700 × 495 px on the slide (scale 1.0: 18 pt = 25 px)
fig = plt.figure(figsize=(17, FH))
DS = 3.65                                   # drawing size, inches
xA, xB, y0 = 0.01, 0.255, 0.115
axA = fig.add_axes([xA, y0, DS / 17, DS / FH])
axB = fig.add_axes([xB, y0, DS / 17, DS / FH])
axC = fig.add_axes([0.578, 0.21, 0.405, 0.70])
wA, rA, lA = draw(axA, G1, "", "#9a8fe3", "#e9e5fb")
wB, rB, lB = draw(axB, G4, "", VIOLET, "#e9e5fb")
cA, cB = xA + DS / 34, xB + DS / 34
fig.text(cA, 0.995, f"One logic die", fontweight="bold", va="top", ha="center", fontsize=22, color=INK)
fig.text(cA, 0.915, f"{G1['outline_mm2']:,.0f} mm², {G1['p']['units']} memory dies", va="top", ha="center",
         fontsize=20, color=INK2)
fig.text(cB, 0.995, f"Four chiplets (2×2)", fontweight="bold", va="top", ha="center", fontsize=22, color=VIOLET)
fig.text(cB, 0.915, f"4 × {G4['chiplet_mm2']:,.0f} mm², {G4['p']['units']} memory dies", va="top", ha="center",
         fontsize=20, color=INK2)
LB = dict(fontsize=20, ha="center", va="center", zorder=10, fontweight="bold")
axA.text(0, 0, f"edge\n{edge_1:.0f} mm", color=INK, **LB)            # dark text on the light-violet die
axB.text(0, 0, f"edge\n{edge_2x2:.0f} mm", color="white", bbox=dict(facecolor=VIOLET, edgecolor="none", pad=2), **LB)
for c, g in ((cA, G1), (cB, G4)):
    ow, oh = g["fp"]["outline_mm"]
    fig.text(c, 0.112, f"package {ow:.0f} mm square", ha="center", va="top", fontsize=19, color=INK2)
assert abs(wA - wB) < 0.05
fig.text(0.01, 0.0, f"Shaded: link reach {dv.REACH_BUMP_MM:.2f} mm from the logic edge · red: longest route, "
         f"{max(wA, wB):.1f} mm · dark line: usable edge (85 %) for link ports", ha="left", va="bottom", fontsize=19,
         color=INK2)

# right: score bars, HGX B300 = 1 (GPU in the house orange)
bars = [("HGX\nB300", 1.0, ORANGE, None),
        ("one\ndie", E31["custom_1die_36x20"]["score"], "#9a8fe3", None),
        ("2×2\nsplit", E31["custom_2x2_48x16"]["score"], VIOLET, None),
        ("GDDR7", E31["gddr7_leader"]["score"], BLUE, None),
        ("one\ndie", L31["custom_1die_36x20"]["corrected_best_layout"], "#9a8fe3", "//"),
        ("2×2\nsplit", L31["custom_2x2_48x16"]["corrected_best_layout"], VIOLET, "//"),
        ("GDDR7", L31["gddr7_leader"]["corrected_best_layout"], BLUE, "//")]
xs = [0, 1.6, 2.9, 4.2, 5.8, 7.1, 8.4]
for x, (lab, v, c, h) in zip(xs, bars):
    axC.bar(x, v, width=0.82, color=c if h is None else "white", edgecolor=c, hatch=h, lw=2.5)
    axC.text(x, v + 0.02, f"{v:.2f}", ha="center", va="bottom", fontsize=20, color=INK,
             fontweight="bold" if "2×2" in lab else None)
axC.set_xticks(xs)
axC.set_xticklabels([b[0] for b in bars], fontsize=19, linespacing=0.95)
axC.set_ylim(0, 1.16)
axC.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
axC.set_yticklabels(["0", "0.25", "0.5", "0.75", "1"], fontsize=19)
axC.set_ylabel("Tokens per four-year $\n(HGX B300 = 1)", fontsize=19)
axC.grid(axis="y", color=GRID)
axC.set_xlim(-0.55, 8.9)
for xm, lab in ((2.9, "evaluator, steady\nstate [model]"), (7.1, "real R1 traffic,\nbest layout [sim]")):
    axC.text(xm, 0.83, lab, ha="center", va="bottom", fontsize=19, color=INK2, linespacing=1.0)
axC.plot([5.0, 5.0], [0, 1.1], color="#c9c8bf", lw=1.5, ls=(0, (3, 3)))

save(fig, "fig_chiplet_explainer", tight=False)
print(json.dumps(dict(
    one_die=dict(outline_mm2=round(G1["outline_mm2"], 1), units=G1["p"]["units"], chips=G1["p"]["chips"],
                 edge_need_mm=round(G1["edge_need"], 2),
                 usable_edge_mm=round(edge_1, 2), package_mm=[round(z, 1) for z in G1["fp"]["outline_mm"]],
                 worst_mm=round(wA, 3), rings=rA),
    split_2x2=dict(base_mm2=round(G4["base"], 1), outline_mm2=round(G4["outline_mm2"], 1),
                   chiplet_mm2=round(G4["chiplet_mm2"], 1), chiplet_no_growth_mm2=round(G4["base"] * (1 + G4["f"]) / 4, 1),
                   growth=G4["grow"], units=G4["p"]["units"], chips=G4["p"]["chips"],
                   edge_need_mm=round(G4["edge_need"], 2),
                   usable_edge_mm=round(edge_2x2, 2), package_mm=[round(z, 1) for z in G4["fp"]["outline_mm"]],
                   worst_mm=round(wB, 3), rings=rB, chiplet_cost_ratio_file=E30["2x2"]["chiplet_cost_ratio"],
                   package_mm2_file=E30["2x2"]["package_mm2"]),
    one_die_for_48_mm2=round(one_die_48, 1), usable_edge_800_mm=round(usable_one_800, 2),
    silicon_cost_4_chiplets_vs_one_die_for_48=round(cost_vs_one, 3),
    scores=dict(one=E31["custom_1die_36x20"]["score"], split=E31["custom_2x2_48x16"]["score"],
                gddr7=E31["gddr7_leader"]["score"],
                real=dict((k, L31[k]["corrected_best_layout"]) for k in ("custom_1die_36x20", "custom_2x2_48x16",
                                                                          "gddr7_leader")))), indent=1))

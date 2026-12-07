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

from style import BLUE, GRID, INK, INK2, MUTED, RED, REPO, RES, SURFACE, VIOLET, apply, plt, save
from matplotlib.patches import Polygon, Rectangle

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
import search.device as dv  # noqa: E402

dv.RULESET = "v5.1"          # experiment 30's rules (the current default v5.3 adds experiment 33's corrections)
from search import evaluator as ev  # noqa: E402
from search.device import memory_entry  # noqa: E402
import model.chassis as Ch  # noqa: E402


def close(value, expected, tol, what):
    if abs(value - expected) > tol:
        raise AssertionError(f"{what}: computed {value!r}, file gives {expected!r}")
    return value


E30 = json.loads((RES / "EXP30/analysis.json").read_text())["best_by_split"]
E31 = json.loads((RES / "EXP31/analysis.json").read_text())["rows"]
L31 = json.loads((RES / "EXP31/layouts.json").read_text())
SURV = json.loads((RES / "EXP14/s3_best_survivor.json").read_text())["design"]


def design(p):
    sp = p["split"]
    return {**SURV, "device": dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25,
                                   bandwidth_per_die_gbs=120.0, link_rate_gts=p["rate"]),
            "units_per_chip": p["units"], "chips": p["chips"], "flop_per_byte": p["fpb"], "serdes_lanes": 24,
            "logic_split": sp}


def geometry(key):
    """Evaluator build of the EXP30 best design for this split: outline, DRAM die, edge, and the score check."""
    p = E30[key]["point"]
    v = ev.validate(design(p))
    s = ev.score(v)
    close(s["combined_score"], E30[key]["score"]["combined_score"], 5e-5, f"{key} score")
    b, I = ev.build_design(v)
    x = memory_entry(v["device"], ev.envelope())
    fp = b["floorplan"]
    f = dv.D2D_AREA_FRAC["mid"] if key != "1x1" else 0.0
    grow = b.get("chiplet_area_growth") or 1.0
    outline_mm2 = b["die_mm2"] * (1 + f) * grow
    W, H = dv.split_outline(outline_mm2, key)
    # circuitry alone (the die before it is grown for edge): same build with the edge rule switched off
    I2 = json.loads(json.dumps(I))
    I2["silicon"]["usable_perimeter"] = 1e6
    D = Ch.Design(v["memory"], v["units_per_chip"], v["capacity_gb_per_unit"], v["flop_per_byte"], v["serdes_lanes"],
                  v["chips"])
    circuits = Ch.build(D, "mid", I2)["die_mm2"]
    aspect = fp["aspect"]
    dram = x["dram_die_mm2"]["mid"]
    w, L = math.sqrt(dram / aspect), math.sqrt(dram * aspect)
    return dict(p=p, b=b, fp=fp, W=W, H=H, w=w, L=L, link=x["edge_mm"], res=ev._reserved_edge(v, I, "mid"),
                edge_need=b["die_edge_mm"], circuits=circuits, outline_mm2=outline_mm2, k=dv.SPLITS[key][0],
                chiplet_mm2=outline_mm2 / dv.SPLITS[key][0], f=f, grow=grow)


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
    # usable edge (85 % of each face, centred) in a light tone: where the memory ports sit
    for f in range(4):
        a = W if f < 2 else H
        u0, u1 = -a * dv.USABLE_PERIMETER / 2, a * dv.USABLE_PERIMETER / 2
        p0, p1 = to_xy(f, W, H, u0, 0.0), to_xy(f, W, H, u1, 0.0)
        ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color=light, lw=4.5, zorder=6, solid_capstyle="butt")
    ax.set_xlim(-ow / 2 - 1, ow / 2 + 1)
    ax.set_ylim(-oh / 2 - 1, oh / 2 + 1)
    ax.set_aspect("equal")
    ax.axis("off")
    return worst, rings, longest


apply()
G1, G4 = geometry("1x1"), geometry("2x2")
assert E31["custom_1die_36x20"]["score"] == E30["1x1"]["score"]["combined_score"]
assert E31["custom_2x2_48x16"]["score"] == E30["2x2"]["score"]["combined_score"]
usable_one_800 = 4 * math.sqrt(800) * dv.USABLE_PERIMETER     # 800 mm² die limit: data/chassis_inputs_v3.yaml max_die_mm2
one_die_48 = (G4["edge_need"] / (4 * dv.USABLE_PERIMETER)) ** 2          # square die that 48 dies' edge would need
edge_2x2 = 2 * (G4["W"] + G4["H"]) * dv.USABLE_PERIMETER
edge_1 = 2 * (G1["W"] + G1["H"]) * dv.USABLE_PERIMETER
d0 = 0.10   # mid defect density per cm² (data/chassis_inputs_v3.yaml silicon.defect_per_cm2)
cost_vs_one = 4 * ev._die_cost_per_wafer_usd(G4["chiplet_mm2"], d0) / ev._die_cost_per_wafer_usd(one_die_48, d0)

fig = plt.figure(figsize=(17, 6.3))
axA = fig.add_axes([0.0, 0.0, 0.265, 0.80])
axB = fig.add_axes([0.275, 0.0, 0.29, 0.80])
axC = fig.add_axes([0.655, 0.20, 0.34, 0.72])
wA, rA, lA = draw(axA, G1, "", "#9a8fe3", "#e9e5fb")
wB, rB, lB = draw(axB, G4, "", VIOLET, "#e9e5fb")

T = dict(fontsize=22, color=INK, ha="center", va="bottom", linespacing=1.05)
fig.text(0.1325, 0.985, f"One logic die (best allowed)", fontweight="bold", va="top", ha="center", fontsize=23,
         color=INK)
fig.text(0.1325, 0.905, f"{G1['outline_mm2']:,.0f} mm², {G1['p']['units']} memory dies", va="top", ha="center",
         fontsize=22, color=INK2)
fig.text(0.42, 0.985, f"Four chiplets (2×2)", fontweight="bold", va="top", ha="center", fontsize=23, color=INK)
fig.text(0.42, 0.905, f"4 × {G4['chiplet_mm2']:,.0f} mm², {G4['p']['units']} memory dies", va="top", ha="center",
         fontsize=22, color=INK2)
LB = dict(fontsize=21, ha="center", va="center", zorder=10)
axA.text(0, 0, f"edge\n{edge_1:.0f} mm", color="white", fontweight="bold", **LB)
axB.text(0, 0, f"edge\n{edge_2x2:.0f} mm", color="white", fontweight="bold",
         bbox=dict(facecolor=VIOLET, edgecolor="none", pad=2), **LB)
for ax, g, wst in ((axA, G1, wA), (axB, G4, wB)):
    ow, oh = g["fp"]["outline_mm"]
    ax.text(0, -oh / 2 - 2.2, f"package {ow:.0f} mm · longest route {wst:.1f} mm", ha="center", va="top", fontsize=20,
            color=INK2)

# right: score bars, HGX B300 = 1
bars = [("HGX\nB300", 1.0, "#3d3d3a", None),
        ("one\ndie", E31["custom_1die_36x20"]["score"], "#9a8fe3", None),
        ("2×2\nsplit", E31["custom_2x2_48x16"]["score"], VIOLET, None),
        ("GDDR7", E31["gddr7_leader"]["score"], BLUE, None),
        ("one\ndie", L31["custom_1die_36x20"]["corrected_best_layout"], "#9a8fe3", "//"),
        ("2×2\nsplit", L31["custom_2x2_48x16"]["corrected_best_layout"], VIOLET, "//"),
        ("GDDR7", L31["gddr7_leader"]["corrected_best_layout"], BLUE, "//")]
xs = [0, 1.35, 2.35, 3.35, 4.7, 5.7, 6.7]
for x, (lab, v, c, h) in zip(xs, bars):
    axC.bar(x, v, width=0.78, color=c if h is None else "white", edgecolor=c, hatch=h, lw=2.5)
    axC.text(x, v + 0.02, f"{v:.2f}" if x else "1", ha="center", va="bottom", fontsize=22, color=INK,
             fontweight="bold" if "2×2" in lab else None)
axC.set_xticks(xs)
axC.set_xticklabels([b[0] for b in bars], fontsize=19, linespacing=0.95)
axC.set_ylim(0, 1.16)
axC.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
axC.set_yticklabels(["0", "0.25", "0.5", "0.75", "1"], fontsize=21)
axC.set_ylabel("Tokens per four-year $\n(HGX B300 = 1)", fontsize=21)
axC.grid(axis="y", color=GRID)
axC.set_xlim(-0.6, 7.2)
for xm, lab in ((2.35, "evaluator, steady\nstate [model]"), (5.7, "real R1 traffic,\nbest layout [sim]")):
    axC.text(xm, 0.83, lab, ha="center", va="bottom", fontsize=19, color=INK2, linespacing=1.0)
axC.plot([4.02, 4.02], [0, 1.1], color="#c9c8bf", lw=1.5, ls=(0, (3, 3)))

save(fig, "fig_chiplet_explainer", tight=False)
print(json.dumps(dict(
    one_die=dict(outline_mm2=round(G1["outline_mm2"], 1), units=G1["p"]["units"], chips=G1["p"]["chips"],
                 circuits_mm2=round(G1["circuits"], 1), edge_need_mm=round(G1["edge_need"], 2),
                 usable_edge_mm=round(edge_1, 2), package_mm=[round(z, 1) for z in G1["fp"]["outline_mm"]],
                 worst_mm=round(wA, 3), rings=rA),
    split_2x2=dict(base_mm2=round(G4["b"]["die_mm2"], 1), outline_mm2=round(G4["outline_mm2"], 1),
                   chiplet_mm2=round(G4["chiplet_mm2"], 1), chiplet_no_growth_mm2=round(G4["b"]["die_mm2"] * 1.1 / 4, 1),
                   growth=G4["grow"], units=G4["p"]["units"], chips=G4["p"]["chips"],
                   circuits_mm2=round(G4["circuits"], 1), edge_need_mm=round(G4["edge_need"], 2),
                   usable_edge_mm=round(edge_2x2, 2), package_mm=[round(z, 1) for z in G4["fp"]["outline_mm"]],
                   worst_mm=round(wB, 3), rings=rB, chiplet_cost_ratio_file=E30["2x2"]["chiplet_cost_ratio"],
                   package_mm2_file=E30["2x2"]["package_mm2"]),
    one_die_for_48_mm2=round(one_die_48, 1), usable_edge_800_mm=round(usable_one_800, 2),
    silicon_cost_4_chiplets_vs_one_die_for_48=round(cost_vs_one, 3),
    scores=dict(one=E31["custom_1die_36x20"]["score"], split=E31["custom_2x2_48x16"]["score"],
                gddr7=E31["gddr7_leader"]["score"],
                real=dict((k, L31[k]["corrected_best_layout"]) for k in ("custom_1die_36x20", "custom_2x2_48x16",
                                                                          "gddr7_leader")))), indent=1))

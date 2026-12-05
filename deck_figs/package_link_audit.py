"""Replot the fixed-design logic edge check and illustrative package assignment."""
import argparse
import json
import math
from pathlib import Path

from style import BLUE_L, GRID, INK, INK2, RED, RES, SURFACE, VIOLET, apply, plt
from matplotlib.patches import Rectangle


def area_chart(ax, result, mobile):
    cases = result["density_cases"]
    typical = next(row for row in cases if row["density_tbps_per_mm"] == 0.9)
    sister = result["alternative"]["design"]["device"]["d2d_tbps_per_mm"]
    lower = next(row for row in cases if row["density_tbps_per_mm"] == sister)
    ceiling = cases[-1]
    ordered = [typical, lower, ceiling]
    area = [row["logic_mm2"] for row in ordered]
    limit = ceiling["logic_cap_mm2"]
    ys = [2, 1, 0]
    bars = ax.barh(ys, area, height=0.36, color=[RED, VIOLET, VIOLET])
    ax.axvline(limit, color=INK2, linestyle="--", linewidth=1.5 if mobile else 2.7)
    ax.text(limit, 2.73, f"{limit:g} mm² limit", color=INK, ha="center",
            bbox=dict(facecolor=SURFACE, edgecolor="none", pad=2))
    for bar, label, row in zip(bars, ("Typical", "Lower-density proposal", "Envelope ceiling"), ordered):
        y = bar.get_y() + bar.get_height() / 2
        density = row["density_tbps_per_mm"]
        ax.text(0, y + 0.26, f"{label} · {density:g} Tb/s/mm", color=INK)
        ax.text(bar.get_width() - max(area) * 0.025, y, f"{row['logic_mm2']:,.0f}",
                color="white", weight="bold", ha="right", va="center")
    ax.set(xlim=(0, max(area) * 1.035), ylim=(-0.42, 3.0), yticks=[], xlabel="Logic die area required (mm²)")
    ax.spines["left"].set_visible(False)
    ax.grid(axis="x", color=GRID)


def orient(side, x, y):
    if side == "north":
        return x, y
    if side == "south":
        return x, -y
    if side == "east":
        return y, x
    return -y, x


def layout_chart(ax, result, mobile):
    geometry = result["x32_footprint"]["geometry"]
    assignment = geometry["illustrative_assignment"]
    half_logic = geometry["logic_side_mm"] / 2
    half_package = geometry["model_package_side_mm"] / 2
    width, depth = geometry["dram_tangential_mm"], geometry["dram_radial_mm"]
    longest = max(s["worst_centreline_mm"] for s in assignment.values())

    ax.add_patch(Rectangle((-half_package, -half_package), 2 * half_package, 2 * half_package,
                           fill=False, edgecolor=INK2, linewidth=1.5))
    ax.add_patch(Rectangle((-half_logic, -half_logic), 2 * half_logic, 2 * half_logic,
                           facecolor=VIOLET, edgecolor="none"))
    for side, data in assignment.items():
        for route in data["routes"]:
            x, r, port = route["x_mm"], route["radial_mm"], route["port_mm"]
            y = half_logic + r
            p1 = orient(side, x - width / 2, y)
            p2 = orient(side, x + width / 2, y + depth)
            xy = tuple(min(a, b) for a, b in zip(p1, p2))
            ax.add_patch(Rectangle(xy, abs(p1[0] - p2[0]), abs(p1[1] - p2[1]),
                                   facecolor=BLUE_L, edgecolor=INK2, linewidth=0.55 if mobile else 1.0, zorder=1))
            diagonal = min(r, abs(x - port))
            corner = (port + math.copysign(diagonal, x - port), half_logic + diagonal)
            route_points = [orient(side, *p) for p in ((port, half_logic), corner, (x, y))]
            highlighted = math.isclose(route["centreline_mm"], longest)
            ax.plot(*zip(*route_points), color=RED if highlighted else INK2,
                    linewidth=(1.5 if mobile else 3.0) if highlighted else (0.4 if mobile else 0.85),
                    alpha=1 if highlighted else 0.37, zorder=4 if highlighted else 2)

    ax.text(0, 0, "Logic\ndie", color="white", weight="bold", ha="center", va="center")
    plot_limit = half_package + 2
    ticks = [-40, -20, 0, 20, 40]
    ax.set(xlim=(-plot_limit, plot_limit), ylim=(-plot_limit, plot_limit),
           xticks=ticks, yticks=ticks, xlabel="Horizontal position (mm)", ylabel="Vertical position (mm)")
    ax.set_aspect("equal", adjustable="box")
    ax.grid(color=GRID)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("figure", choices=("area", "layout"))
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args()

    apply()
    if args.mobile:
        plt.rcParams.update({"font.size": 11, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11})
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": f"decode-chassis-package-audit-{args.figure}"})
    result = json.loads((RES / "EXP18/package_audit.json").read_text())
    chart, size = {
        "area": (area_chart, (4.4, 3.5) if args.mobile else (13.8, 5.5)),
        "layout": (layout_chart, (4.4, 4.4) if args.mobile else (8.5, 8.5)),
    }[args.figure]
    fig, ax = plt.subplots(figsize=size, layout="constrained")
    chart(ax, result, args.mobile)
    fig.savefig(args.output, dpi=180, metadata={"Date": None} if args.output.suffix == ".svg" else None)
    plt.close(fig)


if __name__ == "__main__":
    main()

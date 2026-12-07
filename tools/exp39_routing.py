#!/usr/bin/env python3
"""Enumerate the fixed EXP39 board, backplane and package paths."""
from __future__ import annotations

from collections import Counter
import csv
from itertools import combinations
import json
import math
from pathlib import Path
import sys

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from search import device, evaluator
from tools.exp37_fabrics import write

OUT = ROOT / "results/EXP39"
SCENARIOS = ("low", "mid", "high")


def read_result(exp, name):
    return json.loads((ROOT / "results" / exp / name).read_text())


def distance(points):
    """Rectilinear path length; points are in mm."""
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def location(config, family, name, row, col, tray, x, depth, launch_y):
    z = (tray + 0.5) * config["tray_pitch_mm"]
    return dict(name=name, row=row, col=col, tray=tray, centre=[x, depth, z],
                launch=[x, launch_y, z], family=family)


def fabric_endpoints(config, family, count):
    xs = config[f"{family}_x_mm"]
    nodes = {}
    for tray in range(config["compute_trays"]):
        for pos, x in enumerate(xs):
            # Each logical column is one GDDR7 tray or two adjacent custom trays.
            row, col = (pos, tray) if count == 32 else (2 * (tray % 2) + pos, tray // 2)
            name = f"T{tray + 1:02}C{pos + 1}"
            nodes[row, col] = location(config, family, name, row, col, tray, x, config["package_y_mm"],
                                       config["compute_launch_y_mm"])
    assert len(nodes) == count
    return nodes


def fabric_edges(layout, nodes):
    rows, columns = layout["shape"]
    if layout["kind"] == "fullmesh_groups":
        # Keep each group in consecutive trays, in physical slot order.
        ordered = sorted(nodes.values(), key=lambda p: (p["tray"], p["centre"][0]))
        for start in range(0, len(ordered), columns):
            for a, b in combinations(ordered[start:start + columns], 2):
                yield a, b, "clique-local" if a["tray"] == b["tray"] else "clique-cross-tray"
        return
    wrap = layout["kind"] == "torus2d"
    for (row, col), a in sorted(nodes.items()):
        if row + 1 < rows:
            yield a, nodes[row + 1, col], "row-neighbor"
        elif wrap and rows > 2:
            yield a, nodes[0, col], "row-wrap"
        if col + 1 < columns:
            yield a, nodes[row, col + 1], "column-neighbor"
        elif wrap and columns > 2:
            yield a, nodes[row, 0], "column-wrap"


def fabric_route(C, L, a, b, kind, lanes, is_switch=False, package_depth_mm=0):
    x1, y1, z1 = a["launch"]
    x2, y2, z2 = b["launch"]
    across = a["tray"] != b["tray"]
    guide = C["rear_harness_mm"][1] if across else C["same_tray_guide_y_mm"]
    # Bend points show the centreline of the harness. Reliefs and slack are allowances.
    cable = [(x1, y1, z1), (x1, guide, z1), (x2, guide, z1), (x2, guide, z2), (x2, y2, z2)]
    twinax = C["cable_slack_multiplier"] * distance(cable) + C["cable_end_reliefs_mm"]
    host1 = y1 - a["centre"][1] - package_depth_mm / 2 + C["compute_escape_add_mm"]
    if is_switch:
        host2 = (y2 - b["centre"][1] - C["switch_package_edge_offset_mm"]
                 + abs(x2 - b["centre"][0]) + C["switch_escape_add_mm"])
    else:
        host2 = host1
    hosts = host1 + host2
    pcb = hosts + distance(cable) + C["pcb_end_relief_mm"]
    mates_bp, vias_bp = (2, 4) if across else (0, 2)
    loss, loss_bp = {}, {}
    for s in SCENARIOS:
        packages = 2 * L["package_112g_db"][s]
        loss[s] = (hosts / 1000 * L["pcb_112g_db_per_m"][s] + twinax / 1000 * L["cable_112g_db_per_m"][s]
                   + 2 * L["flyover_mate_db"][s] + 2 * L["via_112g_db"][s] + packages)
        loss_bp[s] = (pcb / 1000 * L["pcb_112g_db_per_m"][s]
                      + mates_bp * L["backplane_mate_db"][s] + vias_bp * L["via_112g_db"][s] + packages)
    budget = L["budget_112g_db"] - L["reserve_db"]
    return dict(src=a["name"], dst=b["name"], route_class=kind, src_tray=a["tray"] + 1, dst_tray=b["tray"] + 1,
                lanes=lanes, crosses_trays=across, src_trace_mm=host1, dst_trace_mm=host2, cable_mm=twinax,
                cable_mates=2, cable_path_pcb_vias=2, pcb_only_mm=pcb, pcb_only_mates=mates_bp, pcb_only_vias=vias_bp,
                loss_low_db=loss["low"], loss_mid_db=loss["mid"], loss_high_db=loss["high"],
                margin_mid_db=budget - loss["mid"], margin_high_db=budget - loss["high"],
                xsr_margin_mid_db=L["xsr_reference_db"] - L["reserve_db"] - loss["mid"],
                pcb_only_loss_mid_db=loss_bp["mid"], pcb_only_loss_high_db=loss_bp["high"],
                pcb_only_margin_mid_db=budget - loss_bp["mid"],
                path_delay_ns=(hosts * L["board_delay_ns_per_m"] + twinax * L["cable_delay_ns_per_m"]) / 1000,
                pcb_only_delay_ns=pcb * L["board_delay_ns_per_m"] / 1000,
                waypoints_mm=cable)


def summarize_fabric(routes, C):
    worst_cut, cut_counts = 0, []
    for tray in range(1, C["switch_tray"] + 1):
        lanes = sum(r["lanes"] for r in routes if min(r["src_tray"], r["dst_tray"]) <= tray
                    < max(r["src_tray"], r["dst_tray"]))
        cut_counts.append(lanes)
        worst_cut = max(worst_cut, lanes)
    x0, y0, x1, y1 = C["rear_harness_mm"]
    available = (x1 - x0) * (y1 - y0)
    cut_mm2 = {s: worst_cut * 2 * math.pi * (C["pair_diameter_mm"][s] / 2) ** 2
               / C["pair_packing_fraction"][s] for s in SCENARIOS}
    return dict(links=len(routes), lane_links=sum(r["lanes"] for r in routes),
                longest_cable_mm=max(r["cable_mm"] for r in routes),
                longest_pcb_only_mm=max(r["pcb_only_mm"] for r in routes),
                worst_mid_db=max(r["loss_mid_db"] for r in routes), worst_high_db=max(r["loss_high_db"] for r in routes),
                worst_delay_ns=max(r["path_delay_ns"] for r in routes),
                min_mid_margin_db=min(r["margin_mid_db"] for r in routes),
                min_high_margin_db=min(r["margin_high_db"] for r in routes),
                best_xsr_margin_db=max(r["xsr_margin_mid_db"] for r in routes),
                fails_mid=sum(r["margin_mid_db"] < 0 for r in routes),
                fails_high=sum(r["margin_high_db"] < 0 for r in routes),
                fails_pcb_only=sum(r["pcb_only_margin_mid_db"] < 0 for r in routes),
                xsr_mid_links=sum(r["xsr_margin_mid_db"] >= 0 for r in routes),
                worst_rear_cut_lanes=worst_cut, rear_cut_lanes=cut_counts,
                rear_cut_area_mm2=cut_mm2, rear_plane_area_mm2=available)


def chassis_routes(C, L, fixed, package_depth):
    all_routes, summary, drawing = [], {}, {}
    for family, arms in fixed.items():
        leader = arms["switch"]["design"]
        nodes = fabric_endpoints(C, family, leader["chips"])
        summary[family], drawing[family] = {}, dict(compute=list(nodes.values()), switch=[])
        for topology in ("switch", "mesh2d", "torus2d", "fullmesh_groups"):
            reference = arms[topology]["hardware"]
            if topology == "switch":
                ports = [162, 198, 234, 270]
                switches = []
                for idx, x in enumerate(ports):
                    bank = location(C, family, f"SW-{idx + 1}", None, None, C["switch_tray"], x,
                                    C["switch_package_mm"][1], C["switch_launch_y_mm"])
                    bank["centre"][0] = C["switch_package_mm"][0]
                    switches.append(bank)
                drawing[family]["switch"] = switches
                edges = [(a, switches[idx % len(switches)], "switch-spoke")
                         for idx, a in enumerate(sorted(nodes.values(), key=lambda n: n["name"]))]
                width, expected = leader["serdes_lanes"], leader["chips"]
            else:
                path = reference["path"]
                width, expected = path["lanes_per_link"], path["links"]
                edges = list(fabric_edges(path, nodes))
            depth = C["gddr7_package_side_mm"] if family == "gddr7" else package_depth
            routes = [fabric_route(C, L, a, b, kind, width, topology == "switch", depth) for a, b, kind in edges]
            assert len(routes) == expected
            assert len({frozenset((r["src"], r["dst"])) for r in routes}) == len(routes)
            lane_count = Counter()
            for route in routes:
                for key in (route["src"], route["dst"]):
                    lane_count[key] += width
            assert all(0 < lane_count[a["name"]] <= leader["serdes_lanes"] for a in nodes.values())
            if topology != "switch":
                assert sum(r["lanes"] for r in routes) == reference["lane_links"]
            classes = {kind: summarize_fabric([r for r in routes if r["route_class"] == kind], C)
                       for kind in sorted({r["route_class"] for r in routes})}
            summary[family][topology] = dict(**summarize_fabric(routes, C), classes=classes,
                                             per_endpoint_lanes=dict(sorted(lane_count.items())))
            all_routes.extend(dict(family=family, fabric=topology, **r) for r in routes)
    return all_routes, summary, drawing

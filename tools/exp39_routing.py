#!/usr/bin/env python3
"""EXP39: chassis routing geometry and 112G channel screen for the two fixed G5 leaders (Plan K3).

Prereg: experiments/EXP39_chassis_routing.md (a09e5813). Fixed geometry and a scalar loss screen; it changes no
evaluator, topology or timing. Coordinates and allowances come from data/exp39_routing.yaml, fixed before any channel result.

Outputs (results/EXP39/): geometry.json (trays, sites, zones), routes.csv (one row per physical edge and route
construction), channel.json (per-topology screen), memory_boards.json, package.json (40-site package export and the
EXP38 overlay), analysis.json (summary and gates).
Rerun: python3 -B tools/exp39_routing.py
"""
from __future__ import annotations

import csv
import itertools
import json
import math
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from model import fabric as FAB  # noqa: E402
from search import device as DEV  # noqa: E402
from search import evaluator as E  # noqa: E402

OUT = ROOT / "results" / "EXP39"
SOURCE = ROOT / "results" / "EXP37" / "analysis.json"
SCENS = ("low", "mid", "high")

# ------------------------------------------------------------------ fixed geometry and channel inputs
# data/exp39_routing.yaml was committed by the preregistering session (d9148dad) before any channel result existed;
# it is the fixed geometry. Provenance: docs/lit/K3_routing_sources.md.
CFG = yaml.safe_load((ROOT / "data" / "exp39_routing.yaml").read_text())
C, L, MEM, STK = CFG["chassis"], CFG["channel"], CFG["memory"], CFG["stackups"]
BUDGET_DB, RESERVE_DB, XSR_DB = L["budget_112g_db"], L["reserve_db"], L["xsr_reference_db"]
SWITCH_LANES = 512                     # one 51.2 Tb/s switch, 512 x 100G lanes [vendor spec]
NVL72_SWITCH_TRAY_PAIRS = 576          # 2 switch chips x 72 links x 2 lanes x 2 directions per 1U tray [estimate]
FAMS = ("gddr7", "custom_dram")


def dist(points):
    return sum(math.dist(a, b) for a, b in zip(points, points[1:]))


def tray_z(t):
    return (t + 0.5) * C["tray_pitch_mm"]


def node(fam, tray, pos):
    x = C[f"{fam}_x_mm"][pos]
    z = tray_z(tray)
    return dict(name=f"T{tray + 1:02}C{pos + 1}", tray=tray, pos=pos, centre=(x, C["package_y_mm"], z),
                launch=(x, C["compute_launch_y_mm"], z))


def switch_banks():
    t = C["switch_tray"]
    sx, sy = C["switch_package_mm"]
    return [dict(name=f"SW{i + 1}", tray=t, pos=i, centre=(sx, sy, tray_z(t)),
                 launch=(x, C["switch_launch_y_mm"], tray_z(t))) for i, x in enumerate((162, 198, 234, 270))]


def folded(k):
    """Folded ring: physical position of logical index i, so every ring edge spans at most two positions."""
    if k <= 2:
        return list(range(k))
    h = (k + 1) // 2
    return [2 * i if i < h else 2 * (k - 1 - i) + 1 for i in range(k)]


def mappings(fam, shape):
    """Logical (r, c) -> (tray, slot). 'line-line' is the preregistering session's map (gddr7: r = slot, c = tray;
    custom: c = tray pair, r on the 2 x 2 block of two trays x two slots). Folded variants change only the order."""
    R, Cn = shape
    out = {}
    for fr, fc in itertools.product((False, True), repeat=2):
        pr = folded(R) if fr else list(range(R))
        pc = folded(Cn) if fc else list(range(Cn))
        tag = f"{'fold' if fr else 'line'}-{'fold' if fc else 'line'}"
        if fam == "gddr7":
            out[tag] = {(r, c): (pc[c], pr[r]) for r in range(R) for c in range(Cn)}
        else:
            blk = [(0, 0), (0, 1), (1, 1), (1, 0)] if fr else [(0, 0), (0, 1), (1, 0), (1, 1)]
            out[tag] = {(r, c): (2 * pc[c] + blk[r][0], blk[r][1]) for r in range(R) for c in range(Cn)}
    return out


def clique_map(fam, shape):
    S = len(C[f"{fam}_x_mm"])
    return {(g, i): ((g * shape[1] + i) // S, (g * shape[1] + i) % S) for g in range(shape[0]) for i in range(shape[1])}


def logical_edges(kind, shape):
    R, Cn = shape
    if kind == "fullmesh_groups":
        for g in range(R):
            for a, b in itertools.combinations(range(Cn), 2):
                yield (g, a), (g, b), "clique"
        return
    wrap = kind == "torus2d"
    for r in range(R):
        for c in range(Cn):
            if c + 1 < Cn or (wrap and Cn > 2):
                yield (r, c), (r, (c + 1) % Cn), "c-wrap" if c + 1 == Cn else "c"
            if r + 1 < R or (wrap and R > 2):
                yield (r, c), ((r + 1) % R, c), "r-wrap" if r + 1 == R else "r"


def route(a, b, depth, is_switch=False):
    """Cabled path (detachable flyover launch at each end, twinax through an in-tray guide or the rear harness) and the
    PCB-only diagnostic on the same waypoints. Lengths in mm, losses in dB at 26.56 GHz."""
    x1, y1, z1 = a["launch"]
    x2, y2, z2 = b["launch"]
    across = a["tray"] != b["tray"]
    guide = C["rear_harness_mm"][1] if across else C["same_tray_guide_y_mm"]
    pts = [(x1, y1, z1), (x1, guide, z1), (x2, guide, z1), (x2, guide, z2), (x2, y2, z2)]
    geo = dist(pts)
    twinax = C["cable_slack_multiplier"] * geo + C["cable_end_reliefs_mm"]
    host1 = y1 - a["centre"][1] - depth / 2 + C["compute_escape_add_mm"]
    if is_switch:
        host2 = (y2 - b["centre"][1] - C["switch_package_edge_offset_mm"] + abs(x2 - b["centre"][0])
                 + C["switch_escape_add_mm"])
    else:
        host2 = host1
    hosts = host1 + host2
    pcb = hosts + geo + C["pcb_end_relief_mm"]
    mates_bp, vias_bp = (2, 4) if across else (0, 2)
    row = dict(src=a["name"], dst=b["name"], src_tray=a["tray"] + 1, dst_tray=b["tray"] + 1, crosses_trays=across,
               host_pcb_mm=round(hosts, 2), twinax_mm=round(twinax, 2), flyover_launches=2, cabled_vias=2,
               pcb_only_mm=round(pcb, 2), pcb_only_mates=mates_bp, pcb_only_vias=vias_bp,
               delay_ns=round((hosts * L["board_delay_ns_per_m"] + twinax * L["cable_delay_ns_per_m"]) / 1e3, 3),
               pcb_only_delay_ns=round(pcb * L["board_delay_ns_per_m"] / 1e3, 3),
               waypoints_mm=json.dumps([[round(v, 2) for v in p] for p in pts]))
    for s in SCENS:
        pk = 2 * L["package_112g_db"][s]
        cab = (hosts / 1e3 * L["pcb_112g_db_per_m"][s] + twinax / 1e3 * L["cable_112g_db_per_m"][s]
               + 2 * L["flyover_mate_db"][s] + 2 * L["via_112g_db"][s] + pk)
        row[f"loss_{s}_db"] = round(cab, 3)
        # serviceable variant: blind-mate connectors at both tray rears (NVL72-style cable cartridge)
        row[f"loss_serviceable_{s}_db"] = round(cab + (2 * L["backplane_mate_db"][s] if across else 0.0), 3)
        row[f"pcb_only_loss_{s}_db"] = round(pcb / 1e3 * L["pcb_112g_db_per_m"][s] + mates_bp * L["backplane_mate_db"][s]
                                             + vias_bp * L["via_112g_db"][s] + pk, 3)
    budget = BUDGET_DB - RESERVE_DB
    row["margin_mid_db"] = round(budget - row["loss_mid_db"], 3)
    row["margin_high_db"] = round(budget - row["loss_high_db"], 3)
    row["xsr_mid_ok"] = row["loss_mid_db"] + RESERVE_DB <= XSR_DB
    return row


def topology_routes(fam, arms, kind, depth, map_tag=None):
    lead = arms["switch"]["design"]
    S = len(C[f"{fam}_x_mm"])
    if kind == "switch":
        nodes = [node(fam, i // S, i % S) for i in range(lead["chips"])]
        banks = switch_banks()
        rows = [dict(axis="switch", lanes=lead["serdes_lanes"], **route(n, banks[i % len(banks)], depth, True))
                for i, n in enumerate(nodes)]
        return rows, dict(map="site order, four switch launch banks")
    path = arms[kind]["hardware"]["path"]
    shape = tuple(path["shape"])
    logical = list(logical_edges(kind, shape))
    if len(logical) != path["links"]:
        raise RuntimeError(f"{fam} {kind}: {len(logical)} edges, EXP37 has {path['links']}")
    maps = {"clique blocks": clique_map(fam, shape)} if kind == "fullmesh_groups" else mappings(fam, shape)
    longest = {}
    for tag, m in maps.items():
        if len(set(m.values())) != lead["chips"]:
            raise RuntimeError("map is not a bijection")
        longest[tag] = round(max(route(node(fam, *m[a]), node(fam, *m[b]), depth)["twinax_mm"]
                                 for a, b, _ in logical), 2)
    tag = map_tag or min(longest, key=lambda t: (longest[t], t != "line-line", t))
    m = maps[tag]
    rows = [dict(axis=ax, lanes=path["lanes_per_link"], **route(node(fam, *m[a]), node(fam, *m[b]), depth))
            for a, b, ax in logical]
    return rows, dict(map=tag, longest_twinax_by_map=longest)


def lanes_check(fam, arms, kind, rows):
    lead = arms["switch"]["design"]
    used = {}
    for r in rows:
        for e in (r["src"], r["dst"]):
            if not e.startswith("SW"):
                used[e] = used.get(e, 0) + r["lanes"]
    out = dict(endpoints=len(used), available=lead["serdes_lanes"], used=sorted(set(used.values())),
               ok=len(used) == lead["chips"] and all(0 < v <= lead["serdes_lanes"] for v in used.values()))
    if kind == "switch":
        tot = sum(r["lanes"] for r in rows)
        out.update(switch_lanes=tot, switch_capacity=SWITCH_LANES, switch_fits=tot <= SWITCH_LANES,
                   lanes_per_bank=tot // 4, integer_fanout=tot % 4 == 0)
    else:
        out["lane_links"] = sum(r["lanes"] for r in rows)
        out["exp37_lane_links"] = arms[kind]["hardware"]["lane_links"]
        out["ok"] = out["ok"] and out["lane_links"] == out["exp37_lane_links"]
    return out


def cuts(rows):
    """(a) twinax pairs leaving each tray's rear; (b) lanes crossing each tray boundary in the rear harness, as area."""
    per_tray = {}
    for r in rows:
        if r["crosses_trays"]:
            for t in (r["src_tray"], r["dst_tray"]):
                per_tray[t] = per_tray.get(t, 0) + 2 * r["lanes"]
    bounds = []
    for k in range(1, C["switch_tray"] + 1):
        bounds.append(sum(r["lanes"] for r in rows if min(r["src_tray"], r["dst_tray"]) <= k < max(r["src_tray"], r["dst_tray"])))
    worst = max(bounds)
    x0, y0, x1, y1 = C["rear_harness_mm"]
    plane = (x1 - x0) * (y1 - y0)
    area = {s: worst * 2 * math.pi * (C["pair_diameter_mm"][s] / 2) ** 2 / C["pair_packing_fraction"][s] for s in SCENS}
    return dict(rear_pairs_by_tray=per_tray, max_rear_pairs=max(per_tray.values(), default=0),
                max_rear_pairs_vs_nvl72_switch_tray=round(max(per_tray.values(), default=0) / NVL72_SWITCH_TRAY_PAIRS, 3),
                boundary_lanes=bounds, worst_boundary_lanes=worst, harness_plan_area_mm2=plane,
                worst_boundary_area_mm2={s: round(v, 1) for s, v in area.items()},
                worst_boundary_share={s: round(v / plane, 4) for s, v in area.items()})


def escape_capacity(fam, kind, rows):
    """Planning proxy: differential pairs that fit the fabric corridor on the allocated signal layers."""
    pitch = STK["fabric_pair_pitch_mm"]
    board = "gddr7_compute" if fam == "gddr7" else "custom_compute"
    per_chip = {}
    for r in rows:
        for e in (r["src"], r["dst"]):
            per_chip[e] = per_chip.get(e, 0) + 2 * r["lanes"]
    chip_need = max(v for e, v in per_chip.items() if not e.startswith("SW"))
    chip_cap = int(STK["fabric_corridor_mm"][board] / pitch) * STK[board]["fabric_signal"]
    out = dict(chip_pairs=chip_need, chip_capacity=chip_cap, chip_ok=chip_need <= chip_cap)
    if kind == "switch":
        need = sum(2 * r["lanes"] for r in rows)
        cap = int(STK["fabric_corridor_mm"]["switch"] / pitch) * STK["switch"]["fabric_signal"]
        out.update(switch_pairs=need, switch_capacity=cap, switch_ok=need <= cap)
    bound = cuts(rows)["worst_boundary_lanes"] * 2
    bp = int(STK["fabric_corridor_mm"]["passive_pcb_backplane"] / pitch) * STK["passive_pcb_backplane"]["fabric_signal"]
    out.update(pcb_backplane_boundary_pairs=bound, pcb_backplane_capacity=bp, pcb_backplane_ok=bound <= bp)
    return out


# Post-hoc (after the sourcing note docs/lit/K3_routing_sources.md, 2026-12-08): sourced values, and the 802.3ck KR
# objective read as ball to ball (TP0-TP5, packages excluded). The primary screen above keeps the preregistering
# session's config, which charges both packages against 28 dB (conservative by 2 x package loss).
SOURCED = dict(pcb_db_per_m={"low": 0.75 / 0.0254, "mid": 1.0 / 0.0254, "high": 1.3 / 0.0254},
               cable_db_per_m={"low": 6.5, "mid": 7.1, "high": 8.0},          # 30 AWG twinax, Samtec
               flyover_mate_db={"low": 0.5, "mid": 0.7, "high": 1.0},
               via_db={"low": 0.3, "mid": 0.6, "high": 1.0},
               package_db={"low": 1.5, "mid": 2.5, "high": 4.0},
               backplane_mate_db={"low": 1.0, "mid": 1.5, "high": 2.5})


def sourced_screen(rows):
    """Ball-to-ball loss with sourced inputs; margin = 28 - 2 dB reserve - ball-to-ball loss. Also the bump-to-bump
    total for reference."""
    out = {}
    for s in SCENS:
        b2b = [r["host_pcb_mm"] / 1e3 * SOURCED["pcb_db_per_m"][s] + r["twinax_mm"] / 1e3 * SOURCED["cable_db_per_m"][s]
               + 2 * SOURCED["flyover_mate_db"][s] + 2 * SOURCED["via_db"][s] for r in rows]
        serv = [b + (2 * SOURCED["backplane_mate_db"][s] if r["crosses_trays"] else 0.0) for b, r in zip(b2b, rows)]
        pcb = [r["pcb_only_mm"] / 1e3 * SOURCED["pcb_db_per_m"][s] + r["pcb_only_mates"] * SOURCED["backplane_mate_db"][s]
               + r["pcb_only_vias"] * SOURCED["via_db"][s] for r in rows]
        lim = BUDGET_DB - RESERVE_DB
        out[s] = dict(worst_ball_to_ball_db=round(max(b2b), 3),
                      worst_bump_to_bump_db=round(max(b2b) + 2 * SOURCED["package_db"][s], 3),
                      min_margin_db=round(lim - max(b2b), 3), fails=sum(b > lim for b in b2b),
                      serviceable_fails=sum(b > lim for b in serv), pcb_only_fails=sum(b > lim for b in pcb),
                      worst_pcb_only_ball_to_ball_db=round(max(pcb), 3))
    return out


def summarize(rows):
    def worst(key):
        return {s: max(r[key.format(s=s)] for r in rows) for s in SCENS}
    return dict(links=len(rows), lane_links=sum(r["lanes"] for r in rows),
                longest_twinax_mm=max(r["twinax_mm"] for r in rows), longest_pcb_only_mm=max(r["pcb_only_mm"] for r in rows),
                worst_loss_db=worst("loss_{s}_db"), worst_serviceable_db=worst("loss_serviceable_{s}_db"),
                worst_pcb_only_db=worst("pcb_only_loss_{s}_db"),
                min_margin_mid_db=min(r["margin_mid_db"] for r in rows),
                min_margin_high_db=min(r["margin_high_db"] for r in rows),
                fails_mid=sum(r["margin_mid_db"] < 0 for r in rows), fails_high=sum(r["margin_high_db"] < 0 for r in rows),
                serviceable_fails_mid=sum(BUDGET_DB - RESERVE_DB - r["loss_serviceable_mid_db"] < 0 for r in rows),
                pcb_only_fails_mid=sum(BUDGET_DB - RESERVE_DB - r["pcb_only_loss_mid_db"] < 0 for r in rows),
                xsr_mid_links=sum(r["xsr_mid_ok"] for r in rows),
                screens_in=all(r["margin_mid_db"] >= 0 for r in rows),
                worst_delay_ns=max(r["delay_ns"] for r in rows),
                by_axis={ax: dict(links=sum(r["axis"] == ax for r in rows),
                                  worst_mid_db=max(r["loss_mid_db"] for r in rows if r["axis"] == ax),
                                  worst_high_db=max(r["loss_high_db"] for r in rows if r["axis"] == ax),
                                  longest_twinax_mm=max(r["twinax_mm"] for r in rows if r["axis"] == ax))
                         for ax in sorted({r["axis"] for r in rows})})


# ------------------------------------------------------------------ memory boards (per-chip reference fixtures)
def gddr7_board(die_mm2):
    die = math.sqrt(die_mm2)
    side = C["gddr7_package_side_mm"]
    dev_t, dev_r = MEM["gddr7_pkg_mm"]
    rows = []
    phy = [(i - 1.5) * die / 4 for i in range(4)]
    for face in range(4):
        for i, t in enumerate(MEM["gddr7_tangential_mm"]):
            sub = side / 2 - die / 2
            board = DEV._octilinear(MEM["gddr7_radial_mm"] - side / 2, abs(t - phy[i])) + MEM["gddr7_esc_and_tuning_mm"]
            for side_ in ("top", "bottom"):
                rows.append(dict(channel=face * 4 + i, face=face, board_side=side_, substrate_mm=round(sub, 2),
                                 board_mm=round(board, 2),
                                 delay_ps=round(sub * L["board_delay_ns_per_m"] + board * L["board_delay_ns_per_m"], 1)))
    reach = MEM["gddr7_radial_mm"] + dev_r / 2
    pitch = min(b - a for a, b in zip(C["gddr7_x_mm"], C["gddr7_x_mm"][1:]))
    wires = 32 + STK["gddr_cac_wire_equivalents_per_channel"] + STK["gddr_strobe_wire_equivalents_per_channel"]
    need = 16 * wires * STK["parallel_wire_pitch_mm"]
    cap = 4 * side * STK["gddr7_compute"]["memory_signal"]
    return dict(channels=16, devices=len(rows), devices_per_board_side=len(rows) // 2, package_side_mm=side,
                die_side_mm=round(die, 2), footprint_mm=round(2 * reach, 1), site_pitch_mm=pitch,
                fits_site_pitch=2 * reach <= pitch, max_board_mm=max(r["board_mm"] for r in rows),
                min_board_mm=min(r["board_mm"] for r in rows),
                max_delay_ps=max(r["delay_ps"] for r in rows),
                routing_need_mm_layers=round(need, 1), escape_capacity_mm_layers=round(cap, 1),
                duplicate_load="clamshell: each x32 channel drives two x16 devices, top and bottom; command/address "
                               "fans out to both",
                limit="unqualified: no transferable public GDDR7 length limit; geometry and allocation only", rows=rows)


def ddr5_boards():
    side = 50.0                       # EXP23 direct-DDR5 chip (369 mm2 die) in a ~50 mm package [estimate]
    dimm = MEM["dimm_slot_mm"][0]
    direct = []
    for sgn in (-1, 1):
        for k, off in enumerate(MEM["ddr5_direct_slot_offsets_mm"]):
            tap = MEM["ddr5_direct_tap_mm"][k]
            core = MEM["ddr5_escape_allowance_mm"] + DEV._octilinear(off, abs(tap))
            direct.append(dict(side=sgn, slot=k, to_slot_mm=round(core, 2),
                               worst_dq_mm=round(core + MEM["ddr5_slot_pin_allowance_mm"], 2),
                               worst_cac_mm=round(core + dimm / 2, 2)))
    cxl, pcie = [], []
    cx, cy = 216.0, C["package_y_mm"]          # fixture chip at the tray centre
    for i, x in enumerate(MEM["cxl_controller_x_mm"]):
        y = MEM["cxl_controller_y_mm"]
        ln = abs(x - cx) + abs(y - cy) - side / 2 - MEM["cxl_controller_pkg_mm"][1] / 2 + MEM["cxl_trace_allowance_mm"]
        loss = {s: round(ln / 1e3 * L["pcb_pcie6_db_per_m"][s] + L["package_pcie6_db_ends"][s] + 2 * L["via_pcie6_db"][s], 2)
                for s in SCENS}
        pcie.append(dict(controller=i, pcie_mm=round(ln, 1), loss_db=loss,
                         margin_mid_db=round(L["budget_pcie6_db"] - L["reserve_db"] - loss["mid"], 2),
                         margin_high_db=round(L["budget_pcie6_db"] - L["reserve_db"] - loss["high"], 2)))
        for sgn in (-1, 1):
            for off in MEM["cxl_slot_offsets_mm"]:
                core = MEM["ddr5_escape_allowance_mm"] + off
                cxl.append(dict(controller=i, side=sgn, to_slot_mm=core,
                                worst_dq_mm=core + MEM["ddr5_slot_pin_allowance_mm"], worst_cac_mm=core + dimm / 2))
    wires = 80 + STK["ddr_cac_wire_equivalents_per_channel"] + STK["ddr_strobe_wire_equivalents_per_channel"]
    dq_guide, cac_guide = MEM["ddr5_guide_dq_mm"], MEM["ddr5_guide_cac_mm"]
    return dict(
        direct=dict(dimms=12, channels=12, bits_per_channel=80, wires_per_channel=wires,
                    routing_need_mm_layers=round(12 * wires * STK["parallel_wire_pitch_mm"], 1),
                    escape_capacity_mm_layers=round(4 * side * STK["ddr5_reference"]["memory_signal"], 1),
                    max_dq_mm=max(r["worst_dq_mm"] for r in direct), max_cac_mm=max(r["worst_cac_mm"] for r in direct),
                    dq_over_guide=sum(r["worst_dq_mm"] > dq_guide for r in direct),
                    cac_over_guide=sum(r["worst_cac_mm"] > cac_guide for r in direct),
                    width_mm=round(side + 2 * (max(MEM["ddr5_direct_slot_offsets_mm"]) + MEM["dimm_slot_mm"][1] / 2), 1),
                    rows=direct),
        cxl=dict(controllers=3, dimms=12, pcie6_lanes=48, chip_pairs=96,
                 chip_routing_need_mm_layers=round(96 * STK["fabric_pair_pitch_mm"], 1),
                 pcie=pcie, pcie_screens_in=all(p["margin_mid_db"] >= 0 for p in pcie),
                 max_dq_mm=max(r["worst_dq_mm"] for r in cxl), max_cac_mm=max(r["worst_cac_mm"] for r in cxl),
                 dq_over_guide=sum(r["worst_dq_mm"] > dq_guide for r in cxl), rows=cxl),
        guides=dict(dq_mm=dq_guide, cac_mm=cac_guide,
                    status="planning guides from data/exp39_routing.yaml; transferable only where K3_routing_sources "
                           "gives a public basis"))


# ------------------------------------------------------------------ package export and EXP38 overlay
def capture_floorplan(design):
    calls = []
    orig = DEV._ports_floorplan_rect

    def spy(*args, **kw):
        r = orig(*args, **kw)
        calls.append((args, kw, r))
        return r
    DEV._ports_floorplan_rect = spy
    DEV._floorplan_cached.cache_clear()
    try:
        b, _ = E.build_design(design)
    finally:
        DEV._ports_floorplan_rect = orig
        DEV._floorplan_cached.cache_clear()
    fp = b["floorplan"]
    # the final floorplan call: the aspect evaluator kept (w, L from that aspect) on the final logic area
    for args, kw, r in reversed(calls):
        W, H, units, w, L = args[:5]
        if r is not None and abs(w * L - w * L) < 1e-9 and abs(L / w - fp["aspect"]) < 1e-9 \
                and abs(r["worst_mm"] - fp["worst_centreline_mm"]) < 5e-4:
            return b, args, kw
    raise RuntimeError("final floorplan call not found")


def rects_from_geometry(geo, W, H, w, L):
    """Die rectangles (x0, y0, x1, y1) with the link edge facing the logic outline; faces 0/1 = +y/-y, 2/3 = +x/-x."""
    out = []
    for face in geo:
        f = face["face"]
        for ln in face["links"]:
            t, r = ln["slot_mm"], ln["radial_mm"]
            if f in (0, 1):
                s = 1 if f == 0 else -1
                y0 = s * (H / 2 + r)
                y1 = s * (H / 2 + r + L)
                rect = (t - w / 2, min(y0, y1), t + w / 2, max(y0, y1))
                port = (ln["port_mm"], s * H / 2)
            else:
                s = 1 if f == 2 else -1
                x0 = s * (W / 2 + r)
                x1 = s * (W / 2 + r + L)
                rect = (min(x0, x1), t - w / 2, max(x0, x1), t + w / 2)
                port = (s * W / 2, ln["port_mm"])
            out.append(dict(face=f, ring=ln["ring"], rect=[round(v, 4) for v in rect], port=[round(v, 4) for v in port],
                            centreline_mm=round(ln["centreline_mm"], 4), slot_mm=t, radial_mm=r))
    return out


def overlay(sites, w0, L0, w1, L1):
    """Grow each die from (w0, L0) to (w1, L1) holding its link edge and tangential centre; count overlaps and
    spacing violations against the 1 mm placement gap."""
    grown = []
    for s in sites:
        x0, y0, x1, y1 = s["rect"]
        f = s["face"]
        if f in (0, 1):
            cx = (x0 + x1) / 2
            if f == 0:
                r = (cx - w1 / 2, y0, cx + w1 / 2, y0 + L1)
            else:
                r = (cx - w1 / 2, y1 - L1, cx + w1 / 2, y1)
        else:
            cy = (y0 + y1) / 2
            if f == 2:
                r = (x0, cy - w1 / 2, x0 + L1, cy + w1 / 2)
            else:
                r = (x1 - L1, cy - w1 / 2, x1, cy + w1 / 2)
        grown.append(r)
    overlaps, spacing, worst = 0, 0, 0.0
    for a, b in itertools.combinations(grown, 2):
        dx = max(a[0], b[0]) - min(a[2], b[2])
        dy = max(a[1], b[1]) - min(a[3], b[3])
        if dx < -1e-3 and dy < -1e-3:
            overlaps += 1
            worst = max(worst, min(-dx, -dy))
        elif max(dx, dy) < DEV.GAP_MM - 1e-3:
            spacing += 1
    xs = [v for r in grown for v in (r[0], r[2])]
    ys = [v for r in grown for v in (r[1], r[3])]
    return grown, dict(overlapping_pairs=overlaps, worst_overlap_mm=round(worst, 3), spacing_violations=spacing,
                       bbox_mm=[round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3)])


def package_study(design):
    b, args, kw = capture_floorplan(design)
    W, H, units, w, L, link_edge, reserve, usable, reach = args[:9]
    segs = args[9] if len(args) > 9 else kw.get("segs", (1, 1, 1, 1))
    geo = DEV._ports_floorplan_rect(W, H, units, w, L, link_edge, reserve, usable, reach, segs, geometry=True)
    worst = max(ln["centreline_mm"] for f in geo["geometry"] for ln in f["links"])
    fp = b["floorplan"]
    sites = rects_from_geometry(geo["geometry"], W, H, w, L)
    ring_out = fp["rings"] * (L + DEV.GAP_MM)
    archived_outline = fp["outline_mm"]
    res = dict(logic_outline_mm=[round(W, 3), round(H, 3)], split=design["logic_split"], units=units,
               dram_die_mm2=round(w * L, 3), aspect=fp["aspect"], die_w_mm=round(w, 4), die_L_mm=round(L, 4),
               link_edge_mm=round(link_edge, 4), reserved_edge_mm=round(reserve, 4), reach_mm=round(reach, 3),
               worst_centreline_mm=round(worst, 4), archived_worst_mm=fp["worst_centreline_mm"],
               reproduces=abs(worst - fp["worst_centreline_mm"]) <= 1e-3,
               outline_mm=[round(v, 3) for v in archived_outline], sites=sites)
    # EXP38 overlay at fixed sites
    A1 = 110.2715109090909
    w1, L1 = math.sqrt(A1 / fp["aspect"]), math.sqrt(A1 * fp["aspect"])
    grown, ov = overlay(sites, w, L, w1, L1)
    _, ov0 = overlay(sites, w, L, w, L)
    lim_area, lim_side = DEV.package_limits("standard", 1e12)
    ov.update(die_w_mm=round(w1, 4), die_L_mm=round(L1, 4), dram_die_mm2=round(A1, 3),
              outline_with_logic_mm=[round(max(ov["bbox_mm"][0], W), 3), round(max(ov["bbox_mm"][1], H), 3)],
              side_limit_mm=lim_side, area_limit_mm2=lim_area)
    ov["outline_area_mm2"] = round(ov["outline_with_logic_mm"][0] * ov["outline_with_logic_mm"][1], 1)
    ov["exceeds_side"] = max(ov["outline_with_logic_mm"]) > lim_side
    ov["exceeds_area"] = ov["outline_area_mm2"] > lim_area
    res["overlay_control_same_dies"] = ov0
    res["overlay_110"] = ov
    res["overlay_110_rects"] = [[round(v, 4) for v in r] for r in grown]
    # independent re-placement with the evaluator's own floorplan (EXP38 outcome)
    logic = W * H
    rep = {}
    for n in (40, 38, 36, 34, 32):
        r = DEV.floorplan(logic, n, A1, "standard", link_edge, reserve, usable, design["logic_split"])
        rep[str(n)] = dict(ok=r["ok"], worst_mm=r.get("worst_centreline_mm"), outline_mm=r.get("outline_mm"),
                           why=r.get("why", "")[:160])
    res["replacement_110"] = rep
    res["certifies"] = ("centreline distance from each assigned port window to its die's link edge, die non-overlap and "
                        "outline size; it does not certify multilayer substrate routability, crosstalk, power delivery "
                        "or warpage")
    return res


# ------------------------------------------------------------------ main
def write(name, data):
    p = OUT / name
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=1, default=lambda o: list(o) if isinstance(o, tuple) else str(o)) + "\n")
    tmp.replace(p)


KEYS = ("map", "links", "lane_links", "longest_twinax_mm", "worst_loss_db", "worst_serviceable_db", "worst_pcb_only_db",
        "min_margin_mid_db", "min_margin_high_db", "fails_mid", "fails_high", "serviceable_fails_mid",
        "pcb_only_fails_mid", "xsr_mid_links", "screens_in", "worst_delay_ns")


def main():
    src = json.loads(SOURCE.read_text())
    OUT.mkdir(parents=True, exist_ok=True)
    pkg = package_study(src["custom_dram"]["switch"]["design"])
    write("package.json", pkg)
    depth = {"gddr7": C["gddr7_package_side_mm"], "custom_dram": pkg["outline_mm"][1]}
    all_rows, fabric = [], {}
    for fam in FAMS:
        for kind in ("switch", "mesh2d", "torus2d", "fullmesh_groups"):
            rows, meta = topology_routes(fam, src[fam], kind, depth[fam])
            cell = dict(**meta, lanes=lanes_check(fam, src[fam], kind, rows), **summarize(rows), cuts=cuts(rows),
                        escape=escape_capacity(fam, kind, rows), sourced_ball_to_ball=sourced_screen(rows))
            if kind != "switch":
                p = src[fam][kind]["hardware"]["path"]
                cell["exp37_assumed"] = dict(route_m=p["max_route_m"], loss_db=round(p["loss_db"], 2))
                if meta["map"] not in ("line-line", "clique blocks"):      # the preregistering session's map, for comparison
                    r0, _ = topology_routes(fam, src[fam], kind, depth[fam], "line-line")
                    cell["line_line_map"] = {k: v for k, v in summarize(r0).items() if k != "by_axis"}
            fabric[f"{fam}/{kind}"] = cell
            all_rows += [dict(family=fam, fabric=kind, map=meta["map"], **r) for r in rows]
    with (OUT / "routes.csv").open("w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(all_rows[0].keys()))
        wr.writeheader()
        wr.writerows(all_rows)
    gd = E.build_design(src["gddr7"]["switch"]["design"])[0]
    mem = dict(gddr7=gddr7_board(gd["die_mm2"]), **ddr5_boards())
    write("memory_boards.json", mem)
    write("geometry.json", dict(config=CFG, tray_z_mm={t + 1: tray_z(t) for t in range(10)},
                                switch_banks=switch_banks(),
                                nodes={f: [node(f, t, p) for t in range(C["compute_trays"])
                                           for p in range(len(C[f"{f}_x_mm"]))] for f in FAMS},
                                custom_package_outline_mm=pkg["outline_mm"]))
    write("channel.json", fabric)
    summary = dict(
        experiment="EXP39", prereg_commit="a09e5813", config_commit="d9148dad",
        budget_db=BUDGET_DB, reserve_db=RESERVE_DB, xsr_db=XSR_DB,
        fabric={k: {kk: v[kk] for kk in KEYS}
                | dict(lanes_ok=v["lanes"]["ok"], exp37_assumed=v.get("exp37_assumed"),
                       max_rear_pairs=v["cuts"]["max_rear_pairs"],
                       rear_vs_nvl72=v["cuts"]["max_rear_pairs_vs_nvl72_switch_tray"],
                       boundary_share_mid=v["cuts"]["worst_boundary_share"]["mid"],
                       escape_ok=all(x for kk, x in v["escape"].items() if kk.endswith("_ok")),
                       line_line_worst_mid_db=(v.get("line_line_map") or {}).get("worst_loss_db", {}).get("mid"),
                       sourced_ball_to_ball=v["sourced_ball_to_ball"])
                for k, v in fabric.items()},
        package=dict(reproduces=pkg["reproduces"], worst_mm=pkg["worst_centreline_mm"],
                     archived_worst_mm=pkg["archived_worst_mm"], overlay_110=pkg["overlay_110"],
                     control=pkg["overlay_control_same_dies"],
                     replacement_110={k: v["ok"] for k, v in pkg["replacement_110"].items()}),
        memory=dict(gddr7={k: v for k, v in mem["gddr7"].items() if k != "rows"},
                    direct={k: v for k, v in mem["direct"].items() if k != "rows"},
                    cxl={k: v for k, v in mem["cxl"].items() if k != "rows"}))
    write("analysis.json", summary)
    for k, v in summary["fabric"].items():
        print(k, json.dumps(v))
    print("package", json.dumps(summary["package"]))
    print("memory", json.dumps(summary["memory"])[:2500])


if __name__ == "__main__":
    main()

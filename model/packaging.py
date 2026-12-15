"""Packaging and space model (EXP73 draft, Kamil's direction 2): height in rack units, tray fixed costs and rack totals at a
fixed rack power, as a second layer over a design built by search/evaluator.build_design (or model/chassis.build).

Inputs: data/packaging_inputs.yaml (low / mid / high with sources; from docs/lit/N_packaging_space.md). Nothing here changes
an evaluator score; callers combine `height()` and `tray_cost()` with the evaluator's per-workload tokens.

Height = max(heat, packages, board area) rounded up to whole trays, plus fixed U (switch trays, front-end share, power).
"""
from __future__ import annotations

import math
from pathlib import Path

import yaml

INPUTS = Path(__file__).resolve().parents[1] / "data" / "packaging_inputs.yaml"


def load(path: Path = INPUTS) -> dict:
    return yaml.safe_load(path.read_text())


def _g(x, scen: str):
    return x[scen] if isinstance(x, dict) else x


def cooling_options(pkg_w: float, P: dict, scen: str = "mid") -> list[str]:
    """Cooling classes that can take a package of pkg_w watts."""
    out = []
    if pkg_w <= _g(P["air"]["max_pkg_w"], scen):
        out.append("air")
    out.append("liquid")
    return out


def height(b: dict, cooling: str, P: dict, scen: str = "mid", switch_trays: int = 0, kw: float | None = None,
           pkg_w: float | None = None) -> dict:
    """Rack units of a built design under one cooling class. b: build_design()[0] (keys chips via design, chip_w, power_w,
    board_m2, package_mm2)."""
    C = P[cooling]
    n = b["design"].chips
    kw = kw if kw is not None else b["power_w"] / 1e3   # EXP73 review: size heat on provisioned power + tray watts
    pw = pkg_w if pkg_w is not None else b["chip_w"]
    u_heat = kw / _g(C["kw_per_u"], scen)
    dens = min(C["pkgs_cap"], _g(C["pkgs_per_tray"], scen) * (C["ref_pkg_w"] / max(pw, 1.0)) ** C["pkg_w_exponent"])
    per_tray = max(1, math.floor(dens)) if cooling == "liquid" else dens     # liquid: whole packages per 1U tray
    u_pkgs = (math.ceil(n / per_tray) if cooling == "liquid" else n / per_tray) * _g(C["tray_u"], scen)
    u_board = b["board_m2"] / _g(C["board_m2_per_u"], scen)
    tray_u = _g(C["tray_u"], scen)
    body = max(u_heat, u_pkgs, u_board)
    body = math.ceil(body / tray_u - 1e-9) * tray_u
    fixed = switch_trays * _g(P["switch_tray_u"], scen) + _g(P["front_end_u"], scen) + _g(C.get("power_u", 0.0), scen)
    binding = max((("heat", u_heat), ("packages", u_pkgs), ("board", u_board)), key=lambda t: t[1])[0]
    return dict(cooling=cooling, u=body + fixed, body_u=body, fixed_u=fixed, u_heat=u_heat, u_pkgs=u_pkgs, u_board=u_board,
                pkgs_per_tray=per_tray, trays=body / tray_u, binding=binding)


def tray_cost(h: dict, b: dict, P: dict, scen: str = "mid") -> dict:
    """Fixed packaging cost of the box (replaces the evaluator's mechanical and PSU/cooling allowances) and its power."""
    cooling = h["cooling"]
    C = P[cooling]
    kw = b["power_w"] / 1e3
    trays = h["trays"] if cooling == "liquid" else math.ceil(h["body_u"] / 4 - 1e-9)   # air: one 4U sled enclosure per 4U
    usd = trays * _g(C["tray_usd"], scen) + kw * _g(C["usd_per_kw"], scen)
    w = trays * _g(P["tray_fixed_w"], scen)
    return dict(usd=usd, w=w, trays=trays, cooling=cooling)


def rack(box_u: float, box_kw: float, P: dict, cooling: str, scen: str = "mid") -> dict:
    """Boxes per rack at the class's fixed rack power and usable height."""
    R = P["rack"][cooling]
    n_power = math.floor(_g(R["kw"], scen) / box_kw)
    n_space = math.floor(_g(R["usable_u"], scen) / box_u)
    return dict(boxes=min(n_power, n_space), by_power=n_power, by_space=n_space,
                binding="power" if n_power <= n_space else "space")

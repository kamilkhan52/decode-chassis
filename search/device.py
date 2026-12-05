"""Search track S1, device level (v1, 2026-12-04 session 5): a custom DRAM die attached to the chip by a die-to-die link.

The commodity memory types (GDDR7, LPDDR5X, DDR5 RDIMM, SOCAMM2) are fixed parts. The one new memory organisation the
sourced envelope can bound today is a DRAM die built on a commodity DRAM process but with a die-to-die (UCIe-class)
interface instead of a JEDEC one, placed in the chip's package:
  * package "standard": organic substrate, UCIe-S class (0.224-1.79 Tb/s per mm of die edge, 0.52-1.0 pJ/bit, reach
    <= 25 mm); substrate <= 100 x 100 mm;
  * package "advanced": silicon interposer or bridge, UCIe-A class (1.3-10.5 Tb/s/mm, 0.29-0.6 pJ/bit, reach <= 2 mm);
    CoWoS-S interposer area and package cost read from the envelope (interposer_area_2p5d low, advanced_package_cost).
The candidate chooses only envelope parameters:
    {"package": "standard" | "advanced", "die_capacity_gbit": 8-32, "bit_density_gbit_mm2": 0.213-0.565 (DDR5-class
     process), "bandwidth_per_die_gbs": <= 410 (activation-limited, 4 x page / tFAW), "d2d_tbps_per_mm": inside the
     package class's envelope}
and the evaluator derives the rest (envelope entry names in brackets; [estimate] where no source exists):
  * die-to-die edge = 2 x bandwidth / edge density (links are symmetric; the envelope's density counts TX+RX), on one
    DRAM die edge, which must fit: edge <= sqrt(array area) [estimate: one edge faces the chip];
  * the same edge on the chip (shoreline), and PHY area = edge x depth 0.6/1.0/1.5 mm on each side [estimate];
  * DRAM die area = capacity / density + PHY area;
  * price per GB = DRAM $/Gb (dram_price_usd_per_Gb_2026q4: 1.5/2.9/3.6) x 8 x (0.431 / density) x (die area / array
    area) x custom-die premium 1.1/1.25/1.5 [estimate: known-good-die test and low volume; GDDR7's 1.7x wafer use
    is almost all area, 0.431/0.25 = 1.72, so its premium beyond area is about 1.0];
  * energy per bit = activation (0.05/0.11/0.30) + on-die datapath (dram_on_die_datapath: 2.24/2.5/3.1) + link energy
    interpolated in the package class's range by the chosen edge density (faster, denser links cost more);
  * package: die attach $2/4/8 per DRAM die [estimate]; advanced adds advanced_package_cost per package and the
    interposer area limit; standard has the substrate area limit [estimate, envelope note on interposer_area_2p5d].
v4.2 (session 10): DRAM-side PHY at 5.5x area (DRAM-process logic), attach yield per die (evaluator), density credit
floored at the DDR5 basis, advanced-package link capped at 3.2 Tb/s/mm, lateral link reach in the floorplan.
Returns a memory entry in chassis_inputs format plus package adders, so model/chassis.py `build` prices it unchanged.
"""
from __future__ import annotations

import math

PKG = {
    "standard": dict(shore="d2d_shoreline_standard_package", energy="d2d_energy_standard_package", area_limit=10_000,
                     pkg_usd=dict(low=0, mid=0, high=0)),
    "advanced": dict(shore="d2d_shoreline_advanced_package", energy="d2d_energy_advanced_package", area_limit=None,
                     pkg_usd=None),        # from the envelope: advanced_package_cost, interposer_area_2p5d (low = CoWoS-S)
}
# Evaluator v4 (2026-12-05, session 9): DRAM internal bandwidth per die is capped by the column path, as the envelope's
# coupled-quantity rule says (tech_envelope.yaml evaluator_rules: <= bank groups x column access bits / tCCD_L). v1-v3
# checked only the activation limit (4 x page / tFAW, up to 410 GB/s), and EXP10's winners took 281-313 GB/s from a
# DDR5-density die (fresh-agent S3 review, results/S3/review_custom_die_feasibility.md). A wider datapath costs area,
# so the datapath class follows the die's bit density, anchored on shipping dies:
#   density <= 0.198 (HBM core die, hbm_core_die_bit_density high): HBM3E 1.2 TB/s per 8-high stack = 150 GB/s per die;
#   density <= 0.25 (GDDR7 die, gddr7_bit_density typical [estimate]): 32 data pins x 30 Gb/s = 120 GB/s;
#   denser (DDR5-class datapath): 8 bank groups x 256-bit column access / tCCD_L 5 ns = 51.2 GB/s.
# A flat (non-stacked) die needs no TSVs, so HBM-class density is conservative for it [estimate]. COLUMN_PATH_FAVOURABLE
# (HBM4 2.8 TB/s / 12-high = 233, GDDR7 at 32 Gb/s = 128, tCCD_L 4 ns = 64) is for S3 sensitivity only.
COLUMN_PATH = ((0.198, 150.0), (0.25, 120.0), (float("inf"), 51.2))
COLUMN_PATH_FAVOURABLE = ((0.198, 233.0), (0.25, 128.0), (float("inf"), 64.0))
DENSITY_LOW = 0.17          # hbm_core_die_bit_density low: a wide-datapath die may trade density for bandwidth
# Evaluator v4.2 (2026-12-05, session 10): the DRAM side of the link is built on a DRAM process, and the envelope's coupled
# rule says logic on a DRAM die pays the DRAM-process penalty (dram_process_transistor_speed_penalty ~3x). The fastest
# interface a DRAM-process die ships with on a microbump (advanced) package is HBM3E at 9.8 Gb/s per pin
# (hbm3e_pin_rate high); UCIe-A's densest 10.5 Tb/s/mm assumes 32 GT/s, so at 9.8 GT/s the same bump map carries
# 10.5 x 9.8 / 32 = 3.2 Tb/s/mm [estimate]. HBM4 moved its base die to a logic process for exactly this reason. On an
# organic (standard) package the cap does not bind: GDDR7 dies drive 30-32 Gb/s per pin from a DRAM process.
DRAM_PROCESS_D2D_MAX = {"advanced": round(10.5 * 9.8 / 32, 2), "standard": None}


def column_path_limit_gbs(density: float, table=None) -> float:
    for dmax, bw in (table or COLUMN_PATH):
        if density <= dmax + 1e-12:
            return bw
    return table[-1][1]


PHY_DEPTH_MM = dict(low=0.6, mid=1.0, high=1.5)
# v4.2 (session 10, review finding 2): the DRAM side of the link is built on the DRAM process, whose logic is ~10x less
# dense (dram_process_logic_density_penalty). The digital share of a die-to-die PHY (adapter, lane repair, sideband,
# clocking logic) is taken as one half [estimate], so the DRAM-side PHY is 0.5 + 0.5 x 10 = 5.5x the logic-side area.
DRAM_PHY_DIGITAL_SHARE = 0.5
DRAM_LOGIC_PENALTY = 10.0
DRAM_PHY_AREA_FACTOR = (1 - DRAM_PHY_DIGITAL_SHARE) + DRAM_PHY_DIGITAL_SHARE * DRAM_LOGIC_PENALTY
# v4.2 (review finding 4): every DRAM die attached in the package can fail at assembly and scrap the whole package
# (logic die, substrate and the other DRAM dies). Per-die attach yield 0.999 / 0.998 / 0.995 (favourable / mid /
# unfavourable) [estimate: known-good-die flows for 2.5D assembly report 99.5-99.9 % per attach]. Package yield = y^dies.
ATTACH_YIELD = dict(low=0.999, mid=0.998, high=0.995)
PREMIUM = dict(low=1.1, mid=1.25, high=1.5)
ATTACH_USD = dict(low=2, mid=4, high=8)
ACT_PJ = dict(low=0.05, mid=0.11, high=0.30)
REF_DENSITY = 0.431            # D1b DDR5, the density the $/Gb price refers to (ddr5_bit_density typical)
SCENS = ("low", "mid", "high")


def _env_range(E, name):
    e = E[name]
    return e["low"], e["high"]


def validate_device(dev: dict, E: dict) -> dict:
    pkg = dev.get("package")
    if pkg not in PKG:
        raise ValueError("device.package must be 'standard' or 'advanced'")
    out = dict(package=pkg)
    checks = {"die_capacity_gbit": "dram_die_capacity_Gb", "bit_density_gbit_mm2": "ddr5_bit_density_Gb_per_mm2",
              "bandwidth_per_die_gbs": "dram_activation_limited_bandwidth_per_die_GBps", "d2d_tbps_per_mm": PKG[pkg]["shore"]}
    for k, name in checks.items():
        v = float(dev[k])
        lo, hi = _env_range(E, name)
        if k == "bandwidth_per_die_gbs":
            lo = 1.0           # any bandwidth up to the activation limit (and the column-path limit below)
        if k == "bit_density_gbit_mm2":
            lo = DENSITY_LOW
        if not (lo - 1e-9 <= v <= hi + 1e-9):
            raise ValueError(f"device.{k} = {v} outside the envelope [{lo}, {hi}] ({name})")
        out[k] = v
    cap = DRAM_PROCESS_D2D_MAX[pkg]
    if cap is not None and out["d2d_tbps_per_mm"] > cap + 1e-9:
        raise ValueError(f"device.d2d_tbps_per_mm = {out['d2d_tbps_per_mm']} exceeds {cap} Tb/s/mm, the densest die-to-die "
                         f"link a DRAM-process die can drive on an advanced package (UCIe-A bump map at HBM3E's 9.8 Gb/s "
                         f"per pin; DRAM-process transistors are ~3x slower than logic)")
    lim = column_path_limit_gbs(out["bit_density_gbit_mm2"])
    if out["bandwidth_per_die_gbs"] > lim + 1e-9:
        raise ValueError(f"device.bandwidth_per_die_gbs = {out['bandwidth_per_die_gbs']} exceeds the column-path limit "
                         f"{lim} GB/s for a die of {out['bit_density_gbit_mm2']} Gb/mm2 (150 GB/s needs <= 0.198 Gb/mm2, "
                         f"HBM-class; 120 GB/s needs <= 0.25, GDDR7-class; denser dies have a DDR5-class datapath, 51.2 GB/s)")
    return out


def memory_entry(dev: dict, E: dict) -> dict:
    """chassis_inputs-style memory entry (scenario dicts) plus package adders and limits. Raises ValueError if the
    DRAM die cannot fit its own link on one edge."""
    P = PKG[dev["package"]]
    bw, dens, cap = dev["bandwidth_per_die_gbs"], dev["bit_density_gbit_mm2"], dev["die_capacity_gbit"]
    edge = 2 * bw * 8 / 1000 / dev["d2d_tbps_per_mm"]                  # mm of edge, both directions provisioned
    array_mm2 = cap / dens
    if edge > math.sqrt(array_mm2):
        raise ValueError(f"the die-to-die link needs {edge:.1f} mm of DRAM die edge, but one edge of a "
                         f"{array_mm2:.0f} mm2 array is {math.sqrt(array_mm2):.1f} mm")
    elo, ehi = _env_range(E, P["energy"])
    slo, shi = _env_range(E, P["shore"])
    link_pj = elo + (ehi - elo) * (dev["d2d_tbps_per_mm"] - slo) / (shi - slo)
    dp = E["dram_on_die_datapath_energy_pJ_per_bit"]
    price = E["dram_price_usd_per_Gb_2026q4"]
    m = dict(label=f"custom DRAM die, {dev['package']} package, {cap:g} Gb, {bw:g} GB/s", unit_gbs=bw,
             cap_gb_options=[cap / 8], max_units_per_chip=64)
    m["phy_mm2"] = {s: edge * PHY_DEPTH_MM[s] for s in SCENS}
    m["shoreline_mm"] = {s: edge for s in SCENS}
    die = {s: array_mm2 + edge * PHY_DEPTH_MM[s] * DRAM_PHY_AREA_FACTOR for s in SCENS}
    # v4.2 (review finding 6): a die denser than the D1b reference is not cheaper per bit than DDR5 (its node costs more
    # per wafer, and the price is the D1b one), so the density credit is floored at 1.
    m["usd_per_gb"] = {s: price[{"low": "low", "mid": "typical", "high": "high"}[s]] * 8 * max(1.0, REF_DENSITY / dens)
                       * (die[s] / array_mm2) * PREMIUM[s] for s in SCENS}
    m["io_pj_per_bit"] = {s: ACT_PJ[s] + dp[{"low": "low", "mid": "typical", "high": "high"}[s]] + link_pj for s in SCENS}
    m["board_mm2_per_unit"] = {s: die[s] * 1.5 for s in SCENS}          # in the package, with spacing [estimate]
    for s in SCENS:
        m["usd_per_gb"][s] = round(m["usd_per_gb"][s], 3)
    pkg_usd, area_limit = P["pkg_usd"], P["area_limit"]
    if dev["package"] == "advanced":
        a = E["advanced_package_cost"]
        pkg_usd = dict(low=a["low"], mid=a["typical"], high=a["high"])
        area_limit = E["interposer_area_2p5d"]["low"]          # CoWoS-S; CoWoS-L (high) only in a stretch scenario
    return dict(memory=m, dram_die_mm2=die, link_pj=link_pj, edge_mm=edge,
                pkg_usd_fixed=pkg_usd, attach_usd=ATTACH_USD, package_area_limit=area_limit)


# Evaluator v4.1 (2026-12-05, session 9): package floorplan and link reach (S3 review, open point 4). The DRAM dies sit
# in rings around the logic die, each with its link edge facing the logic die; a die in ring k has its PHY edge
# GAP + k x (radial depth + GAP) from the logic die's edge, which must be within the link's reach (envelope notes:
# UCIe-S <= 25 mm on organic substrate, UCIe-A <= 2 mm on an interposer or bridge). Dies may be rectangular, with the short
# side (which must still hold the link edge) along the ring; aspect 1-3 is tried [estimate: commodity DRAM dies are
# 1.3-2.5:1]. Corners of each ring are left empty (conservative). Routing of outer rings under inner dies is assumed
# possible on an organic substrate [estimate]; on an interposer only ring 0 is within reach anyway.
REACH_MM = {"standard": 25.0, "advanced": 2.0}
GAP_MM = 1.0
ASPECTS = (1.0, 1.5, 2.0, 2.5, 3.0)


def floorplan(logic_mm2: float, units: int, dram_mm2: float, package: str, link_edge_mm: float,
              reserved_edge_mm: float = 0.0) -> dict:
    """Best ring placement of `units` DRAM dies around a square logic die. Returns dict(ok, rings, side_mm,
    area_mm2, aspect, why). v4.2: `reserved_edge_mm` of the logic die's edge (its SerDes and any second memory's PHYs)
    cannot face a ring-0 DRAM die; it removes whole ring-0 slots."""
    a = math.sqrt(logic_mm2)
    best = None
    for aspect in ASPECTS:
        w, L = math.sqrt(dram_mm2 / aspect), math.sqrt(dram_mm2 * aspect)
        if w + 1e-9 < link_edge_mm:
            continue
        placed, k = 0, 0
        while placed < units:
            r = GAP_MM + k * (L + GAP_MM)                 # radial distance of ring k's link edge from the chip edge
            if r > REACH_MM[package] + 1e-9:
                break
            side = a + 2 * k * (L + GAP_MM)
            per_side = int(side // (w + GAP_MM))
            # v4.2 (review finding 1): dies near the ends of an outer ring sit beyond the chip's corner; their link
            # length is the 45-degree-routed distance to the nearest chip edge point, max(r, o) + (sqrt2 - 1) min(r, o),
            # with o the lateral overhang of the die's near edge past the chip side.
            n_ok = 0
            for i in range(per_side):
                x = -side / 2 + (w + GAP_MM) / 2 + i * (w + GAP_MM)        # slot centre along the side
                o = max(0.0, abs(x) - w / 2 - a / 2)
                if max(r, o) + (math.sqrt(2) - 1) * min(r, o) <= REACH_MM[package] + 1e-9:
                    n_ok += 1
            n = 4 * n_ok
            if k == 0 and reserved_edge_mm > 0:
                n -= math.ceil(reserved_edge_mm / (w + GAP_MM) - 1e-9)
            placed += max(n, 0)
            k += 1
            if n_ok == 0:
                break
        if placed >= units:
            outer = a + 2 * k * (L + GAP_MM)
            cand = dict(ok=True, rings=k, side_mm=outer, area_mm2=outer ** 2, aspect=aspect, why="")
            if best is None or cand["area_mm2"] < best["area_mm2"]:
                best = cand
    if best is None:
        return dict(ok=False, rings=None, side_mm=None, area_mm2=None, aspect=None,
                    why=f"{units} DRAM dies of {dram_mm2:.0f} mm2 do not fit within the {REACH_MM[package]:g} mm link reach "
                        f"around a {logic_mm2:.0f} mm2 chip ({package} package"
                        + (f"; {reserved_edge_mm:.1f} mm of its edge holds SerDes or other PHYs)" if reserved_edge_mm else ")"))
    return best

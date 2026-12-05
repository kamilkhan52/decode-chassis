"""Search track S1, device level (v1, 2026-12-04 session 5): a custom DRAM die attached to the chip by a die-to-die link.

The commodity memory types (GDDR7, LPDDR5X, DDR5 RDIMM, SOCAMM2) are fixed parts. The one new memory organisation the
sourced envelope can bound today is a DRAM die built on a commodity DRAM process but with a die-to-die (UCIe-class)
interface instead of a JEDEC one, placed in the chip's package:
  * package "standard": organic substrate, UCIe-S class (0.22-2.2 Tb/s per mm of die edge, 0.52-1.0 pJ/bit, reach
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
  * package: die attach $2/4/8 per DRAM die [estimate]; advanced adds $700/1,000/1,100 per package
    (advanced_package_cost) and the interposer area limit; standard has the substrate area limit [estimate, envelope
    note on interposer_area_2p5d].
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
PHY_DEPTH_MM = dict(low=0.6, mid=1.0, high=1.5)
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
            lo = 1.0           # any bandwidth up to the activation limit
        if not (lo - 1e-9 <= v <= hi + 1e-9):
            raise ValueError(f"device.{k} = {v} outside the envelope [{lo}, {hi}] ({name})")
        out[k] = v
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
    die = {s: array_mm2 + edge * PHY_DEPTH_MM[s] for s in SCENS}
    m["usd_per_gb"] = {s: price[{"low": "low", "mid": "typical", "high": "high"}[s]] * 8 * (REF_DENSITY / dens)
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

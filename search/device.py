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
v5 (2026-12-06, EXP29; independent package review C1-C6, results/EXP18/independent_review_2026-12-06.md): on the standard
package the link is whole UCIe-S x16 modules at a declared `link_rate_gts` (16 or 24; 32 GT/s NRZ has no public
DRAM-process precedent and is a stretch sensitivity only), with derived edge, 1.54 mm PHY depth and payload <= 93.75 % of
raw; reach is bump to bump (21.92 mm) to an assigned port window on the die's own face; DRAM aspect <= 2.5; link energy
per raw bit in both directions with idle lane groups, standby and a DRAM-end factor; a large-substrate cost term.
Returns a memory entry in chassis_inputs format plus package adders, so model/chassis.py `build` prices it unchanged.
"""
from __future__ import annotations

import copy
import functools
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

# ---- v5 (EXP29, review C3/C4/C5/C6). Standard-package (UCIe-S) link built from whole x16 modules.
# Module footprint: the stacked x32 reference is 1.143 mm of die edge by 1.54 mm deep at 110 um bump pitch, so one x16
# module is 0.5715 mm of edge [vendor spec, UCIe 1.1 Table 5-1; paper, Das Sharma et al., arXiv 2510.06513 IV.E]. A link
# aggregates 1, 2 or 4 modules [vendor spec]. Each module carries 16 lanes per direction. Payload is at most 93.75 % of
# raw [vendor spec, UCIe 4.0 white paper]. The PHY is 1.54 mm deep on both dies (replaces the v4 0.6/1.0/1.5 mm).
X16_WIDTH_MM = 0.5715
UCIE_S_DEPTH_MM = 1.54
UCIE_S_MODULES = (1, 2, 4)
PAYLOAD_MAX = 0.9375
# C4: the fastest public NRZ I/O on a DRAM process is 24 Gb/s (Samsung GDDR6, 2022 [vendor spec]); GDDR7's 32 Gb/s is
# PAM3 at about 21 GBaud. 32 GT/s NRZ is allowed only when STRETCH_32GTS is set (S3 sensitivity, never the search).
STD_RATES_GTS = (16, 24)
STRETCH_RATE_GTS = 32
STRETCH_32GTS = False
# C5: energy per RAW bit at the logic end, by rate (low/mid/high). 16 GT/s: envelope d2d_energy_standard_package (0.52
# measured 3 nm, 0.6 typical, 1.0 high). 24 and 32 GT/s [estimate], toward the 1.25 pJ/bit UCIe 1.1 Table 1-3 target
# that EXP18 cites. A DRAM-process endpoint carries half the link energy at 1-2x: factor 1.0/1.25/1.5 [estimate, review
# B4]. Idle lane groups (unused forward capacity and the mostly idle return direction) draw 0.15 of peak [paper, Das
# Sharma et al. IV.E]. Standby 0.1 W per DRAM die [estimate, EXP18].
LINK_PJ_RAW = {16: dict(low=0.52, mid=0.6, high=1.0), 24: dict(low=0.6, mid=0.8, high=1.25),
               32: dict(low=0.75, mid=1.0, high=1.25)}
DRAM_END_FACTOR = dict(low=1.0, mid=1.25, high=1.5)
IDLE_FRACTION = 0.15
STANDBY_W = 0.1
# C6: substrate premium for packages above 50 x 50 mm, scaled so a ~8,400 mm2 (~91 mm square) package pays the review's
# +$300/+$650/+$1,000 [estimate; no public line-item price for large ABF substrates].
SUBSTRATE_FREE_MM2 = 2500.0
SUBSTRATE_USD_PER_MM2 = dict(low=300 / 5900, mid=650 / 5900, high=1000 / 5900)


def std_rates() -> tuple:
    return STD_RATES_GTS + ((STRETCH_RATE_GTS,) if STRETCH_32GTS else ())


def ucie_s_link(bw_gbs: float, rate_gts: float) -> dict:
    """Smallest whole-module UCIe-S link that carries bw_gbs of payload per direction at rate_gts. Raises ValueError."""
    per_module = 16 * rate_gts / 8                       # raw GB/s per direction per x16 module
    for m in UCIE_S_MODULES:
        if PAYLOAD_MAX * m * per_module >= bw_gbs - 1e-9:
            edge = m * X16_WIDTH_MM
            return dict(modules=m, rate_gts=rate_gts, edge_mm=edge, raw_gbs=m * per_module,
                        tbps_per_mm=2 * m * 16 * rate_gts / 1000 / edge)
    raise ValueError(f"bandwidth_per_die_gbs = {bw_gbs} needs more than 4 x16 UCIe-S modules at {rate_gts:g} GT/s "
                     f"(at most {PAYLOAD_MAX * 4 * per_module:.0f} GB/s of payload)")


def link_pj_per_payload_bit(bw_gbs: float, link: dict) -> dict:
    """C5: link energy per payload bit at full load, both directions, raw bits, idle lane groups and standby."""
    used = bw_gbs / PAYLOAD_MAX
    raw_bits = used + IDLE_FRACTION * (link["raw_gbs"] - used) + IDLE_FRACTION * link["raw_gbs"]
    standby_pj = STANDBY_W / (bw_gbs * 8e9) * 1e12
    return {s: LINK_PJ_RAW[link["rate_gts"]][s] * DRAM_END_FACTOR[s] * raw_bits / bw_gbs + standby_pj
            for s in ("low", "mid", "high")}


def substrate_premium_usd(package_mm2: float, scen: str) -> float:
    return SUBSTRATE_USD_PER_MM2[scen] * max(0.0, package_mm2 - SUBSTRATE_FREE_MM2)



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


def column_organization(org: dict, E: dict) -> dict:
    """Price bank-group replication or ganged column paths before attaching the external PHY (EXP38)."""
    if not isinstance(org, dict) or org.keys() != {"bank_groups", "column_bytes"}:
        raise ValueError("column_organization requires exactly bank_groups and column_bytes")
    groups, width = org["bank_groups"], org["column_bytes"]
    if groups not in _env_range(E, "custom_dram_bank_groups") or width not in _env_range(E, "custom_dram_column_bytes"):
        raise ValueError("column_organization must use 16 or 24 groups and 32 or 64 bytes per access")
    expansions = int(groups > E["custom_dram_bank_groups"]["low"]) + int(width > E["custom_dram_column_bytes"]["low"])
    base = E["gddr7_bit_density_Gb_per_mm2"]["typical"]
    wide = E["hbm_core_die_bit_density_Gb_per_mm2"]["high"]
    density = 1 / (1 / base + expansions * (1 / wide - 1 / base))
    timing = E["dram_tCCD_L_ns"]
    column_gbs = groups * width / timing["low"]
    product_gbs = E["custom_dram_column_class_GBps"]["high" if expansions else "low"]
    activation_gbs = E["dram_activation_limited_bandwidth_per_die_GBps"]["high"]
    energy = E["custom_dram_incremental_datapath_pJ_per_bit"]
    return dict(bit_density_gbit_mm2=density, column_gbs=column_gbs,
                column_slow_gbs=groups * width / timing["high"], core_limit_gbs=min(column_gbs, product_gbs, activation_gbs),
                incremental_pj_per_bit={s: expansions * energy[k] for s, k in zip(SCENS, ("low", "typical", "high"))})


def validate_device(dev: dict, E: dict) -> dict:
    pkg = dev.get("package")
    if pkg not in PKG:
        raise ValueError("device.package must be 'standard' or 'advanced'")
    out = dict(package=pkg)
    checks = {"die_capacity_gbit": "dram_die_capacity_Gb", "bit_density_gbit_mm2": "ddr5_bit_density_Gb_per_mm2",
              "bandwidth_per_die_gbs": "dram_activation_limited_bandwidth_per_die_GBps", "d2d_tbps_per_mm": PKG[pkg]["shore"]}
    if pkg == "standard":                       # v5 (C3/C4): whole UCIe-S modules at a declared rate; density is derived
        rate0 = dev.get("link_rate_gts")
        derived = None
        if rate0 in std_rates():
            try:
                derived = ucie_s_link(float(dev["bandwidth_per_die_gbs"]), rate0)["tbps_per_mm"]
            except (ValueError, KeyError, TypeError):
                derived = None
        if "d2d_tbps_per_mm" in dev and not (derived is not None and abs(float(dev["d2d_tbps_per_mm"]) - derived) < 1e-3):
            raise ValueError("device.d2d_tbps_per_mm is derived on the standard package (v5): declare link_rate_gts "
                             f"(one of {std_rates()}) and the evaluator uses the fewest whole x16 UCIe-S modules")
        del checks["d2d_tbps_per_mm"]
        rate = dev.get("link_rate_gts")
        if rate not in std_rates():
            raise ValueError(f"device.link_rate_gts = {rate} not allowed: a DRAM-process die drives NRZ at most "
                             f"{max(std_rates())} GT/s on an organic package (fastest public DRAM-process NRZ I/O: 24 Gb/s "
                             f"GDDR6); choose one of {std_rates()}")
        out["link_rate_gts"] = int(rate)
    elif "link_rate_gts" in dev:
        raise ValueError("device.link_rate_gts applies to the standard package only")
    org = None
    if "column_organization" in dev:
        if pkg != "standard":
            raise ValueError("column_organization applies to the standard (organic) package only")
        org = column_organization(dev["column_organization"], E)
        out["column_organization"] = {k: int(v) for k, v in dev["column_organization"].items()}
    for k, name in checks.items():
        if org and k == "bit_density_gbit_mm2":
            v = org[k]
            if k in dev and not math.isclose(float(dev[k]), v, rel_tol=1e-9):
                raise ValueError("bit_density_gbit_mm2 is derived from column_organization")
        else:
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
    if cap is not None and out.get("d2d_tbps_per_mm", 0) > cap + 1e-9:
        raise ValueError(f"device.d2d_tbps_per_mm = {out['d2d_tbps_per_mm']} exceeds {cap} Tb/s/mm, the densest die-to-die "
                         f"link a DRAM-process die can drive on an advanced package (UCIe-A bump map at HBM3E's 9.8 Gb/s "
                         f"per pin; DRAM-process transistors are ~3x slower than logic)")
    if org and out["bandwidth_per_die_gbs"] > org["core_limit_gbs"] + 1e-9:
        raise ValueError(f"bandwidth_per_die_gbs exceeds the column organization ceiling {org['core_limit_gbs']:g} GB/s")
    lim = column_path_limit_gbs(out["bit_density_gbit_mm2"])
    if out["bandwidth_per_die_gbs"] > lim + 1e-9:
        raise ValueError(f"device.bandwidth_per_die_gbs = {out['bandwidth_per_die_gbs']} exceeds the column-path limit "
                         f"{lim} GB/s for a die of {out['bit_density_gbit_mm2']} Gb/mm2 (150 GB/s needs <= 0.198 Gb/mm2, "
                         f"HBM-class; 120 GB/s needs <= 0.25, GDDR7-class; denser dies have a DDR5-class datapath, 51.2 GB/s)")
    if pkg == "standard":
        link = ucie_s_link(out["bandwidth_per_die_gbs"], out["link_rate_gts"])          # raises above 4 modules
        out["d2d_tbps_per_mm"] = round(link["tbps_per_mm"], 4)                           # derived, for reporting
    return out


def memory_entry(dev: dict, E: dict) -> dict:
    """chassis_inputs-style memory entry (scenario dicts) plus package adders and limits. Raises ValueError if the
    DRAM die cannot fit its own link on one edge."""
    P = PKG[dev["package"]]
    bw, dens, cap = dev["bandwidth_per_die_gbs"], dev["bit_density_gbit_mm2"], dev["die_capacity_gbit"]
    std = dev["package"] == "standard"
    if std:                                                            # v5: whole UCIe-S modules (C3)
        link = ucie_s_link(bw, dev["link_rate_gts"])
        edge = link["edge_mm"]
        depth = {s: UCIE_S_DEPTH_MM for s in SCENS}
    else:
        link = None
        edge = 2 * bw * 8 / 1000 / dev["d2d_tbps_per_mm"]              # mm of edge, both directions provisioned
        depth = PHY_DEPTH_MM
    array_mm2 = cap / dens
    if edge > math.sqrt(array_mm2):
        raise ValueError(f"the die-to-die link needs {edge:.1f} mm of DRAM die edge, but one edge of a "
                         f"{array_mm2:.0f} mm2 array is {math.sqrt(array_mm2):.1f} mm")
    elo, ehi = _env_range(E, P["energy"])
    slo, shi = _env_range(E, P["shore"])
    if std:
        link_pj_s = link_pj_per_payload_bit(bw, link)                  # C5
    else:
        lp = elo + (ehi - elo) * (dev["d2d_tbps_per_mm"] - slo) / (shi - slo)
        link_pj_s = {s: lp for s in SCENS}
    link_pj = link_pj_s["mid"]
    dp = E["dram_on_die_datapath_energy_pJ_per_bit"]
    org = None
    if "column_organization" in dev:
        org = column_organization(dev["column_organization"], E)
    price = E["dram_price_usd_per_Gb_2026q4"]
    m = dict(label=f"custom DRAM die, {dev['package']} package, {cap:g} Gb, {bw:g} GB/s", unit_gbs=bw,
             cap_gb_options=[cap / 8], max_units_per_chip=64)
    m["phy_mm2"] = {s: edge * depth[s] for s in SCENS}
    m["shoreline_mm"] = {s: edge for s in SCENS}
    die = {s: array_mm2 + edge * depth[s] * DRAM_PHY_AREA_FACTOR for s in SCENS}
    # v4.2 (review finding 6): a die denser than the D1b reference is not cheaper per bit than DDR5 (its node costs more
    # per wafer, and the price is the D1b one), so the density credit is floored at 1.
    m["usd_per_gb"] = {s: price[{"low": "low", "mid": "typical", "high": "high"}[s]] * 8 * max(1.0, REF_DENSITY / dens)
                       * (die[s] / array_mm2) * PREMIUM[s] for s in SCENS}
    m["io_pj_per_bit"] = {s: ACT_PJ[s] + dp[{"low": "low", "mid": "typical", "high": "high"}[s]] + link_pj_s[s]
                         for s in SCENS}
    if org:
        m["io_pj_per_bit"] = {s: p + org["incremental_pj_per_bit"][s] for s, p in m["io_pj_per_bit"].items()}
    m["board_mm2_per_unit"] = {s: die[s] * 1.5 for s in SCENS}          # in the package, with spacing [estimate]
    for s in SCENS:
        m["usd_per_gb"][s] = round(m["usd_per_gb"][s], 3)
    pkg_usd, area_limit = P["pkg_usd"], P["area_limit"]
    if dev["package"] == "advanced":
        a = E["advanced_package_cost"]
        pkg_usd = dict(low=a["low"], mid=a["typical"], high=a["high"])
        area_limit = E["interposer_area_2p5d"]["low"]          # CoWoS-S; CoWoS-L (high) only in a stretch scenario
    return dict(memory=m, dram_die_mm2=die, link_pj=link_pj, link_pj_scen=link_pj_s, link=link, edge_mm=edge,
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
# v5 (C2): aspect <= 2.5, the stated basis for commodity dies (v4.1-v4.2 tried up to 3.0).
ASPECTS = (1.0, 1.5, 2.0, 2.5)
# v5 (C1): the 25 mm UCIe-S reach is bump to bump; the x32 bump field is 1.54 mm deep at each end, leaving 21.92 mm of
# centreline (Das Sharma et al.: "still leaving an ample 22mm for routing" [paper]).
REACH_BUMP_MM = REACH_MM["standard"] - 2 * UCIE_S_DEPTH_MM
USABLE_PERIMETER = 0.85      # silicon.usable_perimeter in data/chassis_inputs_v3.yaml

# Evaluator rule set. "v5.3" (EXP33) adds the EXP30 review's corrections: R1 port windows on one chiplet, R2 package
# size at the 2026 organic-substrate frontier, R4 die-to-die traffic/energy from the link envelope, R5 chiplet attach
# yield and test, R6 a 0.5 mm lane-length margin on reach, R7 placement diagnostics. "v5.1" reproduces EXP30.
RULESET = "v5.3"
LANE_MARGIN_MM = 0.5                         # R6: worst lane of a 2.29 mm bundle vs its centreline [estimate, review]
PKG_AREA_MAX_V53 = 8_100                     # R2: Ibiden 90 x 90 mm leading-edge organic substrate, 2026 [vendor]
PKG_SIDE_MAX_V53 = 105.0                     # R2: Granite Rapids-AP package 104.5 mm, shipping [vendor spec]
# R1: chiplet segments per outline face, faces ordered [W, W, H, H] as in _ports_floorplan_rect.
SEGMENTS = {"1x1": (1, 1, 1, 1), "1x2": (2, 2, 1, 1), "2x2": (2, 2, 2, 2), "1x4": (4, 4, 1, 1)}


def v53() -> bool:
    return RULESET == "v5.3"


def reach_mm() -> float:
    """Centreline reach for the standard package: bump to bump (v5) less the R6 lane margin (v5.3)."""
    return REACH_BUMP_MM - (LANE_MARGIN_MM if v53() else 0.0)


def package_limits(package: str, area_limit) -> tuple:
    """(area limit mm2, longest side mm) for the standard package under the active rule set (R2)."""
    if package == "standard" and v53():
        return min(area_limit, PKG_AREA_MAX_V53), PKG_SIDE_MAX_V53
    return area_limit, None


def _octilinear(radial: float, lateral: float) -> float:
    return max(radial, lateral) + (math.sqrt(2) - 1) * min(radial, lateral)


def _matching_at(cost: list[list[float]], threshold: float) -> dict[int, int] | None:
    """Match ports to slots at a fixed threshold. Return slot index by port."""
    by_slot = {}

    def augment(port, seen):
        for slot, length in enumerate(cost[port]):
            if length <= threshold + 1e-12 and slot not in seen:
                seen.add(slot)
                if slot not in by_slot or augment(by_slot[slot], seen):
                    by_slot[slot] = port
                    return True
        return False

    if all(augment(port, set()) for port in range(len(cost))):
        return {port: slot for slot, port in by_slot.items()}
    return None


def _bottleneck_match(cost: list[list[float]], limit: float) -> float | None:
    """Exact bottleneck assignment of every row (port) to a distinct column (slot): the smallest worst cost <= limit,
    or None. Binary search on the threshold with augmenting-path matching (ports <= ~20, slots <= ~80)."""
    n = len(cost)
    if n == 0:
        return 0.0
    vals = sorted({c for row in cost for c in row if c <= limit + 1e-9})

    if not vals or _matching_at(cost, vals[-1]) is None:
        return None
    lo, hi = 0, len(vals) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if _matching_at(cost, vals[mid]) is not None:
            hi = mid
        else:
            lo = mid + 1
    return vals[lo]


def _ports_floorplan(a: float, units: int, w: float, L: float, link_edge_mm: float, reserved_edge_mm: float,
                     usable: float, reach: float) -> dict | None:
    """Square logic die of side a: the v5 rule (see _ports_floorplan_rect)."""
    return _ports_floorplan_rect(a, a, units, w, L, link_edge_mm, reserved_edge_mm, usable, reach)


def _face_ports(units: int, faces: list) -> list:
    """Ports per face. Equal faces: the v5 allocation (faces 0-1 carry fewer). Otherwise in proportion to face length,
    largest remainder, ties to the later face (EXP30)."""
    if max(faces) - min(faces) < 1e-9:
        base, extra = divmod(units, 4)
        return [base + (1 if f >= 4 - extra else 0) for f in range(4)]
    tot = sum(faces)
    raw = [units * x / tot for x in faces]
    n = [int(r) for r in raw]
    order = sorted(range(4), key=lambda f: (-(raw[f] - n[f]), -f))
    for f in order[:units - sum(n)]:
        n[f] += 1
    return n


def _segment_ports(a: float, n: int, ns: int, usable: float, res: float, link_edge_mm: float):
    """R1 (v5.3): port centres on a face of length a made of ns chiplet segments; each segment's usable strip is
    usable x segment length, centred on the segment; ports divided evenly (extras to later segments); the reserve sits at
    the corner end of the last segment's strip. Returns (ports, hi of the last strip, min pitch) or None if a pitch is
    below the link edge."""
    s = a / ns
    base, extra = divmod(n, ns)
    ports, pmin, hi_last = [], float("inf"), None
    for j in range(ns):
        nj = base + (1 if j >= ns - extra else 0)
        c = -a / 2 + (j + 0.5) * s
        lo, hi = c - usable * s / 2, c + usable * s / 2
        if j == ns - 1:
            hi -= res
            hi_last = hi
        if nj == 0:
            continue
        pitch = (hi - lo) / nj
        if pitch + 1e-6 < link_edge_mm:
            return None
        pmin = min(pmin, pitch)
        ports += [lo + (i + 0.5) * pitch for i in range(nj)]
    return ports, hi_last, pmin


def _ports_floorplan_rect(W: float, H: float, units: int, w: float, L: float, link_edge_mm: float,
                          reserved_edge_mm: float, usable: float, reach: float, segs=(1, 1, 1, 1),
                          *, geometry: bool = False) -> dict | None:
    """v5 (C1): place `units` dies of tangential width w and radial depth L in rings around a square logic die of side
    a; each face has evenly spaced port windows over its usable strip, less its share of the reserved edge (put at the
    strip's high end, and ring-0 slots in front of it are removed); every die is matched to a distinct window on its
    own face, with an octilinear centreline from slot centre to window centre <= reach. The reserved edge is placed on
    two faces, on four equally, or in proportion to each face's spare strip; the best that fits is kept.
    Returns dict(worst_mm, rings, per_face) or None."""
    best = None
    faces_len = [W, W, H, H]                     # faces 0-1 run along W, 2-3 along H (EXP30: W x H outline)
    n_face = _face_ports(units, faces_len)
    spare = [x * usable - n * link_edge_mm for x, n in zip(faces_len, n_face)]
    options = [[reserved_edge_mm / 2 if f < 2 else 0.0 for f in range(4)], [reserved_edge_mm / 4] * 4]
    if sum(spare) > 0 and min(spare) >= -1e-9:
        options.append([reserved_edge_mm * sp / sum(spare) for sp in spare])
    for split, res in enumerate(options):
        worst, rings_used, faces, fail = 0.0, 0, [], False
        geometry_faces = []
        for f in range(4):
            a = faces_len[f]
            lo, hi = -a * usable / 2, a * usable / 2 - res[f]
            n = n_face[f]
            if n == 0:
                continue
            if segs[f] > 1:                               # R1 (v5.3): ports stay on one chiplet
                sp = _segment_ports(a, n, segs[f], usable, res[f], link_edge_mm)
                if sp is None:
                    fail = True
                    break
                ports, hi, pitch = sp
            else:
                pitch = (hi - lo) / n
                if pitch + 1e-6 < link_edge_mm:
                    fail = True
                    break
                ports = [lo + (i + 0.5) * pitch for i in range(n)]
            slots, k = [], 0
            while True:
                r = GAP_MM + k * (L + GAP_MM)
                if r > reach + 1e-9:
                    break
                side = a + 2 * k * (L + GAP_MM)
                for i in range(int(side // (w + GAP_MM))):
                    x = -side / 2 + (w + GAP_MM) / 2 + i * (w + GAP_MM)
                    if k == 0 and res[f] > 0 and x + w / 2 > hi - 1e-9:
                        continue                          # would sit in front of the SerDes / second-memory edge
                    slots.append((k, x, r))
                k += 1
            cost = [[_octilinear(r, abs(x - p)) for (_, x, r) in slots] for p in ports]
            t = _bottleneck_match(cost, reach)
            if t is None:
                fail = True
                break
            # rings needed: the smallest ring set that still matches at <= reach
            need = max(k for (k, x, r) in slots)
            for kmax in range(need + 1):
                sub = [j for j, sl in enumerate(slots) if sl[0] <= kmax]
                if _bottleneck_match([[row[j] for j in sub] for row in cost], reach) is not None:
                    need = kmax
                    break
            worst, rings_used = max(worst, t), max(rings_used, need + 1)
            # R7: spare slots within the rings used, and ring-0 clearance to the reserve window
            spare = sum(1 for sl in slots if sl[0] <= need) - n
            clear = min((hi - (x + w / 2) for (k_, x, r) in slots if k_ == 0 and res[f] > 0), default=None)
            faces.append(dict(ports=n, pitch_mm=round(pitch, 3), worst_mm=round(t, 3), spare_slots=spare,
                              reserve_clearance_mm=None if clear is None else round(clear, 3)))
            if geometry:
                used = [slot for slot in slots if slot[0] <= need]
                lengths = [[_octilinear(r, abs(x - p)) for _, x, r in used] for p in ports]
                threshold = _bottleneck_match(lengths, reach)
                assignment = _matching_at(lengths, threshold)
                geometry_faces.append(dict(face=f, reserve_mm=res[f], usable_end_mm=hi, links=[
                    dict(port_mm=p, ring=used[j][0], slot_mm=used[j][1], radial_mm=used[j][2],
                         centreline_mm=lengths[i][j])
                    for i, p in enumerate(ports) for j in (assignment[i],)
                ]))
        if fail:
            continue
        cand = dict(worst_mm=worst, rings=rings_used, per_face=faces, reserve_split=("two faces", "four faces",
                                                                                   "by spare strip")[split])
        if geometry:
            cand["geometry"] = geometry_faces
        if best is None or (cand["rings"], cand["worst_mm"]) < (best["rings"], best["worst_mm"]):
            best = cand
    return best


def floorplan(logic_mm2: float, units: int, dram_mm2: float, package: str, link_edge_mm: float,
              reserved_edge_mm: float = 0.0, usable: float = USABLE_PERIMETER, split: str = "1x1") -> dict:
    """Memoised (a score builds the same package up to six times): returns a copy of _floorplan's result."""
    return copy.deepcopy(_floorplan_cached(logic_mm2, units, dram_mm2, package, link_edge_mm, reserved_edge_mm, usable,
                                           split, RULESET))


@functools.lru_cache(maxsize=4096)
def _floorplan_cached(logic_mm2, units, dram_mm2, package, link_edge_mm, reserved_edge_mm, usable, split="1x1",
                      ruleset="v5.3"):
    return _floorplan(logic_mm2, units, dram_mm2, package, link_edge_mm, reserved_edge_mm, usable, split)


# v5.1 (EXP30): split logic. Chiplets per layout, outline (W, H) in units of the chiplet side s, external perimeter
# over the perimeter of a square of the same area.
SPLITS = {"1x1": (1, 1, 1), "1x2": (2, 2, 1), "2x2": (4, 2, 2), "1x4": (4, 4, 1)}
D2D_AREA_FRAC = {"low": 0.05, "mid": 0.10, "high": 0.20}          # EXP27 range [estimate]
D2D_TRAFFIC_FRAC = {"low": 0.02, "mid": 0.10, "high": 0.25}       # of memory bandwidth [estimate]
D2D_PJ_PER_BIT = 0.5                                              # each way, organic package, UCIe-S class [estimate]
# R4 (v5.3): crossing traffic 2/10/50% (high = partly interleaved runtime) and energy per crossing bit from the 16 GT/s
# link envelope with payload and idle overheads, replacing 2 x 0.5 pJ.
D2D_TRAFFIC_FRAC_V53 = {"low": 0.02, "mid": 0.10, "high": 0.50}
SPLIT_TEST_USD = 10.0                                             # R5: known-good-die test per chiplet [estimate]
SPLIT_DESIGN_USD = {"1x2": 14.7e6, "2x2": 17.5e6, "1x4": 17.5e6}  # R5: EXP27 split design cost (NRE sensitivity only)


def d2d_pj_per_memory_bit(scen: str) -> float:
    """Die-to-die energy added per memory bit for a split chip, under the active rule set."""
    if v53():
        return D2D_TRAFFIC_FRAC_V53[scen] * LINK_PJ_RAW[16][scen] * (1 / PAYLOAD_MAX + IDLE_FRACTION)
    return 2 * D2D_TRAFFIC_FRAC[scen] * D2D_PJ_PER_BIT
SPLIT_ASSEMBLY = 0.5                                              # extra base-package cost per added chiplet [estimate]


def split_outline(area_mm2: float, split: str) -> tuple:
    k, nw, nh = SPLITS[split]
    sc = math.sqrt(area_mm2 / k)
    return nw * sc, nh * sc


def split_perimeter_ratio(split: str) -> float:
    k, nw, nh = SPLITS[split]
    return 2 * (nw + nh) / (4 * math.sqrt(k))


def _floorplan(logic_mm2: float, units: int, dram_mm2: float, package: str, link_edge_mm: float,
               reserved_edge_mm: float = 0.0, usable: float = USABLE_PERIMETER, split: str = "1x1") -> dict:
    """Best ring placement of `units` DRAM dies around a square logic die. Returns dict(ok, rings, side_mm,
    area_mm2, aspect, why). v4.2: `reserved_edge_mm` of the logic die's edge (its SerDes and any second memory's PHYs)
    cannot face a ring-0 DRAM die; it removes whole ring-0 slots. v5: the standard package uses assigned port windows
    and bump-to-bump reach (_ports_floorplan)."""
    a = math.sqrt(logic_mm2)
    if package == "standard":
        best = None
        W, H = split_outline(logic_mm2, split)
        for aspect in ASPECTS:
            w, L = math.sqrt(dram_mm2 / aspect), math.sqrt(dram_mm2 * aspect)
            if w + 1e-9 < link_edge_mm:
                continue
            r = _ports_floorplan_rect(W, H, units, w, L, link_edge_mm, reserved_edge_mm, usable, reach_mm(),
                                      segs=SEGMENTS[split] if v53() else (1, 1, 1, 1))
            if r is None:
                continue
            ow, oh = W + 2 * r["rings"] * (L + GAP_MM), H + 2 * r["rings"] * (L + GAP_MM)
            cand = dict(ok=True, rings=r["rings"], side_mm=max(ow, oh), area_mm2=ow * oh, aspect=aspect, why="",
                        worst_centreline_mm=round(r["worst_mm"], 3), per_face=r["per_face"], outline_mm=(ow, oh),
                        split=split, reach_mm=round(reach_mm(), 3),
                        spare_slots=sum(p["spare_slots"] for p in r["per_face"]),
                        reserve_clearance_mm=min((p["reserve_clearance_mm"] for p in r["per_face"]
                                                  if p["reserve_clearance_mm"] is not None), default=None))
            if best is None or cand["area_mm2"] < best["area_mm2"]:
                best = cand
        if best is None:
            return dict(ok=False, rings=None, side_mm=None, area_mm2=None, aspect=None,
                        why=f"{units} DRAM dies of {dram_mm2:.0f} mm2 cannot each reach their own {link_edge_mm:.2f} mm "
                            f"port window on a {logic_mm2:.0f} mm2 chip" + (f" split {split}" if split != "1x1" else "")
                            + f" within {reach_mm():.2f} mm of centreline "
                            f"(25 mm UCIe-S reach bump to bump{', less a 0.5 mm lane margin' if v53() else ''}; DRAM aspect <= {ASPECTS[-1]:g}"
                            + (f"; {reserved_edge_mm:.1f} mm of its edge holds SerDes or other PHYs)" if reserved_edge_mm
                               else ")"))
        return best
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

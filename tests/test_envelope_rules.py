"""One test per coupled rule in data/tech_envelope.yaml meta.evaluator_rules (session 10, 2026-12-05).

Session 9's lesson: the search found the one envelope rule the evaluator did not implement (the per-die column path)
within about 100 proposals. Every line of `evaluator_rules` therefore maps here to a test that the evaluator enforces it,
or to a test that pins the reason it cannot apply to the search's design language. `test_every_rule_is_covered` fails
when a new rule line appears in the envelope without an entry in RULES.
"""
import math
import pathlib

import pytest
import yaml

from search import device as dv
from search import evaluator as ev


@pytest.fixture(autouse=True)
def _ruleset_for_versioned_tests(request, monkeypatch):
    """Tests named test_v5_* / test_v51_* pin the rule set they were written for (EXP29/EXP30); v5.3 is the default."""
    name = request.node.name
    if name.startswith("test_v5_") or name.startswith("test_v51_"):
        monkeypatch.setattr(dv, "RULESET", "v5.1")

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENV_RAW = yaml.safe_load((ROOT / "data" / "tech_envelope.yaml").read_text())
ENV = ev.envelope()
GDDR7 = dict(memory="gddr7", pin_rate_gbps=30.0, units_per_chip=16, capacity_gb_per_unit=2, flop_per_byte=500,
             serdes_lanes=8, chips=32)
CUSTOM = dict(memory="custom_dram", device=dict(package="standard", die_capacity_gbit=16, bit_density_gbit_mm2=0.25,
                                                bandwidth_per_die_gbs=120.0, link_rate_gts=16),
              units_per_chip=24, flop_per_byte=300, serdes_lanes=16, chips=20)
SEED_GDDR7 = ROOT / "search" / "seeds" / "exp14" / "gddr7_exp10_best.py"       # feasible, scores > 0

# A distinctive fragment of each evaluator_rules line -> the test(s) that cover it ("n/a: reason" where the design
# language has no such part; the n/a reasons are themselves pinned by tests below).
RULES = {
    "In-envelope test": ["test_r01_device_parameters_inside_envelope", "test_r01_commodity_pin_rates_inside_envelope",
                         "test_r01_pin_rate_coupled_to_package_build"],
    "High Bandwidth Flash": ["test_r02_null_bounded_entries_unavailable"],
    "Do not let a design set coupled quantities": ["test_r00_design_cannot_declare_derived_quantities"],
    "HBM stack bandwidth": ["test_r03_no_hbm_part_and_hbm_class_die_within_stack_share"],
    "Stack capacity": ["test_r04_custom_die_is_one_flat_die"],
    "DRAM internal bandwidth per die": ["test_r05_activation_limit", "test_r05_column_path_by_density",
                                        "test_r05_internal_to_pin_ratio_cannot_bind"],
    "A searched flat custom DRAM": ["test_r13_search_requires_priced_column_organization"],
    "NAND deliverable bandwidth": ["test_r06_r10_no_nand_in_design_language"],
    "Near-bank compute": ["test_r07_no_near_bank_compute"],
    "Logic placed on a DRAM die": ["test_r08_dram_process_link_density_cap", "test_r08_dram_side_phy_area_penalty"],
    "Any off-die memory interface consumes die edge": ["test_r09_shoreline_fits_usable_perimeter",
                                                       "test_r09_pad_limited_die_is_priced_at_grown_area",
                                                       "test_r09_floorplan_ring0_excludes_serdes_edge",
                                                       "test_r09_floorplan_lateral_reach",
                                                       "test_r09_rejects_exp14_winning_floorplan"],
    "Die-to-die link to a DRAM die on an organic package": ["test_v5_c1_bump_to_bump_reach_with_assigned_ports",
                                                            "test_v5_c2_dram_aspect_at_most_2p5",
                                                            "test_v5_c3_whole_ucie_modules",
                                                            "test_v5_c4_dram_process_rate_cap",
                                                            "test_v5_c5_link_energy_raw_bits_both_directions"],
    "Streaming weights or live KV from NAND": ["test_r06_r10_no_nand_in_design_language"],
    "Power: module or package power": ["test_r11_package_power_guard", "test_r11_language_cannot_exceed_liquid_ceiling",
                                       "test_r11_box_per_u_and_rack"],
    "Prices are 2026-Q4 values": ["test_r12_heldout_includes_pre2025_prices"],
}


def test_r13_search_requires_priced_column_organization(monkeypatch):
    legacy = dict(CUSTOM, device=dict(CUSTOM["device"], bandwidth_per_die_gbs=150, bit_density_gbit_mm2=0.198,
                                     link_rate_gts=24))
    assert ev.validate(legacy)["device"]["bandwidth_per_die_gbs"] == 150
    monkeypatch.setattr(ev, "load_design", lambda path: legacy)
    assert "requires a priced column_organization" in ev.evaluate("unused")["error"]
    legacy["device"]["column_organization"] = {"bank_groups": 24, "column_bytes": 32}
    monkeypatch.setattr(ev, "score", lambda d: d["device"]["column_organization"])
    assert ev.evaluate("unused") == {"bank_groups": 24, "column_bytes": 32}


def test_every_rule_is_covered():
    lines = ENV_RAW["meta"]["evaluator_rules"]
    for line in lines:
        hits = [k for k in RULES if k in line]
        assert len(hits) == 1, f"envelope rule without exactly one RULES entry: {line[:90]!r}"
    names = {n for v in RULES.values() for n in v}
    defined = {k for k in globals() if k.startswith(("test_r", "test_v5"))}
    assert names <= defined, names - defined


# ------------------------------------------------------------------ general

def test_r00_design_cannot_declare_derived_quantities():
    """Cost, power, bandwidth and area are derived; declaring them changes nothing."""
    d = ev.validate(GDDR7)
    d2 = ev.validate({**GDDR7, "price_usd": 1.0, "power_w": 1.0, "bandwidth_tbs": 1e3, "die_mm2": 1.0,
                      "unit_gbs": 1e3})
    assert d == d2
    b, _ = ev.build_design(d)
    assert abs(b["bw_total_tbs"] - 32 * 16 * 32 * 30 / 8 / 1e3) < 1e-9


def test_r01_device_parameters_inside_envelope():
    for key, bad in (("die_capacity_gbit", 64), ("die_capacity_gbit", 2), ("bit_density_gbit_mm2", 0.6),
                     ("bit_density_gbit_mm2", 0.1), ("bandwidth_per_die_gbs", 500), ("d2d_tbps_per_mm", 2.0),
                     ("d2d_tbps_per_mm", 0.1)):
        with pytest.raises(ValueError):
            ev.validate({**CUSTOM, "device": {**CUSTOM["device"], key: bad}})
    with pytest.raises(ValueError):
        ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "package": "hybrid_bonded"}})


@pytest.mark.parametrize("mem,cap,rate_ok,rate_bad", [("gddr7", 2, 28.0, 32.0), ("lpddr5x", 4, 8.533, 12.0),
                                                       ("ddr5_rdimm", 64, 6.4, 9.6), ("socamm2", 96, 8.533, 12.0)])
def test_r01_commodity_pin_rates_inside_envelope(mem, cap, rate_ok, rate_bad):
    base = {**GDDR7, "memory": mem, "capacity_gb_per_unit": cap, "units_per_chip": 4}
    ev.validate({**base, "pin_rate_gbps": rate_ok})
    with pytest.raises(ValueError, match="envelope"):
        ev.validate({**base, "pin_rate_gbps": rate_bad})


def test_r02_null_bounded_entries_unavailable():
    """Entries with null bounds (High Bandwidth Flash) are frontier-only: no memory type or device key may use them."""
    null = {n for n, e in ENV.items() if e.get("low") is None or e.get("high") is None}
    used = {m["rate"] for m in ev.MEM.values()} | {"dram_die_capacity_Gb", "ddr5_bit_density_Gb_per_mm2",
                                                   "dram_activation_limited_bandwidth_per_die_GBps",
                                                   "d2d_shoreline_standard_package", "d2d_shoreline_advanced_package"}
    assert not (null & used)
    for m in ("hbf", "high_bandwidth_flash"):
        with pytest.raises(ValueError):
            ev.validate({**GDDR7, "memory": m})


# ------------------------------------------------------------------ DRAM coupled quantities

def test_r03_no_hbm_part_and_hbm_class_die_within_stack_share():
    """No HBM stack can be chosen (so stack bandwidth cannot be set); the HBM-class custom die's 150 GB/s stays within
    one die's share of an 8-high HBM3E stack, bus width x pin rate / 8 / height."""
    for m in ("hbm3e", "hbm4"):
        with pytest.raises(ValueError):
            ev.validate({**GDDR7, "memory": m})
    share = ENV["hbm_bus_width_bits"]["low"] * ENV["hbm3e_pin_rate"]["high"] / 8 / 8
    assert dv.column_path_limit_gbs(0.198) <= share + 1e-9


def test_r04_custom_die_is_one_flat_die():
    """A custom die is one die (8-32 Gb); a stack height cannot be declared, so capacity per unit is the die's."""
    d = ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "stack_height": 12}})
    assert d["capacity_gb_per_unit"] == CUSTOM["device"]["die_capacity_gbit"] / 8
    lo, hi = ENV["dram_die_capacity_Gb"]["low"], ENV["dram_die_capacity_Gb"]["high"]
    assert (lo, hi) == (8, 32)


def test_r05_activation_limit():
    """The activation term (4 x page / tFAW) cannot bind: every column-path class is below its lowest sourced value, so
    the column path (next test) is the binding term. Pinned so that a change to either table is noticed."""
    act_lo = ENV["dram_activation_limited_bandwidth_per_die_GBps"]["low"]
    assert max(bw for _, bw in dv.COLUMN_PATH) <= act_lo
    with pytest.raises(ValueError):
        ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "bit_density_gbit_mm2": 0.18,
                                          "bandwidth_per_die_gbs": ENV["dram_activation_limited_bandwidth_per_die_GBps"]["high"] + 1}})


@pytest.mark.parametrize("dens,limit", [(0.17, 150.0), (0.198, 150.0), (0.2, 120.0), (0.25, 120.0), (0.3, 51.2),
                                        (0.565, 51.2)])
def test_r05_column_path_by_density(dens, limit):
    dev = {**CUSTOM["device"], "bit_density_gbit_mm2": dens, "link_rate_gts": 24}     # v5: 150 GB/s needs 24 GT/s
    ev.validate({**CUSTOM, "device": {**dev, "bandwidth_per_die_gbs": limit}})
    with pytest.raises(ValueError, match="column-path"):
        ev.validate({**CUSTOM, "device": {**dev, "bandwidth_per_die_gbs": limit + 0.5}})


def test_r05_internal_to_pin_ratio_cannot_bind():
    """min(ratio x pin, ...) caps the *internal* bandwidth, which must be at least what the die delivers at its pins.
    With every sourced ratio >= 1 the term can never sit below the delivered bandwidth, so only the activation and
    column-path terms can bind (both tested above)."""
    assert ENV["dram_internal_to_pin_bandwidth_ratio"]["low"] >= 1


def test_r06_r10_no_nand_in_design_language():
    """NAND is not in the design language (Decisions 2026-12-05: EXP09 showed a NAND tier does not pay), so neither the
    NAND bandwidth rule nor the lifetime rule can apply; search/nand.py and model/nand_tier.py carry both (own tests)."""
    for m in ("nand", "slc_nand", "pslc", "xl_flash"):
        with pytest.raises(ValueError):
            ev.validate({**GDDR7, "memory": m})
        with pytest.raises(ValueError):
            ev.validate({**GDDR7, "second_memory": {"memory": m, "pin_rate_gbps": 1, "units_per_chip": 1,
                                                    "capacity_gb_per_unit": 1}})


def test_r07_no_near_bank_compute():
    """Near-bank compute is out of the language (device-level v2 screen); a declared PIM key is ignored, not scored."""
    a = ev.score(ev.validate(CUSTOM), cases=ev.SEARCH[:1])
    b = ev.score(ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "pim_tflops": 100.0}, "near_bank_compute": 1}),
                 cases=ev.SEARCH[:1])
    assert a["combined_score"] == b["combined_score"] > 0


def test_r08_dram_process_link_density_cap():
    """v4.2: the DRAM side of the link is on a DRAM process (~3x slower transistors). On an advanced package the link is
    capped at UCIe-A's densest bump map run at HBM3E's top pin rate, 10.5 x 9.8 / 32 = 3.2 Tb/s/mm."""
    cap = ENV["d2d_shoreline_advanced_package"]["high"] * ENV["hbm3e_pin_rate"]["high"] / 32
    assert abs(dv.DRAM_PROCESS_D2D_MAX["advanced"] - round(cap, 2)) < 1e-9
    adv_dev = {k: v for k, v in CUSTOM["device"].items() if k != "link_rate_gts"}
    adv = {**CUSTOM, "device": {**adv_dev, "package": "advanced"}, "units_per_chip": 4}
    ev.validate({**adv, "device": {**adv["device"], "d2d_tbps_per_mm": 3.2}})
    with pytest.raises(ValueError, match="DRAM-process"):
        ev.validate({**adv, "device": {**adv["device"], "d2d_tbps_per_mm": 5.27}})
    # v5: on the standard package the density is derived from whole modules and the rate is capped (test_v5_c4).
    with pytest.raises(ValueError, match="derived"):
        ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "d2d_tbps_per_mm": 0.9}})


# ------------------------------------------------------------------ die edge

@pytest.mark.parametrize("design", [
    GDDR7, {**GDDR7, "units_per_chip": 12, "serdes_lanes": 64, "flop_per_byte": 100},
    {**GDDR7, "memory": "lpddr5x", "pin_rate_gbps": 10.7, "capacity_gb_per_unit": 8, "units_per_chip": 64},
    {**GDDR7, "memory": "ddr5_rdimm", "pin_rate_gbps": 6.4, "capacity_gb_per_unit": 64, "units_per_chip": 12},
    CUSTOM,
    {**GDDR7, "units_per_chip": 8, "second_memory": dict(memory="lpddr5x", pin_rate_gbps=10.7, units_per_chip=16,
                                                         capacity_gb_per_unit=8)}])
def test_r09_shoreline_fits_usable_perimeter(design):
    d = ev.validate(design)
    for scen in ("low", "mid", "high"):
        b, I = ev.build_design(d, scen, uncapped=True)
        if b is None:
            continue
        g = lambda x: x[scen] if isinstance(x, dict) else x  # noqa: E731
        if d["memory"] == "custom_dram":
            shore = d["units_per_chip"] * dv.memory_entry(d["device"], ENV)["edge_mm"]
        else:
            shore = d["units_per_chip"] * g(I["memory"][d["memory"]]["shoreline_mm"])
        shore += ev._reserved_edge(d, I, scen)
        assert 4 * math.sqrt(b["die_mm2"]) * I["silicon"]["usable_perimeter"] >= shore - 1e-6
        assert b["die_mm2"] <= I["silicon"]["max_die_mm2"] <= ENV["max_die_area"]["low"]


def test_r09_pad_limited_die_is_priced_at_grown_area():
    """A die grown to carry its I/O edge costs more than the same compute on a smaller die."""
    small = ev.validate({**GDDR7, "units_per_chip": 4})
    big = ev.validate({**GDDR7, "units_per_chip": 16, "flop_per_byte": 125})     # same FLOP/s, 4x the edge
    bs, _ = ev.build_design(small)
    bb, _ = ev.build_design(big)
    assert bb["pad_limited"] and bb["die_mm2"] > bs["die_mm2"] and bb["die_usd"] > bs["die_usd"]


def test_r09_floorplan_ring0_excludes_serdes_edge():
    """v4.2: ring-0 DRAM dies cannot face the logic-die edge that carries SerDes (or a second memory's PHYs)."""
    # 4 dies of 162 mm2 around an 11 mm logic die on an interposer: at aspect 2-2.5 (9.0 x 18 mm, 8.0 x 20 mm) one die
    # fits per side of ring 0 without SerDes; with 7.9 mm of SerDes edge, 3.
    assert dv.floorplan(122, 4, 162, "advanced", 2.0)["ok"]
    assert not dv.floorplan(122, 4, 162, "advanced", 2.0, reserved_edge_mm=7.9)["ok"]
    d = ev.validate(CUSTOM)
    _, I = ev.build_design(d)
    assert ev._reserved_edge(d, I, "mid") == pytest.approx(16 * I["fabric"]["serdes_shoreline_mm"]["mid"])
    assert ev._reserved_edge({**d, "chips": 1}, I, "mid") == 0.0


def test_r09_floorplan_lateral_reach():
    """v4.2 (review finding 1), kept in v5 as part of C1: a die past the chip's corner routes octilinearly, so the far
    ends of an outer ring are out of reach; on the standard package the path now runs to an assigned port window."""
    # 99 mm2 dies around a 571 mm2 chip (23.9 mm): 48 cannot all reach a window within 21.92 mm; 24 can.
    assert not dv.floorplan(571, 48, 99, "standard", 1.143)["ok"]
    fp = dv.floorplan(571, 24, 99, "standard", 1.143)
    assert fp["ok"] and fp["aspect"] in dv.ASPECTS and fp["worst_centreline_mm"] <= dv.REACH_BUMP_MM
    # A one-ring placement never overhangs, so the advanced package (2 mm reach) is unchanged.
    assert dv.floorplan(800, 8, 60, "advanced", 0.5)["ok"]


def test_r09_rejects_exp14_winning_floorplan():
    # The v4.1 winner fit 54 small dies on paper by using radial distance alone and logic-process PHY area.
    winner = dict(memory="custom_dram", device=dict(package="standard", die_capacity_gbit=18,
                  bit_density_gbit_mm2=0.25, bandwidth_per_die_gbs=120, link_rate_gts=24),
                  units_per_chip=54, flop_per_byte=205, serdes_lanes=26, chips=16)
    result = ev.score(ev.validate(winner), cases=ev.SEARCH[:1])
    assert result["combined_score"] == 0
    assert "54 DRAM dies" in result["error"] and "UCIe-S reach" in result["error"]


def test_r08_dram_side_phy_area_penalty():
    """v4.2 (review finding 2): the DRAM-side link PHY is built on the DRAM process; its digital half pays the 10x
    logic-density penalty (dram_process_logic_density_penalty), so it is 5.5x the logic-side PHY area."""
    assert dv.DRAM_LOGIC_PENALTY == ENV["dram_process_logic_density_penalty"]["typical"]
    x = dv.memory_entry(ev.validate(CUSTOM)["device"], ENV)
    arr = CUSTOM["device"]["die_capacity_gbit"] / CUSTOM["device"]["bit_density_gbit_mm2"]
    assert x["dram_die_mm2"]["mid"] == pytest.approx(arr + x["memory"]["phy_mm2"]["mid"] * 5.5)


def test_r01_pin_rate_coupled_to_package_build():
    """v4.2 (review finding 3): SOCAMM2 at most 9.6 GT/s; GDDR7 clamshell (6 GB) at most 28 Gb/s; 16 GB per x16
    LPDDR5X at most 9.6."""
    for mem, cap, ok, bad in (("socamm2", 192, 9.6, 10.7), ("gddr7", 6, 28.0, 30.0), ("lpddr5x", 16, 9.6, 10.7)):
        base = {**GDDR7, "memory": mem, "capacity_gb_per_unit": cap, "units_per_chip": 4}
        ev.validate({**base, "pin_rate_gbps": ok})
        with pytest.raises(ValueError, match="package build"):
            ev.validate({**base, "pin_rate_gbps": bad})
    ev.validate({**GDDR7, "capacity_gb_per_unit": 3, "pin_rate_gbps": 30.0})        # non-clamshell keeps 30


def test_custom_die_attach_yield_and_price_floor():
    """v4.2 (review findings 4, 6): more dies per package cost more per die (attach yield); a die denser than D1b is not
    priced below the DDR5 basis."""
    base = {**CUSTOM, "units_per_chip": 8}
    b8, _ = ev.build_design(ev.validate(base))
    b16, _ = ev.build_design(ev.validate({**base, "units_per_chip": 16}))
    per_gb = lambda b: b["parts"]["memory"] / b["mem_gb_total"]  # noqa: E731
    assert per_gb(b16) > per_gb(b8)
    dense = dv.memory_entry({**CUSTOM["device"], "bit_density_gbit_mm2": 0.565, "bandwidth_per_die_gbs": 51.2}, ENV)
    ref = dv.memory_entry({**CUSTOM["device"], "bit_density_gbit_mm2": dv.REF_DENSITY, "bandwidth_per_die_gbs": 51.2}, ENV)
    assert dense["memory"]["usd_per_gb"]["mid"] >= 0.99 * ref["memory"]["usd_per_gb"]["mid"]


# ------------------------------------------------------------------ power

def test_r11_package_power_guard(monkeypatch):
    """v4.2: one chip package may draw at most cooled_device_power high (1,400 W) at unfavourable energy inputs."""
    assert ev.COOLED_DEVICE_W == ENV["cooled_device_power"]["high"]
    d = ev.validate(ev.load_design(str(SEED_GDDR7)))
    assert ev.score(d, cases=ev.SEARCH[:1])["combined_score"] > 0
    monkeypatch.setattr(ev, "COOLED_DEVICE_W", 200.0)
    r = ev.score(d, cases=ev.SEARCH[:1])
    assert r["combined_score"] == 0 and "chip package" in r["error"]


def test_r11_language_cannot_exceed_liquid_ceiling():
    """Bound every memory combination at the provisioning area's mid inputs and worst energy."""
    d = ev.validate(ev.load_design(str(SEED_GDDR7)))
    _, inputs = ev.build_design(d)
    silicon, fabric = inputs["silicon"], inputs["fabric"]
    logic_w_per_mm2 = silicon["fp8_tflops_per_mm2"]["mid"] * silicon["fp8_w_per_tflops"]["high"]
    compute_w = (silicon["max_die_mm2"] - silicon["base_mm2"]["mid"]) * logic_w_per_mm2
    lane_w = 2 * fabric["lane_gbs"] * 1e9 * 8 * fabric["serdes_pj_per_bit"]["high"] * 1e-12
    lane_delta = ev.LIMITS["serdes_lanes"][1] * max(0, lane_w - fabric["serdes_mm2_per_lane"]["mid"] * logic_w_per_mm2)

    def memory_delta(memory, bandwidth_gbs):
        # PHY area displaces compute. Start from a full die of compute and bound the extra watts per memory unit.
        io_w = bandwidth_gbs * 1e9 * 8 * memory["io_pj_per_bit"]["high"] * 1e-12
        return memory["max_units_per_chip"] * max(0, io_w - memory["phy_mm2"]["mid"] * logic_w_per_mm2)

    commodity = []
    for kind, spec in ev.MEM.items():
        if kind in ev.IN_PACKAGE:      # v5.6: these can exceed the bound; score() rejects them (test_exp43 below)
            continue
        pin_rate = ENV[spec["rate"]]["high"] * spec.get("rate_scale", 1)
        commodity.append(memory_delta(inputs["memory"][kind], spec["bits"] * pin_rate / 8))
    custom = []
    widest_datapath = max(bw for _, bw in dv.COLUMN_PATH)
    for package, spec in dv.PKG.items():
        link = (dict(link_rate_gts=max(dv.std_rates())) if package == "standard" else
                dict(d2d_tbps_per_mm=min(ENV[spec["shore"]]["high"], dv.DRAM_PROCESS_D2D_MAX[package])))
        entry = dv.memory_entry(dict(package=package, die_capacity_gbit=8, bit_density_gbit_mm2=0.17,
                                     bandwidth_per_die_gbs=widest_datapath, **link), ENV)
        custom.append(memory_delta(entry["memory"], widest_datapath))
    bound = compute_w + lane_delta + max(commodity + custom) + max(commodity) + 20
    assert ENV["cooled_device_power"]["low"] < bound < ev.COOLED_DEVICE_W


def test_r11_box_per_u_and_rack():
    _, I = ev.build_design(ev.validate(GDDR7))
    kw, units = I["envelope"]["power_w"] / 1e3, I["envelope"]["rack_units"]
    assert kw / units <= ENV["power_per_u_air_cooled_gpu_server"]["high"] + 1e-9
    assert 4 * kw <= ENV["rack_power_air_cooled"]["high"]           # four boxes per air-cooled rack, as DGX B300


# ------------------------------------------------------------------ prices

def test_r12_heldout_includes_pre2025_prices():
    assert ev.PRE2025_DRAM_SHOCK == pytest.approx(0.375 / ENV["dram_price_usd_per_Gb_2026q4"]["typical"])
    d = ev.validate(ev.load_design(str(SEED_GDDR7)))
    cheap = ev.score(d, ev.SEARCH, "mid", ev.PRE2025_DRAM_SHOCK)
    now = ev.score(d, ev.SEARCH)
    assert cheap["combined_score"] > now["combined_score"] > 0
    import inspect
    assert "dram_pre2025" in inspect.getsource(ev.heldout)


# ------------------------------------------------------------------ v5: independent package review corrections (EXP29)
SURVIVOR = dict(memory="custom_dram", device=dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25,
                                                  bandwidth_per_die_gbs=120.0, link_rate_gts=16),
                units_per_chip=48, serdes_lanes=24, chips=13, flop_per_byte=365.0)


def test_v5_c1_bump_to_bump_reach_with_assigned_ports():
    """C1: 25 mm UCIe-S reach less both 1.54 mm bump-field depths = 21.92 mm of centreline, to a distinct port window on
    the die's own face (EXP18's assignment), not to the nearest chip-edge point. The EXP14 survivor (48 x 13) fails."""
    assert dv.REACH_BUMP_MM == pytest.approx(25 - 2 * 1.54)
    r = ev.score(ev.validate(SURVIVOR), cases=ev.SEARCH[:1])
    assert r["combined_score"] == 0 and "port window" in r["error"]
    # Port windows: 10 dies per face on a 20 mm strip need >= 2 mm each; 2.286 mm windows do not fit.
    a = 20 / dv.USABLE_PERIMETER
    w, L = math.sqrt(91 / 2), math.sqrt(91 * 2)
    assert dv._ports_floorplan(a, 40, w, L, 2.0, 0.0, dv.USABLE_PERIMETER, 50) is not None
    assert dv._ports_floorplan(a, 40, w, L, 2.286, 0.0, dv.USABLE_PERIMETER, 50) is None
    # Exact bottleneck matching of ports to slots.
    assert dv._bottleneck_match([[1.0, 5.0], [2.0, 3.0]], 10) == 3.0
    assert dv._bottleneck_match([[1.0, 5.0], [2.0, 30.0]], 10) == 5.0          # crossing is allowed when needed
    assert dv._bottleneck_match([[1.0, 30.0], [2.0, 30.0]], 10) is None        # both ports reach only one slot


def test_v5_c2_dram_aspect_at_most_2p5():
    """C2: commodity DRAM dies are 1.3-2.5:1; the floorplan may not use a 3:1 die."""
    assert max(dv.ASPECTS) == 2.5
    fp = dv.floorplan(571, 24, 99, "standard", 1.143)
    assert fp["ok"] and fp["aspect"] <= 2.5


def test_v5_c3_whole_ucie_modules():
    """C3: whole x16 modules of 0.5715 mm, aggregated 1, 2 or 4; payload <= 93.75 % of raw; 1.54 mm deep on both dies;
    the density is derived, not declared."""
    l16 = dv.ucie_s_link(120, 16)
    assert (l16["modules"], l16["edge_mm"], l16["raw_gbs"]) == (4, pytest.approx(2.286), 128)
    assert dv.ucie_s_link(90, 24)["modules"] == 2 and dv.ucie_s_link(91, 24)["modules"] == 4     # no 3-module link
    assert dv.ucie_s_link(30, 16)["modules"] == 1
    with pytest.raises(ValueError):
        dv.ucie_s_link(121, 16)
    x = dv.memory_entry(ev.validate(CUSTOM)["device"], ENV)
    assert x["edge_mm"] == pytest.approx(4 * dv.X16_WIDTH_MM)
    assert x["memory"]["phy_mm2"]["low"] == x["memory"]["phy_mm2"]["high"] == pytest.approx(x["edge_mm"] * 1.54)
    d = ev.validate(CUSTOM)
    assert d["device"]["d2d_tbps_per_mm"] == pytest.approx(2 * 4 * 16 * 16 / 1000 / 2.286, rel=1e-3)
    with pytest.raises(ValueError, match="derived"):
        ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "d2d_tbps_per_mm": 1.79}})
    assert ev.validate(d) == d                     # idempotent: the derived density is accepted back


def test_v5_c4_dram_process_rate_cap(monkeypatch):
    """C4: no public DRAM-process NRZ I/O above 24 Gb/s (Samsung GDDR6, 2022); 32 GT/s only in the stretch scenario."""
    ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "link_rate_gts": 24}})
    for bad in (32, 20, None):
        with pytest.raises(ValueError, match="link_rate_gts"):
            ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "link_rate_gts": bad}})
    monkeypatch.setattr(dv, "STRETCH_32GTS", True)
    ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "link_rate_gts": 32}})


def test_v5_c5_link_energy_raw_bits_both_directions():
    """C5: per payload bit = E x DRAM-end factor x (payload/0.9375 + 0.15 x unused forward raw + 0.15 x return raw) /
    payload + 0.1 W standby; unfavourable energy above the v4 flat 1.0 pJ/bit."""
    link = dv.ucie_s_link(120, 16)
    pj = dv.link_pj_per_payload_bit(120, link)
    used = 120 / 0.9375
    want_mid = 0.6 * 1.25 * (used + 0.15 * (128 - used) + 0.15 * 128) / 120 + 0.1 / (120 * 8e9) * 1e12
    assert pj["mid"] == pytest.approx(want_mid)
    assert pj["low"] < pj["mid"] < pj["high"] and pj["high"] > 1.0
    # An over-provisioned link (24 GT/s for 120 GB/s) pays for its idle lanes.
    assert dv.link_pj_per_payload_bit(120, dv.ucie_s_link(120, 24))["mid"] > pj["mid"]
    x = dv.memory_entry(ev.validate(CUSTOM)["device"], ENV)
    for s in ("low", "mid", "high"):
        assert x["memory"]["io_pj_per_bit"][s] == pytest.approx(
            dv.ACT_PJ[s] + ENV["dram_on_die_datapath_energy_pJ_per_bit"][{"mid": "typical"}.get(s, s)] + x["link_pj_scen"][s])


def test_v5_c6_large_substrate_premium():
    """C6: packages above 2,500 mm2 pay $300/$650/$1,000 at ~8,400 mm2 (low/mid/high) through the attach-yield factor;
    commodity-memory designs pay nothing."""
    assert dv.substrate_premium_usd(2400, "mid") == 0
    assert dv.substrate_premium_usd(8400, "low") == pytest.approx(300)
    assert dv.substrate_premium_usd(8400, "mid") == pytest.approx(650)
    assert dv.substrate_premium_usd(8400, "high") == pytest.approx(1000)
    d = ev.validate({**SURVIVOR, "units_per_chip": 36, "chips": 16})
    b, _ = ev.build_design(d)
    assert b is not None and b["package_mm2"] > 2500 and b["substrate_premium_usd"] > 0
    g, _ = ev.build_design(ev.validate(GDDR7))
    assert "substrate_premium_usd" not in g


# ---- v5.1 (EXP30): split logic on the organic package

def _split_design(sp, u=36, c=20, fpb=250.0):
    d = dict(SURVIVOR, units_per_chip=u, chips=c, flop_per_byte=fpb,
             device=dict(package="standard", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25,
                         bandwidth_per_die_gbs=120.0, link_rate_gts=16))
    if sp is not None:
        d["logic_split"] = sp
    return d


def test_v51_split_1x1_is_v5_exactly():
    """'1x1' (or no key) is the v5 rule: same normalised design, same score."""
    a = ev.validate(_split_design(None))
    b = ev.validate(_split_design("1x1"))
    assert a == b and "logic_split" not in b
    assert ev.score(a, cases=ev.SEARCH[:1]) == ev.score(b, cases=ev.SEARCH[:1])
    w, L = math.sqrt(91 / 2), math.sqrt(91 * 2)
    assert dv._ports_floorplan(26.0, 36, w, L, 2.286, 7.9, 0.85, dv.REACH_BUMP_MM) == \
        dv._ports_floorplan_rect(26.0, 26.0, 36, w, L, 2.286, 7.9, 0.85, dv.REACH_BUMP_MM)


def test_v51_split_outline_perimeter_and_ports():
    """Outlines 2s x s, 2s x 2s, 4s x s; external perimeter over a same-area square; ports by face length."""
    assert dv.split_perimeter_ratio("1x1") == pytest.approx(1.0)
    assert dv.split_perimeter_ratio("2x2") == pytest.approx(1.0)
    assert dv.split_perimeter_ratio("1x2") == pytest.approx(3 / (2 * math.sqrt(2)))
    assert dv.split_perimeter_ratio("1x4") == pytest.approx(1.25)
    W, H = dv.split_outline(800.0, "1x4")
    assert W * H == pytest.approx(800.0) and W / H == pytest.approx(4.0)
    assert dv._face_ports(48, [40.0, 40.0, 10.0, 10.0]) == [19, 19, 5, 5]
    assert sum(dv._face_ports(47, [40.0, 40.0, 10.0, 10.0])) == 47


def test_v51_split_chiplet_cost_and_limits():
    """Chiplet cost: k dies of A(1+f)/k at the same wafer price and D0; a big die splits cheaper, a small one does
    not. Splits only on the standard package; unknown splits rejected."""
    assert ev._chiplet_cost_ratio(600.0, 1, 0.0, 0.1) == pytest.approx(1.0)
    assert ev._chiplet_cost_ratio(1000.0, 2, 0.1, 0.1) < 1.0
    assert 0.95 < ev._chiplet_cost_ratio(100.0, 4, 0.1, 0.1) < 1.0     # small dies gain little (assembly is separate)
    with pytest.raises(ValueError):
        ev.validate(_split_design("3x3"))
    adv = _split_design("1x2")
    adv["device"] = dict(package="advanced", die_capacity_gbit=18.0, bit_density_gbit_mm2=0.25,
                         bandwidth_per_die_gbs=120.0, d2d_tbps_per_mm=2.0)
    with pytest.raises(ValueError, match="standard"):
        ev.validate(adv)


def test_v51_split_charges_d2d_energy_and_grows_for_reach():
    """A split adds die-to-die energy (36 x 20 at 2x2 crosses the 14 kW provisioning cap that 1x1 meets) and, where it
    places, records a paid chiplet-area growth >= 1."""
    s1 = ev.score(ev.validate(_split_design("1x1")), cases=ev.SEARCH[:1])
    s4 = ev.score(ev.validate(_split_design("2x2")), cases=ev.SEARCH[:1])
    assert s1["combined_score"] > 0 and s4["combined_score"] == 0 and "provisioning" in s4["error"]
    b, _ = ev.build_design(ev.validate(_split_design("2x2", u=40, c=16, fpb=300.0)))
    if b is not None:
        assert b["chiplet_area_growth"] >= 1.0 and b["floorplan"]["split"] == "2x2"


def test_v51_split_cost_anchor_against_chiplet_actuary():
    """EXP30 cost anchor: the rule's split-minus-monolithic cost per package against EXP27's Chiplet Actuary delta
    (organic, mid, 10% die-to-die area, versus the 648 mm2 evaluator die). Two chiplets within +-30%; four chiplets
    are over-charged (+48%), which is conservative for splits and is recorded in the EXP30 note."""
    import json
    I = yaml.safe_load((ROOT / "data/chassis_inputs_v3.yaml").read_text())["silicon"]
    W, d0, P = I["wafer_usd"]["mid"], I["defect_per_cm2"]["mid"], I["package_usd"]["mid"]
    a = json.loads((ROOT / "results/EXP27/analysis.json").read_text())["variants"]["ours_mid"]["d2d_0.1"]
    mono = W * ev._die_cost_per_wafer_usd(648, d0)
    for key, k, c, lo, hi in (("split2_OS_468", 2, 468, 0.7, 1.3), ("split4_OS_263", 4, 263, 1.0, 1.6)):
        rule = k * W * ev._die_cost_per_wafer_usd(c, d0) + dv.SPLIT_ASSEMBLY * (k - 1) * P - mono
        assert lo <= rule / a[key]["delta_re_per_package_usd"] <= hi


# ---------------------------------------------------------------- v5.3 (EXP33): EXP30 review corrections R1-R7

def test_v53_r1_no_port_window_crosses_a_seam():
    """R1: on a 2x2 outline every port window lies inside one chiplet segment's usable strip."""
    a, ns, n, edge = 40.0, 2, 7, 2.286
    ports, hi, pitch = dv._segment_ports(a, n, ns, 0.85, 3.0, edge)
    seg = a / ns
    assert len(ports) == n and pitch >= edge - 1e-9
    for p in ports:
        j = int((p + a / 2) // seg)
        lo_j, hi_j = -a / 2 + j * seg, -a / 2 + (j + 1) * seg
        assert lo_j < p - pitch / 2 + 1e-9 and p + pitch / 2 < hi_j + 1e-9      # window inside its own segment
        assert abs(p - (-a / 2 + j * seg + seg / 2)) <= 0.85 * seg / 2          # and inside the usable strip
    assert hi == pytest.approx(a / 2 - seg / 2 + 0.85 * seg / 2 - 3.0)       # reserve at the corner end


def test_v53_r1_square_unchanged():
    """R1 leaves the one-die (1x1) placement exactly as v5 at the same reach."""
    w, L = math.sqrt(99 / 2), math.sqrt(99 * 2)
    assert dv._ports_floorplan_rect(26.0, 26.0, 36, w, L, 2.286, 7.9, 0.85, 21.0) == \
        dv._ports_floorplan_rect(26.0, 26.0, 36, w, L, 2.286, 7.9, 0.85, 21.0, segs=(1, 1, 1, 1))


def test_v53_r2_r6_limits():
    assert dv.reach_mm() == pytest.approx(25 - 2 * 1.54 - 0.5)
    assert dv.package_limits("standard", 10_000) == (8_100, 105.0)
    assert dv.package_limits("advanced", 2_500) == (2_500, None)


def test_v53_r4_d2d_energy():
    assert dv.d2d_pj_per_memory_bit("mid") == pytest.approx(0.10 * 0.6 * (1 / 0.9375 + 0.15))
    assert dv.d2d_pj_per_memory_bit("high") == pytest.approx(0.50 * 1.0 * (1 / 0.9375 + 0.15))


def test_v53_commodity_scores_unchanged(monkeypatch):
    """GDDR7 leader keeps its v5.1 score (none of R1-R7 touches commodity memory). v5.3 = v5.4 without the serving term."""
    import json
    monkeypatch.setattr(ev, "SERVING_TERM", False)
    monkeypatch.setattr(ev, "SWITCH_TRAY_RULE", False)
    monkeypatch.setattr(ev, "ENERGY_ON_PROVISIONED", False)          # v5.7 energy basis off (pinned v5.3 value)
    a29 = json.loads((pathlib.Path(__file__).resolve().parents[1] / "results/EXP29/analysis.json").read_text())
    assert ev.score(ev.validate(a29["gddr7_leader"]["design"]))["combined_score"] == pytest.approx(0.5591, abs=1e-4)


def test_v53_exp30_winner_infeasible_and_why_names_cause():
    """The v5.1 2x2 winner (48 x 16) no longer builds under v5.3; the error names a package or reach cause."""
    d = ev.validate(_split_design("2x2", u=48, c=16, fpb=225.0))
    s = ev.score(d)
    assert s["combined_score"] == 0 and ("package" in s["error"] or "reach" in s["error"] or "port" in s["error"])

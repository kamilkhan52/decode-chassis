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

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENV_RAW = yaml.safe_load((ROOT / "data" / "tech_envelope.yaml").read_text())
ENV = ev.envelope()
GDDR7 = dict(memory="gddr7", pin_rate_gbps=30.0, units_per_chip=16, capacity_gb_per_unit=2, flop_per_byte=500,
             serdes_lanes=8, chips=32)
CUSTOM = dict(memory="custom_dram", device=dict(package="standard", die_capacity_gbit=16, bit_density_gbit_mm2=0.25,
                                                bandwidth_per_die_gbs=120.0, d2d_tbps_per_mm=0.9),
              units_per_chip=24, flop_per_byte=300, serdes_lanes=16, chips=20)
SEED_GDDR7 = ROOT / "search" / "seeds" / "exp14" / "gddr7_exp10_best.py"       # feasible, scores > 0

# A distinctive fragment of each evaluator_rules line -> the test(s) that cover it ("n/a: reason" where the design
# language has no such part; the n/a reasons are themselves pinned by tests below).
RULES = {
    "In-envelope test": ["test_r01_device_parameters_inside_envelope", "test_r01_commodity_pin_rates_inside_envelope"],
    "High Bandwidth Flash": ["test_r02_null_bounded_entries_unavailable"],
    "Do not let a design set coupled quantities": ["test_r00_design_cannot_declare_derived_quantities"],
    "HBM stack bandwidth": ["test_r03_no_hbm_part_and_hbm_class_die_within_stack_share"],
    "Stack capacity": ["test_r04_custom_die_is_one_flat_die"],
    "DRAM internal bandwidth per die": ["test_r05_activation_limit", "test_r05_column_path_by_density",
                                        "test_r05_internal_to_pin_ratio_cannot_bind"],
    "NAND deliverable bandwidth": ["test_r06_r10_no_nand_in_design_language"],
    "Near-bank compute": ["test_r07_no_near_bank_compute"],
    "Logic placed on a DRAM die": ["test_r08_dram_process_link_density_cap"],
    "Any off-die memory interface consumes die edge": ["test_r09_shoreline_fits_usable_perimeter",
                                                       "test_r09_pad_limited_die_is_priced_at_grown_area",
                                                       "test_r09_floorplan_ring0_excludes_serdes_edge"],
    "Streaming weights or live KV from NAND": ["test_r06_r10_no_nand_in_design_language"],
    "Power: module or package power": ["test_r11_package_power_guard", "test_r11_language_cannot_exceed_liquid_ceiling",
                                       "test_r11_box_per_u_and_rack"],
    "Prices are 2026-Q4 values": ["test_r12_heldout_includes_pre2025_prices"],
}


def test_every_rule_is_covered():
    lines = ENV_RAW["meta"]["evaluator_rules"]
    for line in lines:
        hits = [k for k in RULES if k in line]
        assert len(hits) == 1, f"envelope rule without exactly one RULES entry: {line[:90]!r}"
    names = {n for v in RULES.values() for n in v}
    defined = {k for k in globals() if k.startswith("test_r")}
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
    hi = ENV["dram_activation_limited_bandwidth_per_die_GBps"]["high"]
    with pytest.raises(ValueError):
        ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "bit_density_gbit_mm2": 0.18,
                                          "bandwidth_per_die_gbs": hi + 1}})


@pytest.mark.parametrize("dens,limit", [(0.17, 150.0), (0.198, 150.0), (0.2, 120.0), (0.25, 120.0), (0.3, 51.2),
                                        (0.565, 51.2)])
def test_r05_column_path_by_density(dens, limit):
    dev = {**CUSTOM["device"], "bit_density_gbit_mm2": dens}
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
    adv = {**CUSTOM, "device": {**CUSTOM["device"], "package": "advanced"}, "units_per_chip": 4}
    ev.validate({**adv, "device": {**adv["device"], "d2d_tbps_per_mm": 3.2}})
    with pytest.raises(ValueError, match="DRAM-process"):
        ev.validate({**adv, "device": {**adv["device"], "d2d_tbps_per_mm": 5.27}})
    # The standard package's whole sourced range is below the cap (GDDR7 dies drive 30+ Gb/s per pin on DRAM processes).
    ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "d2d_tbps_per_mm": ENV["d2d_shoreline_standard_package"]["high"]}})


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
    # 4 dies of 162 mm2 (12.7 mm square) around an 11 mm logic die on an interposer: 4 slots without SerDes, 3 with.
    assert dv.floorplan(122, 4, 162, "advanced", 2.0)["ok"]
    assert not dv.floorplan(122, 4, 162, "advanced", 2.0, reserved_edge_mm=7.9)["ok"]
    d = ev.validate(CUSTOM)
    _, I = ev.build_design(d)
    assert ev._reserved_edge(d, I, "mid") == pytest.approx(16 * I["fabric"]["serdes_shoreline_mm"]["mid"])
    assert ev._reserved_edge({**d, "chips": 1}, I, "mid") == 0.0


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
    """Pins why the 1,400 W guard does not bind today. In the provisioning setting (mid areas, unfavourable energy) the
    upper bound is a whole 800 mm2 die of compute, 64 lanes and the most memory power a chip can carry (64 custom dies at
    150 GB/s, which exceeds 16 GDDR7 devices): about 1,330 W. (Mixing the densest compute with the worst energy would
    reach about 1,450 W, which no scored setting does.) The 1,000 W air ceiling could bind; tools/envelope_rule_audit.py
    reports it, and no seed or EXP14 design comes near (max 564 W)."""
    d = ev.validate(ev.load_design(str(SEED_GDDR7)))
    _, I = ev.build_design(d)
    S, F = I["silicon"], I["fabric"]
    comp = (S["max_die_mm2"] - S["base_mm2"]["mid"]) * S["fp8_tflops_per_mm2"]["mid"] * S["fp8_w_per_tflops"]["high"]
    lanes = 64 * 2 * F["lane_gbs"] * 1e9 * 8 * F["serdes_pj_per_bit"]["high"] * 1e-12
    x = dv.memory_entry(dict(package="standard", die_capacity_gbit=8, bit_density_gbit_mm2=0.17,
                             bandwidth_per_die_gbs=150, d2d_tbps_per_mm=1.79), ENV)
    mem = max(64 * 150e9 * 8 * x["memory"]["io_pj_per_bit"]["high"],
              16 * 120e9 * 8 * I["memory"]["gddr7"]["io_pj_per_bit"]["high"]) * 1e-12
    bound = comp + lanes + mem + 20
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

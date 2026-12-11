"""Chassis inputs v3 must sit inside the sourced technology envelope (Plan 3.5, data/tech_envelope.yaml).

Each row maps a chassis input (all three scenario values) to an envelope entry. A change to either file that pushes an
input outside its sourced bounds fails here.
"""
import pathlib

import pytest
import yaml

from model.chassis import load_inputs

ROOT = pathlib.Path(__file__).resolve().parents[1]
ENV = {e["name"]: e for sec, rows in yaml.safe_load((ROOT / "data" / "tech_envelope.yaml").read_text()).items()
       if sec != "meta" for e in rows}
V3 = load_inputs(3)

# (path in chassis inputs, envelope entry, scale from input unit to envelope unit)
MAP = [
    (("silicon", "fp8_w_per_tflops"), "fp8_energy_per_flop_compute_only", 1.0),
    (("fabric", "serdes_pj_per_bit"), "serdes_lr_energy", 1.0),
    (("fabric", "serdes_mm2_per_lane"), "serdes_112g_area_per_lane", 1.0),
    (("fabric", "serdes_shoreline_mm"), "serdes_lr_shoreline_per_lane", 1.0),
    (("memory", "lpddr5x", "shoreline_mm"), "lpddr_phy_shoreline_mm_per_x16", 1.0),
    (("memory", "lpddr5x", "phy_mm2"), "lpddr_phy_area_mm2_per_x16", 1.0),
    (("memory", "gddr7", "shoreline_mm"), "gddr7_phy_shoreline_mm_per_x32", 1.0),
    (("memory", "gddr7", "phy_mm2"), "gddr7_phy_area_mm2_per_x32", 1.0),
    (("memory", "ddr5_rdimm", "io_pj_per_bit"), "ddr5_subsystem_energy", 1.0),
]


def _get(d, path):
    for k in path:
        d = d[k]
    return d


@pytest.mark.parametrize("path,name,scale", MAP, ids=[m[1] for m in MAP])
def test_v3_input_inside_envelope(path, name, scale):
    x, e = _get(V3, path), ENV[name]
    vals = [x[k] for k in ("low", "mid", "high")] if isinstance(x, dict) else [x]
    for v in vals:
        assert e["low"] - 1e-9 <= v * scale <= e["high"] + 1e-9, (path, v, e["low"], e["high"])


def test_gddr7_rate_is_shipping():
    rate = V3["memory"]["gddr7"]["unit_gbs"] * 8 / 32
    assert ENV["gddr7_pin_rate"]["low"] <= rate <= ENV["gddr7_pin_rate"]["high"]


def test_lpddr5x_rate_inside_envelope():
    rate = V3["memory"]["lpddr5x"]["unit_gbs"] * 8 / 16
    assert ENV["lpddr5x_pin_rate"]["low"] <= rate <= ENV["lpddr5x_pin_rate"]["high"]


def test_compute_density_favourable_end_within_demonstrated():
    d = V3["silicon"]["fp8_tflops_per_mm2"]
    assert d["low"] >= d["mid"] >= d["high"]          # scenario keys: low = favourable = denser
    assert d["low"] <= ENV["fp8_dense_tflops_per_mm2"]["high"]


def test_die_and_power_limits():
    assert V3["silicon"]["max_die_mm2"] <= ENV["max_die_area"]["low"]
    kw_per_u = V3["envelope"]["power_w"] / V3["envelope"]["rack_units"] / 1e3
    assert kw_per_u <= ENV["power_per_u_air_cooled_gpu_server"]["high"]


def test_scenario_keys_low_is_favourable():
    """For every cost/energy/area input, 'low' must not be worse for the chassis than 'high'."""
    more_is_better = {("envelope", "board_m2_per_u"), ("silicon", "fp8_tflops_per_mm2")}

    def walk(d, path=()):
        for k, v in d.items():
            if isinstance(v, dict) and "mid" in v and "low" in v:
                yield path + (k,), v
            elif isinstance(v, dict):
                yield from walk(v, path + (k,))
    for path, v in walk(V3):
        if path in more_is_better or path[-1] == "attach_yield":      # a yield: favourable = higher (EXP43)
            assert v["low"] >= v["high"], path
        else:
            assert v["low"] <= v["high"], path


def test_gddr7_price_inside_envelope_note():
    """dram_price_usd_per_Gb_2026q4's bounds are for commodity DDR5/HBM; its note gives GDDR7 1.25-2.9 $/Gb."""
    assert "GDDR7 1.25-2.9" in ENV["dram_price_usd_per_Gb_2026q4"]["note"]
    for v in (V3["memory"]["gddr7"]["usd_per_gb"][k] for k in ("low", "mid", "high")):
        assert 1.25 - 1e-9 <= v / 8 <= 2.9 + 1e-9

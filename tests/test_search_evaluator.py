"""S1 evaluator guards: sandbox, envelope, hard limits, and a positive score for a feasible seed."""
import pathlib

import pytest

from search import evaluator as ev

ROOT = pathlib.Path(__file__).resolve().parents[1]
GOOD = dict(memory="gddr7", pin_rate_gbps=30.0, units_per_chip=16, capacity_gb_per_unit=2, flop_per_byte=500,
            serdes_lanes=8, chips=32)


def _prog(tmp_path, body):
    p = tmp_path / "cand.py"
    p.write_text(body)
    return str(p)


@pytest.mark.parametrize("bad", ["import os\ndef design():\n    return {}\n",
                                 "def design():\n    return open('/etc/passwd').read()\n",
                                 "def design():\n    return __import__('os').getcwd()\n",
                                 "def design():\n    return eval('1')\n"])
def test_sandbox_rejects(tmp_path, bad):
    r = ev.evaluate(_prog(tmp_path, bad))
    assert r["combined_score"] == 0.0 and "forbidden" in r["error"]


@pytest.mark.parametrize("change", [dict(pin_rate_gbps=32.0),          # sampling only, outside the base envelope
                                    dict(capacity_gb_per_unit=5),       # not a buildable device
                                    dict(memory="hbm9"),
                                    dict(chips=1000), dict(flop_per_byte=5000), dict(units_per_chip=2.5)])
def test_validate_rejects(change):
    with pytest.raises((ValueError, KeyError)):
        ev.validate({**GOOD, **change})


def test_hard_limit_reported():
    r = ev.score(ev.validate({**GOOD, "units_per_chip": 12, "chips": 48}))   # 14.7 kW with v3 compute energy
    assert r["combined_score"] == 0.0 and "power" in r["error"]


def test_units_limit_reported():
    r = ev.score(ev.validate({**GOOD, "units_per_chip": 20}))
    assert r["combined_score"] == 0.0 and "units_per_chip" in r["error"]


def test_seed_scores_positive():
    r = ev.evaluate(str(ROOT / "search" / "seeds" / "gddr7_chassis.py"))
    assert 0.1 < r["combined_score"] < 5 and 0 <= r["capacity_bin"] <= 1 and 0 <= r["cost_bw_bin"] <= 1


CUSTOM = dict(memory="custom_dram", device=dict(package="standard", die_capacity_gbit=24, bit_density_gbit_mm2=0.431,
                                                bandwidth_per_die_gbs=51.2, link_rate_gts=16),
              units_per_chip=16, flop_per_byte=200, serdes_lanes=8, chips=24)   # v2: meets the provisioning rule


@pytest.mark.parametrize("change", [dict(bandwidth_per_die_gbs=500),     # above the activation-limited ceiling
                                    dict(bandwidth_per_die_gbs=60),      # v4: above a DDR5-class column path
                                    dict(bit_density_gbit_mm2=0.25, bandwidth_per_die_gbs=130),   # above GDDR7-class
                                    dict(bit_density_gbit_mm2=0.16, bandwidth_per_die_gbs=100),   # below HBM density
                                    dict(d2d_tbps_per_mm=0.9),           # v5: derived on the standard package
                                    dict(link_rate_gts=32),              # v5: no DRAM-process NRZ precedent above 24
                                    dict(bit_density_gbit_mm2=0.7), dict(die_capacity_gbit=64),
                                    dict(package="hybrid"),
                                    dict(die_capacity_gbit=8, bandwidth_per_die_gbs=150, link_rate_gts=16, bit_density_gbit_mm2=0.19)])  # above 4 modules at 16 GT/s
def test_custom_device_rejects(change):
    with pytest.raises((ValueError, KeyError)):
        ev.validate({**CUSTOM, "device": {**CUSTOM["device"], **change}})


def test_custom_device_scores_and_prices_area():
    from search.device import memory_entry
    d = ev.validate(CUSTOM)
    x = memory_entry(d["device"], ev.envelope())
    # denser die -> cheaper per GB; the die-to-die PHY adds area and therefore cost
    d2 = ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "bit_density_gbit_mm2": 0.3}})
    assert memory_entry(d2["device"], ev.envelope())["memory"]["usd_per_gb"]["mid"] > x["memory"]["usd_per_gb"]["mid"]
    assert ev.score(d)["combined_score"] > 0


def test_advanced_package_area_limit():
    adv = {k: v for k, v in CUSTOM["device"].items() if k != "link_rate_gts"}
    d = ev.validate({**CUSTOM, "device": {**adv, "package": "advanced", "d2d_tbps_per_mm": 3.2},
                     "units_per_chip": 48, "flop_per_byte": 120, "chips": 8})
    r = ev.score(d)
    assert r["combined_score"] == 0.0 and "package area" in r["error"]


# ---- evaluator v2 (2026-12-05, session 7)
V1_GDDR7 = dict(GOOD)        # EXP05's GDDR7 seed: 12.7 kW at mid inputs, 16.8 kW with unfavourable energy inputs


def test_provisioning_rule_rejects_and_reports():
    d = ev.validate(V1_GDDR7)
    r = ev.score(d)
    assert r["combined_score"] == 0.0 and "provisioning" in r["error"]
    assert r["power_kw"] < 14 < r["power_kw_provisioned"]
    assert ev.score(d, ev.SEARCH_V1, provisioning=False)["combined_score"] > 0


def test_energy_setter_moves_only_energy():
    d = ev.validate(V1_GDDR7)
    b_mid, _ = ev.build_design(d)
    b_e, _ = ev.build_design(d, energy_scen="high", uncapped=True)
    assert b_e["power_w"] > 1.2 * b_mid["power_w"]
    assert b_e["parts"]["memory"] == b_mid["parts"]["memory"] and b_e["parts"]["chips"] == b_mid["parts"]["chips"]


def test_v2_search_set_has_long_context_and_launch_day_hurts():
    d = ev.validate(ev.load_design(str(ROOT / "search" / "seeds" / "gddr7_chassis.py")))
    r = ev.score(d)
    assert r["combined_score"] > 0 and "ratio_deepseek_v32_35_128k" in r
    r_ld = ev.score(d, eta_attn=ev.LAUNCH_DAY_ETA_ATTN[0])
    assert r_ld["ratio_deepseek_v32_35_128k"] < r["ratio_deepseek_v32_35_128k"]


def test_all_seeds_meet_provisioning_rule():
    for p in sorted((ROOT / "search" / "seeds").glob("*.py")) + sorted((ROOT / "search" / "seeds" / "two_memory").glob("*.py")):
        r = ev.evaluate(str(p))
        assert r["combined_score"] > 0, (p.name, r.get("error"))


def test_column_path_limit_v4():
    """Evaluator v4: per-die bandwidth is capped by the column path, whose class follows the die's density."""
    from search.device import column_path_limit_gbs
    assert column_path_limit_gbs(0.565) == column_path_limit_gbs(0.431) == 51.2
    assert column_path_limit_gbs(0.25) == 120.0 and column_path_limit_gbs(0.198) == 150.0
    for dens, bw in ((0.431, 51.2), (0.25, 120.0), (0.19, 150.0)):
        ev.validate({**CUSTOM, "device": {**CUSTOM["device"], "bit_density_gbit_mm2": dens, "bandwidth_per_die_gbs": bw,
                                          "link_rate_gts": 24}})
    # EXP10's leading design (281 GB/s from a 0.565 Gb/mm2 die) is no longer admissible
    with pytest.raises(ValueError, match="column-path"):
        ev.validate(dict(memory="custom_dram", device=dict(package="standard", die_capacity_gbit=32,
                         bit_density_gbit_mm2=0.565, bandwidth_per_die_gbs=281.1, link_rate_gts=24),
                         units_per_chip=35, flop_per_byte=197, serdes_lanes=24, chips=12))


def test_floorplan_reach_v41():
    """Evaluator v4.1: DRAM dies must sit within the link's reach (UCIe-S 25 mm, UCIe-A 2 mm) in rings around the chip."""
    from search.device import floorplan
    ok = floorplan(500, 24, 130, "standard", 2.286)                    # v5: port windows, 21.92 mm bump to bump
    assert ok["ok"] and ok["rings"] == 2 and ok["side_mm"] < 100
    assert not floorplan(583, 48, 129, "standard", 2.286)["ok"]        # a third ring would sit beyond reach
    assert not floorplan(207, 32, 57, "advanced", 0.5)["ok"]           # an interposer reaches only the first ring
    assert floorplan(800, 8, 60, "advanced", 0.5)["ok"]

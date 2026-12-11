"""EXP43: evaluator v5.6 memory behind an interposer or fan-out package (HBM stacks, GDDR7 behind chiplets)."""
import pytest

from search import evaluator as ev



@pytest.fixture(autouse=True)
def _v56_perimeter(monkeypatch):
    """These tests pin v5.6 package rules (v5.7 adds the joint HBM + SerDes perimeter check, tests/test_v57_*)."""
    monkeypatch.setattr(ev, "JOINT_PERIMETER", False)


def _d(memory="hbm3e", **kw):
    d = dict(memory=memory, pin_rate_gbps=8.0, capacity_gb_per_unit=36, units_per_chip=8, serdes_lanes=16, chips=8,
             flop_per_byte=250.0)
    d.update(kw)
    return d


def _g(**kw):
    return _d("gddr7_fanout", **{**dict(pin_rate_gbps=28.0, capacity_gb_per_unit=4, units_per_chip=40, chips=12,
                                        flop_per_byte=323.0), **kw})


def test_hbm_bandwidth_is_width_times_rate():
    """Coupled rule: stack bandwidth = bus width x pin rate / 8; the design cannot set it."""
    b, _ = ev.build_design(ev.validate(_d()))
    assert b["bw_total_tbs"] == pytest.approx(8 * 8 * 1024 * 8.0 / 8 / 1e3)
    b4, _ = ev.build_design(ev.validate(_d("hbm4", units_per_chip=4)))
    assert b4["bw_total_tbs"] == pytest.approx(8 * 4 * 2048 * 8.0 / 8 / 1e3)


@pytest.mark.parametrize("bad", [dict(pin_rate_gbps=10.5), dict(pin_rate_gbps=5.0), dict(capacity_gb_per_unit=48),
                                 dict(logic_dies=3), dict(pin_rate_gbps=9.2)])
def test_hbm_envelope_rejections(bad):
    with pytest.raises(ValueError):
        ev.validate(_d(**bad))


def test_hbm_at_most_eight_stacks():
    assert ev.build_design(ev.validate(_d(units_per_chip=9)))[0] is None


def test_interposer_area_limit(monkeypatch):
    """Package area = 1.2 x (logic silicon + stacks) must fit the largest interposer in production (4,719 mm2)."""
    ok, _ = ev.build_design(ev.validate(_d("hbm4", units_per_chip=4, flop_per_byte=250.0, logic_dies=2)))
    assert ok is not None and ok["package_mm2"] <= 4719
    import model.chassis as Ch
    load = Ch.load_inputs

    def small(version=2):
        I = load(version)
        I["memory"]["hbm4"]["package"]["area_limit_mm2"] = ok["package_mm2"] - 1
        return I
    monkeypatch.setattr(Ch, "load_inputs", small)
    assert ev.build_design(ev.validate(_d("hbm4", units_per_chip=4, flop_per_byte=250.0, logic_dies=2)))[0] is None


def test_stacks_need_logic_perimeter():
    """Eight stacks need 88 mm of logic-die perimeter: a 150 FLOP/byte die of one stack's bandwidth class is too small."""
    assert ev.build_design(ev.validate(_d(units_per_chip=8, flop_per_byte=20.0, serdes_lanes=4)))[0] is None
    assert ev.build_design(ev.validate(_d(units_per_chip=8, flop_per_byte=250.0)))[0] is not None


def test_attach_yield_and_memory_margin_are_paid(monkeypatch):
    b, _ = ev.build_design(ev.validate(_d()))
    y = 0.9815 ** 9
    assert b["package_yield"] == pytest.approx(y)
    assert b["parts"]["memory"] == pytest.approx(8 * 288 * 15 / y / (1 - 0.5))
    monkeypatch.setattr(ev, "MEMORY_MARGIN", False)
    b2, _ = ev.build_design(ev.validate(_d()))
    assert b2["parts"]["memory"] == pytest.approx(8 * 288 * 15 / y)
    assert b2["parts"]["chips"] == pytest.approx(b["parts"]["chips"])


def test_hbm_module_cost_near_public_b200_estimate():
    """Epoch AI (2025-12-10): B200 manufacturing cost 5,700-7,300 USD (192 GB HBM3E, two dies). A same-memory build
    (8 x 24 GB, two logic dies) must land within +-30 % of 6,250 before any margin."""
    b, I = ev.build_design(ev.validate(_d(capacity_gb_per_unit=24, flop_per_byte=450.0, logic_dies=2)), uncapped=True)
    margin = I["silicon"]["silicon_margin"]["mid"]
    cost = (b["parts"]["chips"] + b["parts"]["memory"]) / 8 * (1 - margin)
    assert 0.7 * 6250 <= cost <= 1.3 * 6250, cost


def test_fanout_rate_cap_and_edge():
    with pytest.raises(ValueError):
        ev.validate(_g(pin_rate_gbps=30.0))
    b, _ = ev.build_design(ev.validate(_g()))
    assert b is not None and b["memory_edge_mm"] == pytest.approx(40 * 1.6)
    # 64 devices need 102 mm of edge plus SerDes: more than one reticle-limited die offers
    assert ev.build_design(ev.validate(_g(units_per_chip=64, chips=8)))[0] is None


def test_fanout_memory_is_at_cost_and_not_scrapped():
    b, _ = ev.build_design(ev.validate(_g()))
    assert b["parts"]["memory"] == pytest.approx(12 * 40 * 4 * 15)
    assert b["package_yield"] == pytest.approx(0.9815 ** 21)


def test_in_package_memory_not_a_second_memory():
    d = dict(memory="gddr7", pin_rate_gbps=30.0, capacity_gb_per_unit=4.0, units_per_chip=8, serdes_lanes=12, chips=32,
             flop_per_byte=300.0, second_memory=dict(memory="hbm3e", pin_rate_gbps=8.0, units_per_chip=1,
                                                     capacity_gb_per_unit=36))
    with pytest.raises(ValueError):
        ev.validate(d)


def test_logic_dies_only_for_in_package_memory():
    with pytest.raises(ValueError):
        ev.validate(dict(memory="gddr7", pin_rate_gbps=30.0, capacity_gb_per_unit=4.0, units_per_chip=16,
                         serdes_lanes=12, chips=32, flop_per_byte=323.0, logic_dies=2))


def test_package_power_rule_applies_to_in_package_memory():
    """In-package memory can describe a chip above 1,400 W; the per-package rule in score() must reject it."""
    r = ev.score(ev.validate(_d(flop_per_byte=450.0, logic_dies=2)))
    assert r["combined_score"] == 0 and "chip package" in r["error"]

import pytest

from model.arch import load_workloads, params, state_bytes_per_seq
from model.chassis import Design, build, chassis_params, evaluate


def test_envelope_rejects_oversized_box():
    assert build(Design("gddr7", 16, 2, 500, 32, 128), "mid") is None   # far beyond 14 kW


def test_cost_grows_with_chip_count():
    a = build(Design("gddr7", 16, 2, 120, 8, 16), "mid")
    b = build(Design("gddr7", 16, 2, 120, 8, 32), "mid")
    assert a and b and b["price_usd"] > a["price_usd"] and b["bw_total_tbs"] == pytest.approx(2 * a["bw_total_tbs"])


def test_gddr7_chip_bandwidth():
    b = build(Design("gddr7", 16, 2, 120, 8, 16), "mid")
    assert b["device"]["bw"] == pytest.approx(16 * 128e9)


def test_evaluate_meets_speed_target():
    b = build(Design("gddr7", 16, 3, 250, 16, 48), "mid")
    ev = evaluate(b, "deepseek_v3", "fp4", 8192, 1024, 1 / 35, chassis_params("mid"))
    assert ev is not None and ev["tpot_ms"] <= 1000 / 35 + 1e-6 and ev["tok_s"] > 0


def test_qwen35_state_size():
    m = load_workloads()["models"]["qwen35_397b"]
    # 45 linear layers x 64 value heads x 128 x 128 x 4 bytes = 188.7 MB per sequence
    assert state_bytes_per_seq(m) == pytest.approx(45 * 64 * 128 * 128 * 4)
    assert params(m).total / 1e9 == pytest.approx(397, rel=0.02)

import pytest

from model.memory_cost import table


def test_cost_identity_and_order():
    rows = {r["key"]: r for r in table()}
    hbm = rows["hbm3e_12h"]
    assert hbm["sweep_ms"] == pytest.approx(36)
    assert hbm["mid"] == pytest.approx(15 * 0.036)
    # RDIMMs are more expensive per GB/s than HBM even at their low price
    assert rows["rdimm_16gb"]["low"] > hbm["high"]

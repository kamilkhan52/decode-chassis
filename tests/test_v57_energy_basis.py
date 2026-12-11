"""Evaluator v5.7 (EXP43 adversarial review finding 3): the chassis pays energy and facility on its provisioned power,
as the B300 does on its 14 kW rating."""
import json
import pathlib

import pytest

from search import evaluator as ev



@pytest.fixture(autouse=True)
def _energy_only(monkeypatch):
    monkeypatch.setattr(ev, "JOINT_PERIMETER", False)          # isolate the energy rule from the perimeter rule


A = json.loads((pathlib.Path(__file__).resolve().parents[1] / "results/EXP43/analysis.json").read_text())


def test_flag_off_reproduces_v56(monkeypatch):
    monkeypatch.setattr(ev, "ENERGY_ON_PROVISIONED", False)
    assert ev.score(json.loads(json.dumps(A["routes"]["hbm3e"]["design"])))["combined_score"] == pytest.approx(0.9966, abs=1e-4)


def test_provisioned_basis_lowers_score_by_the_energy_share(monkeypatch):
    d = json.loads(json.dumps(A["routes"]["hbm3e"]["design"]))
    monkeypatch.setattr(ev, "ENERGY_ON_PROVISIONED", False)
    r0 = ev.score(d)
    monkeypatch.setattr(ev, "ENERGY_ON_PROVISIONED", True)
    r1 = ev.score(d)
    assert r1["power_kw_provisioned"] > r1["power_kw"]
    # every case's cost grows by the same amount, so the score falls by exactly the cost ratio
    c0 = r0["price_usd"] + r0["power_kw"] * ev.PER_KW_4YR
    c1 = r1["price_usd"] + r1["power_kw_provisioned"] * ev.PER_KW_4YR
    assert r1["combined_score"] == pytest.approx(r0["combined_score"] * c0 / c1, rel=2e-3)


def test_joint_perimeter_rejects_hbm3e_best(monkeypatch):
    """Finding 5: 8 stacks x 11 mm + 64 lanes x 0.33 mm (109 mm) exceed 0.85 of the ~701 mm2 die's perimeter (90 mm);
    four stacks and 32 lanes on the same die fit."""
    monkeypatch.setattr(ev, "JOINT_PERIMETER", True)
    d = json.loads(json.dumps(A["routes"]["hbm3e"]["design"]))
    assert ev.build_design(dict(d))[0] is None
    assert ev.build_design(dict(d, units_per_chip=4, serdes_lanes=32))[0] is not None

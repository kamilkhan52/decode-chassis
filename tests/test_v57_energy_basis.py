"""Evaluator v5.7 (EXP43 adversarial review finding 3): the chassis pays energy and facility on its provisioned power,
as the B300 does on its 14 kW rating."""
import json
import pathlib

import pytest

from search import evaluator as ev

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

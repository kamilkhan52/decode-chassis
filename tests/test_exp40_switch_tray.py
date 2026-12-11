"""EXP40 (a): evaluator v5.5 switch-tray rule."""
import copy
import json
import pathlib

import pytest

import model.chassis as Ch
from search import evaluator as ev

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_paid_lanes_and_trays():
    on, off = {"switch_tray_rule": True}, {}
    assert [Ch.paid_switch_lanes(n, off) for n in (128, 384, 768)] == [128, 384, 768]
    assert [Ch.extra_switch_trays(n, on) for n in (0, 256, 288, 289, 384, 576, 768)] == [0, 0, 0, 1, 1, 1, 2]
    assert [Ch.paid_switch_lanes(n, on) for n in (256, 288, 384, 768)] == [256, 288, 512, 768]



@pytest.fixture(autouse=True)
def _v55_energy_basis(monkeypatch):
    """These tests pin v5.5 values: chassis energy at its mid-input draw (v5.7 moved it to provisioned power)."""
    monkeypatch.setattr(ev, "ENERGY_ON_PROVISIONED", False)


def _leader(fam, fab="switch"):
    a = json.loads((ROOT / "results/EXP37/analysis.json").read_text())
    d = copy.deepcopy(a[fam][fab]["design"])
    if fab != "switch":
        d["fabric"] = fab
    return ev.validate(d)


def test_rule_off_reproduces_exp37(monkeypatch):
    monkeypatch.setattr(ev, "SWITCH_TRAY_RULE", False)
    assert ev.score(_leader("gddr7"))["combined_score"] == pytest.approx(0.5001, abs=1e-4)
    assert ev.score(_leader("custom_dram"))["combined_score"] == pytest.approx(0.5243, abs=1e-4)


def test_rule_on_charges_switched_384_lanes(monkeypatch):
    monkeypatch.setattr(ev, "SWITCH_TRAY_RULE", True)
    b, _ = ev.build_design(_leader("gddr7"))
    assert b["parts"]["fabric"] == pytest.approx(512 * 139)
    assert b["parts"]["mechanical"] == pytest.approx(5000 * 1.1)
    assert ev.score(_leader("gddr7"))["combined_score"] == pytest.approx(0.4575, abs=1e-4)


def test_rule_leaves_direct_fabrics(monkeypatch):
    for on in (False, True):
        monkeypatch.setattr(ev, "SWITCH_TRAY_RULE", on)
        assert ev.score(_leader("custom_dram", "torus2d"))["combined_score"] == pytest.approx(0.443, abs=1e-4)

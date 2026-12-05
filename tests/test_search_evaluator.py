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

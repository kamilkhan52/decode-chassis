"""G4 fidelity hook (EXP31): hashing, caching, admission and the EXP20 grouped-table construction."""
import json
import sys
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import fidelity as F  # noqa: E402
from search import evaluator as E  # noqa: E402


def _seed():
    a29 = json.loads((ROOT / "results/EXP29/analysis.json").read_text())
    return a29["gddr7_leader"]["design"]


def test_hash_ignores_key_order_and_tracks_content():
    d = E.validate(_seed())
    rev = dict(reversed(list(d.items())))
    assert F.design_hash(d, "serving_slowest") == F.design_hash(rev, "serving_slowest")
    assert F.design_hash(d, "serving_slowest") != F.design_hash({**d, "chips": d["chips"] + 1}, "serving_slowest")
    assert F.design_hash(d, "serving_slowest") != F.design_hash(d, "chiplet_cost")
    assert E.validate(d) == d                      # validation is idempotent, so cache paths are stable


def test_cache_hit_starts_no_simulator(tmp_path, monkeypatch):
    calls = []

    def fake(design, workdir, **kw):
        calls.append(1)
        return dict(factor=0.9, qualified=2)
    monkeypatch.setattr(F, "CACHE", tmp_path / "cache")
    monkeypatch.setattr(F, "LOG", tmp_path / "log.jsonl")
    monkeypatch.setitem(F.CHECKS, "serving_slowest", fake)
    r1 = F.run_check("serving_slowest", _seed())
    r2 = F.run_check("serving_slowest", _seed())
    assert len(calls) == 1 and r1["cached"] is False and r2["cached"] is True and r2["factor"] == 0.9


def test_correction_uses_admitted_checks_only():
    c = F.correction({"serving_slowest": dict(factor=0.8), "ddr5_stream": dict(factor=0.5)})
    assert c["factor"] == pytest.approx(0.8) and c["applied"] == ["serving_slowest"] and c["diagnostic"] == ["ddr5_stream"]


def _table(nonlinear=False):
    batch, ctx = [1.0, 8.0, 64.0], [256.0, 4096.0, 16384.0]
    rows = [[5.0 + 1e-4 * b * (c - 256) + (0.3 if nonlinear and c == 4096 else 0) for c in ctx] for b in batch]
    return dict(replica_width_chips=16, attn_tp=2, dpattn=True,
                provider_config=dict(batch=batch, context=ctx, decode_ms=rows))


def test_grouped_tables_exp20_construction():
    g = F.grouped_tables(_table())
    assert g["groups"] == 8 and g["ms_per_kv_token"] == pytest.approx(8e-4)
    assert g["tables"]["slowest"]["provider_config"]["grouped_attention"]["charge_skew"] is True
    assert g["tables"]["balanced"]["provider_config"]["grouped_attention"]["charge_skew"] is False
    with pytest.raises(ValueError):
        F.grouped_tables(_table(nonlinear=True))


def test_only_registered_tools_can_be_admitted():
    assert {k for k, v in F.ADMISSION.items() if v["status"] == "admitted"} == {"serving_slowest", "chiplet_cost"}


def test_skew_term_off_by_default_and_positive_for_groups():
    from model.chassis import skew_extra, expected_max_normal
    from model.gpu_step import Params
    assert Params().skew_cv == 0.0
    assert skew_extra(1.0, 16, True, 1, 160.0, 0.0) == 0.0          # default: every earlier result unchanged
    assert skew_extra(1.0, 16, False, None, 160.0, 1.2) == 0.0      # tensor-parallel attention has no groups
    assert skew_extra(1.0, 16, True, 16, 160.0, 1.2) == 0.0         # one group
    x = skew_extra(1.0, 16, True, 1, 160.0, 1.2)
    assert x == pytest.approx(1.2 * expected_max_normal(16) / (10 ** 0.5))
    assert expected_max_normal(2) == pytest.approx(0.5642, abs=1e-3)

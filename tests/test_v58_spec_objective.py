"""Evaluator v5.8 objective option (EXP69): speculative decoding on both sides for Qwen3 and Llama."""
import importlib.util
from pathlib import Path

import pytest

from search import evaluator as E

ROOT = Path(__file__).resolve().parents[1]


def _seed(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "search" / "seeds" / "v57" / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return E.validate(m.design())


@pytest.fixture
def spec_on():
    old = E.SPEC_ALPHA
    E.enable_spec()
    yield
    E.SPEC_ALPHA = old


@pytest.fixture(autouse=True)
def v57_switches(monkeypatch):
    """tools/fidelity_run (imported by an earlier test file) pins older evaluator switches at import; set v5.7's here."""
    from search import device as dv
    for k in ("SERVING_TERM", "SWITCH_TRAY_RULE", "ENERGY_ON_PROVISIONED", "JOINT_PERIMETER", "MEMORY_MARGIN"):
        monkeypatch.setattr(E, k, True)
    monkeypatch.setattr(dv, "RULESET", "v5.3")


def test_default_is_v57():
    assert E.SPEC_ALPHA is None
    assert E.score(_seed("a_hbm3e"))["combined_score"] == pytest.approx(0.909, abs=5e-4)
    assert E.score(_seed("b_hbm4"))["combined_score"] == pytest.approx(0.9836, abs=5e-4)


def test_spec_changes_only_the_draft_models(spec_on):
    d = _seed("a_hbm3e")
    s = E.score(d, include_layouts=True)
    E.SPEC_ALPHA = None
    b = E.score(d)
    for k in ("ratio_deepseek_v3_35", "ratio_deepseek_v32_35_128k"):
        assert s[k] == b[k]
    assert s["ratio_qwen3_235b_35"] != b["ratio_qwen3_235b_35"]
    assert s["layouts"]["qwen3_235b_35"]["draft"] >= 1 and s["layouts"]["llama31_70b_35"]["draft"] >= 1


def test_spec_reference_is_at_least_the_no_draft_reference(spec_on):
    for model in ("qwen3_235b", "llama31_70b"):
        a = E.SPEC_ALPHA[model]
        g = E.spec_reference(model, "fp8", 35, "mid", E.ISL, a)
        assert g["tok_s"] >= E.gpu_reference(model, "fp8", 35, "mid", E.ISL)["tok_s"]


def test_ranking_does_not_depend_on_the_gpu_reference(spec_on, monkeypatch):
    """The objective is a product of per-workload ratios, so scaling a B300 reference rescales every design alike."""
    a, b = _seed("a_hbm3e"), _seed("b_hbm4")
    r0 = E.score(a)["combined_score"] / E.score(b)["combined_score"]
    real = E.spec_reference
    monkeypatch.setattr(E, "spec_reference", lambda *x: {**real(*x), "tok_s": real(*x)["tok_s"] / 1.3})
    r1 = E.score(a)["combined_score"] / E.score(b)["combined_score"]
    assert r1 == pytest.approx(r0, rel=2e-3)


def test_missing_reference_scores_zero(spec_on, tmp_path):
    E.SPEC_ALPHA = {"qwen3_235b": 0.55}          # no such precomputed reference
    p = tmp_path / "c.py"
    p.write_text((ROOT / "search/seeds/v57/a_hbm3e.py").read_text())
    r = E.evaluate(str(p))
    assert r["combined_score"] == 0.0 and "evaluation failed" in r["error"]

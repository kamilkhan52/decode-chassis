"""Evaluator v5.4 (EXP34): the trace-sampled busiest-group term and the 20-sequence floor."""
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from model import chassis as C  # noqa: E402
from model.gpu_step import Params  # noqa: E402
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402


def _gddr7():
    return json.loads((ROOT / "results/EXP29/analysis.json").read_text())["gddr7_leader"]["design"]


def test_v54_defaults_leave_model_unchanged():
    P = Params()
    assert P.skew_form == "" and P.group_floor == 0.0
    for args in [(1.0, 16, True, 1, 160.0), (1.0, 16, False, None, 160.0)]:
        assert C.group_extra(*args, P) == C.skew_extra(*args, 0.0) == 0.0
    assert not C.below_group_floor(16, True, 1, 3.0, P)


def test_v54_excess_matches_exp32_form2_tables(monkeypatch):
    from search import device as dv
    # exp32_form2 imports tools/fidelity_run, which pins the rule set and the serving term for EXP31 at import time;
    # setattr to the current values first so monkeypatch restores them after this test.
    monkeypatch.setattr(dv, "RULESET", dv.RULESET)
    monkeypatch.setattr(E, "SERVING_TERM", E.SERVING_TERM)
    import exp32_form2 as F2
    tabs = json.loads((ROOT / "results/EXP32/excess_table.json").read_text())["tables"]
    for g, n in [(2, 30.0), (4, 56.3), (5, 21.2), (8, 11.0), (16, 17.5), (12, 40.0)]:
        ref = sum(F2.e_of(t["e"], g, n) for t in tabs.values()) / len(tabs)
        assert math.isclose(C.trace_excess(g, n), ref, rel_tol=1e-12)


def test_v54_term_shape():
    P = Params(skew_form="trace", group_floor=20.0)
    assert C.group_extra(1.0, 16, False, None, 160.0, P) == 0.0     # tensor-parallel attention: no groups
    assert C.group_extra(1.0, 16, True, 16, 160.0, P) == 0.0        # one group
    few, many = C.group_extra(1.0, 16, True, 4, 40.0, P), C.group_extra(1.0, 16, True, 4, 400.0, P)
    assert few > many > 0                                            # larger groups average out the long requests
    assert C.group_extra(1.0, 16, True, 1, 160.0, P) > C.group_extra(1.0, 16, True, 4, 160.0, P)
    assert C.below_group_floor(16, True, 1, 300.0, P)                # 16 groups of 18.75
    assert not C.below_group_floor(16, True, 4, 300.0, P)            # 4 groups of 75
    assert not C.below_group_floor(16, False, None, 5.0, P)          # tensor-parallel: no floor


def test_v54_evaluator_switch_and_hash(monkeypatch):
    d = E.validate(_gddr7())
    monkeypatch.setattr(E, "ENERGY_ON_PROVISIONED", False)          # v5.7 energy basis off (pinned v5.3 value)
    monkeypatch.setattr(E, "SERVING_TERM", False)
    off = E.score(d)["combined_score"]
    h_off = F.design_hash(d, "serving_slowest")
    assert off == 0.5591 or abs(off - 0.5591) < 1e-4                # v5.3 regression (EXP33 commodity rows)
    monkeypatch.setattr(E, "SERVING_TERM", True)
    on = E.score(d)["combined_score"]
    assert 0 < on <= off                                             # the term only ever adds step time or drops layouts
    assert F.design_hash(d, "serving_slowest") != h_off              # hook cache keys separate v5.4 from v5.3


def test_v54_chosen_layout_respects_floor():
    from model.chassis import chassis_params, evaluate
    d = E.validate(_gddr7())
    b, I = E.build_design(d, "mid")
    _, tau, cf, em = E.SETTING
    P = E.serving_params(chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I))
    ev = evaluate(b, "deepseek_v3", "fp4", 8192, 1024, 1 / 35.0, P)
    if ev["dpattn"]:
        G = ev["width"] // ev["attn_tp"]
        assert G < 2 or ev["batch"] / G >= E.GROUP_FLOOR

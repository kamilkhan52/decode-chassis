"""EXP21 split-decode model: the chassis attention formulas must match model/gpu_step.py's."""
import numpy as np
import pytest

from model.gpu_baseline import fitted_params
from model.gpu_step import HW, step_time
from model.split_decode import SETTINGS, attn_per_seq, chassis_attn_time, payload


@pytest.mark.parametrize("mk,prec,ctx", [("deepseek_v3", "fp4", 8704), ("deepseek_v32", "fp4", 131584),
                                          ("qwen3_235b", "fp8", 8704), ("llama31_70b", "fp8", 8704)])
def test_attention_matches_gpu_step(mk, prec, ctx):
    """One sequence on one B300 at tp1: gpu_step's attention time equals the split model's per-sequence terms."""
    P = fitted_params()
    s = step_time("b300", mk, prec, 1, 1, False, 1.0, ctx, P)
    by, fl = attn_per_seq(mk, ctx, 1)
    hw = HW["b300"]
    t = max(by / (hw["bw"] * P.eta_mem), fl / (hw["fp8"] * P.eta_attn))
    assert t == pytest.approx(s.t_attn, rel=1e-9)


def test_chassis_time_linear_in_sequences():
    from model.split_decode import Setting
    st = Setting("t", tau_layer_ch=0.0)
    b = dict(device=dict(bw=1e12, fp8=1e15, cap=1e11), design=type("D", (), {"chips": 4})())
    t = chassis_attn_time(b, "qwen3_235b", 8704, 1, np.array([4.0, 8.0]), 1, st, False)
    assert t[1] == pytest.approx(2 * t[0])


def test_payload_gqa():
    o, k = payload("llama31_70b", False)
    assert o == 64 * 128 * 2 + 2 * 8 * 128 and k == 64 * 128 * 2


def test_absorb_on_chassis_shrinks_mla_payload():
    assert sum(payload("deepseek_v3", True)) < sum(payload("deepseek_v3", False)) / 3


def test_reverse_net_counts_distinct_chassis():
    from model.split_decode import Setting, expert_net_time
    st = Setting("t", lat=0.0)
    one = expert_net_time("deepseek_v3", "fp4", np.array([100.0]), 1, 1, st)[0]
    many = expert_net_time("deepseek_v3", "fp4", np.array([100.0]), 1, 1000, st)[0]
    assert many / one == pytest.approx(1000 * (1 - (1 - 1 / 1000) ** 8), rel=1e-9)   # -> ~k = 8 copies


def test_reverse_needs_capacity_for_experts():
    from model.split_decode import SETTINGS, best_reverse
    b = dict(device=dict(bw=1e12, fp8=1e15, fp4=2e15, cap=1e9, hopper=False),
             design=type("D", (), {"chips": 4, "lanes": 4})(), price_usd=1e4, power_w=1e3)
    assert best_reverse([], b, "deepseek_v3", "fp4", 1 / 35, 1, SETTINGS["central"], 0.45) is None


def test_vectorised_busiest_matches_gpu_step():
    from model.gpu_step import _expected_max_binomial
    import math as _m
    q = np.array([0.1, 0.5, 0.99])
    for n_, k in ((2, 64), (5, 32)):
        mu, sd = n_ * q, np.sqrt(n_ * q * (1 - q))
        v = np.minimum(n_, mu + sd * _m.sqrt(2 * _m.log(k)))
        assert np.allclose(v, [_expected_max_binomial(n_, qi, k) for qi in q])

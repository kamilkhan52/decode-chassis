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


# ---------------------------------------------------------------- EXP22 additions (Plan G1b)

def test_load_imbalance_limits():
    from model.split_decode import load_imbalance
    assert load_imbalance(0.0, 8, 32) == 1.0
    assert load_imbalance(0.5, 8, 1) == 1.0
    # more experts per chip average the skew out; more chips raise the expected maximum
    assert load_imbalance(0.5, 16, 32) < load_imbalance(0.5, 4, 32)
    assert load_imbalance(0.5, 8, 64) > load_imbalance(0.5, 8, 16)
    import math
    assert abs(load_imbalance(1.0, 4, 16) - (1 + 0.5 * math.sqrt(2 * math.log(16)))) < 1e-12


def test_exp22_defaults_reproduce_exp21_reverse():
    """With EXP22's knobs at their defaults the reverse-split timing is unchanged, and each knob moves it the right way."""
    from dataclasses import replace
    import numpy as np
    from model.split_decode import SETTINGS, chassis_expert_time
    import tools.run_exp21 as R
    b = [d for d in R.designs() if d["design"].mem == "gddr7"][0]
    S = np.array([200.0, 1000.0, 4000.0])
    st = SETTINGS["central"]
    t0 = chassis_expert_time(b, "deepseek_v3", "fp4", S, 2, 1, st, 0.45)
    t1 = chassis_expert_time(b, "deepseek_v3", "fp4", S, 2, 1, replace(st, expert_cv=0.0, replicas_ch=0.0, imb_ch=1.0), 0.45)
    assert np.allclose(t0, t1)
    assert np.all(chassis_expert_time(b, "deepseek_v3", "fp4", S, 2, 1, replace(st, expert_cv=0.5), 0.45) >= t0)
    assert np.all(chassis_expert_time(b, "deepseek_v3", "fp4", S, 2, 1, replace(st, replicas_ch=0.125), 0.45) >= t0)


def test_draft_experts_hbm_lowers_reverse_capacity():
    """Charging the MTP layer's experts to HBM can only shrink the feasible set (more inf entries, never faster)."""
    import numpy as np
    from model.gpu_baseline import fitted_params
    from model.split_decode import draft_expert_bytes, gpu_tables_reverse
    assert 5e9 < draft_expert_bytes("deepseek_v3", "fp4") < 8e9          # ~6.3 GB at NVFP4 incl. scales
    P = fitted_params()
    a = gpu_tables_reverse("deepseek_v32", "fp4", 131072 + 512, 131072 + 1024, P, npts=400)
    b = gpu_tables_reverse("deepseek_v32", "fp4", 131072 + 512, 131072 + 1024, P, npts=400, draft_experts_hbm=True)
    assert a[0]["d"] == 0 and np.array_equal(a[0]["g_full"], b[0]["g_full"])   # no drafts: unchanged
    for ta, tb in zip(a[1:], b[1:]):
        assert np.isinf(tb["g_full"]).sum() >= np.isinf(ta["g_full"]).sum()
        fin = np.isfinite(tb["g_full"])
        assert np.all(tb["g_full"][fin] >= ta["g_full"][fin] - 1e-15)
    assert sum(np.isinf(t["g_full"]).sum() for t in b) > sum(np.isinf(t["g_full"]).sum() for t in a)


def test_imbalance_at_table():
    from model.split_decode import imbalance_at
    pts = ((16, 1.5), (32, 1.8))
    assert imbalance_at((), 32) == 1.0
    assert abs(imbalance_at(pts, 16) - 1.5) < 1e-12 and abs(imbalance_at(pts, 32) - 1.8) < 1e-12
    assert abs(imbalance_at(pts, 64) - 2.1) < 1e-12                 # log-linear extrapolation
    assert imbalance_at(((16, 1.12), (32, 1.2)), 1) == 1.0            # floored at 1

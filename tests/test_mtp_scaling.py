"""Tests for the EXP03 extensions of model/gpu_step.py: MTP draft steps and hidden-size overhead scaling."""
from dataclasses import replace

import pytest

from model.gpu_baseline import best_at_target, fitted_params
from model.gpu_step import Params, step_time

P = Params(tau_hidden_exp=0.0, mtp_alpha=0.7)
ARGS = ("b300", "deepseek_v3", "fp4", 8, 8, True, 128, 8704)


def test_no_draft_is_unchanged():
    s = step_time(*ARGS, P)
    assert s.draft == 0 and s.accept == 1.0 and s.t_draft == 0.0
    assert s.tpot == pytest.approx(s.t_step)


@pytest.mark.parametrize("d", [1, 2, 3])
def test_draft_acceptance_and_cost(d):
    s0, s = step_time(*ARGS, P), step_time(*ARGS, P, draft=d)
    assert s.accept == pytest.approx((1 - 0.7 ** (d + 1)) / (1 - 0.7))
    assert s.t_draft > 0
    assert s.t_step > s0.t_step                 # verifying d+1 tokens and drafting costs time
    assert s.t_expert >= s0.t_expert            # more tokens touch at least as many experts
    assert s.t_attn >= s0.t_attn


def test_mtp_helps_at_small_batch():
    a = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 8, 8704, P)
    b = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 8, 8704, P, draft=2)
    assert b.tpot < a.tpot


def test_tau_scaling_neutral_at_reference_width():
    a = step_time(*ARGS, P)
    b = step_time(*ARGS, replace(P, tau_hidden_exp=0.56))
    assert b.t_fixed == pytest.approx(a.t_fixed)            # DeepSeek hidden = 7168 = reference


def test_tau_scaling_shrinks_narrow_models():
    args = ("gb200", "gpt_oss_120b", "fp4", 4, 4, False, 64, 8704)
    a = step_time(*args, P)
    b = step_time(*args, replace(P, tau_hidden_exp=0.56))
    assert b.t_fixed == pytest.approx(a.t_fixed * (2880 / 7168) ** 0.56)


def test_mtp_option_never_hurts_gpu_baseline():
    Pf = fitted_params()
    for u in (20, 50):
        a = best_at_target("b300", "deepseek_v3", "fp4", 8704, 9216, 1 / u, Pf)
        b = best_at_target("b300", "deepseek_v3", "fp4", 8704, 9216, 1 / u, Pf, mtp=True)
        assert b["tok_s_gpu"] >= a["tok_s_gpu"] * 0.999


def test_aggregated_prefill_scales_with_acceptance():
    """EXP58 review B1: with drafts, prefill per step = plain prefill share x accepted tokens per step."""
    from dataclasses import replace
    from model.gpu_baseline import fitted_params
    from model.gpu_step import step_time
    P = replace(fitted_params(), mtp_alpha=0.6)
    kw = dict(agg=True, isl=8192, osl=1024)
    plain = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P, **kw)
    spec = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P, draft=2, **kw)
    assert spec.accept > 1.5
    assert abs(spec.t_prefill_share - plain.t_prefill_share * spec.accept) < 1e-12
    dis = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P, draft=2)
    assert dis.t_prefill_share == 0.0


def test_state_per_token_only_touches_recurrent_models_with_drafts():
    """EXP59: the per-token recurrent-state charge changes nothing without drafts or for models without a state."""
    Pon = replace(P, state_per_token=True)
    q = ("gb300", "qwen35_397b", "fp4", 16, 16, True, 2000, 8704)
    assert step_time(*q, Pon).t_step == pytest.approx(step_time(*q, P).t_step)
    assert step_time(*ARGS, Pon, draft=2).t_step == pytest.approx(step_time(*ARGS, P, draft=2).t_step)
    assert step_time(*q, Pon, draft=2).t_attn > step_time(*q, P, draft=2).t_attn

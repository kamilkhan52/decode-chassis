import pytest

from model.gpu_step import Params, max_batch, step_time


def test_tpot_rises_with_batch():
    P = Params()
    a = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P).tpot
    b = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 1024, 8704, P).tpot
    assert b > a


def test_memory_only_limit_matches_roofline():
    # With compute, links and overheads made free, a dense batch-1 step is weights / bandwidth.
    P = Params(eta_mem=1.0, eta_gemm=1e9, eta_attn=1e9, eta_attn_hopper=1e9, eta_link=1e9, tau_layer=0, tau_coll=0,
               tau_a2a=0)
    s = step_time("h200", "llama31_70b", "fp8", 1, 1, False, 1, 1, P)
    assert s.tpot == pytest.approx(70.6e9 / 4.8e12 + 1.05e9 / 4.8e12, rel=0.05)


def test_mla_kv_replicated_under_tp_but_split_under_dp():
    P = Params()
    tp = step_time("b300", "deepseek_v3", "fp4", 8, 8, False, 256, 8704, P).t_attn
    dp = step_time("b300", "deepseek_v3", "fp4", 8, 8, True, 256, 8704, P).t_attn
    assert tp > 4 * dp


def test_deepseek_fp8_does_not_fit_one_h100_node_with_kv():
    assert max_batch("h100", "deepseek_v3", "fp8", 8, False, 9216) == 0.0
    assert max_batch("h200", "deepseek_v3", "fp8", 8, False, 9216) > 10

"""Parameter counts from config fields must match each model's published totals."""
import pytest

from model.arch import kv_bytes_per_token, load_workloads, params

W = load_workloads()["models"]


@pytest.mark.parametrize("key", list(W))
def test_total_params_match_published(key):
    m = W[key]
    got = params(m).total / 1e9
    assert got == pytest.approx(m["published_total_params_b"], rel=0.02)


@pytest.mark.parametrize("key", [k for k, m in W.items() if m.get("published_active_params_b")])
def test_active_params_match_published(key):
    m = W[key]
    breakdown = params(m)
    got = breakdown.active
    if m.get("published_active_includes_input_embedding"):
        got += breakdown.embed
    assert got / 1e9 == pytest.approx(m["published_active_params_b"], rel=0.05)


def test_kv_llama70b_fp16_is_320kB():
    # 80 layers x 2 (K,V) x 8 heads x 128 dim x 2 bytes = 327,680 B
    assert kv_bytes_per_token(W["llama31_70b"], 2.0) == 327_680


def test_kv_deepseek_mla_bf16():
    # 61 layers x (512 + 64) x 2 bytes = 70,272 B
    assert kv_bytes_per_token(W["deepseek_v3"], 2.0) == 70_272


def test_sliding_window_reduces_kv():
    m = W["gpt_oss_120b"]
    assert kv_bytes_per_token(m, 1.0, 100_000) < kv_bytes_per_token(m, 1.0, 128)

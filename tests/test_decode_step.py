import pytest

from model.decode_step import best_throughput, distinct_experts, step_bytes


def test_distinct_experts_limits():
    assert distinct_experts(256, 8, 1) == pytest.approx(8)
    assert distinct_experts(256, 8, 10_000) == pytest.approx(256, rel=1e-6)


def test_dense_weights_independent_of_batch():
    a, b = step_bytes("llama31_70b", 1, 1024), step_bytes("llama31_70b", 64, 1024)
    assert a.weight_bytes == b.weight_bytes
    assert b.kv_bytes == pytest.approx(64 * a.kv_bytes)


def test_moe_large_batch_reads_nearly_all_weights():
    s = step_bytes("deepseek_v3", 1024, 8192)
    assert s.weight_bytes / 1e9 == pytest.approx(671, rel=0.01)


def test_throughput_monotone_in_bandwidth():
    lo = best_throughput("qwen3_235b", 8192, 10e12, 10e12, 0.05)
    hi = best_throughput("qwen3_235b", 8192, 20e12, 10e12, 0.05)
    assert hi["tok_s"] >= lo["tok_s"]


def test_mla_attention_intensity():
    from model.decode_step import attention_intensity
    # DeepSeek-V3, absorbed MLA, fp8 latent: 128 heads x (2x576 + 2x512) / 576 bytes = 483.6
    assert attention_intensity("deepseek_v3") == pytest.approx(128 * (2 * 576 + 2 * 512) / 576)
    # Llama-3.1-70B GQA: 4 x 64 x 128 / (2 x 8 x 128) = 16
    assert attention_intensity("llama31_70b") == pytest.approx(16)

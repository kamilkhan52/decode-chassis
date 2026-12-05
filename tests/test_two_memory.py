"""Two memory types per chip (search S1 system-level widening, 2026-12-05 session 8): weights in the first memory,
the KV cache (or, with placement "latent", DeepSeek-V3.2's latent rows) in the second; optional two-microbatch overlap."""
import pytest

from model.arch import index_bytes_per_token, kv_bytes_per_token
from model.gpu_step import HW, W, Params, max_batch, step_time
from search import evaluator as ev

FREE = Params(eta_mem=1.0, eta_gemm=1e9, eta_attn=1e9, eta_attn_hopper=1e9, eta_link=1e9, tau_layer=0, tau_coll=0,
              tau_a2a=0)
ONE = dict(HW["b300"])
TWO = {**ONE, "cap": 268e9, "pool2": dict(bw=ONE["bw"], cap=268e9, placement="kv", overlap=False)}

BASE = dict(memory="gddr7", pin_rate_gbps=30.0, units_per_chip=16, capacity_gb_per_unit=3, flop_per_byte=250,
            serdes_lanes=8, chips=32)
SECOND = dict(memory="lpddr5x", pin_rate_gbps=10.7, units_per_chip=16, capacity_gb_per_unit=4)


def test_equal_pools_match_one_pool():
    # A second memory as fast as the first, holding only the KV, times a step exactly as one memory does.
    for model, ctx in (("deepseek_v3", 8704), ("llama31_70b", 8704), ("deepseek_v32", 131584)):
        a = step_time(ONE, model, "fp4", 8, 8, True, 64, ctx, Params())
        b = step_time(TWO, model, "fp4", 8, 8, True, 64, ctx, Params())
        assert b.t_step == pytest.approx(a.t_step, rel=1e-9)


def test_kv_time_follows_second_bandwidth():
    slow = {**TWO, "pool2": {**TWO["pool2"], "bw": ONE["bw"] / 4}}
    a = step_time(TWO, "llama31_70b", "fp8", 8, 1, False, 64, 8704, FREE)
    b = step_time(slow, "llama31_70b", "fp8", 8, 1, False, 64, 8704, FREE)
    assert b.t_attn == pytest.approx(4 * a.t_attn, rel=1e-6)
    assert b.t_nonexpert == pytest.approx(a.t_nonexpert, rel=1e-9)


def test_latent_placement_splits_index_and_latent_reads():
    m = W["models"]["deepseek_v32"]
    ctx, B = 131072, 32.0
    slow = {**TWO, "pool2": {**TWO["pool2"], "bw": ONE["bw"] / 8, "placement": "latent"}}
    s = step_time(slow, "deepseek_v32", "fp4", 8, 8, True, B, ctx, FREE)
    idx = index_bytes_per_token(m)
    kv = kv_bytes_per_token(m, 1.0, ctx)
    seqs = B / 8
    want = seqs * ctx * idx / ONE["bw"] + seqs * m["index_topk"] * (kv - idx) / (ONE["bw"] / 8)
    assert s.t_attn == pytest.approx(want, rel=1e-6)


def test_capacity_split_between_pools():
    # Weights must fit the first memory; the KV batch is set by the second.
    tiny2 = {**TWO, "pool2": {**TWO["pool2"], "cap": 10e9}}
    assert max_batch(tiny2, "deepseek_v3", "fp4", 8, True, 9216) < max_batch(TWO, "deepseek_v3", "fp4", 8, True, 9216) / 10
    small1 = {**TWO, "cap": 40e9}                            # 8 x 40 GB cannot hold DeepSeek's ~380 GB of FP4 weights
    assert max_batch(small1, "deepseek_v3", "fp4", 8, True, 9216) == 0.0


def test_overlap_hides_kv_time_without_overheads():
    # KV-dominated step, no fixed costs: overlap approaches max(2 x weights, KV) instead of weights + KV.
    slow = {**TWO, "pool2": {**TWO["pool2"], "bw": ONE["bw"] / 2}}
    ov = {**slow, "pool2": {**slow["pool2"], "overlap": True}}
    a = step_time(slow, "llama31_70b", "fp8", 8, 1, False, 256, 32768, FREE)
    b = step_time(ov, "llama31_70b", "fp8", 8, 1, False, 256, 32768, FREE)
    assert a.t_attn > 2 * (a.t_nonexpert + a.t_expert)        # the case is KV-dominated
    assert b.t_step < a.t_step
    assert b.t_step >= max(2 * (a.t_nonexpert + a.t_expert), a.t_attn) * (1 - 1e-9)


def test_overlap_pays_fixed_costs_twice():
    P = Params()
    ov = {**TWO, "pool2": {**TWO["pool2"], "overlap": True}}
    a = step_time(TWO, "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P)
    b = step_time(ov, "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P)
    assert b.t_fixed == pytest.approx(2 * a.t_fixed)


@pytest.mark.parametrize("change", [dict(second_memory={**SECOND, "memory": "gddr7"}),          # same type twice
                                    dict(second_memory={**SECOND, "memory": "custom_dram"}),    # commodity only
                                    dict(second_memory={**SECOND, "capacity_gb_per_unit": 5}),
                                    dict(second_memory={**SECOND, "pin_rate_gbps": 12.0}),      # outside the envelope
                                    dict(second_memory={**SECOND, "units_per_chip": 0}),
                                    dict(second_memory=SECOND, placement="experts"),
                                    dict(placement="latent")])                                  # placement alone
def test_validate_rejects_bad_second_memory(change):
    with pytest.raises((ValueError, KeyError)):
        ev.validate({**BASE, **change})


def test_two_memory_design_builds_and_sums():
    d1 = ev.validate(BASE)
    d2 = ev.validate({**BASE, "second_memory": SECOND, "placement": "latent"})
    b1, _ = ev.build_design(d1)
    b2, _ = ev.build_design(d2)
    assert b2["mem_gb_total"] == pytest.approx(b1["mem_gb_total"] + 32 * 16 * 4)
    assert b2["bw_total_tbs"] == pytest.approx(b1["bw_total_tbs"] + 32 * 16 * 16 * 10.7 / 8 / 1e3)
    assert b2["price_usd"] > b1["price_usd"] and b2["die_mm2"] > b1["die_mm2"] and b2["power_w"] > b1["power_w"]
    assert b2["device"]["pool2"]["placement"] == "latent"
    r = ev.score(d2)
    assert r["combined_score"] > 0 and r["capacity_tb"] == pytest.approx(b2["mem_gb_total"] / 1e3, rel=1e-3)


def test_second_memory_units_limit_reported():
    r = ev.score(ev.validate({**BASE, "second_memory": {**SECOND, "units_per_chip": 80}}))
    assert r["combined_score"] == 0.0 and "second_memory.units_per_chip" in r["error"]


@pytest.mark.parametrize("B", [8.0, 64.0, 256.0])
def test_latent_overlap_respects_weight_memory_bound(B):
    # Review finding 1: with placement "latent" the index keys share the weight memory, so the overlapped step can never
    # beat (weights read by both halves + all index keys) / bandwidth of the first memory.
    m = W["models"]["deepseek_v32"]
    ctx = 131072
    lat = {**TWO, "pool2": {**TWO["pool2"], "bw": ONE["bw"] / 8, "placement": "latent", "overlap": False}}
    ov = {**lat, "pool2": {**lat["pool2"], "overlap": True}}
    half = step_time(lat, "deepseek_v32", "fp4", 8, 8, True, B / 2, ctx, FREE)
    s = step_time(ov, "deepseek_v32", "fp4", 8, 8, True, B, ctx, FREE)
    idx_time = (B / 8) * ctx * index_bytes_per_token(m) / ONE["bw"]
    assert s.t_step >= (2 * (half.t_nonexpert + half.t_expert) + idx_time) * (1 - 1e-9)


def test_draft_passes_not_hidden_by_overlap():
    # Review finding 2: MTP draft passes are costed on the plain schedule even when the main pass overlaps.
    P = Params()
    slow = {**TWO, "pool2": {**TWO["pool2"], "bw": ONE["bw"] / 4, "overlap": False}}
    ov = {**slow, "pool2": {**slow["pool2"], "overlap": True}}
    a = step_time(slow, "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P, draft=2)
    b = step_time(ov, "deepseek_v3", "fp4", 8, 8, True, 64, 8704, P, draft=2)
    assert b.t_draft == pytest.approx(a.t_draft, rel=1e-9)

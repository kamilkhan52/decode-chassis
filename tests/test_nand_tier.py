"""EXP09 NAND latent-KV tier: lifetime arithmetic, build adders, and that DRAM-only designs and the GPU are unchanged."""
import math

import model.chassis as Ch
from model import nand_tier as NT
from model.gpu_baseline import drafts_for

I = Ch.load_inputs(3)
P = Ch.chassis_params("mid", tau_layer_us=53, coll_factor=1.0, eta_mem=0.62, I=I)


def test_lifetime_writes_scale_with_d():
    kv = NT.tier("ll_slc", 8, 2, "mid", d_tokens=1024)
    a = NT.max_seqs_lifetime(kv, 4.6e9, 61 * 2048, 15.0, 35.0)
    kv16 = {**kv, "d_tokens": 16384}
    b = NT.max_seqs_lifetime(kv16, 4.6e9, 61 * 2048, 15.0, 35.0)
    assert b > 5 * a
    # writes alone: capacity C survives C*PE/(life*WA) bytes; per sequence 4.6 GB every 1024/35 s
    host_only = kv["pe"] / (NT.LIFE_YEARS * NT.YEAR_S) / (4.6e9 * 35 / 1024 * kv["wa"] / kv["cap"])
    assert a < host_only


def test_build_adds_cost_area_power():
    b0 = Ch.build(Ch.Design("gddr7", 16, 2, 500, 8, 32), "mid", I)
    b1 = Ch.build(Ch.Design("gddr7", 16, 2, 500, 8, 32, ("pslc", 8, 2)), "mid", I)
    assert b1["price_usd"] > b0["price_usd"] and b1["die_mm2"] > b0["die_mm2"] and b1["power_w"] > b0["power_w"]
    assert "kv_tier" in b1["device"] and "kv_tier" not in b0["device"]


def test_tier_only_for_sparse_attention_and_dram_only_unchanged():
    b0 = Ch.build(Ch.Design("gddr7", 16, 6, 500, 8, 32), "mid", I)
    e1 = Ch.evaluate(b0, "deepseek_v32", "fp4", 131072, 1024, 1 / 35, P, drafts=drafts_for("deepseek_v32", True))
    e2 = Ch.evaluate(b0, "deepseek_v32", "fp4", 131072, 1024, 1 / 35, P, drafts=drafts_for("deepseek_v32", True),
                     d_tokens=65536)
    assert math.isclose(e1["tok_s"], e2["tok_s"])
    b1 = Ch.build(Ch.Design("gddr7", 16, 6, 500, 8, 32, ("ll_slc", 16, 2)), "mid", I)
    r0 = Ch.evaluate(b0, "deepseek_v3", "fp4", 8192, 1024, 1 / 35, P, drafts=drafts_for("deepseek_v3", True))
    r1 = Ch.evaluate(b1, "deepseek_v3", "fp4", 8192, 1024, 1 / 35, P, drafts=drafts_for("deepseek_v3", True))
    assert math.isclose(r0["tok_s"], r1["tok_s"], rel_tol=1e-9)    # dense MLA ignores the tier


def test_tier_relieves_capacity():
    b = Ch.build(Ch.Design("gddr7", 16, 2, 500, 8, 32, ("ll_slc", 16, 2)), "mid", I)
    b0 = Ch.build(Ch.Design("gddr7", 16, 2, 500, 8, 32), "mid", I)
    kw = dict(drafts=drafts_for("deepseek_v32", True), d_tokens=65536)
    assert Ch.evaluate(b, "deepseek_v32", "fp4", 131072, 1024, 1 / 35, P, **kw)["batch"] > \
        Ch.evaluate(b0, "deepseek_v32", "fp4", 131072, 1024, 1 / 35, P, **kw)["batch"]

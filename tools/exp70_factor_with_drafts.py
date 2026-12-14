"""EXP70 part 2: the traffic factor when the step tables include draft tokens (speculation on both sides, Qwen3 alpha 0.6).

The AISim replay tables are built without drafts (tools/chassis_timing_table.py, drafts=(0,)), while the v5.8 ratio they are
applied to has drafts on both sides. This tool rebuilds each table as time per accepted token, (step + draft passes) / tokens
accepted per step, at the layout and draft depth the model picks, and applies EXP70's validated predictor
(tools/exp70_traffic_factor_mechanism.py: length bias + busiest-group charge; AISim's no-draft factors reproduced within 0.02).
Checks first that depth 0 rebuilds the replayed tables exactly.
Run: python3 -B tools/exp70_factor_with_drafts.py      Output: results/EXP70/with_drafts.json  [model]
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp70_traffic_factor_mechanism as M  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from model.chassis import chassis_params, evaluate  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from model.gpu_step import step_time  # noqa: E402
from search import evaluator as E  # noqa: E402

R = ROOT / "results"
MODEL, PREC, ISL, OSL, U, ALPHA = "qwen3_235b", "fp8", 8192, 1024, 35.0, 0.6
BATCHES = [1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 3072, 4096, 6144, 8192]
CONTEXTS = [256, 1024, 2048, 4096, 6144, 8192, 8704, 9216, 12288, 16384, 24576, 32768, 49152, 65536, 98304, 135168]
L = json.loads((R / "EXP69/leaders.json").read_text())
SEEDS = json.loads((R / "EXP69/seeds.json").read_text()) if (R / "EXP69/seeds.json").exists() else {}
DESIGNS = {"hbm3e_torus9_330": dict(L["hbm3e_torus"], flop_per_byte=330.0),
           "hbm3e_mesh8_330": dict(L["hbm3e_mesh"], flop_per_byte=330.0),
           "hbm4_torus9_210": L["hbm4_torus"], "hbm4_mesh8_210": L["hbm4_mesh"]}


def grouped(tab, groups, batches):
    slope = (tab[-1][-1] - tab[-1][0]) / (CONTEXTS[-1] - CONTEXTS[0]) / batches[-1]
    return dict(batch=[float(b) for b in batches], context=[float(c) for c in CONTEXTS], decode_ms=tab,
                grouped_attention=dict(groups=groups, ms_per_kv_token=slope * groups))


def chassis_table(design, drafts):
    b, I = E.build_design(E.validate(dict(design)), "mid")
    _, tau, cf, em = E.SETTING
    P = replace(E.serving_params(chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)), mtp_alpha=ALPHA)
    ev = evaluate(b, MODEL, PREC, ISL, OSL, 1 / U, P, drafts=drafts)
    dev, gw, ep, dp = b["device"], ev["width"], ev["ep"], ev["dpattn"]
    a = ev["attn_tp"] if dp else None
    dr = ev.get("draft", 0)

    def eff(B, c):
        s = step_time(dev, MODEL, PREC, gw, ep, dp, float(B), float(c), P, attn_tp=a, draft=dr)
        return (s.t_step + (ev["pp"] - 1) * s.t_draft) / s.accept * 1e3
    tab = [[eff(B, c) for c in CONTEXTS] for B in BATCHES]
    acc = step_time(dev, MODEL, PREC, gw, ep, dp, 64.0, 4096.0, P, attn_tp=a, draft=dr).accept
    info = dict(draft=dr, accept=acc, pp=ev["pp"], width=gw, ep=ep, attn_tp=a, groups_replicas=ev["groups"],
                batch=ev["batch"], tok_s=ev["tok_s"], price_usd=b["price_usd"], power_w=b["power_w"])
    return grouped(tab, gw // (a or gw), BATCHES), info


def b300_table(drafts_on, scale):
    P = replace(fitted_params(), mtp_alpha=ALPHA if drafts_on else 0.0)
    old = set(GB.MTP_MODELS)
    GB.MTP_MODELS = (old | {MODEL}) if drafts_on else (old - {MODEL})
    m = best_at_target("b300", MODEL, PREC, ISL + OSL / 2, ISL + OSL, 1 / U, P, mtp=True)
    GB.MTP_MODELS = old
    dr = m.get("draft", 0) if drafts_on else 0

    def eff(B, c):
        s = step_time("b300", MODEL, PREC, m["tp"], m["ep"], True, float(B), float(c), P, attn_tp=1, draft=dr)
        return s.t_step / s.accept * 1e3 / scale
    tab = [[eff(B, c) for c in CONTEXTS] for B in BATCHES]
    return grouped(tab, m["tp"], BATCHES), dict(draft=dr, accept=m.get("accept"), tp=m["tp"], ep=m["ep"], batch=m["batch"],
                                                tok_s_server=8 * m["tok_s_gpu"] * scale, scale=scale)


def factors(pc, rng):
    out = {}
    g, kv = pc["grouped_attention"]["groups"], pc["grouped_attention"]["ms_per_kv_token"]
    for tr, f in M.TR.items():
        Lr = [json.loads(x) for x in open(f)]
        i_len = np.array([x["input_length"] for x in Lr], float)
        o_len = np.array([x["output_length"] for x in Lr], float)
        p = o_len / o_len.sum()
        ctx_syn = i_len.mean() + o_len.mean() / 2
        ctx_tr = float((o_len * (i_len + o_len / 2)).sum() / o_len.sum())

        def step_trace(b, assign, n_draw=120):
            idx = rng.choice(len(Lr), size=(n_draw, b), p=p)
            ctx = i_len[idx] + rng.random((n_draw, b)) * o_len[idx]
            base = np.array([M.interp(pc, b, c) for c in ctx.mean(axis=1)])
            grp = np.tile(np.arange(b) % g, (n_draw, 1)) if assign == "rr" else rng.integers(0, g, (n_draw, b))
            sums = np.stack([(ctx * (grp == k)).sum(axis=1) for k in range(g)], axis=1)
            return float(np.median(base + kv * (sums.max(axis=1) - sums.mean(axis=1))))
        hi = int(pc["batch"][-1]) - 1
        b_syn = M.solve(lambda b: M.interp(pc, b, ctx_syn) if b < hi else 1e9)
        b_rr = M.solve(lambda b: step_trace(b, "rr") if b < hi else 1e9)
        b_rd = M.solve(lambda b: step_trace(b, "random") if b < hi else 1e9)
        b_bias = M.solve(lambda b: M.interp(pc, b, ctx_tr) if b < hi else 1e9)
        out[tr] = dict(batch_synthetic=b_syn, tok_s_synthetic=b_syn / M.interp(pc, b_syn, ctx_syn) * 1e3,
                       factor_bias_only=b_bias / b_syn, factor_rr=b_rr / b_syn, factor_random=b_rd / b_syn,
                       factor=(b_rr + b_rd) / 2 / b_syn)
    return out


def main():
    rng = np.random.default_rng(71)
    out = {"checks": {}, "tables": {}}
    # check: depth 0 reproduces the replayed tables
    for name, f in (("hbm3e_torus9_330", M.TABS["hbm3e_torus9"]), ("hbm3e_mesh8_330", M.TABS["hbm3e_mesh8"])):
        pc, info = chassis_table(DESIGNS[name], (0,))
        old = json.loads(f.read_text())["provider_config"]
        d = max(abs(M.interp(pc, b, c) - M.interp(old, b, c)) for b in (64, 256, 512, 1024) for c in (1024, 8192, 32768))
        out["checks"][name] = dict(max_abs_ms_vs_replayed_table=d, ms_per_kv_token=pc["grouped_attention"]["ms_per_kv_token"],
                                   replayed=old["grouped_attention"]["ms_per_kv_token"], info=info)
        print("check", name, d, info, flush=True)
        assert d < 1e-6, d
    for name, d in DESIGNS.items():
        for lab, drafts in (("no_drafts", (0,)), ("drafts", (0, 1, 2, 3))):
            pc, info = chassis_table(d, drafts)
            out["tables"][f"{name}|{lab}"] = dict(info=info, ms_per_kv_token=pc["grouped_attention"]["ms_per_kv_token"],
                                                  groups=pc["grouped_attention"]["groups"], windows=factors(pc, rng))
            print(name, lab, info, {t: {k: round(v, 3) for k, v in w.items()} for t, w in out["tables"][f"{name}|{lab}"]["windows"].items()}, flush=True)
    for sc_name, scale in (("r1_factor", 1.546), ("qwen_primary", 1.3255955074495607)):
        for lab, on in (("no_drafts", False), ("drafts", True)):
            pc, info = b300_table(on, scale)
            k = f"b300_{sc_name}|{lab}"
            out["tables"][k] = dict(info=info, ms_per_kv_token=pc["grouped_attention"]["ms_per_kv_token"],
                                    groups=pc["grouped_attention"]["groups"], windows=factors(pc, rng))
            print(k, info, {t: {kk: round(v, 3) for kk, v in w.items()} for t, w in out["tables"][k]["windows"].items()}, flush=True)
    (R / "EXP70/with_drafts.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()

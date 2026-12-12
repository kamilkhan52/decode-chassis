"""EXP50 amendment C (after the fresh review): a like-for-like HGX B300 table in the reference's own layout at each per-user speed
and window (model/gpu_baseline.best_at_target), step time scaled so its throughput at the speed target equals the evaluator's
B300 reference at that window's lengths; batch rows to the KV capacity at 1k context; replayed like the chassis on the 24k
Bailian windows with the EXP49 goodput rule. Then the applied numbers (minimum over B300 variants, GPU-favourable).
Preregistered: experiments/EXP50_traffic_factor_by_speed.md (amendment C). Not under nice.
Run: python3 -B tools/exp50_ref_table.py [u ...]   (default 35 50 75)    Output: results/EXP50/ref_table.json, applied_review.json
"""
import json
import os
import sys
from pathlib import Path

os.environ.update(AISIM_MODEL="Qwen/Qwen3-235B-A22B-FP8", KV_BYTES="96256", GOODPUT_TTFT_MS="2000", GOODPUT_TTFT_PCT="p90",
                  EXP45_CRASH_AS_FAIL="1")
os.environ.pop("GPU_LAYOUT", None)
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import fidelity as F  # noqa: E402
from model.gpu_step import step_time, max_batch  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402

OUT = ROOT / "results" / "EXP50"
TR = {"bltraceA": ROOT / "results/EXP45/armC_traces/traceA_0_24000.jsonl",
      "blcoder": ROOT / "results/EXP45/armC_traces/coder_0_24000.jsonl"}
LEN = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}
MODEL, PREC = "qwen3_235b", "fp8"
CACHE = json.loads((ROOT / "results/PHASE7/speed_context_gpu_cache.json").read_text())
ORIG = F._replay_module


def reference(u, isl):
    return CACHE[f"{MODEL}|{PREC}|{u}|mid|{isl}"]["tok_s"]          # evaluator rule, computed with the window's OSL


def ref_table(u, tr, P):
    isl, osl = LEN[tr]
    ctx, cmax = isl + osl / 2, isl + osl
    m = best_at_target("b300", MODEL, PREC, ctx, cmax, 1 / u, P, mtp=True)
    tp, ep, dp, a = m["tp"], m["ep"], m["dpattn"], (m["attn_tp"] if m["dpattn"] else None)
    reps = 8 // tp
    step = lambda B, c, s: step_time("b300", MODEL, PREC, tp, ep, dp, float(B), float(c), P, attn_tp=a).t_step * 1e3 / s  # noqa: E731
    bmax = max_batch("b300", MODEL, PREC, tp, dp, cmax, attn_tp=a)

    def op(s):
        lo, hi = 1.0, float(bmax)
        if step(hi, ctx, s) <= 1e3 / u:
            lo = hi
        else:
            for _ in range(50):
                mid = (lo + hi) / 2
                lo, hi = (mid, hi) if step(mid, ctx, s) <= 1e3 / u else (lo, mid)
        return lo, reps * lo / (step(lo, ctx, s) / 1e3)
    ref = reference(u, isl)
    lo, hi = 0.5, 4.0
    for _ in range(50):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if op(mid)[1] < ref else (lo, mid)
    s = (lo + hi) / 2
    B0, tok = op(s)
    cap_tokens = bmax * cmax
    batches = sorted({1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 3072, 4096, 6144}
                     | {int(round(bmax)), int(round(cap_tokens / 1024))})
    batches = [b for b in batches if b <= cap_tokens / 1024 + 1]
    contexts = sorted({256, 1024, 2048, 4096, 6144, 8192, 9216, 12288, 16384, 24576, 32768, 49152, 65536, 98304, 135168})
    t = dict(provider_config=dict(batch=[float(b) for b in batches], context=[float(c) for c in contexts],
                                  decode_ms=[[step(b, c, s) for c in contexts] for b in batches],
                                  prefill_ms_per_token=0.0, prefill_fixed_ms=0.0, estimation_mode="chassis_table",
                                  label=f"b300 reference-layout table {MODEL} u{u} {tr} tp{tp} ep{ep} dp{dp} s={s:.4f}"),
             replicas=reps, replica_width_chips=tp, ep=ep, dpattn=dp, attn_tp=a, kv_bytes_per_token=96256.0,
             kv_capacity_tokens_per_replica=int(cap_tokens), max_batch_at_ctx_max=bmax,
             model_operating_point=dict(batch_per_replica=B0, tok_s_chassis=tok, scale=s))
    grouped = dp and a and tp // a >= 2
    if grouped:
        t = F.grouped_tables(t)["tables"]["slowest"]
    return t, dict(layout=dict(tp=tp, ep=ep, dpattn=dp, attn_tp=a, replicas=reps), scale=s, batch=B0, tok_s=tok,
                   reference_tok_s=ref, grouped=bool(grouped), grid_top=batches[-1])


def module(wd, u):
    os.environ["GOODPUT_TPOT_MS"] = str(1000 / u)
    rp = ORIG(wd)
    rp.TRACES.update(TR)
    assert abs(rp.TPOT_MS - 1000 / u) < 1e-9
    pb = rp.part_b

    def part_b(target, trace, concs, mean_lengths=False):
        try:
            return pb(target, trace, concs, mean_lengths)
        except RuntimeError as e:
            if "chassis_table" not in str(e) and "resource_limited" not in str(e):
                raise
            return [dict(run=f"crash_c{concs[0]}", concurrency=concs[0], median_tpot_ms=float("inf"),
                         p90_tpot_ms=float("inf"), output_tok_s=0.0, window_share=None, crashed=str(e)[:200])]
    rp.part_b = part_b
    return rp


def run(us):
    op = OUT / "ref_table.json"
    res = json.loads(op.read_text()) if op.exists() else {}
    P = fitted_params()
    for u in us:
        for tr in TR:
            key = f"u{u}|{tr}"
            row = res.get(key)
            if row and len(row.get("cells", {})) == 2:
                continue
            t, meta = ref_table(u, tr, P)
            wd = OUT / f"u{u}" / f"work_b300_ref_{tr}"
            wd.mkdir(parents=True, exist_ok=True)
            p = wd / f"b300ref_u{u}_{tr}.json"
            p.write_text(json.dumps(t))
            p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
            row = res.setdefault(key, dict(meta, cells={}))
            rp = module(wd, u)
            c0 = max(8, int(meta["batch"] * meta["layout"]["replicas"]))
            for mean in (False, True):
                k = "synthetic" if mean else "trace"
                if k in row["cells"]:
                    continue
                g = rp.goodput(str(p), tr, mean, c0, include_runs=True)
                sel = g.get("selected") or {}
                row["cells"][k] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                       median_tpot_ms=g.get("median_tpot_ms"), p90_ttft_ms=sel.get("p90_ttft_ms"),
                                       window_share=sel.get("window_share"))
                op.write_text(json.dumps(res, indent=1, default=float))
                print(key, k, row["cells"][k], flush=True)
            c = row["cells"]
            row["factor"] = c["trace"]["output_tok_s"] / c["synthetic"]["output_tok_s"] if c["synthetic"]["output_tok_s"] else None
            row["qualified"] = all((x["window_share"] or 0) >= 0.5 for x in c.values())
            op.write_text(json.dumps(res, indent=1, default=float))
            print(key, meta["layout"], "factor", row["factor"], "qualified", row["qualified"],
                  "control/ref", c["synthetic"]["output_tok_s"] / meta["reference_tok_s"], flush=True)
    return res


def apply(res):
    """Applied = steady × chassis factor × ref ÷ max over qualified B300 variants of max(ref × factor, variant trace goodput)."""
    sc = json.loads((ROOT / "results/PHASE7/speed_context.json").read_text())
    e47 = json.loads((ROOT / "results/EXP47/applied.json").read_text())["families"]
    out = {}
    for u in (35, 50, 75):
        src = None if u == 35 else json.loads((OUT / f"u{u}.json").read_text())
        for tr in TR:
            ref = reference(u, LEN[tr][0])
            variants = {}
            r = res.get(f"u{u}|{tr}")
            if r and r.get("factor") and r["qualified"]:
                variants["reference_layout_table"] = max(ref * r["factor"], r["cells"]["trace"]["output_tok_s"])
            if src:
                g = src["gpu_aisim"]
                if g.get(f"factor_{tr}") and g.get(f"qualified_{tr}"):
                    variants["aisim_b300"] = max(ref * g[f"factor_{tr}"], g["cells"][f"{tr}|trace"]["output_tok_s"])
                tbl = src.get("gpu_table_ext") if u == 20 else src["gpu_table"]
                if tbl and tbl.get(f"factor_{tr}") and tbl.get(f"qualified_{tr}") and u != 75:   # 75: review blocker 2
                    variants["exp47_layout_table"] = max(ref * tbl[f"factor_{tr}"], tbl["cells"][f"{tr}|trace"]["output_tok_s"])
            for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
                if u == 35:
                    cf, q = e47[fam][tr]["chassis_factor"], True
                    st = e47[fam][tr]["steady_length_matched"]
                    variants35 = dict(variants)
                    a = json.loads((ROOT / "results/EXP45/armC_gpu.json").read_text())[tr]
                    variants35["aisim_b300"] = ref * a["gpu_factor"]
                    b = json.loads((ROOT / "results/EXP47/b300_table.json").read_text())["B"]
                    variants35["exp47_layout_table"] = max(ref * b[f"factor_{tr}"], b["cells"][f"{tr}|trace"]["output_tok_s"])
                    V = variants35
                else:
                    x = src["families"][fam][tr]
                    cf, q, st = x["chassis_factor"], x["qualified"], x["steady"]
                    V = variants
                if not V or not cf:
                    continue
                worst = max(V, key=V.get)
                out.setdefault(fam, {}).setdefault(tr, {})[f"u{u}"] = dict(
                    steady=st, chassis_factor=cf, chassis_qualified=q, b300_variants=V, binding=worst,
                    applied=st * cf * ref / V[worst],
                    by_variant={k: st * cf * ref / v for k, v in V.items()})
    (OUT / "applied_review.json").write_text(json.dumps(out, indent=1, default=float))
    for fam, d in out.items():
        for tr, row in d.items():
            print(fam, tr, {u: (round(v["applied"], 3), v["binding"], v["chassis_qualified"]) for u, v in row.items()})
    return out


if __name__ == "__main__":
    us = [int(x) for x in sys.argv[1:]] or [35, 50, 75]
    apply(run(us))

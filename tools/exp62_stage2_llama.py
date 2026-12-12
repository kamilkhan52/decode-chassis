"""EXP62 stage 2, Llama part (experiments/EXP62_qwen3_designs_on_other_models.md): AISim replay of the two Qwen3-matching HBM4
designs on Llama-3.1-70B FP8 real traffic, EXP51 cells (steady-window p99 TTFT <= 2 s), tables extended as EXP49's seed table.
Applied = stage-1 Llama estimate x (design trace/synthetic factor / seed's EXP51 L_hbm4 factor). Not under nice (AISim).
Run: python3 -B tools/exp62_stage2_llama.py [design ...]     Output: results/EXP62/stage2_llama.json (reruns skip finished cells)
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp51_p99 as P51  # noqa: E402  (EXP51 goodput rule, crash-as-failure, prediction.json cleanup)
from search import evaluator as E  # noqa: E402
from chassis_timing_table import make_table  # noqa: E402

OUT = ROOT / "results" / "EXP62"
S1 = json.loads((OUT / "stage1_llama.json").read_text())
NAMES = ("q1_hbm4_9x6_175_torus", "q2_hbm4_6x6_200_l8")
TRN = {"bltraceA": "chat", "blcoder": "coding"}


def table(d, wd):
    p = wd / "t_ext.json"
    if p.exists():
        return json.loads(p.read_text())
    E.SERVING_TERM = True
    # 04:14 deviation (after the 6-chip design failed: its best Llama layout pipelines over 6 stages, which AISim cannot
    # replay): fall back to the best single-stage layout and record the steady tok/s ratio single-stage / best layout.
    ss = False
    try:
        t0 = make_table(d, "llama31_70b", "fp8", 8192, 1024, 35.0)
    except SystemExit as e:
        if "pipelines" not in str(e):
            raise
        ss = True
        t0 = make_table(d, "llama31_70b", "fp8", 8192, 1024, 35.0, single_stage=True)
    cap = t0["kv_capacity_tokens_per_replica"] / 1024
    t = make_table(d, "llama31_70b", "fp8", 8192, 1024, 35.0, batch_cap=cap, single_stage=ss)
    t["single_stage_fallback"] = ss
    if ss:
        from model.chassis import chassis_params, evaluate
        b, I = E.build_design(d, "mid")
        _, tau, cf, em = E.SETTING
        P = E.serving_params(chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I))
        best = evaluate(b, "llama31_70b", "fp8", 8192, 1024, 1 / 35.0, P, drafts=(0,))
        one = evaluate(b, "llama31_70b", "fp8", 8192, 1024, 1 / 35.0, P, drafts=(0,), single_stage=True)
        t["single_stage_ratio"] = one["tok_s"] / best["tok_s"]
        t["best_layout"] = {k: best[k] for k in ("pp", "width", "groups", "batch", "tok_s", "kv_limited")}
    wd.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(t, indent=1, default=float))
    p.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
    return t


def main():
    rp_path = OUT / "stage2_llama.json"
    res = json.loads(rp_path.read_text()) if rp_path.exists() else {}
    c51 = json.loads((ROOT / "results/EXP51/cells.json").read_text())
    seed_cf = {tr: c51[f"L_hbm4|{tr}|trace"]["output_tok_s"] / c51[f"L_hbm4|{tr}|synthetic"]["output_tok_s"] for tr in P51.TR}
    for name in sys.argv[1:] or NAMES:
        s1 = S1["designs"][name]
        d = E.validate(s1["design"])
        row = res.get(name, dict(design=s1["design"], stage1=s1["estimate"], seed_factor=seed_cf, cells={}))
        wd = OUT / f"work_L_{name}"
        t = table(d, wd)
        row["table"] = dict(max_batch_at_ctx_max=t.get("max_batch_at_ctx_max"), replicas=t.get("replicas"),
                            kv_capacity_tokens_per_replica=t.get("kv_capacity_tokens_per_replica"),
                            op=t.get("model_operating_point"), price_usd=t.get("chassis", {}).get("price_usd"),
                            single_stage_fallback=t.get("single_stage_fallback"), single_stage_ratio=t.get("single_stage_ratio"),
                            best_layout=t.get("best_layout"))
        wc = OUT / f"cells_L_{name}"
        wc.mkdir(parents=True, exist_ok=True)
        rp = P51.module(P51.LLAMA, wc, None)
        c0 = P51.ch(t)
        for tr in P51.TR:
            for mean in (False, True):
                k = f"{tr}|{'synthetic' if mean else 'trace'}"
                if k in row["cells"]:
                    continue
                g = rp.goodput(str(wd / "t_ext.json"), tr, mean, c0, include_runs=True)
                sel = g.get("selected") or {}
                row["cells"][k] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                       median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"),
                                       win_p99_ttft_ms=sel.get("win_p99_ttft_ms"))
                res[name] = row
                rp_path.write_text(json.dumps(res, indent=1, default=float))
                print(name, k, row["cells"][k], flush=True)
        row["applied"] = {}
        for tr, lab in TRN.items():
            tc, sc = row["cells"][f"{tr}|trace"], row["cells"][f"{tr}|synthetic"]
            cf = tc["output_tok_s"] / sc["output_tok_s"] if sc["output_tok_s"] else None
            q = all((c["window_share"] or 0) >= 0.5 for c in (tc, sc))
            row["applied"][lab] = dict(design_factor=cf, seed_factor=seed_cf[tr], qualified=q,
                                       factor_ratio=cf / seed_cf[tr] if cf else None,
                                       applied=s1["estimate"][lab] * cf / seed_cf[tr] if cf else None,
                                       applied_single_stage=(s1["estimate"][lab] * cf / seed_cf[tr] * t["single_stage_ratio"]
                                                             if cf and t.get("single_stage_fallback") else None))
        res[name] = row
        rp_path.write_text(json.dumps(res, indent=1, default=float))
        print(name, json.dumps(row["applied"], default=float), flush=True)
    shutil.rmtree(OUT / "dummy", ignore_errors=True)


if __name__ == "__main__":
    main()

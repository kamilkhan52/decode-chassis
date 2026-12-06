"""EXP21 (Plan G1): attention-only chassis beside HGX B300. experiments/EXP21_attention_chassis_beside_b300.md

Usage: nice python3 -B tools/run_exp21.py [--workers 3]
  -> results/EXP21/part1_breakdown.json, results/EXP21/cases/<model>_<isl>_<u>_<setting>.json, results/EXP21/summary.json
Reruns skip finished cases.
"""
from __future__ import annotations

import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

OUT = ROOT / "results" / "EXP21"
OSL = 1024
WORKLOADS = [("deepseek_v3", "fp4", 8192), ("deepseek_v32", "fp4", 32768), ("deepseek_v32", "fp4", 131072),
             ("qwen3_235b", "fp8", 8192), ("llama31_70b", "fp8", 8192)]
SPEEDS = (35, 20, 50)
NS = (1, 2, 3, 4, 6, 8, 12, 16)
MEASURED_DSR1_35 = 45281.05394691881   # results/S1/gpu_ref_v2.json deepseek_v3|fp4|35|mid (measured B300 frontier)


def designs():
    """v3 grid, mid prices, Pareto-pruned on (four-year cost down; bandwidth, capacity, FP8, fabric up)."""
    import numpy as np
    import model.chassis as Ch
    from model.split_decode import PER_KW_4YR
    I = Ch.load_inputs(3)
    bs = [b for d in Ch.design_space(I) if (b := Ch.build(d, "mid", I))]
    X = np.array([[b["price_usd"] + b["power_w"] / 1e3 * PER_KW_4YR, -b["device"]["bw"] * b["design"].chips,
                   -b["device"]["cap"] * b["design"].chips, -b["device"]["fp8"] * b["design"].chips,
                   -b["design"].lanes * b["design"].chips, -b["design"].chips] for b in bs])
    keep = []
    for i in range(len(X)):
        dom = np.all(X <= X[i], axis=1) & np.any(X < X[i], axis=1)
        if not dom.any():
            keep.append(bs[i])
    return keep


def gpu_P(setting: str):
    from model.gpu_baseline import fitted_params
    P = fitted_params()
    if setting == "adversarial":
        P = replace(P, eta_attn=json.loads((OUT / "adversarial_eta.json").read_text())["eta_attn"])
    return P


def calibrate_adversarial():
    """Raise B300's attention efficiency until the model's DeepSeek-R1 8k/1k throughput at 35 tok/s matches the measured
    frontier: the 'all model error is in attention' case."""
    f = OUT / "adversarial_eta.json"
    if f.exists():
        return json.loads(f.read_text())
    from model.gpu_baseline import best_at_target, fitted_params
    P0 = fitted_params()
    tok = lambda e: 8 * best_at_target("b300", "deepseek_v3", "fp4", 8192 + 512, 8192 + 1024, 1 / 35,
                                       replace(P0, eta_attn=e), mtp=True)["tok_s_gpu"]
    lo, hi = P0.eta_attn, 1.0
    reach = tok(hi)
    if reach < MEASURED_DSR1_35:
        res = dict(eta_attn=hi, matched=False, model_tok_s=reach, measured_tok_s=MEASURED_DSR1_35)
    else:
        for _ in range(30):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if tok(mid) < MEASURED_DSR1_35 else (lo, mid)
        res = dict(eta_attn=hi, matched=True, model_tok_s=tok(hi), measured_tok_s=MEASURED_DSR1_35)
    res["fitted_eta_attn"] = P0.eta_attn
    OUT.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=1))
    return res


def part1():
    f = OUT / "part1_breakdown.json"
    if f.exists():
        return json.loads(f.read_text())
    from model.arch import kv_bytes_per_token, params
    from model.gpu_baseline import best_at_target, fitted_params
    from model.gpu_step import HW, W, _attn_width, precision_plan
    P = fitted_params()
    rows = []
    for mk, prec, isl in WORKLOADS:
        m = W["models"][mk]
        p, pr = params(m), precision_plan(mk, prec, HW["b300"])
        for u in (20, 35, 50):
            r = best_at_target("b300", mk, prec, isl + OSL / 2, isl + OSL, 1 / u, P, mtp=True)
            tot = sum(r["ms"].values())
            aw = r["attn_tp"]
            w_gpu = (p.experts_routed * pr.expert_b / r["tp"] + (p.total - p.experts_routed) * pr.other_b / aw)
            seqs_gpu = r["batch"] * aw / r["tp"] if m["attention"] == "mla" else r["batch"] / r["tp"]
            kv_gpu = seqs_gpu * kv_bytes_per_token(m, pr.kv_b, isl + OSL) * (isl + OSL)
            rows.append(dict(model=mk, isl=isl, u=u, layout=f"tp{r['tp']} ep{r['ep']} dp={r['dpattn']} a{aw} d{r['draft']}",
                             batch=r["batch"], kv_limited=r["kv_limited"], tok_s_server=8 * r["tok_s_gpu"],
                             step_ms=tot, share={k: v / tot for k, v in r["ms"].items()},
                             hbm_gb=dict(weights=w_gpu / 1e9, kv=kv_gpu / 1e9, cap=HW["b300"]["cap"] / 1e9)))
    OUT.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(rows, indent=1))
    return rows


_D = None
_T = {}


def _init():
    global _D
    _D = designs()


def case(args):
    mk, prec, isl, u, setting = args
    out = OUT / "cases" / f"{mk}_{isl // 1024}k_{u}_{setting}.json"
    if out.exists():
        return json.loads(out.read_text())
    from model.split_decode import SETTINGS, b300_alone, best_split, gpu_tables
    st = SETTINGS[setting]
    P = gpu_P(setting)
    ctx, ctx_max = isl + OSL / 2, isl + OSL
    key = (mk, isl, setting == "adversarial")
    if key not in _T:
        _T[key] = gpu_tables(mk, prec, ctx, ctx_max, P)
    T = _T[key]
    alone = b300_alone(mk, prec, ctx, ctx_max, 1 / u, P)
    best, best_by_mem = None, {}
    for b in _D:
        for N in NS:
            r = best_split(T, b, mk, ctx, ctx_max, 1 / u, N, st)
            if not r:
                continue
            r["design"] = b["design"].label()
            r["mem"] = b["design"].mem
            r["chassis_price_usd"] = b["price_usd"]
            r["chassis_kw"] = b["power_w"] / 1e3
            if best is None or r["per_4yr_usd"] > best["per_4yr_usd"]:
                best = r
            k = r["mem"]
            if k not in best_by_mem or r["per_4yr_usd"] > best_by_mem[k]["per_4yr_usd"]:
                best_by_mem[k] = r
    res = dict(model=mk, isl=isl, u=u, setting=setting, b300=alone, best=best,
               ratio_4yr=best["per_4yr_usd"] / alone["per_4yr_usd"] if best else None,
               ratio_kw=best["per_kw"] / alone["per_kw"] if best else None,
               ratio_tok_s=best["tok_s"] / alone["tok_s"] if best else None,
               by_mem={k: round(v["per_4yr_usd"] / alone["per_4yr_usd"], 3) for k, v in best_by_mem.items()})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str))
    return res


def reverse_bound():
    """Upper bound for the reverse split (experts on the chassis), MoE workloads only: B300 with zero expert time and
    no expert weights in HBM (more room for KV); the chassis charged only for streaming the experts touched each step
    and for their FLOPs, each at the cheapest four-year $ per attained GB/s or per attained FLOP/s in the v3 grid
    (lower bound on its cost); network and fixed chassis costs ignored."""
    f = OUT / "reverse_bound.json"
    if f.exists():
        return json.loads(f.read_text())
    import math
    from model.arch import params
    from model.gpu_baseline import drafts_for, fitted_params, layouts
    from model.gpu_step import HW, W, _attn_width, kv_bytes_per_token, precision_plan, step_time
    from model.split_decode import GPU_KW, GPU_PRICE, PER_KW_4YR, SETTINGS, b300_alone
    P = fitted_params()
    st = SETTINGS["central"]
    D = designs()
    c4 = lambda b: b["price_usd"] + b["power_w"] / 1e3 * PER_KW_4YR
    usd_per_bw = min(c4(b) / (b["device"]["bw"] * b["design"].chips * 0.62) for b in D)
    usd_per_flop = min(c4(b) / (b["device"]["fp8"] * b["design"].chips * 0.4547) for b in D)
    rows = []
    for mk, prec, isl in WORKLOADS:
        m = W["models"][mk]
        if m["type"] != "moe":
            continue
        p, pr = params(m), precision_plan(mk, prec, HW["b300"])
        ctx, ctx_max = isl + OSL / 2, isl + OSL
        for u, with_net in ((u, w) for u in SPEEDS for w in (False, True)):
            best = None
            for (tp, ep, dp, a), d in ((l, d) for l in layouts("b300", mk) for d in drafts_for(mk, True)):
                aw = _attn_width(tp, dp, a)
                free = HW["b300"]["cap"] * 0.9 - (p.total - p.experts_routed) * pr.other_b / aw
                kv_seq = kv_bytes_per_token(m, pr.kv_b, ctx_max) * ctx_max
                per_dev = kv_seq if m["attention"] == "mla" else kv_seq / min(aw, m["kv_heads"])
                bmax = (tp // aw) * free / per_dev
                def t(B, tp=tp, ep=ep, dp=dp, a=a, d=d):
                    s = step_time("b300", mk, prec, tp, ep, dp, B, ctx, P, attn_tp=a, draft=d)
                    net = 0.0
                    if with_net:   # one FP8 dispatch + BF16 combine of each token per MoE layer, 2 crossings per layer
                        net = (B * 8 / tp * (d + 1) * p.n_moe_layers * m["hidden"] * 3.0 / (st.nic_bw * st.eta_net)
                               + 2 * p.n_moe_layers * st.lat)
                    return (s.t_step - s.t_expert + net) / s.accept, s
                if bmax < 1 or t(1.0)[0] > 1 / u:
                    continue
                lo, hi = 1.0, bmax
                if t(hi)[0] <= 1 / u:
                    lo = hi
                else:
                    for _ in range(40):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if t(mid)[0] <= 1 / u else (lo, mid)
                tpot, s = t(lo)
                S = lo * 8 / tp
                T = S * (d + 1)
                q = 1 - (1 - m["active_experts"] / m["routed_experts"]) ** T
                ex_bytes = p.n_moe_layers * m["routed_experts"] * q * p.expert_params * pr.expert_b
                ex_flops = 2 * T * m["active_experts"] * p.expert_params * p.n_moe_layers
                step = tpot * s.accept
                ch_cost = max(ex_bytes / step * usd_per_bw, ex_flops / step * usd_per_flop)
                tok_s = S / tpot
                if best is None or tok_s / (GPU_PRICE["mid"] + GPU_KW * PER_KW_4YR + ch_cost) > best["per_4yr_usd"]:
                    best = dict(tok_s=tok_s, chassis_cost4_lower=ch_cost, S=S, layout=f"tp{tp} ep{ep} dp={dp} a{aw} d{d}",
                                per_4yr_usd=tok_s / (GPU_PRICE["mid"] + GPU_KW * PER_KW_4YR + ch_cost),
                                need_tbs=ex_bytes / step / 1e12, need_pflops=ex_flops / step / 1e15)
            alone = b300_alone(mk, prec, ctx, ctx_max, 1 / u, P)
            rows.append(dict(model=mk, isl=isl, u=u, network_charged=with_net, bound_ratio_4yr=best["per_4yr_usd"] / alone["per_4yr_usd"], **best))
    f.write_text(json.dumps(dict(usd_per_gbs=usd_per_bw * 1e9, usd_per_tflops=usd_per_flop * 1e12, rows=rows), indent=1))
    return json.loads(f.read_text())


def case_reverse(args):
    """Reverse split, full model (deviation: run because the bound exceeded 1.10; see the EXP21 note)."""
    mk, prec, isl, u, setting = args
    out = OUT / "reverse_cases" / f"{mk}_{isl // 1024}k_{u}_{setting}.json"
    if out.exists():
        return json.loads(out.read_text())
    from model.split_decode import SETTINGS, b300_alone, best_reverse, gpu_tables_reverse
    st = SETTINGS[setting]
    P = gpu_P(setting)
    ctx, ctx_max = isl + OSL / 2, isl + OSL
    key = ("rev", mk, isl, setting == "adversarial")
    if key not in _T:
        _T[key] = gpu_tables_reverse(mk, prec, ctx, ctx_max, P)
    T = _T[key]
    eta_gemm = P.eta_gemm if setting != "adversarial" else P.eta_gemm / 2   # adversarial: half the GPU-grade GEMM efficiency
    alone = b300_alone(mk, prec, ctx, ctx_max, 1 / u, P)
    best, by_mem = None, {}
    for b in _D:
        for N in NS:
            r = best_reverse(T, b, mk, prec, 1 / u, N, st, eta_gemm)
            if not r:
                continue
            r.update(design=b["design"].label(), mem=b["design"].mem, chassis_price_usd=b["price_usd"],
                     chassis_kw=b["power_w"] / 1e3)
            if best is None or r["per_4yr_usd"] > best["per_4yr_usd"]:
                best = r
            if r["mem"] not in by_mem or r["per_4yr_usd"] > by_mem[r["mem"]]["per_4yr_usd"]:
                by_mem[r["mem"]] = r
    res = dict(model=mk, isl=isl, u=u, setting=setting, b300=alone, best=best,
               ratio_4yr=best["per_4yr_usd"] / alone["per_4yr_usd"] if best else None,
               ratio_kw=best["per_kw"] / alone["per_kw"] if best else None,
               ratio_tok_s=best["tok_s"] / alone["tok_s"] if best else None,
               by_mem={k: round(v["per_4yr_usd"] / alone["per_4yr_usd"], 3) for k, v in by_mem.items()})
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str))
    return res


def main_reverse(workers: int):
    jobs = [(mk, prec, isl, u, s) for mk, prec, isl in WORKLOADS if mk != "llama31_70b"
            for s in ("central", "favourable", "adversarial") for u in SPEEDS]
    with ProcessPoolExecutor(workers, initializer=_init) as ex:
        res = list(ex.map(case_reverse, jobs, chunksize=3))
    summ = [dict(model=r["model"], isl=r["isl"], u=r["u"], setting=r["setting"],
                 ratio_4yr=round(r["ratio_4yr"], 3) if r["ratio_4yr"] else None,
                 ratio_kw=round(r["ratio_kw"], 3) if r["ratio_kw"] else None,
                 ratio_tok_s=round(r["ratio_tok_s"], 3) if r["ratio_tok_s"] else None,
                 N=r["best"]["N"] if r["best"] else None, mode=r["best"]["mode"] if r["best"] else None,
                 design=r["best"]["design"] if r["best"] else None, by_mem=r["by_mem"]) for r in res]
    (OUT / "reverse_summary.json").write_text(json.dumps(summ, indent=1))
    for s_ in summ:
        print(s_)


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
    if "--reverse" in sys.argv:
        return main_reverse(workers)
    part1()
    print(calibrate_adversarial())
    # Group a workload's cases in one worker so its GPU tables are built once per setting family.
    jobs = [(mk, prec, isl, u, s) for mk, prec, isl in WORKLOADS for s in ("central", "favourable", "adversarial")
            for u in SPEEDS]
    with ProcessPoolExecutor(workers, initializer=_init) as ex:
        res = list(ex.map(case, jobs, chunksize=3))
    summ = [dict(model=r["model"], isl=r["isl"], u=r["u"], setting=r["setting"],
                 ratio_4yr=round(r["ratio_4yr"], 3) if r["ratio_4yr"] else None,
                 ratio_kw=round(r["ratio_kw"], 3) if r["ratio_kw"] else None,
                 ratio_tok_s=round(r["ratio_tok_s"], 3) if r["ratio_tok_s"] else None,
                 N=r["best"]["N"] if r["best"] else None, mode=r["best"]["mode"] if r["best"] else None,
                 design=r["best"]["design"] if r["best"] else None, by_mem=r["by_mem"]) for r in res]
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1))
    rb = reverse_bound()
    for r in rb["rows"]:
        print("reverse bound", r["model"], r["isl"], r["u"], r["network_charged"], round(r["bound_ratio_4yr"], 3))
    for s in summ:
        print(s)


if __name__ == "__main__":
    main()

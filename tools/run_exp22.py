"""EXP22 (Plan G1b): harden the experts-on-chassis split. experiments/EXP22_harden_experts_on_chassis.md

One-factor-at-a-time decomposition of EXP21's adversarial reverse split, plus routing imbalance, redundant experts,
the MTP draft layer's experts in HBM, and prices set against the chassis. Reuses tools/run_exp21.py.

Usage: nice python3 -B tools/run_exp22.py [--workers 3]
  -> results/EXP22/cases/<model>_<isl>_<u>_<setting>.json, results/EXP22/summary.json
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

import run_exp21 as R21  # noqa: E402

OUT = ROOT / "results" / "EXP22"
MOE = [w for w in R21.WORKLOADS if w[0] != "llama31_70b"]


def settings(mk: str = "deepseek_v3") -> dict:
    """name -> (Setting, gpu P family, chassis price scenario, GPU price scenario), for model `mk` (the static-skew
    points differ between DeepSeek and Qwen3)."""
    from model.split_decode import SETTINGS
    IMB = json.loads((OUT / "imbalance_inputs.json").read_text())   # from docs/lit/J, written before any run
    fam = "qwen3" if mk.startswith("qwen3") else "deepseek"
    pts = lambda v: tuple(tuple(x) for x in v)
    c = SETTINGS["central"]
    # Corrections of EXP21's known optimism (not stresses): draft-layer experts charged to HBM; EPLB-style redundant
    # experts (1/8 extra) with the residual routing skew measured after rebalancing.
    c22 = replace(c, name="central22", draft_experts_hbm=True, imb_pts=pts(IMB["rebalanced_central"]),
                  replicas_ch=IMB["replicas"])
    a = SETTINGS["adversarial"]
    drift = pts(IMB["rebalanced_drift"])
    S = {
        "central21": (c, "fit", "mid", "mid"),                    # EXP21 reproduction check
        "central22": (c22, "fit", "mid", "mid"),
        "s1_no_pingpong": (replace(c22, name="s1", pingpong=False), "fit", "mid", "mid"),
        "s2_layer_53us": (replace(c22, name="s2", tau_layer_ch=a.tau_layer_ch), "fit", "mid", "mid"),
        "s3_cross_20us": (replace(c22, name="s3", lat=a.lat), "fit", "mid", "mid"),
        "s4_link_high": (replace(c22, name="s4", link_usd=a.link_usd), "fit", "mid", "mid"),
        "s5_gemm_half": (replace(c22, name="s5", gemm_scale_ch=0.5), "fit", "mid", "mid"),
        "s6_b300_frontier": (c22, "adv", "mid", "mid"),
        "s7_net_eq": (replace(c22, name="s7", eta_net=SETTINGS["central_neteq"].eta_net), "fit", "mid", "mid"),
        "s8_skew_drift": (replace(c22, name="s8", imb_pts=drift), "fit", "mid", "mid"),
        "s9_prices": (c22, "fit", "high", "low"),
        # descriptive, not in the decision rule: no rebalancing at all
        "d_static_central": (replace(c22, name="dsc", imb_pts=pts(IMB["static_central"][fam]), replicas_ch=0.0),
                             "fit", "mid", "mid"),
        "d_static_pess": (replace(c22, name="dsp", imb_pts=pts(IMB["static_pess"][fam]), replicas_ch=0.0),
                          "fit", "mid", "mid"),
        # post hoc (deviation 1): partial overlap
        **{f"p_overlap_{int(w * 100)}": (replace(c22, name=f"po{w}", overlap_frac=w), "fit", "mid", "mid")
           for w in (0.5, 0.75, 0.9)},
        "adv22": (replace(a, name="adv22", draft_experts_hbm=True, imb_pts=drift, replicas_ch=IMB["replicas"],
                          gemm_scale_ch=0.5), "adv", "mid", "mid"),
    }
    return S


SPEED_SETTINGS = {35: None, 20: ("central22",), 50: ("central22",)}   # None = all settings

_D = {}
_T = {}


def _designs(scen: str):
    if scen not in _D:
        if scen == "mid":
            _D[scen] = R21.designs()
        else:
            import numpy as np
            import model.chassis as Ch
            from model.split_decode import PER_KW_4YR
            I = Ch.load_inputs(3)
            bs = [b for d in Ch.design_space(I) if (b := Ch.build(d, scen, I))]
            X = np.array([[b["price_usd"] + b["power_w"] / 1e3 * PER_KW_4YR, -b["device"]["bw"] * b["design"].chips,
                           -b["device"]["cap"] * b["design"].chips, -b["device"]["fp8"] * b["design"].chips,
                           -b["design"].lanes * b["design"].chips, -b["design"].chips] for b in bs])
            _D[scen] = [bs[i] for i in range(len(X))
                        if not (np.all(X <= X[i], axis=1) & np.any(X < X[i], axis=1)).any()]
    return _D[scen]


def case(args):
    mk, prec, isl, u, name = args
    out = OUT / "cases" / f"{mk}_{isl // 1024}k_{u}_{name}.json"
    if out.exists():
        return json.loads(out.read_text())
    from model.split_decode import b300_alone, best_reverse, gpu_tables_reverse
    st, pfam, ch_scen, gpu_scen = settings(mk)[name]
    P = R21.gpu_P("adversarial" if pfam == "adv" else "central")
    ctx, ctx_max = isl + R21.OSL / 2, isl + R21.OSL
    key = (mk, isl, pfam, st.draft_experts_hbm)
    if key not in _T:
        _T[key] = gpu_tables_reverse(mk, prec, ctx, ctx_max, P, draft_experts_hbm=st.draft_experts_hbm)
    T = _T[key]
    alone = b300_alone(mk, prec, ctx, ctx_max, 1 / u, P, scen=gpu_scen)
    best = None
    for b in _designs(ch_scen):
        for N in R21.NS:
            r = best_reverse(T, b, mk, prec, 1 / u, N, st, P.eta_gemm, scen=gpu_scen)
            if not r:
                continue
            r.update(design=b["design"].label(), mem=b["design"].mem, flop_per_byte=b["design"].flop_per_byte,
                     chips=b["design"].chips * N, chassis_price_usd=b["price_usd"], chassis_kw=b["power_w"] / 1e3)
            if best is None or r["per_4yr_usd"] > best["per_4yr_usd"]:
                best = r
    if best:
        from model.split_decode import imbalance_at
        best["imbalance"] = st.imb_ch * imbalance_at(st.imb_pts, best["chips"])
    res = dict(model=mk, isl=isl, u=u, setting=name, b300=alone, best=best,
               ratio_4yr=best["per_4yr_usd"] / alone["per_4yr_usd"] if best else None,
               ratio_kw=best["per_kw"] / alone["per_kw"] if best else None,
               ratio_tok_s=best["tok_s"] / alone["tok_s"] if best else None)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(res, indent=1, default=str))
    return res


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 3
    names = list(settings())
    jobs = [(mk, prec, isl, u, s) for mk, prec, isl in MOE for u, only in SPEED_SETTINGS.items()
            for s in (only or names)]
    with ProcessPoolExecutor(workers) as ex:
        res = list(ex.map(case, jobs, chunksize=2))
    summ = [dict(model=r["model"], isl=r["isl"], u=r["u"], setting=r["setting"],
                 ratio_4yr=round(r["ratio_4yr"], 3) if r["ratio_4yr"] else None,
                 ratio_kw=round(r["ratio_kw"], 3) if r["ratio_kw"] else None,
                 N=r["best"]["N"] if r["best"] else None, mode=r["best"]["mode"] if r["best"] else None,
                 design=r["best"]["design"] if r["best"] else None,
                 imbalance=round(r["best"]["imbalance"], 3) if r["best"] else None,
                 b300_tok_s=round(r["b300"]["tok_s"]), split_tok_s=round(r["best"]["tok_s"]) if r["best"] else None)
            for r in res]
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1))
    for s_ in summ:
        print(s_)


if __name__ == "__main__":
    main()

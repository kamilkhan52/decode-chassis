"""Best GPU decode configuration at a per-user speed target, using the calibrated step model (Plan 2.3).

Decode-only (disaggregated serving: prefill runs elsewhere, as in our chassis comparison). For each
parallel layout (tensor-parallel width, expert-parallel, data-parallel attention) the largest batch that meets the
time-per-output-token target and fits in HBM gives the decode tokens/s per GPU. The best layout wins.
"""
from __future__ import annotations

import json
import pathlib

from model.gpu_step import HW, Params, max_batch, step_time

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIT = ROOT / "results" / "EXP01" / "fit.json"
MTP_FIT = ROOT / "results" / "EXP03" / "mtp_fit.json"
TAU_FIT = ROOT / "results" / "EXP03" / "tau_scaling.json"


def use_calibration(fit: str | pathlib.Path, mtp_fit: str | pathlib.Path) -> None:
    """Switch this process to another calibration (EXP06: results/EXP06/fit*.json and mtp_fit.json)."""
    global FIT, MTP_FIT
    FIT, MTP_FIT = pathlib.Path(fit), pathlib.Path(mtp_fit)


# Models whose public checkpoints ship an MTP head that serving stacks use for speculative decoding (EXP03).
MTP_MODELS = {"deepseek_v3", "deepseek_v32"}


def fitted_params() -> Params:
    P = Params(**json.loads(FIT.read_text())["params"]) if FIT.exists() else Params()
    if MTP_FIT.exists():
        P.mtp_alpha = json.loads(MTP_FIT.read_text())["alpha"]
    if TAU_FIT.exists():
        P.tau_hidden_exp = json.loads(TAU_FIT.read_text())["tau_hidden_exp"]
    return P


def drafts_for(model_key: str, mtp: bool) -> tuple:
    return (0, 1, 2, 3) if (mtp and model_key in MTP_MODELS) else (0,)


def layouts(hw_key: str, model_key: str):
    moe = model_key in ("deepseek_v3", "deepseek_v32", "kimi_k2", "qwen3_235b", "gpt_oss_120b", "qwen35_397b")  # qwen35: EXP56
    dom = HW[hw_key].get("nvl_domain", 8)
    for tp in (1, 2, 4, 8, 16, 32, 64, 72):
        if tp > dom:
            break
        yield tp, 1, False, None
        if moe and tp > 1:
            yield tp, tp, False, None
            a = 1
            while a < tp:                       # data-parallel attention, optionally tensor-parallel in groups of a
                yield tp, tp, True, a
                a *= 2


def tpot_at(hw_key, model_key, prec, tp, ep, dp, batch, ctx, P, a=None, d=0):
    return step_time(hw_key, model_key, prec, tp, ep, dp, batch, ctx, P, attn_tp=a, draft=d)


def best_at_target(hw_key: str, model_key: str, prec: str, ctx: float, ctx_max: int, tpot_target: float,
                   P: Params | None = None, mtp: bool = False) -> dict | None:
    """mtp=True lets models with an MTP head use draft depth 0..3 (EXP03); the best depth wins per layout."""
    P = P or fitted_params()
    best = None
    for (tp, ep, dp, a), d in ((lay, d) for lay in layouts(hw_key, model_key) for d in drafts_for(model_key, mtp)):
        tpot_at_d = lambda *x, **k: tpot_at(*x, **k, d=d)
        bmax = max_batch(hw_key, model_key, prec, tp, dp, ctx_max, attn_tp=a)
        if bmax < 1:
            continue
        if tpot_at_d(hw_key, model_key, prec, tp, ep, dp, 1, ctx, P, a).tpot > tpot_target:
            continue
        lo, hi = 1.0, float(bmax)        # TPOT rises with batch: bisect for the largest feasible batch
        if tpot_at_d(hw_key, model_key, prec, tp, ep, dp, hi, ctx, P, a).tpot <= tpot_target:
            lo = hi
        else:
            for _ in range(40):
                mid = (lo + hi) / 2
                if tpot_at_d(hw_key, model_key, prec, tp, ep, dp, mid, ctx, P, a).tpot <= tpot_target:
                    lo = mid
                else:
                    hi = mid
        s = tpot_at_d(hw_key, model_key, prec, tp, ep, dp, lo, ctx, P, a)
        tok_gpu = lo / s.tpot / tp
        if best is None or tok_gpu > best["tok_s_gpu"]:
            best = dict(hw=hw_key, model=model_key, prec=prec, draft=d, accept=s.accept, tp=tp, ep=ep, dpattn=dp, attn_tp=a or (1 if dp else tp), batch=lo,
                        tpot_ms=s.tpot * 1e3, tok_s_user=1 / s.tpot, tok_s_gpu=tok_gpu,
                        kv_limited=lo >= bmax - 1e-6,
                        ms=dict(nonexpert=s.t_nonexpert * 1e3, expert=s.t_expert * 1e3, attn=s.t_attn * 1e3,
                                comm=s.t_comm * 1e3, fixed=s.t_fixed * 1e3, draft=s.t_draft * 1e3))
    return best


def frontier(hw_key, model_key, prec, isl, osl, targets_tok_s_user, P=None, mtp=False):
    ctx = isl + osl / 2
    return [best_at_target(hw_key, model_key, prec, ctx, isl + osl, 1 / u, P, mtp) for u in targets_tok_s_user]


if __name__ == "__main__":
    for hw, mk, prec in [("b300", "deepseek_v3", "fp4"), ("h200", "deepseek_v3", "fp8"), ("b300", "llama31_70b", "fp8"),
                         ("h200", "llama31_70b", "fp8")]:
        print(hw, mk, prec, "8k in / 1k out, decode only")
        for r in frontier(hw, mk, prec, 8192, 1024, [20, 35, 50, 75, 100, 150]):
            if r:
                print(f"  {r['tok_s_user']:6.1f} tok/s/user  {r['tok_s_gpu']:7.0f} tok/s/GPU  tp{r['tp']} ep{r['ep']} "
                      f"dp={r['dpattn']} B={r['batch']:.0f} kvlim={r['kv_limited']}  ms={ {k: round(v, 2) for k, v in r['ms'].items()} }")

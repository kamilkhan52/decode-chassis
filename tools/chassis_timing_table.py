"""Plan 4.2: decode step-time table for AISim's `chassis_table` timing provider (our AISim branch, see
docs/aisim_chassis_provider.md).

For one chassis design (search design JSON or program, any memory type) and one workload, pick the layout our model
uses at the per-user speed target without MTP (model/chassis.py `evaluate`, drafts=(0,)), then tabulate one replica's
decode step time over (running batch, mean context length) with model/gpu_step.py `step_time` at the evaluator's
reference setting (GPU-equal overheads: 53 us per layer, NVLink-equal collectives, memory efficiency 0.62). Also write
the replica's KV capacity in tokens (free memory after weights / KV bytes per token), which AISim needs as an explicit
capacity because the chassis has no GPU memory model.

Usage: nice python3 -B tools/chassis_timing_table.py DESIGN OUT.json [--model deepseek_v3 --prec fp4 --isl 8192
       --osl 1024 --u 35]
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def load_design(arg: str) -> dict:
    from search import evaluator as E
    p = pathlib.Path(arg)
    return E.validate(json.loads(p.read_text()) if p.suffix == ".json" else E.load_design(str(p)))


def make_table(design: dict, model: str, prec: str, isl: int, osl: int, u: float, batch_cap: float | None = None,
               single_stage: bool = False) -> dict:
    """batch_cap (EXP49 amendment A): extend the batch rows up to this value (default: 1.3x the max batch at isl + osl).
    single_stage (EXP62): best layout without pipeline stages (AISim tables support pp = 1 only)."""
    from dataclasses import replace
    from search import evaluator as E
    from model.chassis import chassis_params, evaluate
    from model.gpu_step import step_time, max_batch, W, params, precision_plan, device
    from model.arch import kv_bytes_per_token

    b, I = E.build_design(design, "mid")
    if b is None:
        raise SystemExit("design infeasible at mid inputs")
    _, tau, cf, em = E.SETTING
    P = chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
    if isl <= E.TERM_MAX_ISL:          # as search/evaluator.score (EXP73 basis-fix review, 15 Dec): term only <= 32k
        P = E.serving_params(P)
    ev = evaluate(b, model, prec, isl, osl, 1 / u, P, drafts=(0,), single_stage=single_stage)
    if ev is None:
        raise SystemExit("no layout meets the per-user speed target")
    if ev["pp"] != 1:
        raise SystemExit(f"best layout pipelines over {ev['pp']} stages; the AISim table supports pp = 1 only")
    dev = b["device"]
    gw, ep, dp, a = ev["width"], ev["ep"], ev["dpattn"], (ev["attn_tp"] if ev["dpattn"] else None)
    ctx_max = isl + osl
    bmax = max_batch(dev, model, prec, gw, dp, ctx_max, attn_tp=a)
    m = W["models"][model]
    pr = precision_plan(model, prec, device(dev))
    kvb = kv_bytes_per_token(m, pr.kv_b, ctx_max)
    cap_tokens = int(bmax * ctx_max)
    batches = sorted({1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 3072, 4096}
                     | {int(round(bmax)), int(round(bmax * 1.25)) + 1})
    if batch_cap:
        batches = sorted(set(batches) | {int(round(batch_cap))})
    batches = [x for x in batches if x <= max(2, bmax * 1.3, (batch_cap or 0) + 1)]
    # Up to 128k + 4k so that trace replays (Mooncake windows reach 122k-token prompts) never clamp.
    contexts = sorted({256, 1024, 2048, 4096, 6144, 8192, 8704, 9216, 12288, 16384, 24576, 32768, 49152, 65536,
                       98304, 135168} | {isl + osl // 2})
    tab = [[step_time(dev, model, prec, gw, ep, dp, float(B), float(c), P, attn_tp=a).t_step * 1e3 for c in contexts]
           for B in batches]
    mean_ctx = isl + osl / 2
    check = step_time(dev, model, prec, gw, ep, dp, ev["batch"], mean_ctx, P, attn_tp=a).t_step * 1e3
    return dict(
        provider_config=dict(batch=[float(x) for x in batches], context=[float(c) for c in contexts], decode_ms=tab,
                             prefill_ms_per_token=0.0, prefill_fixed_ms=0.0,
                             # AISim's report needs an estimator name for every role (python.rs timing_provenance)
                             estimation_mode="chassis_table",
                             label=f"decode-chassis {design['memory']} {model} {prec} (model/gpu_step.py)"),
        replicas=ev["groups"], replica_width_chips=gw, ep=ep, dpattn=dp, attn_tp=a,
        kv_bytes_per_token=kvb, kv_capacity_tokens_per_replica=cap_tokens, max_batch_at_ctx_max=bmax,
        model_operating_point=dict(batch_per_replica=ev["batch"], tpot_ms=ev["tpot_ms"], tok_s_chassis=ev["tok_s"],
                                   step_ms_check=check, kv_limited=ev["kv_limited"]),
        chassis=dict(price_usd=b["price_usd"], power_w=b["power_w"], chips=b["design"].chips),
        workload=dict(model=model, prec=prec, isl=isl, osl=osl, tok_s_per_user=u),
        setting=dict(tau_layer_us=tau, coll_factor=cf, eta_mem=em, mtp="off"),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("design")
    ap.add_argument("out")
    ap.add_argument("--model", default="deepseek_v3")
    ap.add_argument("--prec", default="fp4")
    ap.add_argument("--isl", type=int, default=8192)
    ap.add_argument("--osl", type=int, default=1024)
    ap.add_argument("--u", type=float, default=35)
    a = ap.parse_args()
    t = make_table(load_design(a.design), a.model, a.prec, a.isl, a.osl, a.u)
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(t, indent=1))
    (out.with_suffix(".provider.json")).write_text(json.dumps(t["provider_config"]))
    o = t["model_operating_point"]
    print(f"replicas {t['replicas']} x {t['replica_width_chips']} chips; KV {t['kv_capacity_tokens_per_replica']:,} "
          f"tokens per replica ({t['kv_bytes_per_token']:.0f} B/token); model: batch {o['batch_per_replica']:.0f} per "
          f"replica, TPOT {o['tpot_ms']:.1f} ms, {o['tok_s_chassis']:,.0f} tok/s per chassis")


if __name__ == "__main__":
    main()

"""EXP03 runner: MTP on both sides, speeds 20-100 tok/s per user, one fixed chassis design
(experiments/EXP03_mtp_both_sides_fixed_design.md).

Usage: nice python3 -B tools/run_exp03.py [--workers 4]      -> results/EXP03/cases/*.json (phase 1)
       nice python3 -B tools/run_exp03.py --fixed            -> results/EXP03/fixed/*.json (phase 2, after phase 1)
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
from run_exp02 import GPU_PRICE, ISL, MODELS, OSL, SETTINGS as S02, interp_frontier  # noqa: E402

OUT = ROOT / "results" / "EXP03"
SPEEDS = [20, 35, 50, 75, 100]
SETTINGS = {k: S02[k] for k in ("base", "gpu_equal_overheads", "optimistic_overheads", "reference", "sober",
                                "as_measured_rtx_pro")}
# Acceptance sensitivity (prereg: alpha refitted per hardware, the spread is the uncertainty): DeepSeek only.
ALPHA_SETTINGS = {"reference_alpha_low": ("reference", "b200"), "reference_alpha_high": ("reference", "gb300")}
FIXED_FROM = ("deepseek_v3", 35, "reference")


def mtp_fit():
    return json.loads((OUT / "mtp_fit.json").read_text())


def measured_frontier(model, prec):
    """Pareto frontier of measured HGX B300 disaggregated decode, with and without MTP."""
    import calibrate_gpu as C
    from exp01_report import pareto
    if not hasattr(measured_frontier, "pts"):
        measured_frontier.pts = C.load_points("none") + C.load_points("mtp")
    sel = [(1 / r["tpot"], 8 * r["batch"] / r["tpot"] / r["tp"], r["spec"]) for r in measured_frontier.pts
           if (r["hw"], r["model"], r["prec"], r["isl"], r["osl"]) == ("b300", model, prec, ISL, OSL) and r["disagg"]]
    return [(u, g) for u, g, *_ in pareto(sel)]


def gpu_side(model, prec, u, P):
    from model.gpu_baseline import best_at_target
    m = best_at_target("b300", model, prec, ISL + OSL / 2, ISL + OSL, 1 / u, P, mtp=True)
    model_tok = 8 * m["tok_s_gpu"] if m else 0.0
    meas = interp_frontier(measured_frontier(model, prec), u)
    return dict(gpu_tok_s=max(model_tok, meas), gpu_model_tok_s=model_tok, gpu_measured_tok_s=meas,
                model_correction=max(1.0, meas / model_tok) if model_tok else 1.0,
                gpu_draft=m["draft"] if m else None,
                gpu_layout=(f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} attn_tp={m['attn_tp']} d={m['draft']}" if m else ""))


def params_for(setting):
    from model.chassis import chassis_params
    base = ALPHA_SETTINGS.get(setting, (setting, None))
    scen, tau, cf, em = SETTINGS[base[0]]
    P = chassis_params(scen, tau_layer_us=tau, coll_factor=cf, eta_mem=em)
    if base[1]:
        P = replace(P, mtp_alpha=mtp_fit()["alpha_per_hw"][base[1]])
    return scen, P


def run_case(args):
    model, prec, u, setting = args
    f = OUT / "cases" / f"{model}_{prec}_{u}_{setting}.json"
    if f.exists():
        return json.loads(f.read_text())
    from model.chassis import as_row, build, design_space, evaluate
    from model.gpu_baseline import drafts_for
    scen, P = params_for(setting)
    dr = drafts_for(model, True)
    rows = []
    for d in design_space():
        b = build(d, scen)
        if not b:
            continue
        ev = evaluate(b, model, prec, ISL, OSL, 1 / u, P, drafts=dr)
        if ev:
            rows.append(as_row(b, ev))
    rows.sort(key=lambda r: -r["tok_s_per_kusd"])
    best_by_mem = {}
    for r in rows:
        best_by_mem.setdefault(r["mem"], r)
    # The GPU side always uses the EXP01 GPU overheads and the B300-fitted alpha, except in the alpha settings.
    from model.gpu_baseline import fitted_params
    Pg = fitted_params()
    if setting in ALPHA_SETTINGS:
        Pg = replace(Pg, mtp_alpha=P.mtp_alpha)
    g = gpu_side(model, prec, u, Pg)
    gp = GPU_PRICE[scen]
    res = dict(model=model, prec=prec, tok_s_user=u, setting=setting, scen=scen, mtp_alpha=P.mtp_alpha,
               n_feasible=len(rows), best=rows[0] if rows else None, best_by_mem=best_by_mem,
               best_throughput=max(rows, key=lambda r: r["tok_s"]) if rows else None,
               gpu_price_usd=gp, **g, gpu_tok_s_per_kusd=g["gpu_tok_s"] / gp * 1e3)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=1))
    return res


def run_fixed(args):
    """Phase 2: the fixed design (best DeepSeek-R1 at 35 tok/s per user, reference setting) on every case."""
    model, prec, u, setting = args
    f = OUT / "fixed" / f"{model}_{prec}_{u}_{setting}.json"
    if f.exists():
        return json.loads(f.read_text())
    from model.chassis import Design, as_row, build, evaluate
    from model.gpu_baseline import drafts_for
    src = json.loads((OUT / "cases" / "{}_fp4_{}_{}.json".format(*FIXED_FROM)).read_text())["best"]
    d = Design(src["mem"], src["units"], src["cap_gb"], src["flop_per_byte"], src["lanes"], src["chips"])
    scen, P = params_for(setting)
    b = build(d, scen)
    ev = evaluate(b, model, prec, ISL, OSL, 1 / u, P, drafts=drafts_for(model, True)) if b else None
    res = dict(model=model, prec=prec, tok_s_user=u, setting=setting, design=d.label(), row=as_row(b, ev) if b else None,
               feasible=ev is not None)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(res, indent=1))
    return res


def jobs():
    out = [(m, p, u, s) for (m, p) in MODELS for u in SPEEDS for s in SETTINGS]
    out += [("deepseek_v3", "fp4", u, s) for u in SPEEDS for s in ALPHA_SETTINGS]
    # DeepSeek first (MTP, slowest; and the fixed design depends on it).
    return sorted(out, key=lambda j: (j[0] != "deepseek_v3", j[2] != 35))


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    fn = run_fixed if "--fixed" in sys.argv else run_case
    js = [j for j in jobs() if fn is run_case or j[3] in SETTINGS]
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(fn, js):
            print(r["model"], r["tok_s_user"], r["setting"], flush=True)


if __name__ == "__main__":
    main()

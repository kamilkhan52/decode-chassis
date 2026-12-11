"""EXP41: rack-level comparison of the chassis leaders against GB300 NVL72 (Plan Phase 7).

GPU side, GPU-favourable as the B300 reference in search/evaluator.gpu_reference:
  measured InferenceX GB300 NVL72 disaggregated decode frontier (DeepSeek-R1 FP4 8k/1k, MTP and none, measured lengths,
  per decode GPU) at u tok/s per user, x 72 GPUs; other workloads from the calibrated gb300 step model raised by GB300's
  own R1 measured / model factor; the better of model and measurement wins.
Chassis side: per-workload ratios against B300 from search.evaluator.score (v5.5), times the family's AISim real-traffic
correction (hook / steady search score), converted to NVL72 with (B300 per four-year $) / (NVL72 per four-year $).
Output: results/EXP41/analysis.json
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP41"

# assets/prices.csv (vault), rack only: Loop Capital 2026-08 low, BofA / Morgan Stanley 2026-05/07 mid, Data Gravity
# Aug 2026 purchase orders high.
NVL72_PRICE = {"low": 3.70e6, "mid": 4.00e6, "high": 4.97e6}
NVL72_KW = {"typical": 135.0, "max": 142.0}     # Lenovo LP2357 typical; NVIDIA reference architecture "up to"
NVL72_GPUS = 72
RACK_U = 48
CHASSIS_U = 10
CHASSIS_PER_RACK = 4        # 40U of chassis + 8U for top-of-rack switch and power distribution [estimate]
B300_PER_RACK = 4           # Supermicro SuperCluster B300 datasheet: four 8U HGX B300 nodes, about 60 kW per rack
B300_KW_DATASHEET = 15.0    # same datasheet, full load per node (the evaluator's B300 four-year cost uses 14 kW)
HOOK = {"gddr7_switch": 0.5322, "custom_torus": 0.4893}   # AISim-corrected search scores (EXP40 v5.5, EXP40 c)


def gpu_frontier(hw: str, model: str = "deepseek_v3", prec: str = "fp4", isl: int = 8192, osl: int = 1024):
    import calibrate_gpu as C
    from exp01_report import pareto
    C.set_lengths("measured")
    if not hasattr(gpu_frontier, "pts"):
        gpu_frontier.pts = C.load_points("none") + C.load_points("mtp")
    sel = [(1 / r["tpot"], r["batch"] / r["tpot"] / r["tp"], r["spec"], r["date"]) for r in gpu_frontier.pts
           if (r["hw"], r["model"], r["prec"], r["isl"], r["osl"]) == (hw, model, prec, isl, osl) and r["disagg"]]
    return pareto(sel)


def per_gpu_tok_s(hw: str, model: str, prec: str, u: float, isl: int, P) -> dict:
    """Tokens/s per decode GPU: max(model x R1 factor, measured), as evaluator.gpu_reference does for B300."""
    from run_exp02 import interp_frontier
    from model.gpu_baseline import best_at_target
    ISL, OSL = 8192, 1024
    f_r1 = gpu_frontier(hw)
    meas_r1 = interp_frontier([(a, b) for a, b, *_ in f_r1], 35)
    m_r1 = best_at_target(hw, "deepseek_v3", "fp4", ISL + OSL / 2, ISL + OSL, 1 / 35, P, mtp=True)
    factor = max(1.0, meas_r1 / m_r1["tok_s_gpu"]) if m_r1 else 1.0
    m = best_at_target(hw, model, prec, isl + OSL / 2, isl + OSL, 1 / u, P, mtp=True)
    model_tok = m["tok_s_gpu"] if m else 0.0
    meas = 0.0
    if (model, prec) == ("deepseek_v3", "fp4") and isl == ISL:
        meas = interp_frontier([(a, b) for a, b, *_ in f_r1], u)
    if meas > 0:
        tok, src = max(model_tok, meas), "measured" if meas >= model_tok else "model"
    else:
        tok, src = model_tok * factor, "model x R1 factor"
    lay = (f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} attn_tp={m['attn_tp']} d={m['draft']}" if m else "")
    return dict(tok_s_gpu=tok, model_tok_s_gpu=model_tok, measured_tok_s_gpu=meas, r1_factor=factor, source=src,
                layout=lay)


def four_year(price: float, kw: float) -> float:
    from search.evaluator import PER_KW_4YR
    return price + kw * PER_KW_4YR


def main():
    from search import evaluator as E
    from model.gpu_baseline import fitted_params
    OUT.mkdir(parents=True, exist_ok=True)
    P = fitted_params()
    E.SWITCH_TRAY_RULE = True
    E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
    a37 = json.loads((ROOT / "results" / "EXP37" / "analysis.json").read_text())
    designs = {"gddr7_switch": copy.deepcopy(a37["gddr7"]["switch"]["design"])}
    t = json.loads((ROOT / "results" / "EXP40" / "custom_torus_hook.json").read_text())
    designs["custom_torus"] = copy.deepcopy(t["design"])

    out = {"inputs": dict(nvl72_price=NVL72_PRICE, nvl72_kw=NVL72_KW, b300_price=None, per_kw_4yr=E.PER_KW_4YR,
                          rack_u=RACK_U, chassis_u=CHASSIS_U, chassis_per_rack=CHASSIS_PER_RACK, hook=HOOK),
           "frontiers": {}, "gpu": {}, "chassis": {}}
    from run_exp02 import GPU_PRICE
    out["inputs"]["b300_price"] = GPU_PRICE
    for hw in ("b300", "gb300"):
        out["frontiers"][hw] = [dict(u=round(a, 2), tok_s_gpu=round(b, 1), spec=s, date=d) for a, b, s, d in gpu_frontier(hw)]

    cases = [(*E._case(c),) for c in E.SEARCH] + [(*E._case(c),) for c in E.HELDOUT]
    names = {E._case_key(m, u, isl): (m, p, u, isl) for m, p, u, isl in cases}
    search_keys = [E._case_key(*[E._case(c)[i] for i in (0, 2, 3)]) for c in E.SEARCH]

    # GPU side per workload
    for key, (m, p, u, isl) in names.items():
        g = {}
        for hw in ("b300", "gb300"):
            g[hw] = per_gpu_tok_s(hw, m, p, u, isl, P)
        # the evaluator's own B300 reference (8 GPUs, server) for the ratio conversion: same rule, its cached value
        ref = E.gpu_reference(m, p, u, "mid", isl)
        g["b300_eval_server_tok_s"] = ref["tok_s"]
        # Post hoc, GPU-favourable: an NVL72 GPU is the same Blackwell Ultra as B300 (1,400 vs 1,100 W) and can run as
        # nine 8-GPU groups, so it is floored at the evaluator's B300 per-GPU rate (this also carries the Qwen3.5 GB300
        # factor the B300 reference already uses).
        g["gb300_floor_tok_s_gpu"] = max(g["gb300"]["tok_s_gpu"], ref["tok_s"] / 8)
        out["gpu"][key] = g
        print(key, {hw: round(g[hw]["tok_s_gpu"]) for hw in ("b300", "gb300")}, round(ref["tok_s"] / 8), g["gb300"]["source"], flush=True)

    # per four-year $ ratios
    def nvl_per_usd(key, scen="mid", kw="typical", floor=False):
        t = out["gpu"][key]["gb300_floor_tok_s_gpu"] if floor else out["gpu"][key]["gb300"]["tok_s_gpu"]
        return t * NVL72_GPUS / four_year(NVL72_PRICE[scen], NVL72_KW[kw])

    def b300_per_usd(key, scen="mid"):
        return out["gpu"][key]["b300_eval_server_tok_s"] / four_year(GPU_PRICE[scen], E.GPU_KW)

    conv = {}
    for scen in ("low", "mid", "high"):
        for kw in ("typical", "max"):
            conv[f"{scen}_{kw}"] = {k: b300_per_usd(k) / nvl_per_usd(k, scen, kw) for k in names}
            conv[f"{scen}_{kw}_floor"] = {k: b300_per_usd(k) / nvl_per_usd(k, scen, kw, True) for k in names}
    out["b300_over_nvl72_per_4yr_usd"] = {s: {k: round(v, 4) for k, v in d.items()} for s, d in conv.items()}

    for name, d in designs.items():
        s = E.score(E.validate(d), include_layouts=True)
        h = E.score(E.validate(d), E.HELDOUT, include_layouts=True)
        hook_f = HOOK[name] / s["combined_score"]
        per_b300 = {k: s[f"ratio_{k}"] for k in search_keys}
        per_b300_h = {k[len("ratio_"):]: v for k, v in h.items() if k.startswith("ratio_")}
        row = dict(design=d, search_vs_b300=s["combined_score"], heldout_vs_b300=h["combined_score"],
                   hook_factor=round(hook_f, 4), price_usd=s["price_usd"], power_kw=s["power_kw"],
                   power_kw_provisioned=s["power_kw_provisioned"], per_workload_vs_b300=per_b300,
                   per_workload_heldout_vs_b300=per_b300_h)
        # chassis tokens/s per workload (steady, evaluator layout) and AISim-corrected
        tok = {k: s["layouts"][k]["tok_s"] for k in search_keys}
        row["tok_s_steady"] = {k: round(v) for k, v in tok.items()}
        res = {}
        for sc, cv in conv.items():
            per = {k: per_b300[k] * cv[k] * hook_f for k in search_keys}
            gm = math.exp(sum(math.log(v) for v in per.values()) / len(per))
            perh = {k: v * conv[sc][k] * hook_f for k, v in per_b300_h.items() if k in conv[sc] and v > 0}
            gmh = math.exp(sum(math.log(v) for v in perh.values()) / len(perh)) if perh else 0.0
            res[sc] = dict(search_gm=round(gm, 4), heldout_gm=round(gmh, 4),
                           per_workload={k: round(v, 4) for k, v in per.items()})
        row["vs_nvl72_per_4yr_usd"] = res
        # rack level: tokens/s per 48U rack, per provisioned kW; AISim-corrected chassis throughput
        rack = {}
        for k in search_keys:
            ch_tok = tok[k] * hook_f
            nvl_tok = out["gpu"][k]["gb300"]["tok_s_gpu"] * NVL72_GPUS
            ch_rack = CHASSIS_PER_RACK * ch_tok
            rack[k] = dict(chassis_tok_s=round(ch_tok), chassis_rack_tok_s=round(ch_rack), nvl72_rack_tok_s=round(nvl_tok),
                           per_rack_ratio=round(ch_rack / nvl_tok, 4),
                           per_kw_ratio=round((ch_tok / 14.0) / (nvl_tok / NVL72_KW["typical"]), 4),
                           per_kw_ratio_mid_power=round((ch_tok / s["power_kw"]) / (nvl_tok / NVL72_KW["typical"]), 4),
                           racks_for_equal_tok=round(nvl_tok / ch_rack, 2),
                           chassis_for_equal_tok=round(nvl_tok / ch_tok, 1))
        gmr = lambda f: round(math.exp(sum(math.log(rack[k][f]) for k in search_keys) / len(search_keys)), 4)
        row["rack"] = dict(per_workload=rack, per_rack_gm=gmr("per_rack_ratio"), per_kw_gm=gmr("per_kw_ratio"),
                           per_kw_mid_power_gm=gmr("per_kw_ratio_mid_power"))
        out["chassis"][name] = row
        print(name, "search vs B300", s["combined_score"], "hook", HOOK[name], "vs NVL72 mid",
              res["mid_typical"]["search_gm"], "range", min(r["search_gm"] for r in res.values()), "-",
              max(r["search_gm"] for r in res.values()), "per rack", row["rack"]["per_rack_gm"], "per kW",
              row["rack"]["per_kw_gm"], flush=True)
    # Systems side by side per workload (real units): tokens/s per $1M of four-year cost, per 48U rack, joules per token
    systems = {}
    for k in search_keys:
        g = out["gpu"][k]
        b_srv = g["b300_eval_server_tok_s"]
        nvl = g["gb300"]["tok_s_gpu"] * NVL72_GPUS
        row = {"nvl72": dict(tok_s_per_musd_4yr=nvl / four_year(NVL72_PRICE["mid"], NVL72_KW["typical"]) * 1e6,
                             tok_s_per_rack=nvl, j_per_token=NVL72_KW["typical"] * 1e3 / nvl),
               "b300": dict(tok_s_per_musd_4yr=b_srv / four_year(GPU_PRICE["mid"], E.GPU_KW) * 1e6,
                            tok_s_per_rack=B300_PER_RACK * b_srv, j_per_token=E.GPU_KW * 1e3 / b_srv,
                            j_per_token_datasheet=B300_KW_DATASHEET * 1e3 / b_srv)}
        for name, r in out["chassis"].items():
            t = r["rack"]["per_workload"][k]["chassis_tok_s"]
            cost = r["price_usd"] + r["power_kw"] * E.PER_KW_4YR
            row[name] = dict(tok_s_per_musd_4yr=t / cost * 1e6, tok_s_per_rack=CHASSIS_PER_RACK * t,
                             j_per_token=r["power_kw"] * 1e3 / t, j_per_token_provisioned=r["power_kw_provisioned"] * 1e3 / t,
                             four_year_usd=round(cost))
        systems[k] = {n: {f: round(v, 4 if f.startswith("j_") else 1) for f, v in d.items()} for n, d in row.items()}
    out["systems"] = systems
    gm = lambda xs: math.exp(sum(math.log(x) for x in xs) / len(xs))
    out["systems_gm"] = {n: {f: round(gm([systems[k][n][f] for k in search_keys]), 4) for f in systems[search_keys[0]][n]
                             if f != "four_year_usd"} for n in systems[search_keys[0]]}
    for sc in ("low", "high"):   # NVL72 price band (typical power)
        out["systems_gm"]["nvl72"][f"tok_s_per_musd_4yr_{sc}"] = round(gm(
            [out["gpu"][k]["gb300"]["tok_s_gpu"] * NVL72_GPUS / four_year(NVL72_PRICE[sc], NVL72_KW["typical"]) * 1e6
             for k in search_keys]), 1)
        out["systems_gm"]["b300"][f"tok_s_per_musd_4yr_{sc}"] = round(gm(
            [out["gpu"][k]["b300_eval_server_tok_s"] / four_year(GPU_PRICE[sc], E.GPU_KW) * 1e6 for k in search_keys]), 1)
    # The hand-designed DeepSeek-R1 headline chassis (EXP06/EXP36): its B300 ratios converted to NVL72 at R1, 35 tok/s
    g = out["gpu"]["deepseek_v3_35"]
    b_pp = g["b300_eval_server_tok_s"] / GPU_PRICE["mid"]
    n_pp = g["gb300"]["tok_s_gpu"] * NVL72_GPUS / NVL72_PRICE["mid"]
    out["headline_chassis"] = dict(
        b300_over_nvl72_per_purchase_usd=round(b_pp / n_pp, 4),
        b300_over_nvl72_per_4yr_usd=out["b300_over_nvl72_per_4yr_usd"]["mid_typical"]["deepseek_v3_35"],
        note="EXP36: 0.87-1.1x B300 per purchase $ on real traffic (steady 1.01x); EXP06: 0.77x per four-year $; "
             "fails the 14 kW provisioning rule (17.1 kW at unfavourable inputs)",
        vs_nvl72_per_purchase_usd=[round(x * b_pp / n_pp, 3) for x in (0.865, 1.01, 1.11)],
        vs_nvl72_per_4yr_usd_steady=round(0.77 * out["b300_over_nvl72_per_4yr_usd"]["mid_typical"]["deepseek_v3_35"], 3))
    # What would parity need: factor by which the leader's tokens per four-year $ must rise
    out["parity_factor"] = {n: round(1 / r["vs_nvl72_per_4yr_usd"]["mid_typical"]["search_gm"], 3) for n, r in out["chassis"].items()}
    # verdict per preregistration
    best_mid = max(r["vs_nvl72_per_4yr_usd"]["mid_typical"]["search_gm"] for r in out["chassis"].values())
    best_hi = max(r["vs_nvl72_per_4yr_usd"]["high_max"]["search_gm"] for r in out["chassis"].values())
    best_mid_floor = max(r["vs_nvl72_per_4yr_usd"]["mid_typical_floor"]["search_gm"] for r in out["chassis"].values())
    out["best_mid_floor"] = best_mid_floor
    out["verdict"] = ("supported" if best_mid >= 1.0 else
                      "refuted" if (best_mid < 0.9 and best_hi < 1.0) else "not separated")
    out["best_mid"], out["best_gpu_unfavourable"] = best_mid, best_hi
    (OUT / "analysis.json").write_text(json.dumps(out, indent=1, default=str))
    print("verdict", out["verdict"], best_mid, best_hi)


if __name__ == "__main__":
    main()

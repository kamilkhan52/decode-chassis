"""EXP71 extras (after the grids): (1) the CPU-less host applied to the HBM3E torus (330 FLOP/byte) and the GDDR7-via-chiplets
leader, to price "no host CPU" on its own (and its low / high cases); (2) LPDDR5X price sensitivity ($10 / 20 / 27 per GB,
note M, December 2026) on each arm's best design; (3) tokens per box, per kW (provisioned) and per 45 kW air rack for each
arm's best design, against the B300 (14 kW, 10U; three per 45 kW rack).
Run: nice python3 -B tools/exp71_extras.py     Output: results/EXP71/extras.json  [model]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp71_cxl_nmp as X  # noqa: E402
from search import evaluator as E  # noqa: E402

OUT = ROOT / "results" / "EXP71"
CASES = [("deepseek_v3", "fp4", 8192), ("qwen3_235b", "fp8", 8192), ("llama31_70b", "fp8", 8192), ("deepseek_v32", "fp4", 131072)]


def scores(d):
    r = X.score_both(d)
    return {k: (r[k].get("combined_score"), r[k].get("price_usd"), r[k].get("power_kw_provisioned")) for k in ("v57", "v58")}, r


def physical(d, spec):
    """Tokens/s per box by workload against the B300 box, per provisioned kW and per 45 kW rack."""
    from model.chassis import chassis_params
    E.SPEC_ALPHA = dict(E.SPEC_DEFAULT) if spec else None
    v = E.validate(dict(d))
    b, I = E.build_design(v, "mid")
    _, tau, cf, em = E.SETTING
    P0 = chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
    P = E.serving_params(P0)   # applied below only where the evaluator applies it (isl <= TERM_MAX_ISL; EXP73 addendum 15 Dec)
    kw = E.provisioned_power_w(v) / 1e3
    out = dict(provisioned_kw=kw, price_usd=b["price_usd"], workloads={})
    for name, (model, prec, u) in zip(("r1", "qwen3", "llama", "v32_128k"), [c[:3] for c in E.SEARCH]):
        case = [c for c in E.SEARCH if c[0] == model][0]
        isl = case[3] if len(case) > 3 else E.ISL
        Pc = P if isl <= E.TERM_MAX_ISL else P0
        r, ev = E._ratio(b, model, prec, u, Pc, "mid", isl=isl, energy_w=kw * 1e3)
        if not ev:
            out["workloads"][name] = None
            continue
        alpha = E.SPEC_ALPHA.get(model) if E.SPEC_ALPHA else None
        g = E.spec_reference(model, prec, u, "mid", isl, alpha) if alpha is not None else E.gpu_reference(model, prec, u, "mid", isl)
        box = ev["tok_s"] / g["tok_s"]
        n_power, n_b300 = int(45 // kw), int(45 // E.GPU_KW)
        out["workloads"][name] = dict(per_four_year_usd=r, tok_s_box=ev["tok_s"], tok_s_b300=g["tok_s"], per_box=box,
                                      per_kw=box * E.GPU_KW / kw, boxes_per_45kw_rack=n_power, b300_per_45kw_rack=n_b300,
                                      per_45kw_rack_power_only=box * n_power / n_b300,
                                      per_45kw_rack_10u_boxes=box * min(n_power, 4) / n_b300)
    E.SPEC_ALPHA = None
    return out


def main():
    an = json.loads((OUT / "analysis.json").read_text())
    ref = json.loads((ROOT / "results/EXP69/refined.json").read_text())["corrected"]
    L = json.loads((ROOT / "results/EXP69/leaders.json").read_text())
    known = {"hbm3e_torus9_330": dict(L["hbm3e_torus"], flop_per_byte=330.0), "gddr7_chiplets": ref["gddr7_fanout"]["best"]["design"]}
    out = dict(no_host={}, lpddr_price={}, physical={})
    for name, d in known.items():
        row = {}
        X.patch("as_is")
        row["with_host"] = scores(d)[0]
        for scen in ("mid", "low", "high"):
            X.HOST["_tmp"] = dict(usd={s: X.HOST["cpuless"]["usd"][scen] for s in ("low", "mid", "high")},
                                  w={s: X.HOST["cpuless"]["w"][scen] for s in ("low", "mid", "high")})
            X.ARMS["_tmp"] = dict(host="_tmp", cxl=False, fabrics=("switch",))
            X.patch("_tmp")
            row[f"cpuless_{scen}"] = scores(d)[0]
        out["no_host"][name] = row
        print(name, row, flush=True)
    for arm in ("as_is", "cpuless", "cpuless_cxl", "cpuless_direct"):
        if arm not in an:
            continue
        for key in ("v57", "v58"):
            b = an[arm][key]["best"]
            if not b:
                continue
            d = b["design"]
            row = {}
            for lab, usd in (("evaluator_13_17_21", None), ("usd10", dict(low=10, mid=10, high=10)), ("usd20", dict(low=20, mid=20, high=20)),
                             ("usd27", dict(low=27, mid=27, high=27))):
                X.patch(arm, usd)
                row[lab] = scores(d)[0][key][0]
            out["lpddr_price"][f"{arm}|{key}"] = dict(design=d, **row)
            X.patch(arm)
            out["physical"][f"{arm}|{key}"] = dict(design=d, **physical(d, key == "v58"))
            print(arm, key, row, {w: (x and {k: round(v, 3) for k, v in x.items() if k.startswith("per_")}) for w, x in out["physical"][f"{arm}|{key}"]["workloads"].items()}, flush=True)
    X.patch("as_is")
    for name, d in known.items():
        out["physical"][f"{name}|v58"] = dict(design=d, **physical(d, True))
    (OUT / "extras.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()

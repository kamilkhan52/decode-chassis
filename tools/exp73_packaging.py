"""EXP73 stage 1 (preregistered 2026-12-15 03:47 PT, experiments/EXP73_packaging_space_model.md): box height in U, packaging cost
and tokens per rack at fixed rack power for the chassis leaders, against racks of B300s in the same cooling class.
Run: python3 -B tools/exp73_packaging.py   -> results/EXP73/stage1.json   [model]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP73"
PER_KW_4YR = 3364 + 2933


def leaders():
    L = json.loads((ROOT / "results/EXP69/leaders.json").read_text())
    ref = json.loads((ROOT / "results/EXP69/refined.json").read_text())["corrected"]
    a71 = json.loads((ROOT / "results/EXP71/analysis.json").read_text())
    return {"hbm3e_torus9_330": (dict(L["hbm3e_torus"], flop_per_byte=330.0), "as_is"),
            "hbm3e_mesh8_330": (dict(L["hbm3e_mesh"], flop_per_byte=330.0), "as_is"),
            "hbm4_torus": (dict(L["hbm4_torus"]), "as_is"),
            "gddr7_chiplets": (ref["gddr7_fanout"]["best"]["design"], "as_is"),
            "cxl_box_armC": (a71["cpuless_cxl"]["v58"]["best"]["design"], "cpuless_cxl")}


def main():
    import exp71_cxl_nmp as X
    import exp71_extras as XE
    import model.packaging as PK
    from model.chassis import extra_switch_trays
    from search import evaluator as E
    P = PK.load()
    out = dict(inputs="data/packaging_inputs.yaml", designs={}, reference={})
    R = P["reference"]
    for scen in ("low", "mid", "high"):
        for cool, ref in (("air", R["b300_air"]), ("liquid", R["b300_liquid"])):
            rk = PK.rack(ref["u"], ref["kw"], P, cool, scen)
            out["reference"][f"b300_{cool}|{scen}"] = dict(u=ref["u"], kw=ref["kw"], **rk)
    for name, (d, arm) in leaders().items():
        X.patch(arm)
        v = E.validate(dict(d))
        b, I = E.build_design(v, "mid")
        phys = XE.physical(d, spec=True)
        # EXP73 addendum (15 Dec 23:36): physical() must reproduce the evaluator's own ratios (serving term only <= 32k)
        E.enable_spec()
        sc = E.score(v)
        E.SPEC_ALPHA = None
        for k, w in phys["workloads"].items():
            key = {"r1": "ratio_deepseek_v3_35", "qwen3": "ratio_qwen3_235b_35", "llama": "ratio_llama31_70b_35",
                   "v32_128k": "ratio_deepseek_v32_35_128k"}[k]
            assert (w is None) == (not sc.get(key)), (name, k, "physical and evaluator disagree on feasibility")
            if w:
                assert abs(w["per_four_year_usd"] / sc[key] - 1) < 1e-3, (name, k, w["per_four_year_usd"], sc[key])
        kw_prov = phys["provisioned_kw"]
        F = I["fabric"]
        sw_lanes = b["design"].chips * b["design"].lanes if b["design"].fabric == "switch" else 0
        sw_trays = (1 + extra_switch_trays(sw_lanes, F)) if sw_lanes else 0
        cost4_old = phys["price_usd"] + kw_prov * PER_KW_4YR
        row = dict(design=d, arm=arm, chips=b["design"].chips, chip_w=round(b["chip_w"]), power_kw=round(b["power_w"] / 1e3, 2),
                   provisioned_kw=round(kw_prov, 2), price_usd=round(phys["price_usd"]), board_m2=round(b["board_m2"], 3),
                   switch_trays=sw_trays, score_v58=None, workloads={k: (w and dict(per_box=w["per_box"], tok_s_box=w["tok_s_box"],
                   tok_s_b300=w["tok_s_b300"], per_four_year_usd=w["per_four_year_usd"])) for k, w in phys["workloads"].items()},
                   cases={})
        for scen in ("low", "mid", "high"):
            pkg_w = b["chip_w"] * kw_prov / (b["power_w"] / 1e3)       # provisioned package power (review change 1)
            for cool in PK.cooling_options(pkg_w, P, scen):
                h0 = PK.height(b, cool, P, scen, switch_trays=sw_trays, kw=kw_prov, pkg_w=pkg_w)
                c0 = PK.tray_cost(h0, b, P, scen)
                h = PK.height(b, cool, P, scen, switch_trays=sw_trays, kw=kw_prov + c0["w"] / 1e3, pkg_w=pkg_w)
                c = PK.tray_cost(h, b, P, scen)
                old_pack = b["parts"]["mechanical"] + b["parts"]["power_cooling"]
                margin = phys["price_usd"] / b["bom_usd"]
                price_new = phys["price_usd"] + margin * (c["usd"] - old_pack)
                kw_new = kw_prov + c["w"] / 1e3
                cost4_new = price_new + kw_new * PER_KW_4YR
                per_usd_factor = cost4_old / cost4_new
                rk = PK.rack(h["u"], kw_new, P, cool, scen)
                ref = R["b300_air"] if cool == "air" else R["b300_liquid"]
                rb = PK.rack(ref["u"], ref["kw"], P, cool, scen)
                per_rack = {k: (w and rk["boxes"] * w["tok_s_box"] / (rb["boxes"] * w["tok_s_b300"]))
                            for k, w in phys["workloads"].items()}
                # per rack per four-year $ incl. rack fixed cost (review change 5); B300 price as the evaluator's reference
                from run_exp02 import GPU_PRICE
                rusd = P["rack"][cool]["usd"][scen]
                b300_c4 = GPU_PRICE["mid"] + E.GPU_KW * PER_KW_4YR
                rack_c4 = rk["boxes"] * cost4_new + rusd
                b300_rack_c4 = rb["boxes"] * b300_c4 + rusd
                per_rack_usd = {k: (w and (rk["boxes"] * w["tok_s_box"] / rack_c4) / (rb["boxes"] * w["tok_s_b300"] / b300_rack_c4))
                                for k, w in phys["workloads"].items()}
                vals = [x for x in per_rack.values() if x]
                gm = math.exp(sum(math.log(x) for x in vals) / len(vals)) if vals else None
                row["cases"][f"{cool}|{scen}"] = dict(
                    height_u=h["u"], body_u=h["body_u"], binding=h["binding"], u_heat=round(h["u_heat"], 2),
                    u_pkgs=round(h["u_pkgs"], 2), u_board=round(h["u_board"], 2), pkgs_per_tray=round(h["pkgs_per_tray"], 2),
                    packaging_usd=round(c["usd"]), replaced_usd=round(old_pack), price_new=round(price_new), kw_new=round(kw_new, 2),
                    per_four_year_usd_factor=round(per_usd_factor, 4), boxes_per_rack=rk["boxes"], rack_binding=rk["binding"],
                    b300_per_rack=rb["boxes"], per_rack_vs_b300=per_rack, per_rack_gm=gm, pkg_w=round(pkg_w),
                    per_rack_four_year_usd_vs_b300={k: v_ for k, v_ in per_rack_usd.items()})
        out["designs"][name] = row
        mid = {k: (v_["height_u"], v_["boxes_per_rack"], v_["per_four_year_usd_factor"], v_["per_rack_gm"] and round(v_["per_rack_gm"], 3), v_["pkg_w"])
               for k, v_ in row["cases"].items() if k.endswith("|mid")}
        print(name, row["chip_w"], "W/chip", row["power_kw"], "kW", mid, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stage1.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()

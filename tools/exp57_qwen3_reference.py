"""EXP57: Qwen3-235B B300 reference after EXP56's expert-parallel fix. Preregistered: experiments/EXP57_qwen3_reference_after_ep_fix.md.
Checks (a) fraction of the zero-overhead ceiling reached by measured runs (Qwen3.5 GB300 FP4 vs R1 B300 FP4, at 50 and 75), and
(b) the Qwen3 reference with f_Q against its own ceiling; then Qwen3 ratios with speculation (EXP53 basis) x 1.546 / f_Q.
Run: python3 -B tools/exp57_qwen3_reference.py    Output: results/EXP57/result.json"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from exp55_qwen_factor import frontier, ALPHA  # noqa: E402  (sets lengths to measured)
from exp52_llama_b300 import TRS  # noqa: E402
from run_exp02 import interp_frontier, ISL, OSL  # noqa: E402

GB.MTP_MODELS = set(GB.MTP_MODELS) | {"qwen35_397b", "qwen3_235b"}
P0 = GB.fitted_params()
Z = dict(tau_layer=0.0, tau_coll=0.0, tau_a2a=0.0)
F_R1 = 1.546


def tok(hw, mk, prec, isl, osl, u, P):
    m = GB.best_at_target(hw, mk, prec, isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
    return (8 * m["tok_s_gpu"], f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} d={m['draft']}") if m else (0.0, "")


def main():
    pts = C.load_points("none") + C.load_points("mtp")
    out = dict(check_a={}, check_b={}, ratios={})
    for hw, mk, prec in [("b300", "deepseek_v3", "fp4"), ("gb300", "deepseek_v3", "fp4"), ("gb300", "qwen35_397b", "fp4")]:
        fr, _ = frontier(pts, hw, mk, prec)
        P = replace(P0, mtp_alpha=ALPHA[mk])
        for u in (50, 75):
            meas = interp_frontier(fr, u, strict=True)
            mod, lay = tok(hw, mk, prec, ISL, OSL, u, P)
            ceil, lay0 = tok(hw, mk, prec, ISL, OSL, u, replace(P, **Z))
            out["check_a"][f"{hw}|{mk}|{prec}|{u}"] = dict(measured=meas, model=mod, ceiling=ceil, factor=meas / mod,
                                                         frac_of_ceiling=meas / ceil, layout=lay, ceiling_layout=lay0)
            print("a", hw, mk, prec, u, round(meas), round(mod), round(ceil), "factor", round(meas / mod, 3),
                  "frac ceiling", round(meas / ceil, 3), lay, lay0, flush=True)
    fq = out["check_a"]["gb300|qwen35_397b|fp4|50"]["factor"]
    fa = {u: out["check_a"][f"gb300|qwen35_397b|fp4|{u}"]["frac_of_ceiling"] / out["check_a"][f"b300|deepseek_v3|fp4|{u}"]["frac_of_ceiling"]
          for u in (50, 75)}
    out["f_Q"], out["frac_ratio_qwen35_over_r1"] = fq, fa
    print("f_Q", round(fq, 3), "Qwen3.5 / R1 fraction of ceiling", {u: round(v, 3) for u, v in fa.items()})
    P = replace(P0, mtp_alpha=0.6)
    for tr, (isl, osl) in TRS.items():
        mod, lay = tok("b300", "qwen3_235b", "fp8", isl, osl, 35, P)
        ceil, _ = tok("b300", "qwen3_235b", "fp8", isl, osl, 35, replace(P, **Z))
        out["check_b"][tr] = dict(model=mod, ceiling=ceil, ref_r1=mod * F_R1, ref_q=mod * fq,
                                  frac_r1=mod * F_R1 / ceil, frac_q=mod * fq / ceil, layout=lay)
        print("b", tr, round(mod), round(ceil), "ref/ceiling R1", round(mod * F_R1 / ceil, 3), "Qwen", round(mod * fq / ceil, 3), lay)
    qs = json.loads((ROOT / "results/EXP53/qwen3_spec.json").read_text())
    for fam, row in qs["families"].items():
        for tr in TRS:
            a = row[f"a0.6|{tr}"]["applied_spec"]
            out["ratios"].setdefault(fam, {})[tr] = dict(r1_factor=a, qwen_factor=a * F_R1 / fq)
    print({f: {t: (round(v["r1_factor"], 3), round(v["qwen_factor"], 3)) for t, v in r.items()} for f, r in out["ratios"].items()})
    (ROOT / "results/EXP57/result.json").write_text(json.dumps(out, indent=1))


def apply():
    """After the Fable review (results/EXP57/review_fable_2026-12-12.md): primary Qwen-family factor = measured ÷ model in the
    measured layout (TP16 EP16, GB300 FP4, 50 tok/s; results/EXP57/same_layout_factors.json, computed by the review and
    reproduced); chassis-favourable end = model's best layout (1.19); GPU-favourable bound = R1's 1.546. Writes
    results/EXP57/applied.json with the multiplier the deck figures apply to EXP53's Qwen3 applied_spec ratios, and the band
    with acceptance moved on both sides of the fit (α 0.5 / 0.6 / 0.7)."""
    sl = json.loads((ROOT / "results/EXP57/same_layout_factors.json").read_text())
    qs = json.loads((ROOT / "results/EXP53/qwen3_spec.json").read_text())["families"]
    f = {k: sl[f"{k}|a0.6"]["factor"] for k in ("tp16ep16", "best")}
    out = dict(primary="qwen_same_layout", f_primary=f["tp16ep16"], f_chassis_favourable=f["best"], f_r1=F_R1,
               multiplier=F_R1 / f["tp16ep16"], families={})
    for fam, row in qs.items():
        for tr in TRS:
            a = row[f"a0.6|{tr}"]["applied_spec"]
            out["families"].setdefault(fam, {})[tr] = dict(
                primary=a * F_R1 / f["tp16ep16"], chassis_favourable=a * F_R1 / f["best"], gpu_favourable_r1=a,
                alpha_comoved={al: row[f"a{al}|{tr}"]["applied_spec"] * F_R1 / sl[f"tp16ep16|a{al}"]["factor"]
                               for al in (0.5, 0.6, 0.7)})
    (ROOT / "results/EXP57/applied.json").write_text(json.dumps(out, indent=1))
    print("multiplier", round(out["multiplier"], 4))
    for fam, v in out["families"].items():
        print(fam, {tr: (round(x["primary"], 3), round(x["chassis_favourable"], 3), round(x["gpu_favourable_r1"], 3),
                         {al: round(y, 2) for al, y in x["alpha_comoved"].items()}) for tr, x in v.items()})


if __name__ == "__main__":
    apply() if sys.argv[1:2] == ["apply"] else main()

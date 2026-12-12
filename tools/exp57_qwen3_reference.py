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


def apply(primary: str):
    """Write results/EXP57/applied.json: the multiplier the deck figures apply to EXP53's Qwen3 applied_spec ratios
    (1.0 if R1's factor stays primary; 1.546 / f_Q if the Qwen-family factor becomes primary), with both readings."""
    r = json.loads((ROOT / "results/EXP57/result.json").read_text())
    assert primary in ("r1", "qwen")
    mult = 1.0 if primary == "r1" else F_R1 / r["f_Q"]
    out = dict(primary=primary, f_r1=F_R1, f_Q=r["f_Q"], multiplier=mult, ratios=r["ratios"])
    (ROOT / "results/EXP57/applied.json").write_text(json.dumps(out, indent=1))
    print(primary, round(mult, 4))


if __name__ == "__main__":
    apply(sys.argv[2]) if sys.argv[1:2] == ["apply"] else main()

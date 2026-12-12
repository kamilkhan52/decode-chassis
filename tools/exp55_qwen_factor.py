"""EXP55: measured / model decode frontier factor with drafts in the model, for Qwen3.5-397B (GB300, B300; FP4, FP8) and the
DeepSeek-R1 B300 FP4 control. Preregistered: experiments/EXP55_qwen_reference_with_speculation.md.
Run: python3 -B tools/exp55_qwen_factor.py      Output: results/EXP55/factors.json
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from exp01_report import pareto  # noqa: E402
from run_exp02 import interp_frontier, ISL, OSL  # noqa: E402

C.set_lengths("measured")
ALPHA = {"qwen35_397b": 0.6, "deepseek_v3": 0.708}


def frontier(pts, hw, mk, prec):
    sel = [(1 / r["tpot"], 8 * r["batch"] / r["tpot"] / r["tp"], r["spec"]) for r in pts
           if (r["hw"], r["model"], r["prec"], r["isl"], r["osl"]) == (hw, mk, prec, ISL, OSL) and r["disagg"]]
    return [(u, g) for u, g, *_ in pareto(sel)], len(sel)


def main():
    pts = C.load_points("none") + C.load_points("mtp")
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {"qwen35_397b"}
    P0 = fitted_params()
    out = {}
    for hw, mk, prec in [("b300", "deepseek_v3", "fp4"), ("gb300", "deepseek_v3", "fp4"), ("b300", "qwen35_397b", "fp4"),
                         ("b300", "qwen35_397b", "fp8"), ("gb300", "qwen35_397b", "fp4"), ("gb300", "qwen35_397b", "fp8")]:
        fr, n = frontier(pts, hw, mk, prec)
        row = dict(n_points=n, frontier=fr)
        P = replace(P0, mtp_alpha=ALPHA[mk])
        for u in (35, 50):
            meas = interp_frontier(fr, u) if fr else 0.0
            m = best_at_target(hw, mk, prec, ISL + OSL / 2, ISL + OSL, 1 / u, P, mtp=True)
            mod = 8 * m["tok_s_gpu"] if m else 0.0
            row[f"u{u}"] = dict(measured=meas, model=mod, factor=meas / mod if (meas and mod) else None,
                                layout=f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} d={m['draft']}" if m else "")
        out[f"{hw}|{mk}|{prec}"] = row
        print(hw, mk, prec, n, {u: (round(row[u]["measured"]), round(row[u]["model"]), row[u]["factor"] and round(row[u]["factor"], 3))
                                 for u in ("u35", "u50")}, flush=True)
    (ROOT / "results/EXP55/factors.json").write_text(json.dumps(out, indent=1))


def apply():
    """Qwen3 ratios with speculation on both sides (EXP53, alpha 0.6) against the Qwen-family reference: steady and applied
    scale by R1 factor / Qwen3.5 factor (traffic factors held). Variants: Qwen3.5 GB300 factor as B300-equivalent (prereg
    primary), scaled by R1's B300 / GB300 factor ratio (GPU-favourable), and R1's factor (bound, = EXP53)."""
    f = json.loads((ROOT / "results/EXP55/factors.json").read_text())
    qs = json.loads((ROOT / "results/EXP53/qwen3_spec.json").read_text())["families"]
    fr1 = f["b300|deepseek_v3|fp4"]["u35"]["factor"]
    fq = max(f["gb300|qwen35_397b|fp4"]["u35"]["factor"], f["gb300|qwen35_397b|fp8"]["u35"]["factor"])
    fq_scaled = fq * fr1 / f["gb300|deepseek_v3|fp4"]["u35"]["factor"]
    out = dict(f_r1=fr1, f_qwen=fq, f_qwen_scaled=fq_scaled, families={})
    for fam, row in qs.items():
        for tr in ("bltraceA", "blcoder"):
            a = row[f"a0.6|{tr}"]["applied_spec"]
            out["families"].setdefault(fam, {})[tr] = dict(r1_factor=a, qwen_factor=a * fr1 / fq, qwen_scaled=a * fr1 / fq_scaled,
                                                           alpha_band=[row[f"a{al}|{tr}"]["applied_spec"] * fr1 / fq
                                                                       for al in (0.5, 0.7)])
    (ROOT / "results/EXP55/applied.json").write_text(json.dumps(out, indent=1))
    print(round(fr1, 3), round(fq, 3), round(fq_scaled, 3))
    for fam, v in out["families"].items():
        print(fam, {tr: (round(x["qwen_factor"], 3), round(x["qwen_scaled"], 3), round(x["r1_factor"], 3),
                         [round(b, 3) for b in x["alpha_band"]]) for tr, x in v.items()})


if __name__ == "__main__":
    apply() if sys.argv[1:2] == ["apply"] else main()

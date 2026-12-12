"""EXP61: measured / model decode factor, gpt-oss-120b vs DeepSeek-R1, GB200 FP4 disaggregated plain runs (1k/1k).
Preregistered: experiments/EXP61_gptoss_uplift_check.md. Run: python3 -B tools/exp61_gptoss_factor.py -> results/EXP61/factors.json"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from exp01_report import pareto  # noqa: E402
from run_exp02 import interp_frontier  # noqa: E402
ISL, OSL = (1024, 1024) if "--1k" in sys.argv else (8192, 1024)  # 8k/1k = basis of R1's 1.546 (EXP55/57)
TAG = "1k1k" if "--1k" in sys.argv else "8k1k"

C.set_lengths("measured")
R1_B300 = 1.546
SPEEDS = (35, 50, 75)
HW, PREC = "gb200", "fp4"


def frontier(pts, mk):
    sel = [(1 / r["tpot"], 8 * r["batch"] / r["tpot"] / r["tp"], (r["tp"], r["ep"], r["dpattn"])) for r in pts
           if (r["hw"], r["model"], r["prec"], r["isl"], r["osl"]) == (HW, mk, PREC, ISL, OSL) and r["disagg"]]
    return pareto(sel), len(sel)


def nearest_layout(fr, u):
    return min(fr, key=lambda p: abs(p[0] - u))[2]


def main():
    pts = C.load_points("none")
    P = GB.fitted_params()
    ALL = GB.layouts
    out = dict(hw=HW, prec=PREC, isl=ISL, osl=OSL, r1_b300_factor=R1_B300, models={})
    for mk in ("deepseek_v3", "gpt_oss_120b"):
        fr, n = frontier(pts, mk)
        row = dict(n_points=n, frontier=[(u, g, list(l)) for u, g, l in fr], speeds={})
        f2 = [(u, g) for u, g, _ in fr]
        for u in SPEEDS:
            meas = interp_frontier(f2, u, strict=True)
            GB.layouts = ALL
            m = GB.best_at_target(HW, mk, PREC, ISL + OSL / 2, ISL + OSL, 1 / u, P, mtp=False)
            lay = nearest_layout(fr, u)
            GB.layouts = lambda hw, k, lay=lay: [l for l in ALL(hw, k) if (l[0], l[1], l[2]) == lay]
            ms = GB.best_at_target(HW, mk, PREC, ISL + OSL / 2, ISL + OSL, 1 / u, P, mtp=False)
            GB.layouts = ALL
            mod, mods = (8 * m["tok_s_gpu"] if m else 0.0), (8 * ms["tok_s_gpu"] if ms else 0.0)
            row["speeds"][u] = dict(measured=meas, model_best=mod, factor_best=meas / mod if meas and mod else None,
                                    best_layout=f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} a={m['attn_tp']} kvlim={m['kv_limited']}" if m else "",
                                    same_layout=f"tp{lay[0]} ep{lay[1]} dp={lay[2]}", model_same=mods,
                                    factor_same=meas / mods if meas and mods else None,
                                    same_detail=f"a={ms['attn_tp']} kvlim={ms['kv_limited']} batch={ms['batch']:.0f}" if ms else "")
            r = row["speeds"][u]
            print(mk, u, round(meas), round(mod), r["factor_best"] and round(r["factor_best"], 3), r["best_layout"], "|",
                  r["same_layout"], round(mods), r["factor_same"] and round(r["factor_same"], 3), r["same_detail"], flush=True)
        out["models"][mk] = row
    g = {}
    for u in SPEEDS:
        a, b = out["models"]["gpt_oss_120b"]["speeds"][u], out["models"]["deepseek_v3"]["speeds"][u]
        g[u] = dict(g_best=a["factor_best"] / b["factor_best"] if a["factor_best"] and b["factor_best"] else None,
                    g_same=a["factor_same"] / b["factor_same"] if a["factor_same"] and b["factor_same"] else None)
        g[u]["implied_b300_uplift_best"] = g[u]["g_best"] and R1_B300 * g[u]["g_best"]
        print("g", u, {k: v and round(v, 3) for k, v in g[u].items()})
    out["g"] = g

    def side(key):
        vals = [g[u][key] for u in SPEEDS if g[u][key]]
        hi, lo = sum(v >= 0.93 for v in vals), sum(v <= 0.86 for v in vals)
        return "R1-like (high end)" if hi >= 2 else "Llama-like (low end)" if lo >= 2 else "indeterminate"
    rb, rs = side("g_best"), side("g_same")
    out["reading"] = dict(best=rb, same=rs, final=rb if rb == rs else "indeterminate (best and same-layout disagree)")
    print(out["reading"])
    (ROOT / f"results/EXP61/factors_{TAG}.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()

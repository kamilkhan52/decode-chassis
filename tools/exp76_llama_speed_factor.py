"""EXP76: Llama-own measured ÷ model factor vs per-user speed on InferenceX B200 runs (witness for EXP74's 75 tok/s cell).
Preregistered: experiments/EXP76_llama_speed_factor_witness.md.
Run: python3 -B tools/exp76_llama_speed_factor.py -> results/EXP76/factors.json
"""
import json
import statistics
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402

OUT = ROOT / "results" / "EXP76"
SPEEDS = (20, 25, 30, 35, 40, 45, 50, 60, 75, 90)
PAIRS = ((1024, 1024), (1024, 8192), (8192, 1024))


def frontier(prec, isl, osl, u):
    raw = json.loads((C.RAW / "bench_Llama-3.3-70B-Instruct-FP8.json").read_text())
    best = None
    for x in raw:
        m = x["metrics"]
        if (x["hardware"], x["precision"], x["isl"], x["osl"], x["spec_method"]) != ("b200", prec, isl, osl, "none"):
            continue
        if m.get("median_tpot") and m["median_tpot"] <= 1 / u and m.get("output_tput_per_gpu"):
            if best is None or m["output_tput_per_gpu"] > best["tok_s_gpu"]:
                best = dict(tok_s_gpu=m["output_tput_per_gpu"], tpot_ms=m["median_tpot"] * 1e3, tp=x["decode_tp"],
                            conc=x["conc"], framework=x["framework"])
    return best


def main():
    C.set_lengths("measured")
    fj = json.loads((ROOT / "results/EXP52/fit.json").read_text())
    P = replace(fitted_params(), tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
    out = {"params": {"tau_layer": P.tau_layer, "tau_coll": P.tau_coll}, "rows": [], "summary": {}}
    for prec in ("fp8", "fp4"):
        for isl, osl in PAIRS:
            f = {}
            for u in SPEEDS:
                meas = frontier(prec, isl, osl, u)
                mod = best_at_target("b200", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
                row = dict(prec=prec, isl=isl, osl=osl, u=u, measured=meas,
                           model_tok_s_gpu=mod["tok_s_gpu"] if mod else None,
                           model_layout=f"tp{mod['tp']} B={mod['batch']:.0f}" if mod else None)
                if meas and mod:
                    row["factor"] = meas["tok_s_gpu"] / mod["tok_s_gpu"]
                    f[u] = row["factor"]
                out["rows"].append(row)
                print(prec, isl, osl, u, row.get("factor"), meas and (round(meas["tok_s_gpu"]), meas["tp"], meas["conc"],
                      meas["framework"], round(meas["tpot_ms"], 1)), row["model_layout"])
            key = f"{prec}|{isl}/{osl}"
            s = {}
            if 35 in f and 75 in f:
                s["r_75_35"] = f[75] / f[35]
            if 75 in f and (35 in f or 50 in f):
                s["r_75_max35_50"] = f[75] / max(f.get(35, 0), f.get(50, 0))
            out["summary"][key] = s
        rs = [v["r_75_35"] for k, v in out["summary"].items() if k.startswith(prec) and "r_75_35" in v]
        out["summary"][f"{prec}|median_r_75_35"] = statistics.median(rs) if rs else None
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "factors.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["summary"], indent=1))


if __name__ == "__main__":
    main()

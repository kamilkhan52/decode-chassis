"""EXP12 part A (experiments/EXP12_aisim_gpu_crosscheck.md): AISim vs measured vs our step model on the 13 measured
InferenceX B300 points for DeepSeek-R1-0528 FP4, SGLang 0.5.21, aggregated, 8k/1k, no MTP.

Usage: python3 -B tools/exp12_analyze.py   (AISim outputs copied from Cashew to results/EXP12/aisim/a_tp{4,8}_c{N}.json)
"""
from __future__ import annotations

import json
import math
import pathlib
import statistics
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import calibrate_gpu as C  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402

OUT = ROOT / "results" / "EXP12"


def main():
    rows = []
    for mode in ("nominal", "measured"):
        C.set_lengths(mode)
        pts = [r for r in C.load_points("none") if r["hw"] == "b300" and r["model"] == "deepseek_v3" and r["prec"] == "fp4"
               and r["framework"] == "sglang" and not r["disagg"] and r["isl"] == 8192 and r["osl"] == 1024]
        P = fitted_params()
        for r in sorted(pts, key=lambda r: (r["tp"], r["conc"])):
            f = OUT / "aisim" / f"a_tp{r['tp']}_c{r['conc']}.json"
            a = json.loads(f.read_text()) if f.exists() else None
            ours = C.predict(r, P).tpot
            rows.append(dict(lengths=mode, tp=r["tp"], ep=r["ep"], conc=r["conc"], measured_ms=r["tpot"] * 1e3,
                             aisim_ms=a["median_tpot_ms"] if a else None, ours_ms=ours * 1e3, batch=r["batch"]))
    out = {}
    for mode in ("nominal", "measured"):
        rs = [r for r in rows if r["lengths"] == mode]
        ea = [r["aisim_ms"] / r["measured_ms"] - 1 for r in rs if r["aisim_ms"]]
        eo = [r["ours_ms"] / r["measured_ms"] - 1 for r in rs]
        out[mode] = dict(n=len(rs), aisim_median_abs_err=statistics.median(abs(e) for e in ea),
                         aisim_median_signed=statistics.median(ea), ours_median_abs_err=statistics.median(abs(e) for e in eo),
                         ours_median_signed=statistics.median(eo), aisim_max_abs=max(abs(e) for e in ea),
                         ours_max_abs=max(abs(e) for e in eo))
        print(f"lengths={mode}")
        for r in rs:
            print(f"  TP{r['tp']} conc {r['conc']:4d}  measured {r['measured_ms']:6.2f} ms  AISim {r['aisim_ms']:6.2f} "
                  f"({r['aisim_ms'] / r['measured_ms'] - 1:+.1%})  ours {r['ours_ms']:6.2f} ({r['ours_ms'] / r['measured_ms'] - 1:+.1%})"
                  f"  batch {r['batch']:.1f}")
        print("  ", {k: round(v, 3) if isinstance(v, float) else v for k, v in out[mode].items()})
    out["part_a_pass"] = out["measured"]["aisim_median_abs_err"] <= 0.20
    (OUT / "part_a.json").write_text(json.dumps(dict(summary=out, rows=rows), indent=1))
    print("part A pass:", out["part_a_pass"])


if __name__ == "__main__" and "--bc" not in sys.argv:
    main()


def part_b_c():
    """Part B (V3.2 128k, B300, AISim static decode, DEP8, per-rank batch) and post-hoc part C (AISim vs measured
    large-batch disaggregated decode) from results/EXP12/aisim/fpm_sweep.json and fpm_disagg.json."""
    from model.gpu_baseline import best_at_target
    sw = json.loads((OUT / "aisim" / "fpm_sweep.json").read_text())
    res = {}
    target = 1e3 / 35
    for be in ("trtllm", "vllm"):
        pts = sorted((r for r in sw if r["backend"] == be and "V3.2" in r["model"]), key=lambda r: r["batch"])
        best = None
        for a, b in zip(pts, pts[1:]):
            if a["step_ms"] <= target <= b["step_ms"]:
                f = (target - a["step_ms"]) / (b["step_ms"] - a["step_ms"])
                per_rank = a["batch"] + f * (b["batch"] - a["batch"])
                best = dict(per_rank_batch=per_rank, total_batch=8 * per_rank, tok_s_server=8 * per_rank / target * 1e3)
        res[be] = best
    P = fitted_params()
    ours = best_at_target("b300", "deepseek_v32", "fp4", 131072 + 512, 131072 + 1024, 1 / 35, P, mtp=False)
    res["ours_no_mtp_tok_s_server"] = 8 * ours["tok_s_gpu"]
    res["ours_no_mtp_batch"] = ours["batch"]
    res["reference_tok_s_server"] = json.loads((ROOT / "results" / "S1" / "gpu_ref_v2.json").read_text())[
        "deepseek_v32|fp4|35|mid|131072"]["tok_s"]
    best_aisim = max(v["tok_s_server"] for k, v in res.items() if k in ("trtllm", "vllm") and v)
    res["raise_reference"] = best_aisim > 1.2 * res["reference_tok_s_server"]
    dis = json.loads((OUT / "aisim" / "fpm_disagg.json").read_text())
    res["part_c_post_hoc"] = dis
    (OUT / "part_b_c.json").write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k != "part_c_post_hoc"}, indent=1))


if __name__ == "__main__" and "--bc" in sys.argv:
    part_b_c()

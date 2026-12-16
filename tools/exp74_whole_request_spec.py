"""EXP74 part B: whole-request cost with prefill on GPUs, on the speculation basis (drafts on both sides).

Same construction as tools/phase7_whole_request.py: x = B300 GPU-seconds of prefill per output token ÷ B300 GPU-seconds of
decode per output token; whole ratio = (1 + x) / (1/R + x); prefill at 1.3 and 3.0 PFLOP/s per B300 GPU. Each reading uses its
own decode ratio R and its own B300 decode rate:
  Qwen3 (alpha 0.6): GPU-favourable = EXP69 window reference (v5.8 rule, x R1's 1.546); primary = that x 1.3256 / 1.546 (EXP57).
    Seeds: results/EXP57/applied.json; HBM3E leaders: results/EXP70/analysis.json applied_window_lengths_after_review
    (applied_drafts, GPU-favourable basis; primary = x 1.546 / 1.3256).
  Llama-3.1-70B (alpha 0.708): central = EXP52's Llama-calibrated C_trt with drafts at the window lengths; bound (EXP63 rule) =
    central x EXP52 reference / C_trt (no drafts). Ratios: results/EXP63/llama50_spec.json, u35, a0.708.
  DeepSeek-R1: carried over from results/PHASE7/whole_request.json (MTP on both sides already).
Preregistered: experiments/EXP74_speed_and_whole_request_spec.md.
Run: python3 -B tools/exp74_whole_request_spec.py     Output: results/EXP74/whole_request.json
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.gpu_baseline as GB  # noqa: E402
from model import arch  # noqa: E402
from model.gpu_baseline import best_at_target, fitted_params  # noqa: E402
from exp45_vendor_check import prefill_flops  # noqa: E402

R = ROOT / "results"
RATES = {"low_eff": 1.3e15, "high_eff": 3.0e15}
WIN = {"chat": ("bltraceA", 2151, 416), "coding": ("blcoder", 5836, 796)}


def whole(r, x):
    return (1 + x) / (1 / r + x)


def ctrt_spec(isl, osl, al=0.708):
    fj = json.loads((R / "EXP52/fit.json").read_text())
    Pt = replace(fitted_params(), tau_layer=fj["refit_trt"]["tau_layer"], tau_coll=fj["refit_trt"]["tau_coll"])
    s = set(GB.MTP_MODELS)
    GB.MTP_MODELS = s | {"llama31_70b"}
    m = best_at_target("b300", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / 35, replace(Pt, mtp_alpha=al), mtp=True)
    GB.MTP_MODELS = s - {"llama31_70b"}
    m0 = best_at_target("b300", "llama31_70b", "fp8", isl + osl / 2, isl + osl, 1 / 35, replace(Pt, mtp_alpha=0.0), mtp=True)
    GB.MTP_MODELS = s
    return max(8 * m["tok_s_gpu"], 8 * m0["tok_s_gpu"]), f"tp{m['tp']} d={m['draft']} B={m['batch']:.0f}"


def main():
    W = arch.load_workloads()["models"]
    F_R1 = json.loads((R / "EXP52/refs.json").read_text())["f_r1_35"]
    a57 = json.loads((R / "EXP57/applied.json").read_text())
    F_Q = a57["f_primary"]
    spec = json.loads((R / "EXP69/gpu_ref_spec.json").read_text())
    e70 = json.loads((R / "EXP70/analysis.json").read_text())["applied_window_lengths_after_review"]
    e63 = json.loads((R / "EXP63/llama50_spec.json").read_text())["cells"]
    r52 = json.loads((R / "EXP52/refs.json").read_text())
    old = json.loads((R / "PHASE7/whole_request.json").read_text())
    out = dict(method=__doc__, f_r1_35=F_R1, f_qwen=F_Q, cases={})
    for L, (tr, isl, osl) in WIN.items():
        # Qwen3
        fav = spec[f"qwen3_235b|fp8|35|{isl}|{osl}|a0.6"]["tok_s"]
        refs = {"gpu_favourable": fav, "primary": fav * F_Q / F_R1}
        pf = prefill_flops(W["qwen3_235b"], isl) / osl
        row = dict(isl=isl, osl=osl, prefill_flops_per_out_tok=pf, readings={})
        for rd, tok in refs.items():
            g = dict(b300_decode_tok_s_per_gpu=tok / 8, designs={})
            for k, rate in RATES.items():
                g[f"x_{k}"] = (pf / rate) * (tok / 8)
            for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
                r = a57["families"][fam][tr]["primary" if rd == "primary" else "gpu_favourable_r1"]
                g["designs"][f"seed_{fam}"] = dict(decode_only=r, **{f"whole_{k}": whole(r, g[f"x_{k}"]) for k in RATES})
            for dn in ("hbm3e_mesh8_330", "hbm3e_torus9_330"):
                r = e70[f"{dn}|{tr}"]["applied_drafts"] * (1 if rd == "gpu_favourable" else F_R1 / F_Q)
                g["designs"][dn] = dict(decode_only=r, **{f"whole_{k}": whole(r, g[f"x_{k}"]) for k in RATES})
            row["readings"][rd] = g
        ox = old[f"qwen3_{L}"]
        row["no_draft_basis"] = dict(x_low_eff=ox["x_low_eff"], x_high_eff=ox["x_high_eff"],
                                     decode_tok_s_per_gpu=ox["decode_tok_s_per_gpu"])
        out["cases"][f"qwen3_{L}"] = row
        # Llama-3.1-70B
        c_spec, lay = ctrt_spec(isl, osl)
        k52 = r52[f"35|{isl}|{osl}"]
        refs = {"central": c_spec, "bound": c_spec * k52["reference"] / k52["C_trt"]}
        pf = prefill_flops(W["llama31_70b"], isl) / osl
        row = dict(isl=isl, osl=osl, prefill_flops_per_out_tok=pf, ctrt_spec_layout=lay,
                   exp69_gpu_fav_window_ref=spec[f"llama31_70b|fp8|35|{isl}|{osl}|a0.708"]["tok_s"], readings={})
        for rd, tok in refs.items():
            g = dict(b300_decode_tok_s_per_gpu=tok / 8, designs={})
            for k, rate in RATES.items():
                g[f"x_{k}"] = (pf / rate) * (tok / 8)
            for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
                r = e63[f"{fam}|{tr}|u35|a0.708"]["central_spec" if rd == "central" else "bound_spec"]
                g["designs"][f"seed_{fam}"] = dict(decode_only=r, **{f"whole_{k}": whole(r, g[f"x_{k}"]) for k in RATES})
            row["readings"][rd] = g
        ox = old[f"llama_{L}"]
        row["no_draft_basis"] = dict(x_low_eff=ox["x_low_eff"], x_high_eff=ox["x_high_eff"],
                                     decode_tok_s_per_gpu=ox["decode_tok_s_per_gpu"])
        out["cases"][f"llama_{L}"] = row
    out["cases"]["r1_mooncake"] = dict(old["r1_mooncake"], note="carried over: MTP on both sides already")
    (R / "EXP74/whole_request.json").write_text(json.dumps(out, indent=1))
    for c, row in out["cases"].items():
        if c == "r1_mooncake":
            print(c, "x", round(row["x_low_eff"], 2), round(row["x_high_eff"], 2),
                  {f: (round(v["decode_only"], 3), round(v["whole_low_eff"], 3), round(v["whole_high_eff"], 3)) for f, v in row["designs"].items()})
            continue
        print(c, "old x", round(row["no_draft_basis"]["x_low_eff"], 2), round(row["no_draft_basis"]["x_high_eff"], 2))
        for rd, g in row["readings"].items():
            print("  ", rd, "x", round(g["x_low_eff"], 2), round(g["x_high_eff"], 2), "dec/GPU", round(g["b300_decode_tok_s_per_gpu"]),
                  {f: (round(v["decode_only"], 3), round(v["whole_low_eff"], 3), round(v["whole_high_eff"], 3)) for f, v in g["designs"].items()})


if __name__ == "__main__":
    main()

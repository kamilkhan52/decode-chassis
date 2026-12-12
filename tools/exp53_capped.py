"""EXP53 calibrated bracket (12 Dec): each side's speculative-decoding gain (tokens/s with drafts ÷ without, same speed and
lengths) capped at the largest measured Blackwell MTP gain at that per-user speed in InferenceX 8k/1k (B300 Qwen3.5-397B FP4
aggregated 1.69 at 35 tok/s; 2.1 at 50 from GB300 disaggregated Qwen3.5 FP8 2.17 / B300 aggregated 1.87) [measured].
steady_capped = steady_nospec × min(gain_chassis, cap) ÷ min(gain_B300, cap); traffic factors held.
Run: python3 -B tools/exp53_capped.py      Output: results/EXP53/capped.json
"""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results"
CAP = {35: 1.69, 50: 2.1}
TRS = {"bltraceA": 2151, "blcoder": 5836}
LEN = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}


def main():
    out = dict(cap=CAP, llama={}, qwen3={})
    ls = json.loads((R / "EXP53/spec.json").read_text())
    r52 = json.loads((R / "EXP52/refs.json").read_text())
    for fam, row in ls["families"].items():
        for k, c in row.items():
            a, tr, uu = k.split("|")
            u = int(uu[1:])
            ref0 = r52[f"{u}|{LEN[tr][0]}|{LEN[tr][1]}"]["reference"]
            ref1 = ls["refs"][f"{a}|{u}|{tr}"]["reference"]
            g_gpu, g_ch = ref1 / ref0, c["steady_spec"] * ref1 / (c["steady_exp52"] * ref0)
            f = min(g_ch, CAP[u]) / min(g_gpu, CAP[u])
            out["llama"].setdefault(fam, {})[k] = dict(gain_b300=g_gpu, gain_chassis=g_ch, applied_exp52=c["applied_exp52"],
                                                     applied_raw=c["applied_spec"], applied_capped=c["applied_exp52"] * f)
    qs = json.loads((R / "EXP53/qwen3_spec.json").read_text())
    for fam, row in qs["families"].items():
        for k, c in row.items():
            a, tr = k.split("|")
            rr = qs["refs"][k]
            g_gpu = rr["ratio"]
            g_ch = c["steady_spec"] * rr["reference"] / (c["steady_nospec"] * rr["nospec"])
            f = min(g_ch, CAP[35]) / min(g_gpu, CAP[35])
            out["qwen3"].setdefault(fam, {})[k] = dict(gain_b300=g_gpu, gain_chassis=g_ch, applied_exp47=c["applied_exp47"],
                                                     applied_raw=c["applied_spec"], applied_capped=c["applied_exp47"] * f)
    (R / "EXP53/capped.json").write_text(json.dumps(out, indent=1))
    for g in ("llama", "qwen3"):
        for fam, row in out[g].items():
            for k, v in row.items():
                if "a0.708" in k:
                    print(g, fam, k, {kk: round(vv, 2) for kk, vv in v.items()})


if __name__ == "__main__":
    main()

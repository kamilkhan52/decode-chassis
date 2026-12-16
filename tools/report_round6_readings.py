"""Report round 6 (Fable review 16 Dec, findings 1-2): the E73 rack numbers at four B300 readings.
  gpu_fav          : as stored (v5.8 rule at 35 tok/s; Qwen3 and Llama B300 = model x R1's 1.546)
  gpu_fav_monotone : the B300 reference never falls as speed drops (Decisions 15 Dec 23:25): ref(35) = max over 35/50/75
  central          : Qwen3 at the Qwen family's x1.3256 (EXP57), Llama at EXP52's Llama-calibrated C_trt (no borrowed factor)
  central_monotone : central with the same envelope (moves V3.2 only; C_trt is highest at 35)
Each per-workload ratio is inverse in its B300 reference (the NVL72 reference is the B300's x a fixed GB300 / B300 ratio), so
ratio_new = ratio x ref_old / ref_new. Sources: results/EXP73/stage1.json, stage2_nvl72.json, results/EXP74 reference caches.
Run: python3 -B tools/report_round6_readings.py  ->  results/EXP73/round6_readings.json
"""
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"


def main():
    sp = json.loads((R / "EXP74/gpu_ref_spec_copy.json").read_text())
    v2 = json.loads((R / "EXP74/gpu_ref_v2_copy.json").read_text())
    sd = json.loads((R / "EXP74/speed.json").read_text())["refs"]
    F_R1 = json.loads((R / "EXP52/refs.json").read_text())["f_r1_35"]
    F_Q = json.loads((R / "EXP57/applied.json").read_text())["f_primary"]
    q = {u: sp[f"qwen3_235b|fp8|{u}|8192|1024|a0.6"]["tok_s"] for u in (35, 50, 75)}
    l = {u: sp[f"llama31_70b|fp8|{u}|8192|1024|a0.708"]["tok_s"] for u in (35, 50, 75)}
    v = {u: v2[f"deepseek_v32|fp4|{u}|mid|131072"]["tok_s"] for u in (35, 50, 75)}
    c = {u: sd[f"llama_ctrt_{u}"] for u in (35, 50, 75)}
    env = lambda d: max(d.values())
    # multiplier on each per-workload ratio (old ref / new ref)
    M = {"gpu_fav": dict(r1=1, qwen3=1, llama=1, v32_128k=1),
         "gpu_fav_monotone": dict(r1=1, qwen3=q[35] / env(q), llama=l[35] / env(l), v32_128k=v[35] / env(v)),
         "central": dict(r1=1, qwen3=F_R1 / F_Q, llama=l[35] / c[35], v32_128k=1),
         "central_monotone": dict(r1=1, qwen3=(F_R1 / F_Q) * q[35] / env(q), llama=l[35] / env(c), v32_128k=v[35] / env(v))}
    gm = lambda d: math.exp(sum(math.log(x) for x in d.values()) / len(d))
    out = dict(method=__doc__, multipliers=M, refs=dict(qwen3=q, llama=l, v32_128k=v, llama_ctrt=c, f_r1=F_R1, f_qwen=F_Q),
               nvl72={}, b300_racks={})
    n = json.loads((R / "EXP73/stage2_nvl72.json").read_text())["designs"]
    for d, corners in n.items():
        for cn, row in corners.items():
            if "|" in cn:
                continue
            for rd, m in M.items():
                usd = {k: row["per_four_year_usd"][k] * m[k] for k in m}
                tok = {k: row["per_rack"][k] * m[k] for k in m}
                out["nvl72"][f"{d}|{cn}|{rd}"] = dict(per_four_year_usd_gm=gm(usd), per_rack_gm=gm(tok))
    s1 = json.loads((R / "EXP73/stage1.json").read_text())["designs"]
    for d, row in s1.items():
        cs = row["cases"]["liquid|mid"]
        for rd, m in M.items():
            tok = {k: cs["per_rack_vs_b300"][k] * m[k] for k in m if cs["per_rack_vs_b300"].get(k)}
            usd = {k: cs["per_rack_four_year_usd_vs_b300"][k] * m[k] for k in m if cs["per_rack_four_year_usd_vs_b300"].get(k)}
            out["b300_racks"][f"{d}|{rd}"] = dict(per_rack_gm=gm(tok), per_rack_four_year_usd_gm=gm(usd))
    (R / "EXP73/round6_readings.json").write_text(json.dumps(out, indent=1))
    print({rd: {k: round(x, 4) for k, x in m.items()} for rd, m in M.items()})
    for d in n:
        for cn in ("mid", "gpu_unfavourable", "gpu_unfavourable_midpack", "nvl72_high_price_only", "chassis_unfavourable"):
            print(d, cn, {rd: round(out["nvl72"][f"{d}|{cn}|{rd}"]["per_four_year_usd_gm"], 3) for rd in M},
                  "tok", {rd: round(out["nvl72"][f"{d}|{cn}|{rd}"]["per_rack_gm"], 3) for rd in M} if cn == "mid" else "")
    for k, x in out["b300_racks"].items():
        print(k, {a: round(b, 3) for a, b in x.items()})


if __name__ == "__main__":
    main()

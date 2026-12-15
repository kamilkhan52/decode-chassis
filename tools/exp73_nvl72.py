"""EXP73 stage 2(a) (preregistered 2026-12-15 03:57 PT, experiments/EXP73_packaging_space_model.md): racks of 4U liquid chassis
(stage-1 heights and boxes per 135 kW rack) against one GB300 NVL72 rack, per rack and per four-year $ incl. rack fixed cost.
NVL72 on the chassis's own B300 basis (v5.8, drafts on both sides): 72 x B300 tokens per GPU x GB300/B300 per GPU (EXP41).
Run: python3 -B tools/exp73_nvl72.py -> results/EXP73/stage2_nvl72.json   [model + measured]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT)]
OUT = ROOT / "results" / "EXP73"
PER_KW_4YR = 3364 + 2933
WMAP = {"r1": "deepseek_v3_35", "qwen3": "qwen3_235b_35", "llama": "llama31_70b_35", "v32_128k": "deepseek_v32_35_128k"}
# corners: (name, chassis packaging scenario, NVL72 price key, NVL72 kW key)
CORNERS = [("mid", "mid", "mid", "typical"), ("gpu_unfavourable", "low", "high", "max"), ("chassis_unfavourable", "high", "low", "typical"),
           # review 2026-12-15 (results/EXP73/review_stage2_2026-12-15.md): EXP41's corner moved only the GPU side
           ("gpu_unfavourable_midpack", "mid", "high", "max"), ("nvl72_high_price_only", "mid", "high", "typical")]
CORNER_DEF = {c[0]: dict(chassis_packaging=c[1], nvl72_price=c[2], nvl72_kw=c[3]) for c in CORNERS}
# EXP70 (experiments/EXP70_hbm3e_traffic_factor_diagnosis.md): HBM3E torus share of its modelled Qwen3 ratio kept on replayed
# traffic: no drafts 0.925 chat / 0.964 coding (EXP54 part A adjustments), with drafts on both sides 0.99-1.03 [sim]
EXP70_TRAFFIC = dict(no_drafts_chat=0.925, no_drafts_coding=0.964, drafts_low=0.99, drafts_high=1.03)


def gm(xs):
    xs = list(xs)
    assert len(xs) == 4 and all(x for x in xs), xs
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def main():
    import model.packaging as PK
    P = PK.load()
    s1 = json.loads((OUT / "stage1.json").read_text())
    a41 = json.loads((ROOT / "results/EXP41/analysis.json").read_text())
    inp = a41["inputs"]
    out = dict(source=["results/EXP73/stage1.json", "results/EXP41/analysis.json"], corners=CORNER_DEF, exp70_traffic=EXP70_TRAFFIC,
               nvl72={}, designs={})
    for floor in (True, False):
        ratio = {w: (a41["gpu"][k]["gb300_floor_tok_s_gpu"] if floor else a41["gpu"][k]["gb300"]["tok_s_gpu"]) / a41["gpu"][k]["b300"]["tok_s_gpu"]
                 for w, k in WMAP.items()}
        out["nvl72"]["gb300_over_b300_per_gpu" + ("_floor" if floor else "")] = ratio
    for name, row in s1["designs"].items():
        W = row["workloads"]
        res = {}
        for corner, scen, pkey, kkey in CORNERS:
            c = row["cases"].get(f"liquid|{scen}")
            if not c:
                continue
            rack_usd = P["rack"]["liquid"]["usd"][scen]
            ch_c4 = c["boxes_per_rack"] * (c["price_new"] + c["kw_new"] * PER_KW_4YR) + rack_usd
            nv_c4 = inp["nvl72_price"][pkey] + inp["nvl72_kw"][kkey] * PER_KW_4YR
            for floor in (True, False):
                ratio = out["nvl72"]["gb300_over_b300_per_gpu" + ("_floor" if floor else "")]
                per_rack, per_usd, per_kw, ab = {}, {}, {}, {}
                for w, v in W.items():
                    if not v:
                        continue
                    nv_tok = 72 * (v["tok_s_b300"] / 8) * ratio[w]
                    ch_tok = c["boxes_per_rack"] * v["tok_s_box"]
                    ab[w] = dict(chassis_tok_s_rack=ch_tok, nvl72_tok_s_rack=nv_tok)
                    per_rack[w] = ch_tok / nv_tok
                    per_usd[w] = (ch_tok / ch_c4) / (nv_tok / nv_c4)
                    per_kw[w] = (ch_tok / (c["boxes_per_rack"] * c["kw_new"])) / (nv_tok / inp["nvl72_kw"][kkey])
                key = corner + ("" if floor else "|nofloor")
                res[key] = dict(boxes=c["boxes_per_rack"], height_u=c["height_u"], rack_kw=round(c["boxes_per_rack"] * c["kw_new"], 1),
                                chassis_rack_four_year_usd=round(ch_c4), nvl72_four_year_usd=round(nv_c4),
                                absolute=ab, chassis_tok_s_rack_gm=gm(x["chassis_tok_s_rack"] for x in ab.values()),
                                nvl72_tok_s_rack_gm=gm(x["nvl72_tok_s_rack"] for x in ab.values()),
                                per_rack=per_rack, per_rack_gm=gm(per_rack.values()),
                                per_four_year_usd=per_usd, per_four_year_usd_gm=gm(per_usd.values()),
                                per_kw=per_kw, per_kw_gm=gm(per_kw.values()))
        out["designs"][name] = res
        m = res.get("mid", {})
        print(f"{name:18s} boxes {m.get('boxes')} rack {m.get('per_rack_gm', 0):.3f}  per4y$ {m.get('per_four_year_usd_gm', 0):.3f}  "
              f"perkW {m.get('per_kw_gm', 0):.3f} | GPU-unfav per4y$ {res.get('gpu_unfavourable', {}).get('per_four_year_usd_gm', 0):.3f} "
              f"| chassis-unfav {res.get('chassis_unfavourable', {}).get('per_four_year_usd_gm', 0):.3f} | nofloor mid "
              f"{res.get('mid|nofloor', {}).get('per_four_year_usd_gm', 0):.3f}", flush=True)
    best_mid = max(r["mid"]["per_four_year_usd_gm"] for r in out["designs"].values() if "mid" in r)
    best_unf = max(r["gpu_unfavourable"]["per_four_year_usd_gm"] for r in out["designs"].values() if "gpu_unfavourable" in r)
    out["best_mid"], out["best_gpu_unfavourable"] = best_mid, best_unf
    t = out["designs"]["hbm3e_torus9_330"]
    out["torus_traffic_reading"] = {k: dict(mid=t["mid"]["per_four_year_usd_gm"] * f, gpu_unfavourable=t["gpu_unfavourable"]["per_four_year_usd_gm"] * f)
                                    for k, f in EXP70_TRAFFIC.items()}
    print("torus corners", {k: round(v["per_four_year_usd_gm"], 3) for k, v in t.items() if "|" not in k})
    print("torus traffic reading", {k: {a: round(b, 3) for a, b in v.items()} for k, v in out["torus_traffic_reading"].items()})
    out["verdict"] = "supports" if best_mid >= 1.0 else ("refuted" if best_mid < 0.9 and best_unf < 1.0 else "in between")
    print("best mid", round(best_mid, 3), "best GPU-unfavourable", round(best_unf, 3), "->", out["verdict"])
    (OUT / "stage2_nvl72.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""EXP51 apply: compare each cell's concurrency under the steady-window p99 TTFT rule with EXP49's rule (whole-run p90), and
recompute the applied numbers (Llama: EXP46 steady ratios, AISim B300 TP2 factor, Llama B300 table, asymmetric rule;
Qwen3 at 35 tok/s: EXP47 steady ratios, AISim B300, EXP47 variant-B table, asymmetric rule).
Run: python3 -B tools/exp51_apply.py      Output: results/EXP51/applied.json
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
TRS = ("bltraceA", "blcoder")
new = json.loads((R / "EXP51/cells.json").read_text())
old49 = json.loads((R / "EXP49/cells_p90_2000.json").read_text())
ext = json.loads((R / "EXP49/ext.json").read_text())


def old(name, tr, kind):
    m = {"L_gpu_tp2": "E46_gpu_tp2", "L_hbm3e": "E46_hbm3e", "L_gddr7_fanout": "E46_gddr7_fanout", "Q_gpu": "E45C_gpu",
         "Q_hbm4": "E45C_hbm4", "Q_hbm3e": "E45C_hbm3e", "Q_gddr7_fanout": "E45C_gddr7_fanout", "Q_b300_table": "E47_B"}
    if name in m:
        return old49[f"{m[name]}|{tr}|{kind}"]["new"]
    return ext[{"L_hbm4": "hbm4", "L_b300_table": "llama_b300"}[name]]["cells"][f"{tr}|{kind}"]


def factor(name, tr, src):
    t, s = src(name, tr, "trace"), src(name, tr, "synthetic")
    return t["output_tok_s"] / s["output_tok_s"], all((c["window_share"] or 0) >= 0.5 for c in (t, s))


def cur(name, tr, kind):
    return new[f"{name}|{tr}|{kind}"]


def main():
    out = dict(compare={}, llama={}, qwen={})
    for k, v in new.items():
        name, tr, kind = k.split("|")
        o = old(name, tr, kind)
        out["compare"][k] = dict(old=o["concurrency"], new=v["concurrency"], rel=v["concurrency"] / o["concurrency"] - 1
                                 if o["concurrency"] else None, win_p99_ttft_ms=v["win_p99_ttft_ms"])
    ll = json.loads((R / "EXP46/length_rescore.json").read_text())["families"]
    e47 = json.loads((R / "EXP47/applied.json").read_text())["families"]
    e49 = json.loads((R / "EXP49/applied_p90_2000.json").read_text())["families"]
    for group, pre, gpu, table, fams in (("llama", "L_", "L_gpu_tp2", "L_b300_table", ("hbm4", "hbm3e", "gddr7_fanout")),
                                         ("qwen", "Q_", "Q_gpu", "Q_b300_table", ("hbm4", "hbm3e", "gddr7_fanout"))):
        if f"{gpu}|bltraceA|trace" not in new:
            continue
        for fam in fams:
            if f"{pre}{fam}|blcoder|synthetic" not in new:
                continue
            for tr in TRS:
                cf, cq = factor(f"{pre}{fam}", tr, cur)
                g, gq = factor(gpu, tr, cur)
                tb, tq = factor(table, tr, cur)
                st = ll[fam][tr]["steady"] if group == "llama" else e47[fam][tr]["steady_length_matched"]
                ai, tt = st * cf / g, st * cf / tb
                app = min(ai, tt) if tq else ai
                before = e49[fam][tr]["applied"] if group == "llama" else e47[fam][tr]["applied"]
                out[group].setdefault(fam, {})[tr] = dict(chassis_factor=cf, gpu_factor=g, table_factor=tb, steady=st,
                                                          qualified=cq and gq, applied=app, before=before,
                                                          change=app / before - 1)
    (R / "EXP51/applied.json").write_text(json.dumps(out, indent=1))
    big = {k: v for k, v in out["compare"].items() if v["rel"] is not None and abs(v["rel"]) > 0.03}
    print("cells moved > 3 %:", {k: (v["old"], v["new"]) for k, v in big.items()})
    for group in ("llama", "qwen"):
        for fam, d in out[group].items():
            print(group, fam, {tr: (round(x["applied"], 3), round(x["before"], 3), f"{x['change']:+.1%}", x["qualified"])
                               for tr, x in d.items()})


if __name__ == "__main__":
    main()

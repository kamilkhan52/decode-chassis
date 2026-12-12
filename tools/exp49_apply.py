"""EXP49 apply: with the TTFT-limited goodput cells (results/EXP49/cells_<pct>_<ms>.json), recompute the Llama-3.1-70B
numbers: chassis factor (trace ÷ mean-length goodput) per window, adjustment ÷ AISim B300 factor (EXP46 best layout TP2),
length-matched with EXP46's steady ratios, and EXP47's asymmetric rule with the corrected Llama B300-table factors.
Run: python3 -B tools/exp49_apply.py [pct_ms ...]   (default p90_2000; output results/EXP49/applied_<pct>_<ms>.json)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/EXP49"
TRS = ("bltraceA", "blcoder")
WMIN = 0.5


def factor(cells, name, tr):
    t, s = cells[f"{name}|{tr}|trace"]["new"], cells[f"{name}|{tr}|synthetic"]["new"]
    f = t["output_tok_s"] / s["output_tok_s"] if s["output_tok_s"] else None
    q = all((c["window_share"] or 0) >= WMIN for c in (t, s))
    return f, q, t, s


def ext_cells(cells):
    """Amendment A: replace the HBM4 and Llama B300-table cells by the extended-batch-table cells (results/EXP49/ext.json)."""
    x = json.loads((OUT / "ext.json").read_text())
    cells = dict(cells)
    for name, key in (("hbm4", "E46_hbm4"), ("llama_b300", "E47_llama")):
        for k, c in x[name]["cells"].items():
            cells[f"{key}|{k}"] = dict(new=dict(c), source="ext")
    return cells


def main(tag, use_ext=True):
    cells = json.loads((OUT / f"cells_{tag}.json").read_text())
    if use_ext and (OUT / "ext.json").exists():
        cells = ext_cells(cells)
    else:
        use_ext = False
    ll = json.loads((ROOT / "results/EXP46/length_rescore.json").read_text())["families"]
    res = dict(limit=tag, extended_tables=use_ext, gpu={}, table={}, families={})
    for tr in TRS:
        g, gq, gt, _ = factor(cells, "E46_gpu_tp2", tr)
        # EXP46's best-layout choice: largest absolute trace goodput among TP1/2/4 (recheck under the new rule)
        best = max((f"E46_gpu_tp{tp}" for tp in (1, 2, 4)), key=lambda n: cells[f"{n}|{tr}|trace"]["new"]["output_tok_s"])
        g, gq, gt, _ = factor(cells, best, tr)
        res["gpu"][tr] = dict(layout=best, factor=g, qualified=gq, trace_tok_s=gt["output_tok_s"])
        tb, tq, tt, ts = factor(cells, "E47_llama", tr)
        res["table"][tr] = dict(factor=tb, qualified=tq, trace=tt, synthetic=ts)
    for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
        row = {}
        for tr in TRS:
            f, q, t, s = factor(cells, f"E46_{fam}", tr)
            st = ll[fam][tr]["steady"]
            g, tb = res["gpu"][tr]["factor"], res["table"][tr]["factor"]
            a_ai, a_tb = st * f / g, st * f / tb
            row[tr] = dict(chassis_factor=f, qualified=q and res["gpu"][tr]["qualified"], steady=st,
                           trace=dict(c=t["concurrency"], tok_s=t["output_tok_s"], p90_ttft_ms=t["p90_ttft_ms"],
                                      window_share=t["window_share"]),
                           synthetic=dict(c=s["concurrency"], tok_s=s["output_tok_s"], p90_ttft_ms=s["p90_ttft_ms"],
                                          window_share=s["window_share"]),
                           with_aisim_b300=a_ai, with_table_b300=a_tb,
                           # EXP47 asymmetric rule: take the table only when it lowers the number (B300 loses less),
                           # and only when the table cell itself qualifies
                           applied=min(a_ai, a_tb) if res["table"][tr]["qualified"] else a_ai)
        res["families"][fam] = row
    h = res["families"]["hbm4"]
    ok = [h[tr]["qualified"] for tr in TRS]
    v = [h[tr]["applied"] for tr in TRS]
    res["decision_hbm4"] = ("supports" if all(ok) and min(v) >= 1.0 else
                            "refutes" if all(ok) and max(v) < 0.9 else "not settled")
    (OUT / f"applied_{tag}{'' if use_ext else '_primary_only'}.json").write_text(json.dumps(res, indent=1, default=float))
    print(tag, "ext" if use_ext else "primary only", "gpu", {tr: (res["gpu"][tr]["layout"], round(res["gpu"][tr]["factor"], 3)) for tr in TRS},
          "table", {tr: (round(res["table"][tr]["factor"], 3), res["table"][tr]["qualified"]) for tr in TRS})
    for fam, row in res["families"].items():
        print(f"  {fam:13s}", {tr: (round(row[tr]["chassis_factor"], 3), round(row[tr]["applied"], 3), row[tr]["qualified"])
                               for tr in TRS})
    print("  HBM4 decision:", res["decision_hbm4"])


if __name__ == "__main__":
    for tag in sys.argv[1:] or ["p90_2000"]:
        main(tag, use_ext=False)
        main(tag)

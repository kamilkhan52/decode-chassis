"""EXP70 (14 Dec 2026; experiments/EXP70_hbm3e_traffic_factor_diagnosis.md): can two length effects explain the AISim traffic
factors of every Qwen3 table (HBM4 seed, HBM3E torus = EXP45's HBM3E seed table, HBM3E full mesh, GDDR7, B300 table)?

No AISim run. For each table (decode time per step on a batch x mean-context grid, plus a per-group charge of
ms_per_kv_token x (busiest group's KV tokens - mean group's KV tokens)) and each Bailian window:
  synthetic  : every request has the window's mean input and output length;
  trace      : in-flight requests are drawn in proportion to their output length (a request occupies a slot for its whole
               output), at a uniform point of their output; groups are filled round-robin (variant: random).
The largest batch whose median step meets the 35 tok/s limit (1000/35 ms) is found for both; predicted factor =
trace batch / synthetic batch (throughput = batch / step and both sit at the limit). Parts: (a) length bias only (mean in-flight
context longer than the mean-length request), (b) plus the busiest-group charge.
Compared with AISim's factors in results/EXP51/cells.json and results/EXP69/replay.json.
Run: python3 -B tools/exp70_traffic_factor_mechanism.py     Output: results/EXP70/mechanism.json  [model vs sim]
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results"
LIMIT = 1000.0 / 35.0
TABS = {"hbm4_seed": R / "EXP45/work_C_hbm4_slowest/t_slowest.json",
        "hbm3e_torus9": R / "EXP69/work_B_hbm3e_torus9_330/t_slowest.json",
        "hbm3e_mesh8": R / "EXP69/work_B_hbm3e_mesh8_330/t_slowest.json",
        "gddr7_fanout": R / "EXP45/work_C_gddr7_fanout_slowest/t_slowest.json",
        "b300_table": R / "EXP47/work_B/b300_slowest.json"}
TR = {"bltraceA": R / "EXP45/armC_traces/traceA_0_24000.jsonl", "blcoder": R / "EXP45/armC_traces/coder_0_24000.jsonl"}


def interp(pc, b, c):
    bs, cs, d = np.array(pc["batch"]), np.array(pc["context"]), np.array(pc["decode_ms"])
    i = int(np.clip(np.searchsorted(bs, b) - 1, 0, len(bs) - 2))
    j = int(np.clip(np.searchsorted(cs, c) - 1, 0, len(cs) - 2))
    u, v = (b - bs[i]) / (bs[i + 1] - bs[i]), (c - cs[j]) / (cs[j + 1] - cs[j])
    return (1 - u) * (1 - v) * d[i, j] + u * (1 - v) * d[i + 1, j] + (1 - u) * v * d[i, j + 1] + u * v * d[i + 1, j + 1]


def aisim_factors():
    c51 = json.loads((R / "EXP51/cells.json").read_text())
    rep = json.loads((R / "EXP69/replay.json").read_text())
    out = {}
    for n, k in (("hbm4_seed", "Q_hbm4"), ("gddr7_fanout", "Q_gddr7_fanout"), ("b300_table", "Q_b300_table")):
        out[n] = {tr: dict(factor=c51[f"{k}|{tr}|trace"]["output_tok_s"] / c51[f"{k}|{tr}|synthetic"]["output_tok_s"],
                           conc_trace=c51[f"{k}|{tr}|trace"]["concurrency"], conc_syn=c51[f"{k}|{tr}|synthetic"]["concurrency"])
                  for tr in TR}
    for n, k in (("hbm3e_torus9", "hbm3e_torus9_330"), ("hbm3e_mesh8", "hbm3e_mesh8_330")):
        out[n] = {tr: dict(factor=rep[k]["cells"][f"{tr}|trace"]["output_tok_s"] / rep[k]["cells"][f"{tr}|synthetic"]["output_tok_s"],
                           conc_trace=rep[k]["cells"][f"{tr}|trace"]["concurrency"],
                           conc_syn=rep[k]["cells"][f"{tr}|synthetic"]["concurrency"]) for tr in TR}
    return out


def solve(f):
    lo, hi = 8, 4000
    while hi - lo > 1:
        m = (lo + hi) // 2
        lo, hi = (m, hi) if f(m) <= LIMIT else (lo, m)
    return lo


def main():
    rng = np.random.default_rng(70)
    ais = aisim_factors()
    out = {}
    for tr, f in TR.items():
        L = [json.loads(x) for x in open(f)]
        i_len = np.array([x["input_length"] for x in L], float)
        o_len = np.array([x["output_length"] for x in L], float)
        p = o_len / o_len.sum()
        ctx_syn = i_len.mean() + o_len.mean() / 2
        ctx_tr = float((o_len * (i_len + o_len / 2)).sum() / o_len.sum())
        for n, tf in TABS.items():
            t = json.loads(tf.read_text())
            pc = t["provider_config"]
            g, kv = pc["grouped_attention"]["groups"], pc["grouped_attention"]["ms_per_kv_token"]

            def step_trace(b, skew=True, n_draw=200, assign="rr"):
                idx = rng.choice(len(L), size=(n_draw, b), p=p)
                ctx = i_len[idx] + rng.random((n_draw, b)) * o_len[idx]
                base = np.array([interp(pc, b, c) for c in ctx.mean(axis=1)])
                if skew:
                    grp = np.tile(np.arange(b) % g, (n_draw, 1)) if assign == "rr" else rng.integers(0, g, (n_draw, b))
                    sums = np.stack([(ctx * (grp == k)).sum(axis=1) for k in range(g)], axis=1)
                    base = base + kv * (sums.max(axis=1) - sums.mean(axis=1))
                return float(np.median(base))

            b_syn = solve(lambda b: interp(pc, b, ctx_syn))
            b_bias = solve(lambda b: interp(pc, b, ctx_tr))
            b_full = solve(lambda b: step_trace(b))
            b_rand = solve(lambda b: step_trace(b, assign="random"))
            # share of the step at the synthetic operating point that scales with KV tokens
            kv_share = (interp(pc, b_syn, ctx_syn) - interp(pc, b_syn, 0.0 + pc["context"][0])) / interp(pc, b_syn, ctx_syn)
            a = ais[n][tr]
            out[f"{n}|{tr}"] = dict(groups=g, ms_per_kv_token=kv, ctx_synthetic=ctx_syn, ctx_trace_in_flight=ctx_tr,
                                    batch_synthetic=b_syn, batch_length_bias=b_bias, batch_bias_and_busiest=b_full,
                                    batch_bias_and_busiest_random=b_rand,
                                    pred_factor_length_bias=b_bias / b_syn, pred_factor=b_full / b_syn,
                                    pred_factor_random_groups=b_rand / b_syn, kv_share_of_step=kv_share,
                                    aisim_factor=a["factor"], aisim_conc_trace=a["conc_trace"], aisim_conc_synthetic=a["conc_syn"])
            r = out[f"{n}|{tr}"]
            print(f"{n:14s} {tr:9s} kv/us {kv*1e6:5.1f} syn B {b_syn:5d} (AISim {a['conc_syn']:5d})  bias {r['pred_factor_length_bias']:.3f}"
                  f"  +busiest rr {r['pred_factor']:.3f} rand {r['pred_factor_random_groups']:.3f}   AISim {a['factor']:.3f}", flush=True)
    x = np.array([[v["pred_factor"], v["aisim_factor"]] for v in out.values()])
    summ = dict(mean_abs_error=float(np.abs(x[:, 0] - x[:, 1]).mean()), max_abs_error=float(np.abs(x[:, 0] - x[:, 1]).max()),
                corr=float(np.corrcoef(x[:, 0], x[:, 1])[0, 1]))
    print(summ)
    (R / "EXP70").mkdir(exist_ok=True)
    (R / "EXP70/mechanism.json").write_text(json.dumps(dict(cells=out, summary=summ, limit_ms=LIMIT), indent=1))


if __name__ == "__main__":
    main()

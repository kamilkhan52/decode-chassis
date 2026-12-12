"""EXP54 part B (12 Dec 03:19 PT start; experiments/EXP54_redesign_with_speculation.md): AISim replay of the best qualifying
designs against the EXP57 primary Qwen3 reference. Builds each design's table exactly as the HBM4 seed's (EXP45 arm C,
F.serving_slowest, slowest mode, 8k/1k table), then EXP51's cells (steady-window p99 TTFT <= 2 s, 24k Bailian windows).
Applied = proxy x (design trace/synthetic factor / seed's factor, EXP51 cells Q_hbm4). Not under nice (AISim).
Run: python3 -B tools/exp54_partB.py      Output: results/EXP54/partB.json
"""
import json
import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp45_qwen_replay as X  # noqa: E402  (sets Qwen3 AISim model, KV bytes, F.SERVING)
import exp51_p99 as P51  # noqa: E402  (sets the EXP51 goodput rule)
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP54"
DESIGNS = {
    "q1_hbm4_9x6_175_torus": {"memory": "hbm4", "pin_rate_gbps": 8.0, "capacity_gb_per_unit": 24, "units_per_chip": 6,
                              "serdes_lanes": 64, "chips": 9, "flop_per_byte": 175.0, "fabric": "torus2d"},
    "q2_hbm4_6x6_200_l8": {"memory": "hbm4", "pin_rate_gbps": 8.0, "capacity_gb_per_unit": 24, "units_per_chip": 6,
                           "serdes_lanes": 8, "chips": 6, "flop_per_byte": 200.0},
}


def proxies():
    adj = json.loads((OUT / "partA_summary.json").read_text())["adjustments"]["hbm4"]
    m = json.loads((ROOT / "results/EXP57/applied.json").read_text())["multiplier"]
    out = {}
    for line in open(OUT / "rescore_a0.6.jsonl"):
        r = json.loads(line)
        for k, d in DESIGNS.items():
            if r["design"] == d:
                out[k] = {tr: dict(steady_spec_r1=r[tr], proxy_r1=r[tr] * adj[tr], proxy_primary=r[tr] * adj[tr] * m)
                          for tr in ("bltraceA", "blcoder")}
    return out


def main():
    os.environ["EXP45_MODES"] = "slowest"
    X.arm_c()
    res_p = OUT / "partB.json"
    res = json.loads(res_p.read_text()) if res_p.exists() else {}
    cells51 = json.loads((ROOT / "results/EXP51/cells.json").read_text())
    seed_cf = {tr: cells51[f"Q_hbm4|{tr}|trace"]["output_tok_s"] / cells51[f"Q_hbm4|{tr}|synthetic"]["output_tok_s"]
               for tr in P51.TR}
    px = proxies()
    for name, d0 in DESIGNS.items():
        d = E.validate(d0)
        row = res.get(name, dict(design=d0, proxy=px.get(name), seed_factor=seed_cf, cells={}))
        wd = OUT / f"work_B_{name}"
        tab = wd / "t_slowest.json"
        if not tab.exists():
            F.serving_slowest(d, wd, modes=("slowest",))          # builds the table (and runs EXP45's old-rule goodput)
            shutil.rmtree(wd / "runs", ignore_errors=True)
        t = json.loads(tab.read_text())
        row["table"] = dict(max_batch_at_ctx_max=t.get("max_batch_at_ctx_max"),
                            kv_capacity_tokens_per_replica=t.get("kv_capacity_tokens_per_replica"),
                            replicas=t.get("replicas"), op=t.get("model_operating_point"))
        wd51 = OUT / f"cells_{name}"
        wd51.mkdir(parents=True, exist_ok=True)
        rp = P51.module(P51.QWEN, wd51, None)
        c0 = P51.ch(t)
        for tr in P51.TR:
            for mean in (False, True):
                k = f"{tr}|{'synthetic' if mean else 'trace'}"
                if k in row["cells"]:
                    continue
                g = rp.goodput(str(tab), tr, mean, c0, include_runs=True)
                sel = g.get("selected") or {}
                row["cells"][k] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                       median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"),
                                       win_p99_ttft_ms=sel.get("win_p99_ttft_ms"))
                res[name] = row
                res_p.write_text(json.dumps(res, indent=1, default=float))
                print(name, k, row["cells"][k], flush=True)
        row["applied"] = {}
        for tr in P51.TR:
            tc, sc = row["cells"][f"{tr}|trace"], row["cells"][f"{tr}|synthetic"]
            cf = tc["output_tok_s"] / sc["output_tok_s"] if sc["output_tok_s"] else None
            q = all((c["window_share"] or 0) >= 0.5 for c in (tc, sc))
            p = row["proxy"][tr]
            row["applied"][tr] = dict(design_factor=cf, qualified=q, factor_ratio=cf / seed_cf[tr] if cf else None,
                                      applied_primary=p["proxy_primary"] * cf / seed_cf[tr] if cf else None,
                                      applied_r1_bound=p["proxy_r1"] * cf / seed_cf[tr] if cf else None)
        res[name] = row
        res_p.write_text(json.dumps(res, indent=1, default=float))
        print(name, {tr: {k: (round(v, 3) if isinstance(v, float) else v) for k, v in a.items()} for tr, a in row["applied"].items()},
              flush=True)


if __name__ == "__main__":
    main()

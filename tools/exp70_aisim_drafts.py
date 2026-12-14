"""EXP70 part 3 (preregistered 13 Dec 23:08 PT in experiments/EXP70_hbm3e_traffic_factor_diagnosis.md): AISim replay of
single-replica tables that include draft tokens (time per accepted token; best depth 0-3 at 8k/1k, alpha 0.6), EXP51 cells.
Tables: HBM3E torus of 9 and full mesh of 8 at 330 FLOP/byte, HBM4 torus of 9 at 210, B300 (8 GPUs, EP 8, model x 1.546).
The predictor of part 2 is run on the same tables. Not under nice (AISim). Resumable.
Run: python3 -B tools/exp70_aisim_drafts.py      Output: results/EXP70/aisim_drafts.json
"""
import json
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp45_qwen_replay as X  # noqa: E402
import exp51_p99 as P51  # noqa: E402
import exp70_factor_with_drafts as W  # noqa: E402
import exp70_traffic_factor_mechanism as M  # noqa: E402
from chassis_timing_table import make_table  # noqa: E402
from model.chassis import chassis_params  # noqa: E402
from model.gpu_baseline import fitted_params  # noqa: E402
from model.gpu_step import step_time  # noqa: E402
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP70"
LIMIT = 1000.0 / 35.0
CTX0 = W.ISL + W.OSL / 2
BATCHES = [1, 2, 4, 8, 16, 32, 64, 96, 128, 192, 256, 384, 512, 768, 1024, 1536, 2048, 3072, 4096]
CHASSIS = {"hbm3e_torus9_330": W.DESIGNS["hbm3e_torus9_330"], "hbm3e_mesh8_330": W.DESIGNS["hbm3e_mesh8_330"],
           "hbm4_torus9_210": W.DESIGNS["hbm4_torus9_210"]}


def best_depth(eff):
    """Depth 0-3 with the largest batch meeting the limit at the 8k/1k mean context; returns (depth, batch)."""
    best = (0, 0.0)
    for dr in (0, 1, 2, 3):
        lo, hi = 1.0, 8192.0
        if eff(lo, CTX0, dr) > LIMIT:
            continue
        for _ in range(40):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if eff(mid, CTX0, dr) <= LIMIT else (lo, mid)
        if lo > best[1]:
            best = (dr, lo)
    return best


def chassis(design):
    base = make_table(E.validate(dict(design)), W.MODEL, W.PREC, W.ISL, W.OSL, W.U)
    assert base["replicas"] == 1 and base["attn_tp"] == 1, (base["replicas"], base["attn_tp"])
    b, I = E.build_design(E.validate(dict(design)), "mid")
    _, tau, cf, em = E.SETTING
    P = replace(E.serving_params(chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)), mtp_alpha=W.ALPHA)
    gw, ep = base["replica_width_chips"], base["ep"]

    def eff(B, c, dr):
        s = step_time(b["device"], W.MODEL, W.PREC, gw, ep, True, float(B), float(c), P, attn_tp=1, draft=dr)
        return s.t_step / s.accept * 1e3
    return base, eff


def b300():
    base = json.loads((ROOT / "results/EXP47/work_B/b300_slowest.json").read_text())
    P = replace(fitted_params(), mtp_alpha=W.ALPHA)

    def eff(B, c, dr):
        s = step_time("b300", W.MODEL, W.PREC, 8, 8, True, float(B), float(c), P, attn_tp=1, draft=dr)
        return s.t_step / s.accept * 1e3 / 1.546
    return base, eff


def build(name):
    base, eff = b300() if name == "b300" else chassis(CHASSIS[name])
    dr, b0 = best_depth(eff)
    tab = [[eff(B, c, dr) for c in W.CONTEXTS] for B in BATCHES]
    pc = {k: v for k, v in base["provider_config"].items() if k != "grouped_attention"}
    pc.update(batch=[float(x) for x in BATCHES], context=[float(c) for c in W.CONTEXTS], decode_ms=tab,
              label=f"{pc.get('label', name)} + drafts depth {dr} (time per accepted token)")
    t = {**base, "provider_config": pc,
         "model_operating_point": dict(batch_per_replica=b0, tok_s_chassis=b0 / eff(b0, CTX0, dr) * 1e3, draft=dr)}
    return F.grouped_tables(t)["tables"]["slowest"], dr, b0


def main():
    os.environ["EXP45_MODES"] = "slowest"
    X.arm_c()
    OUT.mkdir(exist_ok=True)
    res_p = OUT / "aisim_drafts.json"
    res = json.loads(res_p.read_text()) if res_p.exists() else {}
    rng = np.random.default_rng(72)
    for name in ("hbm3e_torus9_330", "b300", "hbm3e_mesh8_330", "hbm4_torus9_210"):
        row = res.get(name, dict(cells={}))
        wd = OUT / f"work_{name}"
        wd.mkdir(parents=True, exist_ok=True)
        tab = wd / f"t_drafts_{name}.json"                      # unique stem per work dir
        t, dr, b0 = build(name)
        tab.write_text(json.dumps(t))
        tab.with_suffix(".provider.json").write_text(json.dumps(t["provider_config"]))
        row.update(draft=dr, batch_8k1k=b0, ms_per_kv_token=t["provider_config"]["grouped_attention"]["ms_per_kv_token"],
                   groups=t["provider_config"]["grouped_attention"]["groups"])
        if "predictor" not in row:
            row["predictor"] = W.factors(t["provider_config"], rng)
        res[name] = row
        res_p.write_text(json.dumps(res, indent=1, default=float))
        print(name, "depth", dr, "batch", round(b0), {k: round(v["factor"], 3) for k, v in row["predictor"].items()}, flush=True)
        wd51 = OUT / f"cells_{name}"
        wd51.mkdir(parents=True, exist_ok=True)
        rp = P51.module(P51.QWEN, wd51, None)
        c0 = max(8, int(b0))
        for tr in P51.TR:
            for mean in (False, True):
                k = f"{tr}|{'synthetic' if mean else 'trace'}"
                if k in row["cells"]:
                    continue
                g = rp.goodput(str(tab), tr, mean, c0, include_runs=True)
                sel = g.get("selected") or {}
                row["cells"][k] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                       median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"),
                                       win_p99_ttft_ms=sel.get("win_p99_ttft_ms"), n_runs=len(g.get("runs", {})),
                                       crashed=[c for c, r in g.get("runs", {}).items() if r.get("crashed")])
                res[name] = row
                res_p.write_text(json.dumps(res, indent=1, default=float))
                print(name, k, row["cells"][k], flush=True)
        row["aisim_factor"] = {tr: row["cells"][f"{tr}|trace"]["output_tok_s"] / row["cells"][f"{tr}|synthetic"]["output_tok_s"]
                               for tr in P51.TR if row["cells"][f"{tr}|synthetic"]["output_tok_s"]}
        res[name] = row
        res_p.write_text(json.dumps(res, indent=1, default=float))
        print(name, "AISim factor", row["aisim_factor"], flush=True)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""EXP34 follow-up (reported, not a gate): v5.3 versus v5.4 scores of the EXP29 archive's feasible designs and the
EXP33 hook designs, per search case, with the DeepSeek-R1 layout each version picks; and v5.4's family ratios against
the AISim hook's best-layout ratios (EXP33). Usage: nice python3 -B tools/exp34_v54_seeds.py -> results/EXP34/v54_seeds.json"""
from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import device as dv  # noqa: E402
from search import evaluator as E  # noqa: E402
E.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
from exp30_split_grid import design  # noqa: E402  (pins E.SERVING_TERM = False at import; set per call below)

OUT = ROOT / "results" / "EXP34" / "v54_seeds.json"
dv.RULESET = "v5.3"
dv._floorplan_cached.cache_clear()


def r1_layout(d):
    from model.chassis import chassis_params, evaluate
    b, I = E.build_design(d, "mid")
    _, tau, cf, em = E.SETTING
    P = E.serving_params(chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I))
    ev = evaluate(b, "deepseek_v3", "fp4", 8192, 1024, 1 / 35.0, P)
    if not ev:
        return None
    G = ev["width"] // ev["attn_tp"] if ev["dpattn"] else 1
    return dict(width=ev["width"], ep=ev["ep"], dpattn=ev["dpattn"], attn_tp=ev["attn_tp"], replicas=ev["groups"],
                attn_groups=G, seqs_per_group=round(ev["batch"] / G, 1), tok_s=round(ev["tok_s"], 1))


def both(d):
    out = {}
    for on in (False, True):
        E.SERVING_TERM = on
        s = E.score(d)
        out["v5.4" if on else "v5.3"] = dict(score=s["combined_score"],
                                             cases={k: v for k, v in s.items() if k.startswith("ratio_")},
                                             r1_layout=r1_layout(d) if s["combined_score"] > 0 else None)
    return out


def main():
    a29 = json.loads((ROOT / "results/EXP29/analysis.json").read_text())
    designs = {"gddr7_leader": a29["gddr7_leader"]["design"],
               "custom_1x2_40x16": design(("1x2", 16, 40, 16, 300.0)),
               "custom_1die_32x20": design(("1x1", 16, 32, 20, 300.0))}
    for i, r in enumerate(a29["archive_rows"]):
        if r["v5"] > 0:
            designs[f"archive{i:02d}_{r['family']}"] = r["design_v42"]
    rows = {}
    for name, d in designs.items():
        try:
            v = E.validate(d)
        except ValueError as e:
            rows[name] = dict(error=str(e)[:200])
            continue
        rows[name] = both(v)
        print(name, rows[name]["v5.3"]["score"], "->", rows[name]["v5.4"]["score"], rows[name]["v5.4"]["r1_layout"],
              flush=True)
    E.SERVING_TERM = True
    g = rows["gddr7_leader"]["v5.4"]["score"]
    hook = json.loads((ROOT / "results/EXP33/hook.json").read_text())["ratios_to_gddr7_best_layout"]
    cmp = {k: dict(v54_ratio=round(rows[k]["v5.4"]["score"] / g, 4), hook_ratio=hook[k]) for k in hook if k in rows}
    ok = [n for n, r in rows.items() if "v5.4" in r and r["v5.3"]["score"] > 0]
    import scipy.stats as st
    rho = st.spearmanr([rows[n]["v5.3"]["score"] for n in ok], [rows[n]["v5.4"]["score"] for n in ok])[0]
    OUT.write_text(json.dumps(dict(rows=rows, v54_vs_hook=cmp, spearman_v53_v54=round(float(rho), 3), n=len(ok)),
                              indent=1))
    print(json.dumps(cmp, indent=1), "spearman", round(float(rho), 3), "n", len(ok))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""EXP31 / G4: run the fidelity hook (search/fidelity.py) on named designs, after its regression checks.

Usage (repo root, detached):
  nice python3 -B tools/fidelity_run.py regression      # table equality + pooled GDDR7 replay vs EXP13
  nice python3 -B tools/fidelity_run.py seeds           # serving_slowest on the three G5 seed designs
  nice python3 -B tools/fidelity_run.py analyse         # results/EXP31/analysis.json from the cache
One AISim process at a time. Every result is cached; reruns skip finished cells and designs.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from search import evaluator as E  # noqa: E402
E.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
E.ENERGY_ON_PROVISIONED = False  # ran before evaluator v5.7's energy basis (EXP43 review)
from search import fidelity as F  # noqa: E402
from search import device as _dv  # noqa: E402

_dv.RULESET = "v5.1"          # EXP31 ran on evaluator v5.1; its cache is keyed by that rule set
E.SERVING_TERM = False        # EXP31 ran before the v5.4 serving term (EXP34)

OUT = ROOT / "results" / "EXP31"


def seeds() -> dict:
    from exp30_split_grid import design
    a29 = json.loads((ROOT / "results/EXP29/analysis.json").read_text())
    return {"custom_2x2_48x16": design(("2x2", 16, 48, 16, 225.0)),
            "custom_1die_36x20": design(("1x1", 16, 36, 20, 250.0)),
            "gddr7_leader": a29["gddr7_leader"]["design"]}


def write(path: pathlib.Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float))
    tmp.replace(path)


def regression() -> dict:
    from chassis_timing_table import make_table
    S = F.SERVING
    g7 = E.validate(seeds()["gddr7_leader"])
    t = make_table(g7, S["model"], S["prec"], S["isl"], S["osl"], S["u"])
    arch = json.loads((ROOT / "results/EXP13/tables/gddr7_exp10_r1.json").read_text())
    a, b = arch["provider_config"], t["provider_config"]
    same_axes = a["batch"] == b["batch"] and a["context"] == b["context"]
    worst = max(abs(x / y - 1) for ra, rb in zip(a["decode_ms"], b["decode_ms"]) for x, y in zip(rb, ra)) \
        if same_axes else None
    out = dict(table_axes_equal=same_axes, table_worst_rel=worst,
               table_equal=bool(same_axes and worst is not None and worst <= 1e-9))
    # Pooled (ungrouped) replay of the archived table must reproduce EXP13's goodput on both traces within 2%.
    wd = F.CACHE / "regression_gddr7_pooled"
    wd.mkdir(parents=True, exist_ok=True)
    p = wd / "gddr7_exp10_r1.json"
    p.write_text(json.dumps(arch))
    p.with_suffix(".provider.json").write_text(json.dumps(arch["provider_config"]))
    rp = F._replay_module(wd)
    ref = {(r["trace"], r["mean"]): r for r in map(json.loads, (ROOT / "results/EXP13/goodput.jsonl").read_text()
                                                    .splitlines()) if r["target"].endswith("gddr7_exp10_r1.json")}
    rows = {}
    for tr in F.SERVING["traces"]:
        r = rp.goodput(str(p), tr, False, ref[tr, False]["concurrency"])
        e = ref[tr, False]
        rows[tr] = dict(new_tok_s=r["output_tok_s"], exp13_tok_s=e["output_tok_s"], new_conc=r["concurrency"],
                        exp13_conc=e["concurrency"], rel=r["output_tok_s"] / e["output_tok_s"] - 1)
    out["pooled_replay"] = rows
    out["replay_ok"] = all(abs(r["rel"]) <= 0.02 for r in rows.values())
    out["passed"] = out["table_equal"] and out["replay_ok"]
    write(OUT / "regression.json", out)
    print(json.dumps(out, indent=1), flush=True)
    return out


def run_seeds() -> None:
    for name, d in seeds().items():
        t0 = time.time()
        r = F.run_check("serving_slowest", d)
        print(f"{name}: factor={r['factor']} qualified={r['qualified']} cached={r['cached']} "
              f"{time.time() - t0:.0f} s", flush=True)


def analyse() -> dict:
    rows = {}
    for name, d in seeds().items():
        v = E.validate(d)
        p = F.cache_path(v, "serving_slowest")
        if not p.exists():
            rows[name] = dict(missing=True)
            continue
        r = json.loads(p.read_text())
        s = E.score(v)["combined_score"]
        c = F.correction({"serving_slowest": r})
        rows[name] = dict(hash=r["hash"], score=s, layout=r["layout"], groups=r["groups"],
                          adjustments=r["adjustments"], cells=r["cells"], factor=r["factor"],
                          qualified=r["qualified"], corrected=round(s * c["factor"], 4), seconds=r["seconds"])
    out = dict(rows=rows)
    if all(not rows[k].get("missing") for k in rows):
        c2, g = rows["custom_2x2_48x16"]["corrected"], rows["gddr7_leader"]["corrected"]
        ratio = c2 / g
        out["ratio_2x2_over_gddr7_corrected"] = round(ratio, 4)
        out["ratio_2x2_over_gddr7_uncorrected"] = round(rows["custom_2x2_48x16"]["score"] /
                                                        rows["gddr7_leader"]["score"], 4)
        out["ruling"] = ("EXP30 ruling stands: 2x2 custom leads" if ratio >= 1.10 else
                         "custom 2x2 is a seed, not separated" if ratio >= 1.00 else "GDDR7 leads G5")
        out["needs_imbalance_term"] = any(a["adjustment"] is not None and a["adjustment"] < 0.90
                                          for r in rows.values() for k, a in r["adjustments"].items()
                                          if k.startswith("slowest|"))
    reg = OUT / "regression.json"
    out["regression"] = json.loads(reg.read_text()) if reg.exists() else None
    write(OUT / "analysis.json", out)
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))
    for k, r in rows.items():
        if not r.get("missing"):
            print(k, r["score"], r["factor"], r["corrected"],
                  {a: round(x["adjustment"], 3) if x["adjustment"] else None for a, x in r["adjustments"].items()})
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "all"
    if cmd in ("regression", "all"):
        reg = regression()
        if cmd == "all" and not reg["passed"]:
            sys.exit("regression failed; not running seeds")
    if cmd in ("seeds", "all"):
        run_seeds()
    if cmd in ("analyse", "all"):
        analyse()

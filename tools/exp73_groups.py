"""EXP73 stage 2(b) part 1 (preregistered 2026-12-15 04:03 PT, experiments/EXP73_packaging_space_model.md): multi-tray groups.
N boxes wired into one direct fabric; the evaluator's box envelope (power, rack units) scaled by N; v5.8 with drafts on both sides.
Run: python3 -B tools/exp73_groups.py -> results/EXP73/stage2_groups.json   [model]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP73"
PER_KW_4YR = 3364 + 2933


def patch_envelope(n, hosts=True):
    import model.chassis as Ch
    if not hasattr(Ch, "_orig_load_inputs"):
        Ch._orig_load_inputs = Ch.load_inputs

    def li(version=2):
        I = Ch._orig_load_inputs(version)
        if "envelope" in I:
            I["envelope"]["power_w"] *= n
            I["envelope"]["rack_units"] *= n
        if hosts and "system" in I:     # one host per tray, as a GB300 tray carries its own CPUs (charged N times)
            for k in ("host_usd", "host_w", "mechanical_usd"):   # review 2026-12-15: one enclosure per tray too
                I["system"][k] = {s_: (v * n if s_ in ("low", "mid", "high") else v) for s_, v in I["system"][k].items()}
        return I
    Ch.load_inputs = li


def main():
    import exp71_extras as XE
    from search import evaluator as E
    L = json.loads((ROOT / "results/EXP69/leaders.json").read_text())
    s1 = json.loads((OUT / "stage1.json").read_text())
    s2 = json.loads((OUT / "stage2_nvl72.json").read_text())
    ratio = s2["nvl72"]["gb300_over_b300_per_gpu_floor"]
    nv_c4 = s2["designs"]["hbm3e_torus9_330"]["mid"]["nvl72_four_year_usd"]
    variants = [("hbm3e_torus9_330", dict(L["hbm3e_torus"], flop_per_byte=330.0), 9, [1, 2, 3, 4]),
                ("hbm3e_mesh8_330", dict(L["hbm3e_mesh"], flop_per_byte=330.0), 8, [1, 2, 3, 4])]
    out = dict(designs={}, designs_one_host={})
    for hosts in (True, False):
      key = "designs" if hosts else "designs_one_host"
      for name, d0, per_box, ns in variants:
          box = s1["designs"][name]["cases"]["liquid|mid"]
          rows = {}
          for n in ns:
              patch_envelope(n, hosts)
              d = dict(d0, chips=per_box * n)
              try:
                  v = E.validate(dict(d))
                  b, _ = E.build_design(v, "mid")
                  if b is None:
                      rows[n] = dict(error="infeasible (build)")
                      print(name, n, "infeasible", flush=True)
                      continue
                  ph = XE.physical(d, spec=True)
              except Exception as e:      # record and continue
                  rows[n] = dict(error=repr(e)[:300])
                  print(name, n, "error", repr(e)[:200], flush=True)
                  continue
              W = ph["workloads"]
              if not all(W.values()):
                  rows[n] = dict(error="a workload has no feasible layout", workloads=W)
                  print(name, n, "missing workload", flush=True)
                  continue
              per_usd = {k: w["per_four_year_usd"] for k, w in W.items()}
              gm = math.exp(sum(math.log(x) for x in per_usd.values()) / 4)
              # packaging: stage-1 box repricing applied per box; group = n boxes; rack holds whole groups at 135 kW
              pkg_factor = box["per_four_year_usd_factor"]
              kw_group = ph["provisioned_kw"] + n * (box["kw_new"] - s1["designs"][name]["provisioned_kw"])
              groups = min(int(135 // kw_group), int(40 // (n * box["height_u"])))
              c4_group = (ph["price_usd"] + ph["provisioned_kw"] * PER_KW_4YR) / pkg_factor
              rack_c4 = groups * c4_group + 25000
              tok = {k: groups * w["tok_s_box"] for k, w in W.items()}
              nv = {k: 72 * (w["tok_s_b300"] / 8) * ratio[k] for k, w in W.items()}
              per_rack = {k: tok[k] / nv[k] for k in W}
              per_rack_usd = {k: (tok[k] / rack_c4) / (nv[k] / nv_c4) for k in W}
              g = lambda dd: math.exp(sum(math.log(x) for x in dd.values()) / 4)
              rows[n] = dict(chips=d["chips"], price_usd=round(ph["price_usd"]), provisioned_kw=round(ph["provisioned_kw"], 2),
                             per_four_year_usd=per_usd, per_four_year_usd_gm=gm, groups_per_rack=groups, kw_group=round(kw_group, 2),
                             nvl72_per_rack=per_rack, nvl72_per_rack_gm=g(per_rack), nvl72_per_rack_usd=per_rack_usd,
                             nvl72_per_rack_usd_gm=g(per_rack_usd),
                             tok_s_group={k: w["tok_s_box"] for k, w in W.items()})
              print(f"{key[:12]} {name} N={n} chips={d['chips']} kW={ph['provisioned_kw']:.1f} per4y$ gm={gm:.3f} "
                    f"{ {k: round(x, 3) for k, x in per_usd.items()} } groups/rack={groups} NVL72 rack {g(per_rack):.3f} "
                    f"per$ {g(per_rack_usd):.3f}", flush=True)
          base = rows.get(1, {}).get("per_four_year_usd_gm")
          for n, r in rows.items():
              if base and "per_four_year_usd_gm" in r:
                  r["vs_single_box"] = r["per_four_year_usd_gm"] / base
          out[key][name] = rows
          OUT.mkdir(parents=True, exist_ok=True)
          (OUT / "stage2_groups.json").write_text(json.dumps(out, indent=1, default=str))
    patch_envelope(1, False)


if __name__ == "__main__":
    main()

"""EXP69 stage 0 checks asked for by the fresh review (results/EXP69/review_stage0_2026-12-13.md, M2 and M3).

gate:  free-capacity bound for a second KV memory on the three leaders (per-chip capacity raised at no cost), and a free slow
       pool that holds only DeepSeek-V3.2's latent rows ("latent" placement), the workload that carries the bound.
mesh:  what the full mesh's lead over the torus rests on: the price of a 0.9 m cable per lane (the model charges every direct
       lane-link the same), a derate of the full mesh's pairwise shuffle bandwidth (no path diversity), and the lane count.
Leaders are read from results/EXP69/leaders.json (written by tools/exp69_analyze_refine.py) or default to the grid leaders.
Run: python3 -B tools/exp69_checks.py      Output: results/EXP69/checks.json
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.chassis as Ch  # noqa: E402
from model import fabric as FB  # noqa: E402
from search import evaluator as E  # noqa: E402

OUT = ROOT / "results" / "EXP69"
R = ("ratio_deepseek_v3_35", "ratio_qwen3_235b_35", "ratio_llama31_70b_35", "ratio_deepseek_v32_35_128k")
M3 = dict(memory="hbm3e", pin_rate_gbps=8.0, capacity_gb_per_unit=24, units_per_chip=8, serdes_lanes=64, chips=8,
          flop_per_byte=300.0, fabric="fullmesh_groups", logic_dies=2)
DEFAULT = {"hbm3e_mesh": M3, "hbm3e_torus": dict(M3, chips=9, fabric="torus2d"),
           "hbm4_mesh": dict(memory="hbm4", pin_rate_gbps=8.0, capacity_gb_per_unit=24, units_per_chip=6, serdes_lanes=64,
                             chips=8, flop_per_byte=200.0, fabric="fullmesh_groups", logic_dies=2),
           "hbm4_torus": dict(memory="hbm4", pin_rate_gbps=8.0, capacity_gb_per_unit=24, units_per_chip=6, serdes_lanes=64,
                              chips=9, flop_per_byte=200.0, fabric="torus2d", logic_dies=2)}


def sc(d, **k):
    try:
        r = E.score(E.validate(dict(d)), **k)
    except Exception as e:  # noqa: BLE001
        return dict(score=0.0, error=str(e)[:80])
    return dict(score=r["combined_score"], ratios=[r.get(x) for x in R], kv_limited={
        k2: bool(v and v["kv_limited"]) for k2, v in (r.get("layouts") or {}).items()} if k.get("include_layouts") else None,
        error=r.get("error"))


def gate(L):
    orig = E.build_design
    out = {}
    for name in ("hbm3e_torus", "hbm3e_mesh", "hbm4_mesh"):
        d = L[name]

        def run(capx=1.0, pool=None):
            def bd(*a, **k):
                b, I = orig(*a, **k)
                if b is not None:
                    b["device"] = dict(b["device"])
                    b["device"]["cap"] *= capx
                    if pool:
                        b["device"]["pool2"] = dict(bw=pool[0], cap=pool[1], placement=pool[2])
                return b, I
            E.build_design = bd
            try:
                return sc(d, include_layouts=True)
            finally:
                E.build_design = orig
        base = run()
        row = dict(design=d, base=base, free_capacity={}, free_pool={})
        for cx in (1.25, 1.5, 2.0, 4.0, 10.0):
            r = run(cx)
            row["free_capacity"][str(cx)] = dict(score=r["score"], gain=round(r["score"] / base["score"] - 1, 4),
                                                 ratio_gain=[round(a / b - 1, 4) for a, b in zip(r["ratios"], base["ratios"])],
                                                 kv_limited=r["kv_limited"])
        for bw, pl in ((0.3e12, "kv"), (1e12, "kv"), (0.3e12, "latent"), (1e12, "latent")):
            r = run(1.0, (bw, 2e12, pl))
            row["free_pool"][f"{bw / 1e12:g} TB/s per chip, 2 TB, {pl}"] = dict(
                score=r["score"], gain=round(r["score"] / base["score"] - 1, 4), ratios=r["ratios"])
        out[name] = row
    return out


def mesh(L):
    out = dict(base={k: sc(v)["score"] for k, v in L.items()}, cable_price={}, shuffle_derate={}, lanes={})
    orig = Ch.load_inputs
    for mult in (1.0, 1.25, 1.33, 1.5, 2.0, 3.0):
        def li(v=2, mult=mult):
            I = orig(v)
            if v == 3:
                c = I["fabric"]["direct"]["copper_usd_per_lane_link"]
                I["fabric"]["direct"]["copper_usd_per_lane_link"] = {k: x * mult for k, x in c.items()}
            return I
        Ch.load_inputs = li
        out["cable_price"][str(mult)] = {k: sc(v)["score"] for k, v in L.items() if k.endswith("mesh")}
    Ch.load_inputs = orig
    oc = FB._collective
    for der in (1.0, 0.9, 0.8, 0.7, 0.5):
        def col(f, w, g, der=der):
            c = oc(f, w, g)
            return replace(c, shuffle_bytes_s=c.shuffle_bytes_s * der) if f.kind == "fullmesh_groups" else c
        FB._collective = col
        out["shuffle_derate"][str(der)] = {k: sc(v) for k, v in L.items() if k.endswith("mesh")}
    FB._collective = oc
    for lanes in (28, 42, 49, 56, 63, 64):
        out["lanes"][str(lanes)] = {k: sc(dict(v, serdes_lanes=lanes))["score"] for k, v in L.items()}
    return out


def main():
    E.enable_spec()
    lp = OUT / "leaders.json"
    L = json.loads(lp.read_text()) if lp.exists() else DEFAULT
    out = dict(leaders=L, gate=gate(L), mesh=mesh(L))
    (OUT / "checks.json").write_text(json.dumps(out, indent=1))
    for n, g in out["gate"].items():
        print(n, g["base"]["score"], {k: v["gain"] for k, v in g["free_capacity"].items()},
              {k: v["gain"] for k, v in g["free_pool"].items()})
    print("cable", out["mesh"]["base"], out["mesh"]["cable_price"])
    print("derate", {k: {n: x["score"] for n, x in v.items()} for k, v in out["mesh"]["shuffle_derate"].items()})
    print("lanes", out["mesh"]["lanes"])


if __name__ == "__main__":
    main()

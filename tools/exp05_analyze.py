"""EXP05 analysis (experiments/EXP05_search_pilot.md): top distinct designs, held-out re-scoring against the best seed,
score decomposition, and edge-of-envelope flags for the exploit hunt.

Usage: nice python3 -B tools/exp05_analyze.py [results/EXP05]   -> <dir>/analysis.json and a printed table
Runs serially (one process): it shares the Mac's 4-worker cap with other jobs.
"""
from __future__ import annotations

import json
import math
import pathlib
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import evaluator as E  # noqa: E402

SEEDS = sorted((ROOT / "search" / "seeds").glob("*.py"))


def key(d: dict) -> str:
    return json.dumps(d, sort_keys=True)


def design_from_code(code: str) -> dict | None:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as f:
        f.write(code)
    try:
        return E.validate(E.load_design(f.name))
    except Exception as e:  # noqa: BLE001
        print("  skip (invalid):", e)
        return None


def gm(xs):
    xs = [x for x in xs if x is not None]
    return math.exp(sum(math.log(max(x, 1e-6)) for x in xs) / len(xs)) if xs else 0.0


def ratios(s: dict) -> dict:
    return {k[6:]: v for k, v in s.items() if k.startswith("ratio_")}


def cost_lines(d: dict) -> dict:
    b, _ = E.build_design(d)
    if b is None:
        return {}
    keep = ("price_usd", "usd_chips", "usd_memory", "usd_boards", "usd_fabric", "usd_host", "usd_power_cooling",
            "usd_mechanical", "die_mm2", "pad_limited", "chip_w", "power_w", "board_m2", "mem_gb_total", "bw_total_tbs",
            "fp8_total_pf", "package_mm2")
    return {k: (round(v, 3) if isinstance(v, float) else v) for k, v in b.items() if k in keep}


def edge_flags(d: dict) -> list[str]:
    """Parameters at (within 2 % of) an envelope or grid bound: where an exploit would live."""
    env = E.envelope()
    out = []
    for k, (lo, hi) in E.LIMITS.items():
        v = d[k]
        if v <= lo * 1.02 or v >= hi * 0.98:
            out.append(f"{k}={v} at limit [{lo}, {hi}]")
    if d["memory"] == "custom_dram":
        from search.device import PKG, _env_range
        dev = d["device"]
        checks = {"die_capacity_gbit": "dram_die_capacity_Gb", "bit_density_gbit_mm2": "ddr5_bit_density_Gb_per_mm2",
                  "bandwidth_per_die_gbs": "dram_activation_limited_bandwidth_per_die_GBps",
                  "d2d_tbps_per_mm": PKG[dev["package"]]["shore"]}
        for k, name in checks.items():
            lo, hi = _env_range(env, name)
            v = dev[k]
            if (k != "bandwidth_per_die_gbs" and v <= lo * 1.02) or v >= hi * 0.98:
                out.append(f"device.{k}={v} at envelope bound [{lo}, {hi}] ({name})")
    elif d.get("pin_rate_gbps") is not None:
        spec = E.MEM[d["memory"]]
        e = env[spec["rate"]]
        hi = e["high"] * spec.get("rate_scale", 1)
        if d["pin_rate_gbps"] >= hi * 0.98:
            out.append(f"pin_rate_gbps={d['pin_rate_gbps']} at envelope high {hi}")
    return out


def analyze(run: pathlib.Path):
    summ = json.loads((run / "summary.json").read_text())
    progs = summ["top"]
    # All programs from the last checkpoint, not just the top 10, for distinctness.
    ck = sorted((run / "openevolve" / "checkpoints").glob("checkpoint_*"), key=lambda p: int(p.name.split("_")[1]))
    allp = []
    if ck:
        for f in (ck[-1] / "programs").glob("*.json"):
            p = json.loads(f.read_text())
            allp.append({"score": p.get("metrics", {}).get("combined_score", 0), "code": p["code"],
                         "island": p.get("metadata", {}).get("island"), "iteration": p.get("iteration_found")})
    pool = sorted(allp or progs, key=lambda p: -(p["score"] or 0))
    top, seen = [], set()
    for p in pool:
        d = design_from_code(p["code"])
        if d is None or key(d) in seen:
            continue
        seen.add(key(d))
        top.append(dict(design=d, iteration=p.get("iteration"), island=p.get("island")))
        if len(top) == 5:
            break
    seeds = []
    for s in SEEDS:
        d = E.validate(E.load_design(str(s)))
        seeds.append(dict(name=s.stem, design=d))
    rows = []
    for tag, items in (("seed", seeds), ("top", top)):
        for it in items:
            d = it["design"]
            s = E.score(d)
            h = E.heldout(d)
            r = dict(kind=tag, name=it.get("name", f"iter {it.get('iteration')}"), design=d,
                     search=s["combined_score"], search_ratios=ratios(s),
                     heldout_workloads=h["heldout_workloads"]["combined_score"],
                     heldout_ratios=ratios(h["heldout_workloads"]), prices_low=h["prices_low"]["combined_score"],
                     prices_high=h["prices_high"]["combined_score"], dram_shock=h["dram_shock_1p5"]["combined_score"],
                     power_kw=s.get("power_kw"), capacity_tb=s.get("capacity_tb"), bandwidth_tbs=s.get("bandwidth_tbs"),
                     cost=cost_lines(d), edges=edge_flags(d))
            rows.append(r)
            print(f"{tag:4s} {r['name']:28s} search {r['search']:.3f}  held-out {r['heldout_workloads']:.3f}  "
                  f"low {r['prices_low']:.3f} high {r['prices_high']:.3f} shock {r['dram_shock']:.3f}  "
                  f"{json.dumps(d, sort_keys=True)}", flush=True)
    seed_best = max((r for r in rows if r["kind"] == "seed"), key=lambda r: r["search"])
    best = max((r for r in rows if r["kind"] == "top"), key=lambda r: r["search"])
    m_search = best["search"] / seed_best["search"] - 1
    m_held = best["heldout_workloads"] / seed_best["heldout_workloads"] - 1 if seed_best["heldout_workloads"] else None
    verdict = dict(best=best["search"], seed_best=seed_best["search"], seed_best_name=seed_best["name"],
                   threshold=round(1.10 * seed_best["search"], 4), adds_value_search=best["search"] >= 1.10 * seed_best["search"],
                   margin_search=round(m_search, 4), margin_heldout=round(m_held, 4) if m_held is not None else None,
                   retention=round(m_held / m_search, 3) if (m_held is not None and m_search > 0) else None,
                   n_programs=summ.get("n_programs"), islands=summ.get("islands"))
    verdict["adds_value"] = bool(verdict["adds_value_search"] and verdict["retention"] is not None
                                 and verdict["retention"] >= 0.9)
    (run / "analysis.json").write_text(json.dumps(dict(verdict=verdict, rows=rows), indent=1, default=str))
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    analyze(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "results" / "EXP05"))

"""EXP69 stage 0, after the fresh review (M1, M4): refine compute per byte and put both objectives on one population.

Part "v57ext": score every feasible extension-grid design under v5.7 too (the v5.7 column of the note used the old grid only).
Part "fpb": for each family, take the 40 best distinct designs (ignoring compute per byte) over the known and extension grids
under either objective, and sweep compute per byte from 100 to 600 FLOP/byte in steps of 10, scoring under v5.7 and v5.8
(custom memory: its 8 best, 200-500 in steps of 20). The coarse grids stepped 300 -> 400, which hid the leader's optimum.
Run (not under nice): python3 -B tools/exp69_refine.py v57ext|fpb [workers]     Output: results/EXP69/grid_<part>.jsonl
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
PART = sys.argv[1]
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 2
OUT = ROOT / "results" / "EXP69"
KEEP = ("combined_score", "price_usd", "power_kw_provisioned", "capacity_tb", "bandwidth_tbs", "feasible_unfavourable",
        "die_mm2", "error")


def key(d):
    return json.dumps(d, sort_keys=True)


def run(d):
    from search import evaluator as E
    out = dict(design=d)
    try:
        dv = E.validate(json.loads(json.dumps(d)))
        for name, alpha in (("v57", None), ("v58", E.SPEC_DEFAULT)):
            E.SPEC_ALPHA = alpha
            r = E.score(dv)
            out[name] = {k: v for k, v in r.items() if k in KEEP or k.startswith("ratio_")}
            if name == "v58" and r.get("combined_score", 0) > 0:
                _, chip_w = E.provisioned_power_w(dv, per_chip=True)
                out["package_w_provisioned"] = round(chip_w)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"[:200]
    return out


def rows(name):
    p = OUT / f"grid_{name}.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def population():
    if PART == "v57ext":
        return [r["design"] for r in rows("ext") if r.get("combined_score", 0) > 0]
    old = {key(json.loads(l)["design"]): json.loads(l).get("combined_score", 0)
           for l in (ROOT / "results/PHASE7/pareto_v57.jsonl").read_text().splitlines()}
    v57x = {key(r["design"]): r.get("v57", {}).get("combined_score", 0) for r in rows("v57ext")}
    pop = []
    for fam in ("hbm3e", "hbm4", "gddr7_fanout", "gddr7"):
        cand = {}
        for r in rows("known") + rows("ext"):
            d = r["design"]
            if d["memory"] != fam or r.get("combined_score", 0) <= 0:
                continue
            base = key({k: v for k, v in d.items() if k != "flop_per_byte"})
            s = max(r["combined_score"], old.get(key(d), 0), v57x.get(key(d), 0))
            if s > cand.get(base, (0, None))[0]:
                cand[base] = (s, d)
        for _, d in sorted(cand.values(), key=lambda x: -x[0])[:40]:
            pop += [dict(d, flop_per_byte=float(f)) for f in range(100, 601, 10)]
    cs = [r for r in rows("custom") if r.get("v58", {}).get("combined_score", 0) > 0]
    cand = {}
    for r in cs:
        d = r["design"]
        base = key({k: v for k, v in d.items() if k != "flop_per_byte"})
        s = max(r["v58"]["combined_score"], r["v57"]["combined_score"])
        if s > cand.get(base, (0, None))[0]:
            cand[base] = (s, d)
    for _, d in sorted(cand.values(), key=lambda x: -x[0])[:8]:
        pop += [dict(d, flop_per_byte=float(f)) for f in range(200, 501, 20)]
    return pop


def main():
    out = OUT / f"grid_{PART}.jsonl"
    pop = population()
    done = {key(json.loads(l)["design"]) for l in out.read_text().splitlines()} if out.exists() else set()
    todo = [d for d in pop if key(d) not in done]
    print(PART, "todo", len(todo), flush=True)
    with Pool(WORKERS) as pool, out.open("a") as f:
        for i, r in enumerate(pool.imap_unordered(run, todo, chunksize=8)):
            f.write(json.dumps(r) + "\n")
            if i % 200 == 0:
                f.flush()
                print(i, flush=True)


if __name__ == "__main__":
    main()

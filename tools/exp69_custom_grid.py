"""EXP69 stage 0, custom memory die: a small plain grid under the v5.8 speculation objective to pick the dense-die seed and to
see whether the matched-memory idea (more capacity per unit bandwidth) carries into the custom family.
Run (not under nice): python3 -B tools/exp69_custom_grid.py [workers]     Output: results/EXP69/grid_custom.jsonl
"""
import itertools
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
OUT = ROOT / "results" / "EXP69" / "grid_custom.jsonl"
WORKERS = int(sys.argv[1]) if len(sys.argv) > 1 else 1
# (bit density Gb/mm2, bandwidth per die GB/s, link GT/s): GDDR7-class datapath at full and reduced rate, DDR5-class dense dies
DIES = [(0.25, 120.0, 16), (0.25, 90.0, 24), (0.431, 51.2, 16), (0.565, 51.2, 16)]


def key(d):
    return json.dumps(d, sort_keys=True)


def init():
    from search import evaluator as E
    E.enable_spec()


def run(d):
    from search import evaluator as E
    out = dict(design=d)
    try:
        dv = E.validate(json.loads(json.dumps(d)))
        for name, alpha in (("v57", None), ("v58", E.SPEC_DEFAULT)):
            E.SPEC_ALPHA = alpha
            r = E.score(dv)
            out[name] = {k: v for k, v in r.items() if k in ("combined_score", "price_usd", "power_kw_provisioned",
                                                             "capacity_tb", "bandwidth_tbs", "error", "die_mm2",
                                                             "feasible_unfavourable") or k.startswith("ratio_")}
    except (Exception, SystemExit) as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"[:200]
    return out


def main():
    pop = []
    for cap, (dens, bw, link), u, chips, fpb, split in itertools.product(
            (16, 18, 24, 32), DIES, (32, 40, 48, 64), (12, 16, 20, 24), (200.0, 300.0, 400.0), ("1x1", "1x2")):
        d = dict(memory="custom_dram", device=dict(package="standard", die_capacity_gbit=cap, bit_density_gbit_mm2=dens,
                                                   bandwidth_per_die_gbs=bw, link_rate_gts=link),
                 units_per_chip=u, chips=chips, flop_per_byte=fpb, serdes_lanes=24)
        if split != "1x1":
            d["logic_split"] = split
        pop.append(d)
    done = {key(json.loads(l)["design"]) for l in OUT.read_text().splitlines()} if OUT.exists() else set()
    todo = [d for d in pop if key(d) not in done]
    print("todo", len(todo), flush=True)
    with Pool(WORKERS, initializer=init) as pool, OUT.open("a") as f:
        for i, r in enumerate(pool.imap_unordered(run, todo, chunksize=4)):
            f.write(json.dumps(r) + "\n")
            f.flush()
            if i % 100 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    main()

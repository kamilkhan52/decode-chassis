"""EXP54 part A: re-score the v5.7-feasible designs with a no-speculation Qwen3 ratio >= 0.5 on Qwen3-235B FP8 at both
Bailian window lengths, with speculative decoding on both sides (alpha from argv, default 0.6), B300 reference from EXP53.
Preregistered: experiments/EXP54_redesign_with_speculation.md.
Run (not under nice): python3 -B tools/exp54_rescore.py [alpha] [workers] [keys-file]
Output: results/EXP54/rescore_a<alpha>.jsonl (rerun skips scored designs)
"""
import json
import sys
from dataclasses import replace
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
ALPHA = float(sys.argv[1]) if len(sys.argv) > 1 else 0.6
WORKERS = int(sys.argv[2]) if len(sys.argv) > 2 else 4
KEYS = sys.argv[3] if len(sys.argv) > 3 else None
LEN = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}
OUT = ROOT / "results" / "EXP54" / f"rescore_a{ALPHA}.jsonl"


def key(d):
    return json.dumps(d, sort_keys=True)


def init():
    import model.gpu_baseline as GB
    import model.chassis as MC
    from search import evaluator as E
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {"qwen3_235b"}
    P = replace(GB.fitted_params(), mtp_alpha=ALPHA)
    MC.fitted_params = lambda: P
    cache = ROOT / "results" / "EXP53" / f"qwen3_cache_a{ALPHA}.json"
    E.CACHE = cache
    E.SERVING_TERM = False


def run(d):
    from search import evaluator as E
    out = dict(design=d)
    try:
        dv = E.validate(dict(d))
        for tr, (isl, osl) in LEN.items():
            E.OSL = osl
            r = E.score(dv, [("qwen3_235b", "fp8", 35, isl)])
            k = [x for x in r if x.startswith("ratio_qwen3_235b_35")]
            out[tr] = r[k[0]] if k else 0.0
    except (Exception, SystemExit) as e:  # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {e}"[:200]
    return out


def main():
    rows = [json.loads(l) for l in (ROOT / "results/PHASE7/pareto_v57.jsonl").read_text().splitlines()]
    pop = [r["design"] for r in rows if r.get("combined_score", 0) > 0 and r.get("ratio_qwen3_235b_35", 0) >= float(__import__("os").environ.get("EXP54_MIN", "0.5"))]
    if KEYS:
        want = set(json.loads(Path(KEYS).read_text()))
        pop = [d for d in pop if key(d) in want]
    done = {key(json.loads(l)["design"]) for l in OUT.read_text().splitlines()} if OUT.exists() else set()
    todo = [d for d in pop if key(d) not in done]
    print("alpha", ALPHA, "todo", len(todo), "done", len(done), flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with Pool(WORKERS, initializer=init) as pool, OUT.open("a") as f:
        for i, r in enumerate(pool.imap_unordered(run, todo, chunksize=8)):
            f.write(json.dumps(r) + "\n")
            f.flush()
            if i % 200 == 0:
                print(i, flush=True)


if __name__ == "__main__":
    main()

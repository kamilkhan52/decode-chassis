"""Evaluator v2 calibration (2026-12-05, session 7): re-score the seeds and EXP05's top designs under v1 rules (three
8k workloads, no provisioning rule) and v2 rules (+ DeepSeek-V3.2 at 128k, provisioning rule), plus held-out checks.
Usage: nice python3 -B tools/s1_v2_rescore.py [--heldout] -> results/S1/v2/rescore.json"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from search import evaluator as ev

def designs():
    a = json.loads((ROOT / "results/EXP05/analysis.json").read_text())
    out = [(r["name"] if r["kind"] == "seed" else f"EXP05 {r['name']}", r["design"]) for r in a["rows"]]
    for f in sorted((ROOT / "search/seeds").glob("*.py")):
        out.append((f"v2 seed {f.stem}", ev.load_design(str(f))))
    return out

def main():
    res = {}
    for name, d in designs():
        d = ev.validate(d)
        v1 = ev.score(d, ev.SEARCH_V1, provisioning=False)
        v2 = ev.score(d)
        v2_noprov = ev.score(d, provisioning=False)
        row = dict(design=d, v1=v1, v2=v2, v2_no_provisioning=v2_noprov)
        if "--heldout" in sys.argv:
            row["heldout"] = ev.heldout(d)
        res[name] = row
        print(f"{name:40s} v1 {v1['combined_score']:.3f}  v2-noprov {v2_noprov['combined_score']:.3f} "
              f"v2 {v2['combined_score']:.3f}  P {v2_noprov.get('power_kw')} / prov {v2_noprov.get('power_kw_provisioned')} kW  "
              f"v32_128k {v2_noprov.get('ratio_deepseek_v32_35_128k')}", flush=True)
    out = ROOT / "results/S1/v2/rescore.json"
    out.write_text(json.dumps(res, indent=1, default=str))

if __name__ == "__main__":
    main()

"""EXP63: Llama-70B at 50 tok/s with speculation on both sides; Llama-calibrated reference and the GPU-favourable bound.
Preregistered: experiments/EXP63_llama_50_speculation.md. Arithmetic on results/EXP52/central*.json.
Run: python3 -B tools/exp63_llama50_spec.py      Output: results/EXP63/llama50_spec.json
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {0.6: "central_a0.6.json", 0.708: "central.json", 0.8: "central_a0.8.json"}
out = dict(rule="bound_spec = applied_central_spec * applied_gpu_favourable / applied_central", cells={}, reading={})
for al, fn in FILES.items():
    d = json.loads((ROOT / "results/EXP52" / fn).read_text())
    for fam, cells in d["families"].items():
        for u in (35, 50):
            for tr in ("bltraceA", "blcoder"):
                c = cells[f"{tr}|u{u}"]
                b = c["applied_central_spec"] * c["applied_gpu_favourable"] / c["applied_central"]
                out["cells"][f"{fam}|{tr}|u{u}|a{al}"] = dict(central_spec=round(c["applied_central_spec"], 4),
                                                              bound_spec=round(b, 4),
                                                              central_nospec=round(c["applied_central"], 4),
                                                              bound_nospec=round(c["applied_gpu_favourable"], 4))
for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
    for u in (35, 50):
        cs = [v for k, v in out["cells"].items() if k.startswith(fam + "|") and f"|u{u}|" in k]
        lo = min(v["bound_spec"] for v in cs); hi = max(v["central_spec"] for v in cs)
        if lo >= 1.0:
            r = "supported"
        elif all(v["central_spec"] < 1.0 for v in cs):
            r = "refuted"
        else:
            r = "open"
        out["reading"][f"{fam}|u{u}"] = dict(range=[round(lo, 3), round(hi, 3)], verdict=r)
(ROOT / "results/EXP63").mkdir(parents=True, exist_ok=True)
(ROOT / "results/EXP63/llama50_spec.json").write_text(json.dumps(out, indent=1))
for k, v in out["cells"].items():
    print(k, v)
for k, v in out["reading"].items():
    print(k, v)

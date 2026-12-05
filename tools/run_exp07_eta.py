"""EXP07 part A (model only): how the DeepSeek-R1 headline depends on the chassis's decode-attention efficiency.

The chassis step model uses EXP01's fitted attention efficiency (eta_attn = 0.318 of FP8 peak), which was fitted mostly on
TensorRT-LLM Blackwell runs. Plan 3.8 asks whether a new chip would reach TensorRT-LLM-grade MLA kernels. This sweep maps
the chassis's eta_attn (GPU side unchanged: EXP06's measured B300 frontier) onto chassis / B300 tokens per dollar, so the
kernel measurement (EXP07 part B) can be read off directly. Everything else is EXP06's GPU-equal-overheads case.

Usage: nice python3 -B tools/run_exp07_eta.py [--workers 2]   -> results/EXP07/eta/<setting>_<eta>/cases/*.json
"""
from __future__ import annotations

import json
import pathlib
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

OUT = ROOT / "results" / "EXP07" / "eta"
ETAS = (0.047, 0.078, 0.10, 0.15, 0.18, 0.25, 0.318, 0.40, 0.50, 0.60, 0.80)
SETTINGS = ("gpu_equal_overheads", "reference")


def job(args):
    setting, eta = args
    import calibrate_gpu as C
    import model.chassis as Ch
    import run_exp06 as E6
    from run_exp04 import _setup
    C.set_lengths("measured")
    R = _setup(Ch.load_inputs(3), OUT / f"{setting}_{eta:.3f}")
    R.gpu_side = E6.gpu_side
    base = R.params_for

    def params_for(s):
        scen, P = base(s)
        return scen, replace(P, eta_attn=eta)

    R.params_for = params_for
    r = R.run_case(("deepseek_v3", "fp4", 35, setting))
    b = r["best"]
    return dict(setting=setting, eta_attn=eta,
                per_usd=round(b["tok_s_per_kusd"] / r["gpu_tok_s_per_kusd"], 3) if b else None,
                throughput=round(b["tok_s"] / r["gpu_tok_s"], 3) if b else None,
                design=(f"{b['chips']} x {b['units']} {b['mem']} x {b['cap_gb']} GB, {b['flop_per_byte']} FLOP/B, "
                        f"{b['lanes']} lanes, draft {b['draft']}") if b else None,
                ms_attn=b["ms_attn"] if b else None, tpot_ms=b["tpot_ms"] if b else None)


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 2
    js = [(s, e) for s in SETTINGS for e in ETAS]
    rows = []
    with ProcessPoolExecutor(workers) as ex:
        for r in ex.map(job, js):
            print(json.dumps(r), flush=True)
            rows.append(r)
    (OUT / "summary.json").write_text(json.dumps(rows, indent=1))


if __name__ == "__main__":
    main()

"""EXP53 figure data: decode tokens/s per system (HGX B300 server, one chassis) on Qwen3-235B FP8 at 35 tok/s per user at each
Bailian window's mean lengths, without and with speculative decoding (alpha 0.6, depth <= 3) on both sides. B300 = the
reference rule (step model x R1's measured / model factor); chassis = model.chassis.evaluate at evaluator settings.
Output results/EXP53/throughput_qwen3.json.  Run: python3 -B tools/exp53_throughput.py
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.gpu_baseline as GB  # noqa: E402
from model.chassis import chassis_params, evaluate  # noqa: E402
from search import evaluator as E  # noqa: E402

LEN = {"bltraceA": (2151, 416), "blcoder": (5836, 796)}


def main():
    qs = json.loads((ROOT / "results/EXP53/qwen3_spec.json").read_text())["refs"]
    P = chassis_params("mid", tau_layer_us=53, coll_factor=1.0, eta_mem=0.62)
    out = {}
    for tr, (isl, osl) in LEN.items():
        row = dict(b300=dict(nospec=qs[f"a0.6|{tr}"]["nospec"], spec=qs[f"a0.6|{tr}"]["reference"]))
        for fam in ("hbm4", "hbm3e", "gddr7_fanout"):
            d = E.validate(json.loads((ROOT / f"results/EXP45/armC_{fam}.json").read_text())["design"])
            b, _ = E.build_design(d, "mid")
            r = {}
            for k, spec in (("nospec", False), ("spec", True)):
                GB.MTP_MODELS = {"deepseek_v3", "deepseek_v32"} | ({"qwen3_235b"} if spec else set())
                ev = evaluate(b, "qwen3_235b", "fp8", isl, osl, 1 / 35, replace(P, mtp_alpha=0.6),
                              drafts=GB.drafts_for("qwen3_235b", True))
                r[k] = ev["tok_s"]
                r[f"{k}_layout"] = dict(draft=ev.get("draft"), width=ev.get("width"), batch=ev.get("batch"),
                                        kv_limited=ev.get("kv_limited"))
            row[fam] = r
        out[tr] = row
        print(tr, {k: (round(v["nospec"]), round(v["spec"])) for k, v in row.items()})
    (ROOT / "results/EXP53/throughput_qwen3.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

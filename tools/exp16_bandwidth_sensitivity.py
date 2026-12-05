"""Stress-test the archived DeepSeek-R1 reference chassis at EXP16's effective bandwidth fractions."""
from dataclasses import replace
import json

from exp16_analyze import RESULTS, ROOT
from model.chassis import Design, as_row, build, chassis_params, evaluate, load_inputs
from exp04_analyze import ratios
from run_exp02 import ISL, OSL
from run_exp04 import SETTINGS

CASE = ROOT / "results" / "EXP06" / "run" / "cases" / "deepseek_v3_fp4_35_reference.json"


def main():
    analysis = json.loads((RESULTS / "analysis.json").read_text())
    observed = analysis["cohorts"]["original"]["summaries"]["qwen3_8b"]["bw_share_spec_b1_16"]
    reference = json.loads(CASE.read_text())
    original = reference["best"]
    design = Design(*(original[k] for k in ("mem", "units", "cap_gb", "flop_per_byte", "lanes", "chips")))
    scen, tau, coll, eta = SETTINGS["reference"]
    inputs = load_inputs(3)
    built = build(design, scen, inputs)
    baseline = chassis_params(scen, tau, coll, eta, inputs)
    rows = []
    for name, share in zip(("observed_low", "observed_high", "reference"), [*observed, eta]):
        best = evaluate(built, reference["model"], reference["prec"], ISL, OSL,
                        1 / reference["tok_s_user"], replace(baseline, eta_mem=share), drafts=(0, 1, 2, 3))
        result = ratios({**reference, "best": as_row(built, best)}, {}, {}) if best else None
        rows.append(dict(scenario=name, assumed_eta_mem=share, result=result))
    output = dict(reference=str(CASE.relative_to(ROOT)), rows=rows)
    (RESULTS / "bandwidth_sensitivity.json").write_text(json.dumps(output, indent=1) + "\n")
    print(json.dumps(output, indent=1))


if __name__ == "__main__":
    main()

"""Verify saved EXP22 cases and score each saved central chassis under the same stresses."""
from __future__ import annotations

import json
import math
import run_exp22 as exp
from model import chassis
from model.split_decode import GPU_KW, GPU_PRICE, PER_KW_4YR, best_reverse, gpu_tables_reverse

ROOT = exp.ROOT
TARGET = 35
RULE = 1.10


def read(path):
    return json.loads(path.read_text())


def case_path(model, length, speed, setting):
    return exp.OUT / "cases" / f"{model}_{length // 1024}k_{speed}_{setting}.json"


def check_cases():
    summary = read(exp.OUT / "summary.json")
    summary_by_case = {(r["model"], r["isl"], r["u"], r["setting"]): r for r in summary}
    expected = {(model, length, speed, setting)
                for model, _, length in exp.MOE for speed, only in exp.SPEED_SETTINGS.items()
                for setting in (only or exp.settings(model))}
    assert len(expected) == len(summary) and expected == summary_by_case.keys()
    assert {case_path(*key) for key in expected} == set((exp.OUT / "cases").glob("*.json"))
    for key in expected:
        row = read(case_path(*key))
        assert key == (row["model"], row["isl"], row["u"], row["setting"])
        split, alone = row["best"], row["b300"]
        assert 0 < split["tpot_ms"] <= 1e3 / row["u"]
        assert math.isclose(split["tok_s"], split["S"] / (split["tpot_ms"] / 1e3))
        for metric, column in (("per_4yr_usd", "ratio_4yr"), ("per_kw", "ratio_kw"), ("tok_s", "ratio_tok_s")):
            value = split[metric] / alone[metric]
            assert math.isclose(value, row[column])
            if column in summary_by_case[key]:
                assert round(value, 3) == summary_by_case[key][column]
        assert math.isclose(split["per_4yr_usd"], split["tok_s"] / split["cost4_usd"])
        assert math.isclose(split["per_kw"], split["tok_s"] / split["kw"])

    for model, _, length in exp.MOE:
        old = read(ROOT / "results" / "EXP21" / "reverse_cases" / f"{model}_{length // 1024}k_{TARGET}_central.json")
        new = read(case_path(model, length, TARGET, "central21"))
        for field in ("ratio_4yr", "ratio_kw", "ratio_tok_s"):
            assert math.isclose(old[field], new[field], rel_tol=1e-12)
        assert old["best"]["design"] == new["best"]["design"]
    return len(expected)


def audit():
    checked = check_cases()
    envelope = chassis.load_inputs(3)
    design_by_label = {d.label(): d for d in chassis.design_space(envelope)}
    reference = read(ROOT / "results" / "S1" / "gpu_ref_v2.json")
    r1_measured = reference[f"deepseek_v3|fp4|{TARGET}|mid"]["tok_s"]
    r1_model = read(case_path("deepseek_v3", 8192, TARGET, "central22"))["b300"]["tok_s"]

    workloads = []
    for model, prec, length in exp.MOE:
        central = read(case_path(model, length, TARGET, "central22"))
        design = design_by_label[central["best"]["design"]]
        n = central["best"]["N"]
        reference_key = f"{model}|{prec}|{TARGET}|mid"
        if length != 8192:
            reference_key += f"|{length}"
        if reference_key in reference:
            ref = reference[reference_key]
            reference_tok_s = ref["tok_s"]
            reference_kind = "measured frontier" if ref["measured"] else "frozen GPU-favourable proxy"
        else:
            reference_tok_s = central["b300"]["tok_s"] * r1_measured / r1_model
            reference_kind = "R1 measured-to-modeled uplift applied to this workload's fitted B300"

        rows = {}
        tables = {}
        for name, (setting, fit, ch_price, gpu_price) in exp.settings(model).items():
            if name == "central21":
                continue
            saved = read(case_path(model, length, TARGET, name))
            params = exp.R21.gpu_P("adversarial" if fit == "adv" else "central")
            if fit not in tables:
                tables[fit] = gpu_tables_reverse(model, prec, length + exp.R21.OSL / 2, length + exp.R21.OSL,
                                                 params, draft_experts_hbm=True)
            winner = saved["best"]
            winning_box = chassis.build(design_by_label[winner["design"]], ch_price, envelope)
            replay = best_reverse(tables[fit], winning_box, model, prec, 1 / TARGET, winner["N"],
                                  setting, params.eta_gemm, scen=gpu_price)
            assert replay["mode"] == winner["mode"] and replay["draft"] == winner["draft"]
            assert math.isclose(replay["per_4yr_usd"], winner["per_4yr_usd"], rel_tol=1e-12), name
            box = chassis.build(design, ch_price, envelope)
            fixed = best_reverse(tables[fit], box, model, prec, 1 / TARGET, n, setting, params.eta_gemm,
                                 scen=gpu_price) if box else None
            alone = saved["b300"]
            strong_tok_s = max(reference_tok_s, alone["tok_s"])
            strong_per_dollar = strong_tok_s / (GPU_PRICE[gpu_price] + GPU_KW * PER_KW_4YR)
            rows[name] = {
                "best_ratio_4yr": saved["ratio_4yr"],
                "fixed_ratio_4yr": fixed["per_4yr_usd"] / alone["per_4yr_usd"] if fixed else None,
                "best_ratio_stronger_b300": saved["best"]["per_4yr_usd"] / strong_per_dollar,
                "fixed_ratio_stronger_b300": fixed["per_4yr_usd"] / strong_per_dollar if fixed else None,
                "strong_b300_tok_s": strong_tok_s,
                "fixed": fixed,
            }
            if fixed:
                assert fixed["per_4yr_usd"] <= saved["best"]["per_4yr_usd"] * (1 + 1e-12), name

        assert math.isclose(rows["central22"]["fixed_ratio_4yr"], central["ratio_4yr"], rel_tol=1e-12)
        stresses = [name for name in rows if name.startswith("s")]
        worst = min(stresses, key=lambda name: rows[name]["best_ratio_4yr"])
        workloads.append({
            "model": model, "isl": length, "central_design": design.label(), "central_boxes": n,
            "central_chip_mm2": chassis.build(design, "mid", envelope)["die_mm2"],
            "reference_tok_s": reference_tok_s, "reference_kind": reference_kind,
            "worst_preregistered_stress": worst, "settings": rows,
        })
    passes = sum(
        all(data["best_ratio_4yr"] >= RULE for name, data in w["settings"].items()
            if name == "central22" or name.startswith("s"))
        for w in workloads
    )
    return {"target_tok_s_per_user": TARGET, "case_files_verified": checked, "exp21_controls_matched": len(exp.MOE),
            "admission_ratio": RULE, "workloads_passing_admission": passes, "workloads": workloads}


if __name__ == "__main__":
    result = audit()
    (exp.OUT / "audit.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Checked {result['case_files_verified']} cases and {result['exp21_controls_matched']} EXP21 controls.")

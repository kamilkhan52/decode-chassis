"""EXP70 summary: re-based EXP69 replay numbers and the with-drafts confirmation (reads result files; evaluator v5.8 for the
steady Qwen3 ratios). Run: python3 -B tools/exp70_analyze.py      Output: results/EXP70/analysis.json
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402

R = ROOT / "results"
TR = ("bltraceA", "blcoder")


def main():
    rep = json.loads((R / "EXP69/replay.json").read_text())
    a47 = json.loads((R / "EXP47/applied.json").read_text())
    ad = json.loads((R / "EXP70/aisim_drafts.json").read_text())
    mech = json.loads((R / "EXP70/mechanism.json").read_text())
    L = json.loads((R / "EXP69/leaders.json").read_text())
    E.enable_spec()
    steady = {}
    for k, d in (("hbm3e_torus9_330", dict(L["hbm3e_torus"], flop_per_byte=330.0)),
                 ("hbm3e_mesh8_330", dict(L["hbm3e_mesh"], flop_per_byte=330.0)), ("hbm4_torus9_210", L["hbm4_torus"])):
        r = E.score(E.validate(dict(d)))
        steady[k] = dict(v58_score=r["combined_score"], qwen3=r["ratio_qwen3_235b_35"])
    b300 = {"bltraceA": dict(exp47_basis=a47["b300_factor_aisim"]["bltraceA"], table=a47["b300_factor_table_B"]["bltraceA"]),
            "blcoder": dict(exp47_basis=a47["b300_factor_table_B"]["blcoder"], table=a47["b300_factor_table_B"]["blcoder"])}
    out = dict(steady=steady, b300_factor_no_drafts=b300, rebased={}, with_drafts={}, mechanism_summary=mech["summary"])
    for k in ("hbm3e_torus9_330", "hbm3e_mesh8_330"):
        for tr in TR:
            f = rep[k]["applied"][tr]["design_factor"]
            q = steady[k]["qwen3"]
            out["rebased"][f"{k}|{tr}"] = dict(
                steady=q, design_factor=f, exp69_as_written=rep[k]["applied"][tr]["applied_primary"],
                applied_exp47_basis=q * f / b300[tr]["exp47_basis"], applied_table_basis=q * f / b300[tr]["table"],
                change_exp47_basis=f / b300[tr]["exp47_basis"] - 1, change_table_basis=f / b300[tr]["table"] - 1)
    qual = lambda row, tr: all((row["cells"][f"{tr}|{m}"]["window_share"] or 0) >= 0.5 for m in ("trace", "synthetic"))  # noqa: E731
    for k, row in ad.items():
        out["with_drafts"][k] = {tr: dict(aisim_factor=row["aisim_factor"][tr], predictor=row["predictor"][tr]["factor"],
                                          qualified=qual(row, tr), draft=row["draft"],
                                          median_tpot_trace=row["cells"][f"{tr}|trace"]["median_tpot_ms"],
                                          median_tpot_synthetic=row["cells"][f"{tr}|synthetic"]["median_tpot_ms"]) for tr in TR}
    b = out["with_drafts"]["b300"]
    out["with_drafts_vs_b300"] = {}
    for k in ("hbm3e_torus9_330", "hbm3e_mesh8_330", "hbm4_torus9_210"):
        for tr in TR:
            w = out["with_drafts"][k][tr]
            row = dict(pred_ratio=w["predictor"] / b[tr]["predictor"], b300_qualified=b[tr]["qualified"],
                       aisim_ratio=w["aisim_factor"] / b[tr]["aisim_factor"],
                       aisim_chassis_over_predicted_b300=w["aisim_factor"] / b[tr]["predictor"])
            row["applied_qwen3"] = steady[k]["qwen3"] * (row["aisim_ratio"] if b[tr]["qualified"] else row["aisim_chassis_over_predicted_b300"])
            row["applied_basis"] = "AISim both sides" if b[tr]["qualified"] else "AISim chassis, predicted B300 (its AISim cell is capacity-bound)"
            out["with_drafts_vs_b300"][f"{k}|{tr}"] = row
    (R / "EXP70/analysis.json").write_text(json.dumps(out, indent=1, default=float))
    for sec in ("steady", "rebased", "with_drafts", "with_drafts_vs_b300"):
        print(sec)
        for k, v in out[sec].items():
            print("  ", k, {a: (round(x, 3) if isinstance(x, float) else x) for a, x in v.items()} if not any(isinstance(x, dict) for x in v.values())
                  else {t: {a: (round(x, 3) if isinstance(x, float) else x) for a, x in w.items()} for t, w in v.items()})


if __name__ == "__main__":
    main()

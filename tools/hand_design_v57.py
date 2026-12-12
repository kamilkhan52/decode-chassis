"""Deck-lane request (rounds 22-23): the hand-designed headline chassis (EXP06: 24 chips x 16 GDDR7 x 3 GB, 750 FLOP/B,
16 lanes; 1.015x HGX B300 per purchase $, 0.768x per four-year $, GPU-equal setting, DeepSeek-R1 at 35 tok/s per user) on the
search's rules: evaluator v5.7 at the reference setting, with and without the v5.5 switch-tray rule. The design fails the
14 kW provisioning rule (17.1 kW at unfavourable inputs), so it is scored with that one rule lifted and labelled infeasible.
Output: results/PHASE7/hand_design_v57.json.  Run: python3 -B tools/hand_design_v57.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from search import evaluator as E  # noqa: E402

H = dict(memory="gddr7", pin_rate_gbps=30, units_per_chip=16, capacity_gb_per_unit=3, flop_per_byte=750, serdes_lanes=16, chips=24)
KEYS = ("combined_score", "ratio_deepseek_v3_35", "ratio_qwen3_235b_35", "ratio_llama31_70b_35", "ratio_deepseek_v32_35_128k",
        "price_usd", "power_kw", "power_kw_provisioned", "feasible_unfavourable")


def main():
    row = next(r for r in csv.DictReader(open(ROOT / "results/EXP06/run/analysis.csv"))
               if (r["model"], r["tok_s_user"], r["setting"]) == ("deepseek_v3", "35", "gpu_equal_overheads"))
    out = dict(design=H, exp06=dict(per_purchase_usd=float(row["per_usd"]), per_four_year_usd=float(row["four_year"]),
                                    price_usd=float(row["price_usd"]), setting="gpu_equal_overheads"))
    old = E.SWITCH_TRAY_RULE
    for tray in (False, True):
        E.SWITCH_TRAY_RULE = tray
        r = E.score(E.validate(dict(H)), provisioning=False)
        out["v57_tray" if tray else "v57_no_tray"] = {k: r.get(k) for k in KEYS}
    E.SWITCH_TRAY_RULE = old
    t, n = out["v57_tray"], out["v57_no_tray"]
    tray_usd = t["price_usd"] - n["price_usd"]
    out["tray_usd"] = tray_usd
    out["headline_per_purchase_usd_with_tray"] = out["exp06"]["per_purchase_usd"] * out["exp06"]["price_usd"] / (out["exp06"]["price_usd"] + tray_usd)
    out["headline_per_four_year_usd_with_tray"] = out["exp06"]["per_four_year_usd"] * t["ratio_deepseek_v3_35"] / n["ratio_deepseek_v3_35"]
    out["setting_effect_r1_four_year"] = out["exp06"]["per_four_year_usd"] / n["ratio_deepseek_v3_35"]
    out["note"] = ("scored with the provisioning rule lifted (infeasible: 17.1 kW provisioned > 14 kW); the GPU-equal setting "
                   "credits the chassis with the GPU's measured overheads, the reference setting does not")
    (ROOT / "results/PHASE7").mkdir(exist_ok=True)
    (ROOT / "results/PHASE7/hand_design_v57.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()

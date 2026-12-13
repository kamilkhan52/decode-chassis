"""EXP68 post-hoc diagnostic (not preregistered): does the closure residual come from scale? Re-run the all-swapped chassis
with its per-chip bandwidth, capacity, compute and links scaled so the chassis total equals the B300's 64 TB/s (9 chips).
Output: results/EXP68/scale_diag.json   Run: python3 -B tools/exp68_scale_diag.py
"""
import json
import sys
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp68_decompose as X  # noqa: E402


def main():
    import model.chassis as MC
    import model.gpu_baseline as GB
    from model.chassis import evaluate
    from model.gpu_baseline import best_at_target, drafts_for, fitted_params
    from model.gpu_step import HW
    from search import evaluator as E
    g = HW["b300"]
    P0 = fitted_params()
    base_fp = MC.fitted_params
    out = {}
    for name, fam in (("a_hbm3e", "hbm3e"), ("b_hbm4", "hbm4")):
        b0, I = E.build_design(E.validate(X.seed(name)))
        k = 64.0 / b0["bw_total_tbs"]
        for case in X.CASES:
            key, model, prec, isl, osl, u, alpha, _ = case
            P = replace(P0, mtp_alpha=alpha) if alpha is not None else P0
            mtp0 = set(GB.MTP_MODELS)
            if alpha is not None:
                GB.MTP_MODELS = mtp0 | {model}
            MC.fitted_params = (lambda P=P: P)
            try:
                b, Pc = X.variant(E, g, b0, I, frozenset("ABCDG"))
                row = {}
                for label, scale in (("all_swapped", 1.0), ("all_swapped_scaled_to_64TBs", k)):
                    bb = dict(b)
                    dev = dict(b["device"])
                    for f in ("bw", "cap", "fp4", "fp8", "bf16", "link", "scaleout"):
                        if f in dev:
                            dev[f] *= scale
                    bb["device"] = dev
                    bb["bw_total_tbs"] = b0["bw_total_tbs"] * scale
                    ev = evaluate(bb, model, prec, isl, osl, 1 / u, Pc, drafts=drafts_for(model, True))
                    row[label] = round(ev["tok_s"] / bb["bw_total_tbs"], 2) if ev else 0.0
                m = best_at_target("b300", model, prec, isl + osl / 2, isl + osl, 1 / u, P, mtp=True)
                row["b300_model"] = round(8 * m["tok_s_gpu"] / 64.0, 2)
                row["closure_scaled"] = round(row["all_swapped_scaled_to_64TBs"] / row["b300_model"], 4)
                row["closure_unscaled"] = round(row["all_swapped"] / row["b300_model"], 4)
            finally:
                MC.fitted_params = base_fp
                GB.MTP_MODELS = mtp0
            out[f"{fam}|{key}"] = row
            print(fam, key, row, flush=True)
    (ROOT / "results" / "EXP68" / "scale_diag.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

"""EXP68 review checks (post hoc): (1) capacity swap held inside the HBM envelope (36 GB stacks: HBM4 7 x 36 = 252 GB, HBM3E
8 x 36 = 288 GB per chip) instead of the B300's 33.5 GB per TB/s; (2) the preregistered test 'is A material with drafts but not
without': single-swap A on Qwen3 with and without speculation. Output: results/EXP68/checks.json
"""
import copy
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
    from model.gpu_baseline import drafts_for, fitted_params
    from model.gpu_step import HW
    from search import evaluator as E
    g = HW["b300"]
    P0 = fitted_params()
    base_fp = MC.fitted_params
    out = {}
    env_cap = {"hbm3e": 8 * 36e9, "hbm4": 7 * 36e9}
    for name, fam in (("a_hbm3e", "hbm3e"), ("b_hbm4", "hbm4")):
        b0, I = E.build_design(E.validate(X.seed(name)))
        for case in X.CASES[:2]:
            key, model, prec, isl, osl, u, alpha, _ = case
            row = {}
            for spec in (True, False):
                P = replace(P0, mtp_alpha=alpha) if spec else P0
                mtp0 = set(GB.MTP_MODELS)
                GB.MTP_MODELS = (mtp0 | {model}) if spec else (mtp0 - {model})
                MC.fitted_params = (lambda P=P: P)
                try:
                    def tok(on, cap=None):
                        b, Pc = X.variant(E, g, b0, I, frozenset(on))
                        if cap:
                            b = copy.deepcopy(b)
                            b["device"] = dict(b["device"], cap=cap)
                        if "D" not in on and isl <= E.TERM_MAX_ISL:
                            Pc = E.serving_params(Pc)
                        ev = evaluate(b, model, prec, isl, osl, 1 / u, Pc, drafts=drafts_for(model, True))
                        return ev["tok_s"] / b0["bw_total_tbs"] if ev else 0.0
                    base = tok("")
                    tag = "spec" if spec else "nospec"
                    row[f"A_single_{tag}"] = round(tok("A") / base, 3)
                    if spec:
                        row["G_single_full"] = round(tok("G") / base, 3)
                        row["cap_envelope_single"] = round(tok("", env_cap[fam]) / base, 3)
                        row["cap_envelope_with_AC"] = round(tok("AC", env_cap[fam]) / tok("AC"), 3)
                finally:
                    MC.fitted_params = base_fp
                    GB.MTP_MODELS = mtp0
            out[f"{fam}|{key}"] = row
            print(fam, key, row, flush=True)
    (ROOT / "results" / "EXP68" / "checks.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()

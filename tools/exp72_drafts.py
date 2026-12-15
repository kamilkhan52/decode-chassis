"""EXP72 review check (results/EXP72/review_2026-12-15.md, change 1): Llama-3.1-70B with draft tokens on both sides (EAGLE-style
head, acceptance 0.708, as EXP53) in the split model. Same arms as tools/exp72_cxl_kv_tier.py.
Run: nice python3 -B tools/exp72_drafts.py  -> results/EXP72/drafts/<arm>/cases/*.json, results/EXP72/drafts/summary.json
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp72_cxl_kv_tier as X  # noqa: E402
OUT = X.OUT / "drafts"
ARMS = ("exp21_now", "cpuless_cxl_box", "cxl_attach", "cxl_attach_review")


def setup(arm):
    X.setup(arm)
    import model.gpu_baseline as GB
    import run_exp21 as R
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {"llama31_70b"}
    g0 = R.gpu_P
    R.gpu_P = lambda s, g0=g0: replace(g0(s), mtp_alpha=0.708)
    R.OUT = OUT / arm


def _init(arm):
    setup(arm)
    import run_exp21 as R
    R._init()


def _case(a):
    import run_exp21 as R
    return R.case(a)


if __name__ == "__main__":
    import shutil
    summ = {}
    for arm in ARMS:
        (OUT / arm).mkdir(parents=True, exist_ok=True)
        shutil.copy(X.OUT / "adversarial_eta.json", OUT / arm / "adversarial_eta.json")
        jobs = [("llama31_70b", "fp8", 8192, 35, s) for s in X.SETTINGS]
        with ProcessPoolExecutor(2, initializer=_init, initargs=(arm,)) as ex:
            for r in ex.map(_case, jobs):
                b = r["best"] or {}
                summ.setdefault(arm, {})[r["setting"]] = dict(ratio_4yr=r["ratio_4yr"], by_mem=r["by_mem"], N=b.get("N"),
                                                              design=b.get("design"), draft=b.get("draft"), b300=r["b300"]["layout"],
                                                              b300_tok_s=r["b300"]["tok_s"], b300_kv_limited=r["b300"]["kv_limited"])
                print(arm, r["setting"], r["ratio_4yr"] and round(r["ratio_4yr"], 3), r["by_mem"], r["b300"]["layout"], flush=True)
    (OUT / "summary.json").write_text(json.dumps(summ, indent=1, default=str))

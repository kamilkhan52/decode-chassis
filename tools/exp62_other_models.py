"""EXP62 stage 1: seed vs the two EXP54 part B HBM4 designs on DeepSeek-R1 and Llama-70B (steady, evaluator), estimate =
seed applied x design/seed steady. Preregistered: experiments/EXP62_qwen3_designs_on_other_models.md.
Run: python3 -B tools/exp62_other_models.py r1|llama   (separate processes: llama mode edits GB.MTP_MODELS)"""
import json, sys
from dataclasses import replace
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import model.gpu_baseline as GB  # noqa: E402
import model.chassis as MC  # noqa: E402
from search import evaluator as E  # noqa: E402
sys.path.insert(0, str(ROOT / "search/seeds/v57"))
from b_hbm4 import design as seed  # noqa: E402

MODE = sys.argv[1]
pb = json.loads((ROOT / "results/EXP54/partB.json").read_text())
DES = {"seed_hbm4_9x7_150": seed(), **{k: v["design"] for k, v in pb.items()}}
SEED_APPLIED = {"r1": {"r1_traffic": 0.59}, "llama": {"chat": 1.24, "coding": 1.00}}
E.SERVING_TERM = False
E.CACHE = ROOT / "results/EXP62" / f"cache_{MODE}.json"
if MODE == "r1":
    W = ("deepseek_v3", "fp4", 35)
else:
    GB.MTP_MODELS = set(GB.MTP_MODELS) | {"llama31_70b"}
    P = replace(GB.fitted_params(), mtp_alpha=0.6)
    MC.fitted_params = lambda: P
    W = ("llama31_70b", "fp8", 35)
out = dict(mode=MODE, workload=W, seed_applied=SEED_APPLIED[MODE], designs={})
for name, d in DES.items():
    try:
        r = E.score(E.validate(dict(d)), [W])
        k = [x for x in r if x.startswith(f"ratio_{W[0]}_35")]
        out["designs"][name] = dict(design=d, steady=r[k[0]] if k else 0.0, keys=k)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        out["designs"][name] = dict(design=d, steady=0.0, error=f"{type(e).__name__}: {e}"[:200])
s0 = out["designs"]["seed_hbm4_9x7_150"]["steady"]
for name, row in out["designs"].items():
    row["vs_seed"] = row["steady"] / s0 if s0 else None
    row["estimate"] = {t: v * row["vs_seed"] for t, v in SEED_APPLIED[MODE].items()} if row["vs_seed"] is not None else None
    print(MODE, name, round(row["steady"], 4), row["vs_seed"] and round(row["vs_seed"], 3), row["estimate"], row.get("error", ""))
(ROOT / "results/EXP62" / f"stage1_{MODE}.json").write_text(json.dumps(out, indent=1, default=str))

"""EXP62 stage 2, R1 part: EXP44 hook (v5.7 mode) on the 9x6 HBM4 design and the seed; applied = stage-1 R1 estimate x
(design best_factor / seed best_factor). Preregistered in experiments/EXP62_qwen3_designs_on_other_models.md.
Not under nice. Rerun skips finished designs. Run: python3 -B tools/exp62_stage2_r1.py"""
import json, os, sys, time
from pathlib import Path
os.environ["HOOK_EVALUATOR"] = "v5.7"
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import g5_hook_watch as W  # noqa: E402
from search import evaluator as E  # noqa: E402
sys.path.insert(0, str(ROOT / "search/seeds/v57"))
from b_hbm4 import design as seed  # noqa: E402

s1 = json.loads((ROOT / "results/EXP62/stage1_r1.json").read_text())["designs"]
OUT = ROOT / "results/EXP62/stage2_r1.json"
res = json.loads(OUT.read_text()) if OUT.exists() else {}
todo = {"seed_hbm4_9x7_150": E.validate(dict(seed())), "q1_hbm4_9x6_175_torus": E.validate(dict(s1["q1_hbm4_9x6_175_torus"]["design"]))}
for name, d in todo.items():
    if name in res and res[name].get("best_factor"):
        continue
    t0 = time.time()
    try:
        h = W.hook(json.loads(json.dumps(d)), include_layout_rows=True)
    except (Exception, SystemExit) as e:  # noqa: BLE001
        h = dict(error=f"{type(e).__name__}: {e}"[:400])
    res[name] = dict(design=d, seconds=round(time.time() - t0, 1), stage1=s1[name].get("estimate"), **h)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print(name, {k: v for k, v in res[name].items() if k not in ("layouts", "design")}, flush=True)
fs, fd = res["seed_hbm4_9x7_150"].get("best_factor"), res["q1_hbm4_9x6_175_torus"].get("best_factor")
if fs and fd:
    est = s1["q1_hbm4_9x6_175_torus"]["estimate"]["r1_traffic"]
    res["applied"] = dict(stage1=est, factor_ratio=fd / fs, applied_r1=est * fd / fs, seed_applied=0.59)
    OUT.write_text(json.dumps(res, indent=1, default=str))
    print("applied", res["applied"])

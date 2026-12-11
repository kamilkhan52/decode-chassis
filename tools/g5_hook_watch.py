#!/usr/bin/env python3
"""G5 fidelity watcher (EXP35): after each OpenEvolve checkpoint of a search run, take the top designs of every memory
family and run the AISim serving check with the layout re-pick on them (EXP31/EXP33 method, cached by design hash).

The search ranks designs within a family by evaluator v5.4; families are compared only through this hook (EXP34
amended ruling). For each picked design the watcher records its v5.4 score, its v5.3 steady-state score, the hook's
best-layout factor and the corrected score = v5.3 score x best factor (the quantity EXP31 and EXP33 reported).

Usage: python3 -B tools/g5_hook_watch.py RUN_DIR (not under nice: the replays run at nice 10 and AISim's worker adds 5;
at nice 20 its os.nice call fails on macOS)
       [--per-family 2] [--poll 120] [--once]
Output: RUN_DIR/hook/hook.jsonl (one line per checkpoint and design), RUN_DIR/hook/processed.json. Exits after it has
processed RUN_DIR/final_population (written when the run ends). Safe to restart: finished checkpoints are skipped and
the simulator cache makes repeated designs free.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys
import tempfile
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import exp31_layouts as XL  # noqa: E402  (imports fidelity_run, which pins v5.1 and the term off; reset below)
from search import device as dv  # noqa: E402
from search import evaluator as E  # noqa: E402
E.SWITCH_TRAY_RULE = False  # ran before evaluator v5.5's switch-tray rule (EXP40)
from search import fidelity as F  # noqa: E402

dv.RULESET = "v5.3"
dv._floorplan_cached.cache_clear()
# EXP44 and later: HOOK_EVALUATOR=v5.7 scores with the v5.5 switch-tray rule and the v5.7 energy basis and joint
# perimeter (fidelity_run pins the older behaviour at import for EXP31-43 reproducibility).
if __import__("os").environ.get("HOOK_EVALUATOR") == "v5.7":
    E.SWITCH_TRAY_RULE, E.ENERGY_ON_PROVISIONED, E.JOINT_PERIMETER = True, True, True


def family(d: dict) -> str:
    s = d.get("second_memory")
    return d["memory"] + (f"+{s['memory']}" if s else "")


def load_programs(pdir: pathlib.Path) -> list[dict]:
    out = []
    for f in sorted(pdir.glob("*.json")):
        try:
            p = json.loads(f.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if (p.get("metrics") or {}).get("combined_score", 0) > 0:
            out.append(p)
    return out


def design_of(code: str) -> dict | None:
    with tempfile.NamedTemporaryFile("w", suffix=".py", delete=False) as t:
        t.write(code)
    try:
        return E.validate(E.load_design(t.name))
    except Exception:  # noqa: BLE001 - a program that no longer loads is skipped
        return None
    finally:
        pathlib.Path(t.name).unlink(missing_ok=True)


def pick(progs: list[dict], k: int) -> list[tuple[str, dict, dict]]:
    """Top k distinct designs per family by the search score (v5.4)."""
    seen, per, out = set(), {}, []
    for p in sorted(progs, key=lambda p: -p["metrics"]["combined_score"]):
        d = design_of(p["code"])
        if d is None:
            continue
        key = F.canonical(d)
        if key in seen:
            continue
        seen.add(key)
        fam = family(d)
        if per.get(fam, 0) < k:
            per[fam] = per.get(fam, 0) + 1
            out.append((fam, d, p))
    return out


def hook(d: dict, *, include_layout_rows: bool = False) -> dict:
    """AISim serving check with layout re-pick. The check is anchored on the steady-state evaluator layout; if that
    layout pipelines over several stages (AISim's tables support one stage only), it is anchored on the best
    single-stage layout instead and the corrected score is scaled by that layout's steady rate ÷ the best rate."""
    import model.chassis as C
    E.SERVING_TERM = False                           # the hook measures against the steady-state layout (EXP31/33)
    real = C.evaluate
    try:
        s53 = E.score(d)
        v53, r1_53 = s53["combined_score"], s53.get("ratio_deepseek_v3_35")
        b, I = E.build_design(d, "mid")
        _, tau, cf, em = E.SETTING
        P = C.chassis_params("mid", tau_layer_us=tau, coll_factor=cf, eta_mem=em, I=I)
        S = F.SERVING
        ev = C.evaluate(b, S["model"], S["prec"], S["isl"], S["osl"], 1 / S["u"], P, drafts=(0,))
        scale, anchor = 1.0, None
        if ev and ev["pp"] != 1:
            L1 = max(XL.all_layouts(b, I), key=lambda L: L["tok_s"])
            scale, anchor = L1["tok_s"] / ev["tok_s"], XL.layout_tag(L1)
            C.evaluate = lambda *a, **k: dict(L1)   # make_table reads the layout from evaluate()
        F.run_check("serving_slowest", d)
        XL.seeds = lambda: {}
        h = F.design_hash(d, "serving_slowest")
        lay = XL.run_design(h, d)
    finally:
        C.evaluate = real
        E.SERVING_TERM = True
    f = lay["best_factor"]
    return dict(hook_hash=h, v53=v53, anchor_layout=anchor, anchor_scale=round(scale, 4), best_layout=lay["best_layout"],
                best_factor=f, corrected=round(v53 * scale * f, 4) if f else None,
                # EXP43 review finding 1: the replay traces are DeepSeek-R1 only; this is R1 alone on traffic
                r1_steady_serving_off=r1_53, corrected_r1=round(r1_53 * scale * f, 4) if f and r1_53 else None,
                **({"layouts": lay["rows"]} if include_layout_rows else {}))


def process(run: pathlib.Path, tag: str, pdir: pathlib.Path, k: int, out: pathlib.Path):
    for fam, d, p in pick(load_programs(pdir), k):
        t0 = time.time()
        try:
            h = hook(d)
            err = None
        except (Exception, SystemExit) as e:  # noqa: BLE001 - a simulator failure is logged, not fatal
            h, err = {}, f"{type(e).__name__}: {e}"[:300]
        row = dict(checkpoint=tag, family=fam, program=p["id"], iteration=p.get("iteration_found"),
                   v54=p["metrics"]["combined_score"], design=d,
                   seconds=round(time.time() - t0, 1), error=err, **h)
        with out.open("a") as f:
            f.write(json.dumps(row, default=float) + "\n")
        print(tag, fam, row["v54"], h.get("corrected"), err or "", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--per-family", type=int, default=2)
    ap.add_argument("--poll", type=float, default=120)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args()
    run = pathlib.Path(a.run).resolve()
    hd = run / "hook"
    hd.mkdir(parents=True, exist_ok=True)
    done_p = hd / "processed.json"
    done = set(json.loads(done_p.read_text())) if done_p.exists() else set()
    while True:
        cks = sorted((run / "openevolve" / "checkpoints").glob("checkpoint_*"), key=lambda p: int(p.name.split("_")[1]))
        todo = [(c.name, c / "programs") for c in cks if c.name not in done]
        final = run / "final_population" / "programs"
        if (run / "summary.json").exists() and final.exists() and "final_population" not in done:
            todo.append(("final_population", final))
        # Only the newest unprocessed checkpoint matters; older ones are skipped once a newer one exists.
        ck = [t for t in todo if t[0] != "final_population"]
        for name, _ in ck[:-1]:
            done.add(name)
        todo = ck[-1:] + [t for t in todo if t[0] == "final_population"]
        for name, pdir in todo:
            process(run, name, pdir, a.per_family, hd / "hook.jsonl")
            done.add(name)
            done_p.write_text(json.dumps(sorted(done)))
        if "final_population" in done or a.once:
            break
        time.sleep(a.poll)


if __name__ == "__main__":
    main()

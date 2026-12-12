"""EXP56: Qwen3.5 reference hygiene (MoE layouts, frontier factors read in range only) and the held-out re-score.
Preregistered: experiments/EXP56_qwen35_reference_hygiene.md.  Run: python3 -B tools/exp56_qwen35_hygiene.py
Output: results/EXP56/hygiene.json.  Old values: the pre-fix layout function (reproduced here) and the evaluator cache
entry written before the fix (79,965 tok/s per server, results/S1/gpu_ref_v2.json at 4799bd75)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import calibrate_gpu as C  # noqa: E402
import model.gpu_baseline as GB  # noqa: E402
from exp01_report import measured_frontier, pareto  # noqa: E402
from run_exp02 import interp_frontier, ISL, OSL  # noqa: E402

OLD_REF = 79965.13957935794
NEW_LAYOUTS = GB.layouts


def old_layouts(hw_key, model_key):
    moe = model_key in ("deepseek_v3", "deepseek_v32", "kimi_k2", "qwen3_235b", "gpt_oss_120b")
    dom = GB.HW[hw_key].get("nvl_domain", 8)
    for tp in (1, 2, 4, 8, 16, 32, 64, 72):
        if tp > dom:
            break
        yield tp, 1, False, None
        if moe and tp > 1:
            yield tp, tp, False, None
            a = 1
            while a < tp:
                yield tp, tp, True, a
                a *= 2


def model_tok(hw, prec, u, lay):
    GB.layouts = lay
    m = GB.best_at_target(hw, "qwen35_397b", prec, ISL + OSL / 2, ISL + OSL, 1 / u, GB.fitted_params(), mtp=True)
    GB.layouts = NEW_LAYOUTS
    return (8 * m["tok_s_gpu"], f"tp{m['tp']} ep{m['ep']} dp={m['dpattn']} attn_tp={m['attn_tp']} B={m['batch']:.0f}") if m else (0.0, "")


def main():
    out = dict(model_b300={}, factors={}, evaluator={}, heldout={})
    for prec in ("fp4", "fp8"):
        for u in (35, 50):
            o, ol = model_tok("b300", prec, u, old_layouts)
            n, nl = model_tok("b300", prec, u, NEW_LAYOUTS)
            out["model_b300"][f"{prec}|{u}"] = dict(old=o, old_layout=ol, new=n, new_layout=nl, new_over_old=n / o)
            print("B300 model", prec, u, round(o), ol, "->", round(n), nl, round(n / o, 3), flush=True)
    # GB300 measured (no-speculation runs) / model (no drafts), both length bases, strict range
    for lengths in ("nominal", "measured"):
        C.set_lengths(lengths)
        pts = C.load_points("none")
        for prec in ("fp4", "fp8"):
            front = [(u, g) for u, g, *_ in measured_frontier(pts, "gb300", "qwen35_397b", prec, ISL, OSL)]
            if not front:
                continue
            row = dict(slowest=front[0][0], fastest=front[-1][0])
            for u in (35, 50, 75):
                meas = interp_frontier(front, u, strict=True)
                clamp = interp_frontier(front, u)
                o, _ = model_tok("gb300", prec, u, old_layouts)
                n, nl = model_tok("gb300", prec, u, NEW_LAYOUTS)
                row[u] = dict(measured_in_range=meas, measured_clamped=clamp, model_old=o / 8, model_new=n / 8, model_new_layout=nl,
                              factor_old_layouts_clamped=8 * clamp / o if (clamp and o) else None,
                              factor_new_strict=8 * meas / n if (meas and n) else None)
            out["factors"][f"{lengths}|{prec}"] = row
            print(lengths, prec, "range", round(front[0][0], 1), "-", round(front[-1][0], 1),
                  {u: (row[u]["factor_old_layouts_clamped"] and round(row[u]["factor_old_layouts_clamped"], 2),
                       row[u]["factor_new_strict"] and round(row[u]["factor_new_strict"], 2)) for u in (35, 50, 75)}, flush=True)
    C.set_lengths("nominal")
    # evaluator reference and held-out scores, old (cached entry) vs new
    import search.evaluator as E
    cache = json.loads(E.CACHE.read_text())
    key = "qwen35_397b|fp4|35|mid"
    old_entry = dict(tok_s=OLD_REF, price_usd=425000.0, measured=False)   # pre-fix cache entry
    seeds = sorted((ROOT / "search/seeds/v57").glob("*.py"))
    olds = {}
    cache[key] = old_entry
    E.CACHE.write_text(json.dumps(cache, indent=1))
    for s in seeds:
        olds[s.stem] = E.score(E.load_design(str(s)), E.HELDOUT)
    cache.pop(key)
    E.CACHE.write_text(json.dumps(cache, indent=1))
    new_entry = E.gpu_reference("qwen35_397b", "fp4", 35)
    from exp03_analyze import qwen_factors
    out["evaluator"] = dict(old=old_entry["tok_s"], new=new_entry["tok_s"], new_over_old=new_entry["tok_s"] / old_entry["tok_s"],
                            qwen_factors_new=qwen_factors())
    print("evaluator ref", round(old_entry["tok_s"]), "->", round(new_entry["tok_s"]), round(new_entry["tok_s"] / old_entry["tok_s"], 3))
    for s in seeds:
        n = E.score(E.load_design(str(s)), E.HELDOUT)
        o = olds[s.stem]
        ks = [k for k in n if k.startswith("ratio_")]
        out["heldout"][s.stem] = dict(old={k: o.get(k) for k in ks + ["combined_score"]}, new={k: n.get(k) for k in ks + ["combined_score"]})
        q = [k for k in ks if "qwen35" in k][0]
        print(s.stem, q, o.get(q), "->", n.get(q), "| held-out geomean", o["combined_score"], "->", n["combined_score"], flush=True)
    (ROOT / "results/EXP56/hygiene.json").write_text(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()

"""EXP66: Qwen3-235B on long-context conversation traffic (the full public Mooncake conversation trace, 12,020 requests of
<= 122,752 tokens, mean 12,445 in / 342 out, 6.9 % >= 32k), the three replayed designs and the HGX B300, with speculative
decoding on both sides applied as in EXP53 / EXP57. Preregistered: experiments/EXP66_qwen3_long_conversation_replay.md.
Same machinery as EXP45 arm C (tools/exp45_qwen_replay.py): AISim, Qwen/Qwen3-235B-A22B-FP8, slowest-group mode,
crash-as-failure, B300 rows on the same window first; layouts and tables chosen at 8k in / 1k out as in every EXP45 arm.

  python3 -B tools/exp66_conv_replay.py replay [family ...]   # AISim (long; run detached, not under nice)
  python3 -B tools/exp66_conv_replay.py apply                 # length-matched steady x adjustment x speculation
Window: results/EXP66/traces/conv_full_s4.8.jsonl, built from vidur-rl's mooncake_conversation_trace.csv (rows with
prompt + output <= 122,752, the ConvHW rule) with ~/vidur-rl-aisim/tools/window_to_mooncake.py at scale 4.8; its first
2,000 lines equal ~/vidur-rl-aisim/data/Conv_0_2000_s4.8.jsonl (EXP45 arm A's window) byte for byte (checked below).
"""
import json
import os
import sys
import time
from dataclasses import replace
from pathlib import Path

# Goodput rule: median TPOT within the speed target and TTFT <= 2 s over the steady window at p90 (EXP66 amendment A;
# EXP51's p99 is a prefill floor on this window),
# for both machines; replay tables extended to the KV capacity (EXP49 amendment A), installed in install().
os.environ.update(GOODPUT_TTFT_MS="2000", GOODPUT_TTFT_PCT="win_p90")   # amendment A (EXP66 note)
ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import exp45_qwen_replay as Q  # noqa: E402  (sets AISIM_MODEL and KV_BYTES, F.SERVING for Qwen3)
from search import evaluator as E  # noqa: E402
from search import fidelity as F  # noqa: E402

OUT = ROOT / "results" / "EXP66"
TRACE = OUT / "traces/conv_full_s4.8.jsonl"
ARM_A = Path.home() / "vidur-rl-aisim/data/Conv_0_2000_s4.8.jsonl"
TR = "mcconv"
FAMILIES = ("hbm3e", "hbm4", "gddr7_fanout")    # HBM3E first: the design slide 77 now recommends for Qwen3
ISL, OSL = 12445, 342                           # the window's mean lengths (length-matched steady ratio, EXP45 review)


def check_window():
    a = TRACE.read_bytes().splitlines(keepends=True)
    assert len(a) == 12020, len(a)
    assert b"".join(a[:2000]) == ARM_A.read_bytes(), "prefix differs from EXP45 arm A's window"


def gpu_rows() -> dict:
    """B300 rows on the window (EXP17 settings, DEP8): real and mean-length goodput, bracket start 256 (as arm C)."""
    gp = OUT / "gpu.json"
    res = json.loads(gp.read_text()) if gp.exists() else {}
    if TR in res:
        return res
    rp = F._replay_module(OUT / "work_gpu")
    rp.TRACES[TR] = TRACE
    os.environ.pop("GPU_LAYOUT", None)
    cells = {}
    for mean in (False, True):
        g = rp.goodput("gpu", TR, mean, 256, include_runs=True)
        sel = g.get("selected") or {}
        cells["synthetic" if mean else "trace"] = dict(concurrency=g["concurrency"], output_tok_s=g["output_tok_s"],
                                                      median_tpot_ms=g.get("median_tpot_ms"), window_share=sel.get("window_share"))
        gp.write_text(json.dumps(dict(res, partial={TR: cells}), indent=1))
    t, m = cells["trace"], cells["synthetic"]
    res[TR] = dict(cells=cells, gpu_factor=t["output_tok_s"] / m["output_tok_s"] if m["output_tok_s"] else None,
                   gpu_trace_tok_s=t["output_tok_s"], gpu_qualified=all((c["window_share"] or 0) >= 0.5 for c in cells.values()))
    res.pop("partial", None)
    gp.write_text(json.dumps(res, indent=1))
    print("gpu", res[TR], flush=True)
    return res


def extend_tables():
    """EXP49 amendment A: AISim clamps step time past the table's batch edge, so extend the rows to the KV capacity
    (capacity tokens / 1024, as tools/exp49_ext.py). The rows inside the default grid are unchanged."""
    import chassis_timing_table as CT
    base = CT.make_table

    def make_table(design, model, prec, isl, osl, u, batch_cap=None, single_stage=False):
        t = base(design, model, prec, isl, osl, u, single_stage=single_stage)
        cap = t["kv_capacity_tokens_per_replica"] / 1024
        return base(design, model, prec, isl, osl, u, batch_cap=max(cap, batch_cap or 0), single_stage=single_stage)
    CT.make_table = make_table


def install(gpu):
    extend_tables()
    os.environ["EXP45_CRASH_AS_FAIL"] = "1"
    os.environ["EXP45_MODES"] = "slowest"
    Q.arm_b()                                  # crash-as-failure wrapper (replaces the trace set below)
    orig = F._replay_module

    def replay_module(workdir):
        rp = orig(workdir)
        rp.TRACES[TR] = TRACE
        return rp
    F._replay_module = replay_module
    F.SERVING["traces"] = (TR,)
    F.gpu_reference = lambda tr: dict(factor=gpu[tr]["gpu_factor"], trace_tok_s=gpu[tr]["gpu_trace_tok_s"])


def replay(fams):
    check_window()
    OUT.mkdir(parents=True, exist_ok=True)
    gpu = gpu_rows()
    install(gpu)
    designs = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    for fam in fams or FAMILIES:
        p = OUT / f"{fam}.json"
        if p.exists():
            continue
        d = E.validate(designs[fam]["design"])
        t0 = time.time()
        row = dict(family=fam, design=d)
        try:
            r = F.serving_slowest(d, OUT / f"work_{fam}_slowest", modes=("slowest",))
            row.update(replay=r, factor=r["factor"])
        except (Exception, SystemExit) as e:  # noqa: BLE001
            row["error"] = f"{type(e).__name__}: {e}"[:400]
        row["seconds"] = round(time.time() - t0, 1)
        p.write_text(json.dumps(row, indent=1, default=float))
        print(fam, row.get("factor"), row.get("error", ""), flush=True)
        # disk: AISim writes ~46 MB per run (memory note); drop the per-run dumps once the row is saved
        for q in (OUT / f"work_{fam}_slowest").rglob("out_*/*"):
            if q.name in ("prediction.json", "execution-events.jsonl"):
                q.unlink()


def apply():
    """Length-matched steady ratio at the window's mean lengths, without and with drafts on both sides (EXP53 rule for the
    B300 reference, alpha 0.5 / 0.6 / 0.7; upper end x EXP57's multiplier), times the replay adjustment."""
    import phase7_spec_context as SC
    SC.OSL = OSL
    from model.gpu_baseline import fitted_params
    P0 = fitted_params()
    f_r1 = json.loads((ROOT / "results/EXP52/refs.json").read_text())["f_r1_35"]
    mult = json.loads((ROOT / "results/EXP57/applied.json").read_text())["multiplier"]
    gpu = json.loads((OUT / "gpu.json").read_text())[TR]
    designs = json.loads((ROOT / "results/PHASE7/rack_carryover.json").read_text())["designs"]
    tmp = OUT / "caches"
    tmp.mkdir(exist_ok=True)
    key = f"qwen3_235b|fp8|35|mid|{ISL}"
    base_t, _ = SC.gpu("qwen3_235b", ISL, P0, False)
    nospec = dict(SC.OLD, **{key: dict(tok_s=base_t * f_r1, price_usd=SC.OLD["qwen3_235b|fp8|35|mid"]["price_usd"],
                                       measured=False)})
    p0 = tmp / "nospec.json"
    p0.write_text(json.dumps(nospec, indent=1))
    out = dict(isl=ISL, osl=OSL, f_r1=f_r1, multiplier=mult, gpu=gpu, families={})
    for fam in FAMILIES:
        rp = OUT / f"{fam}.json"
        row = json.loads(rp.read_text()) if rp.exists() else {}
        adj = row.get("factor")
        d = E.validate(designs[fam]["design"])
        s0 = SC.with_mtp("qwen3_235b", False, lambda: SC.steady(d, "qwen3_235b", ISL, p0, P0))
        cell = dict(adjustment=adj, qualified=(row.get("replay") or {}).get("qualified"), steady_nospec=s0,
                    applied_nospec=(s0 * adj if adj else None), spec={})
        for al in (0.5, 0.6, 0.7):
            P = replace(P0, mtp_alpha=al)
            t, lay = SC.gpu("qwen3_235b", ISL, P, True)
            c = dict(nospec, **{key: dict(nospec[key], tok_s=max(t * f_r1, nospec[key]["tok_s"]))})
            pc = tmp / f"spec_a{al}.json"
            pc.write_text(json.dumps(c, indent=1))
            s1 = SC.with_mtp("qwen3_235b", True, lambda: SC.steady(d, "qwen3_235b", ISL, pc, P))
            g = s1 / s0
            cell["spec"][str(al)] = dict(steady_spec=s1, gain_ratio=g, b300_layout=lay,
                                         bound=(s0 * adj * g if adj else None),
                                         primary=(s0 * adj * g * mult if adj else None))
        out["families"][fam] = cell
        print(fam, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in cell.items() if k != "spec"},
              {a: (round(v["bound"], 3) if v["bound"] else None, round(v["primary"], 3) if v["primary"] else None)
               for a, v in cell["spec"].items()}, flush=True)
    # EXP47's asymmetric rule (step 2, tools/exp66_b300_table.py): use the B300 traffic factor (AISim's or the like-for-like
    # variant-B table's) that gives the LOWER chassis number.
    bt = OUT / "b300_table.json"
    if bt.exists():
        tb = json.loads(bt.read_text())["B"]
        cut = min(1.0, gpu["gpu_factor"] / tb["factor"]) if tb.get("qualified") else 1.0
        out.update(b300_factor_aisim=gpu["gpu_factor"], b300_factor_table_B=tb["factor"], table_qualified=tb.get("qualified"),
                   cut=cut, basis="table B300 (EXP47 rule)" if cut < 1 else "AISim B300")
        for fam, cell in out["families"].items():
            for al, v in cell["spec"].items():
                v["bound_applied"] = v["bound"] * cut if v["bound"] else None
                v["primary_applied"] = v["primary"] * cut if v["primary"] else None
            cell["applied_nospec_applied"] = cell["applied_nospec"] * cut if cell["applied_nospec"] else None
            print(fam, "after EXP47 rule", {al: (round(v["bound_applied"], 3), round(v["primary_applied"], 3))
                                            for al, v in cell["spec"].items()}, flush=True)
    (OUT / "applied.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "replay"
    apply() if cmd == "apply" else replay([a for a in sys.argv[2:]])

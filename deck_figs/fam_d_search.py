"""Family D, search figures: fig_search_loop, fig_search_history, fig_search_feasibility, fig_search_map,
fig_package_edge, fig_package_layout.

Run: cd /Users/kamil/decode-chassis/deck_figs && nice -n 10 python3 -B fam_d_search.py [loop history feasibility map
edge layout]   (no argument = all six).
Inputs (read-only): results/EXP05, EXP10, EXP14 run.log + analysis*.json + checkpoint_600 programs + s3_best_*.json;
results/EXP35/analysis.json (test1), llm_calls.jsonl, run.log; experiments/EXP35_g5_search_v54.md (budget, gate);
results/S3/reopt_v42/summary.json; results/EXP18/package_audit.json; data/tech_envelope.yaml; search/evaluator.py
constants; docs/S1_evaluator_design.md; experiments/EXP14_search_s2_v41.md.
"""
import json
import math
import re
import sys
from collections import OrderedDict

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from fam_d_common import (arrow, box, canvas, close, grab, label, load, module_constants, pill, text)
from style import (AMBER, BLUE, BLUE_L, GRID, INK, INK2, LIGHT, MUTED, ORANGE, RED, REPO, RES, SURFACE, TEAL, VIOLET,
                   apply, plt, save)

VIOLET_L = "#b9b1ee"
VIOLET_M = "#8d80e3"


# ------------------------------------------------------------------------------------------------ shared data
def best_events(run_log):
    """(iteration, score) steps of the as-run best: the first 'a -> b' gives the starting seed best a at iteration 0."""
    src = (RES / run_log).read_text()
    pairs = re.findall(r"combined_score: ([0-9.]+) → ([0-9.]+)", src)
    iters = [int(i) for i in re.findall(r"New best solution found at iteration (\d+)", src)]
    assert len(pairs) == len(iters) and pairs, (run_log, len(pairs), len(iters))
    pts = [(0, float(pairs[0][0]))] + [(i, float(b)) for i, (_, b) in zip(iters, pairs)]
    last_iter = max(int(i) for i in re.findall(r"Iteration (\d+): Program", src))
    n_metrics = len(re.findall(r"Metrics: combined_score", src))
    return pts, last_iter, n_metrics


def step_xy(pts, end):
    xs, ys = [], []
    for k, (x, y) in enumerate(pts):
        if k:
            xs.append(x)
            ys.append(ys[-1])
        xs.append(x)
        ys.append(y)
    xs.append(end)
    ys.append(ys[-1])
    return xs, ys


def v42():
    return load("EXP14/analysis_v42.json")


# ------------------------------------------------------------------------------------------------ search loop
def fig_search_loop():
    ev = module_constants(REPO / "search/evaluator.py", ["SEARCH", "HELDOUT", "GPU_KW", "LAUNCH_DAY_ETA_ATTN"])
    env_n = grab(r"entry_count:\s*'?(\d+)", text(REPO / "data/tech_envelope.yaml"), "envelope entries", int)
    close(env_n, 139, 0, "envelope parameters")
    note = text(REPO / "experiments/EXP14_search_s2_v41.md")
    calls = grab(r"at most (\d+)\s+calls\s+at\s+once", note, "proposer calls at once", int)
    migrate = grab(r"migration\s+every\s+(\d+)\s+generations", note, "migration", int)
    s1 = text(REPO / "docs/S1_evaluator_design.md")
    bins = grab(r"MAP-Elites\s+feature\s+axes\s+\(bins\s+of\s+(\d+)\)", s1, "MAP-Elites bins", int)
    islands = load("EXP14/summary.json")["islands"]
    pkg = load("EXP18/package_audit.json")
    die_cap = pkg["density_cases"][0]["logic_cap_mm2"]
    reach = pkg["x32_footprint"]["geometry"]["channel_reach_mm"]
    close(len(islands), 4, 0, "islands")
    close(die_cap, 800, 0, "logic die cap")
    close(reach, 25, 0, "link reach")
    n_search, n_held = len(ev["SEARCH"]), len(ev["HELDOUT"])
    close(n_held, 7, 0, "held-out workloads")
    speed = ev["SEARCH"][0][2]

    apply()
    fig, ax = canvas(1700, 600)
    top, h = 14, 330
    box(ax, 10, top, 270, h, VIOLET, f"{len(islands)} islands", "seeded from\nknown designs\n(custom die,\nGDDR7, two\nmemories)",
        body_size=24)
    box(ax, 330, top, 285, h, VIOLET, "Proposer", f"Claude Opus 5.5\nedits a design\nprogram; ≤ {calls}\nat once, no tools",
        body_size=24)
    box(ax, 665, top, 660, h, INK2, "Evaluator (our code)", None, title_color=INK)
    inner = [("Envelope:", f"{env_n} sourced bounds"),
             ("Limits:", f"die ≤ {die_cap:g} mm², die edge,\nreach ≤ {reach:g} mm, ≤ {ev['GPU_KW']:g} kW, 10U"),
             ("Score:", f"tokens per four-year $ ÷\nB300, {n_search} workloads, {speed} tok/s")]
    y = 92
    for t, b_ in inner:
        ax.text(683, y, t, fontsize=24, weight="bold", color=INK, va="top")
        ax.text(850, y, b_, fontsize=24, color=INK2, va="top", linespacing=1.2)
        y += 42 * (b_.count("\n") + 1) + 18
    box(ax, 1380, top, 310, h, VIOLET, "MAP-Elites\narchive", f"{bins} × {bins} cells:\ncapacity ×\n$ per GB/s",
        body_size=24)
    for x0, x1 in ((280, 330), (615, 665), (1325, 1380)):
        arrow(ax, (x0, top + h / 2), (x1, top + h / 2), color=VIOLET)
    yr = top + h + 26
    ax.plot([1535, 1535, 145, 145], [top + h, yr, yr, top + h + 12], color=VIOLET, lw=3.2, zorder=3)
    arrow(ax, (145, top + h + 14), (145, top + h + 2), color=VIOLET)
    label(ax, 840, yr, f"parents drawn from the archive; islands swap designs every {migrate} generations",
          size=24, color=VIOLET)
    box(ax, 10, 405, 820, 185, INK2, "Held out: the search never sees these",
        f"{n_held} other workloads; low / high prices; +50 %\nDRAM shock; pre-2025 DRAM; launch-day attention",
        body_size=24, title_color=INK, rule_color=RED)
    box(ax, 870, 405, 820, 185, INK2, "A top design counts only after",
        "held-out re-score → fresh-agent review:\ncan it be built? → novelty check", body_size=24,
        title_color=INK, rule_color=RED)
    save(fig, "fig_search_loop", tight=False)


# ------------------------------------------------------------------------------------------------ search history
def exp35_islands():
    """Fourth search (experiment 35, evaluator v5.4): seed and best per island, proposals, budget; read from files."""
    a = load("EXP35/analysis.json")
    t1 = a["test1"]
    rows = [("gddr7", "GDDR7", BLUE), ("custom_dram:1x2", "custom memory, 1×2 split logic", VIOLET),
            ("custom_dram:1x1", "custom memory, one logic die", VIOLET_M), ("gddr7+lpddr5x", "GDDR7 + LPDDR5X", "#8fb8ea")]
    out = [(lab, col, t1[k]["seed_v54"], t1[k]["best_v54"], t1[k]["passes"]) for k, lab, col in rows]
    for (lab, _, sd, bs, ok), (want_s, want_b) in zip(out, ((0.5001, 0.5001), (0.5231, 0.5246), (0.4843, 0.4843),
                                                           (0.1683, 0.1683))):
        close(sd, want_s, 1e-4, f"EXP35 seed {lab}")
        close(bs, want_b, 1e-4, f"EXP35 best {lab}")
        assert ok is False, f"EXP35 {lab} passed the 5 % gate: redraw the panel"
    ok_calls = sum(1 for l in (RES / "EXP35/llm_calls.jsonl").read_text().splitlines() if json.loads(l).get("ok"))
    src = (RES / "EXP35/run.log").read_text()
    last = max(int(i) for i in re.findall(r"Iteration (\d+): Program", src))
    close(ok_calls, 253, 0, "EXP35 successful proposer responses")
    close(last, 253, 0, "EXP35 last iteration")
    note = text(REPO / "experiments/EXP35_g5_search_v54.md")
    budget = grab(r"up to \*\*(\d+) iterations", note, "EXP35 iteration budget", int)
    gate = grab(r"best v5\.4 ≥ 1\.(\d+)× its seed", note, "EXP35 gate (per cent above the seed)", int)
    close(budget, 300, 0, "EXP35 budget")
    close(gate, 5, 0, "EXP35 search-value gate (per cent)")
    return out, ok_calls, budget, gate


def fig_search_history():
    p05, end05, n05 = best_events("EXP05/run.log")
    p10, end10, n10 = best_events("EXP10/run.log")
    p14, end14, n14 = best_events("EXP14/run.log")
    close(p05[-1][1], 1.010, 0.001, "EXP05 best as run")
    close(p10[-1][1], load("EXP10/analysis_v3_as_run.json")["verdict"]["best"], 1e-4, "EXP10 best vs analysis")
    close(p10[-1][1], 1.396, 0.001, "EXP10 best as run")
    close(p14[-1][1], 0.903, 0.0005, "EXP14 best as run")
    close(end14, 171, 0, "EXP14 completed proposals")
    close(n14, 171, 0, "EXP14 Metrics lines")
    a = v42()
    surv = a["verdict"]["best"]
    gddr = next(r for r in a["rows"] if r["kind"] == "family" and r["family"] == "gddr7")["search"]
    close(surv, 0.739, 0.0005, "v4.2 survivor")
    close(gddr, 0.559, 0.0005, "GDDR7 v4.2")
    top = [(t["iteration"], t["score"], t["as_run_score"]) for t in a["top10"]]
    rej = [(r["iteration"], r["as_run_score"]) for r in a["rejected"] if r.get("iteration") is not None]
    close(len(a["rejected"]), 45, 0, "v4.2 rejected programs")
    slots = a["verdict"]["proposals"]["calls"]
    isl, n35, budget35, gate35 = exp35_islands()

    # 17 x 5 in, shown 1:1 (1700 x 500 px): 20 pt = 28 px on the slide
    FS = 20
    apply()
    fig = plt.figure(figsize=(17, 5.0))
    ax = fig.add_axes([0.085, 0.165, 0.505, 0.74])
    ax2 = fig.add_axes([0.665, 0.165, 0.325, 0.74])
    ax.tick_params(labelsize=FS)
    ax.grid(axis="y", color=GRID)
    X1 = 330
    # reference lines
    ax.plot([0, X1], [1.0, 1.0], color=INK2, lw=2.6, zorder=1)
    ax.plot([0, X1], [surv, surv], color=VIOLET, lw=2.2, ls=(0, (2, 2)), zorder=1)
    ax.plot([0, X1], [gddr, gddr], color=BLUE, lw=2.2, ls=(0, (2, 2)), zorder=1)
    # as-run step lines
    x, y = step_xy(p05, end05)
    ax.plot(x, y, color=MUTED, lw=3.0, zorder=2)
    x, y = step_xy(p10, end10)
    ax.plot(x, y, color=VIOLET_L, lw=3.0, ls=(0, (5, 2)), zorder=2)
    x, y = step_xy(p14, end14)
    ax.plot(x, y, color=VIOLET_M, lw=3.4, zorder=3)
    # run 1 end: withdrawn
    ax.plot([end10], [p10[-1][1]], marker="X", ms=17, color=RED, mec="white", mew=1.5, zorder=5)
    ax.text(end10 - 4, p10[-1][1] + 0.035, f"first full search {p10[-1][1]:.2f} (withdrawn)", ha="right",
            va="bottom", fontsize=FS, color=INK2)
    ax.text(end05 + 3, p05[-1][1] + 0.03, f"pilot {p05[-1][1]:.2f}", ha="left", va="bottom", fontsize=FS,
            color=MUTED)
    # run 3 stop
    ax.axvline(end14, color=INK2, lw=2.2, ymax=0.78, zorder=1)
    ax.text(end14 + 4, 1.17, f"third search stopped:\n{end14} of {slots} proposals", fontsize=FS, color=INK2,
            va="center", ha="left", linespacing=1.1)
    x14 = next(it for it, v in p14 if v == p14[-1][1])   # iteration where the 0.90 step starts
    ax.text(x14 + 9, p14[-1][1] + 0.012, f"third search as run {p14[-1][1]:.2f}", ha="left", va="center",
            fontsize=FS - 1, color=VIOLET_M, weight="bold", zorder=6)
    # v4.2 re-score: rejected (as-run score, crossed) and survivors (corrected score)
    ax.scatter([r[0] for r in rej], [r[1] for r in rej], marker="x", s=90, linewidths=2.4, color=RED, zorder=4,
               alpha=0.85)
    ax.scatter([t[0] for t in top], [t[1] for t in top], s=220, color=VIOLET, edgecolor="white", linewidth=2,
               zorder=6)
    ax.text(X1 - 2, 1.0 + 0.02, "parity", va="bottom", ha="right", fontsize=FS, color=INK2)
    ax.text(X1 - 2, surv + 0.002, f"best after re-score {surv:.3f}", va="bottom", ha="right", fontsize=FS - 1,
            color=VIOLET, weight="bold")
    ax.text(X1 - 2, gddr + 0.004, f"GDDR7 chassis {gddr:.3f}", va="bottom", ha="right", fontsize=FS - 1, color=BLUE,
            weight="bold")
    handles = [Line2D([], [], marker="o", ls="", ms=13, color=VIOLET, mec="white", label="re-scored, corrected rules"),
               Line2D([], [], marker="x", ls="", ms=11, mew=2.4, color=RED,
                      label=f"rejected ({len(a['rejected'])}, repeats counted)"),
               Line2D([], [], color=VIOLET_M, lw=3.4, label="best so far, as the search saw it")]
    ax.legend(handles=handles, loc="lower right", fontsize=FS, handletextpad=0.4, labelspacing=0.25,
              borderaxespad=0.2, handlelength=1.4, frameon=True, framealpha=1.0, facecolor="white",
              edgecolor=GRID)
    ax.set_xlim(0, X1)
    ax.set_ylim(-0.32, 1.6)   # empty band below 0.25 holds the legend, clear of the data
    ax.set_xticks([0, 50, 100, 150, 200, 250, 300])
    ax.set_yticks([0.25, 0.5, 0.75, 1.0, 1.25, 1.5])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
    ax.set_xlabel("Design proposals evaluated (search iteration)", fontsize=FS + 1)
    ax.set_ylabel("Tokens per four-year $,\nchassis ÷ HGX B300", fontsize=FS + 1, linespacing=1.05)
    ax.set_title("Pilot, first and third searches (older rules)", fontsize=FS + 2, weight="bold", color=INK,
                 loc="left", pad=8)

    # fourth search: seed and best per island, bars normalised to HGX B300 = 1 (B300 bar drawn)
    labs = [("HGX B300", ORANGE, 1.0, 1.0)] + [(lab, col, sd, bs) for lab, col, sd, bs, _ in isl]
    H = 0.42
    for i, (lab, col, sd, bs) in enumerate(labs):
        ax2.barh(i, bs, height=H, color=col, zorder=2)
        ax2.text(0.005, i - H / 2 - 0.05, lab, ha="left", va="bottom", fontsize=FS, color=INK, zorder=4,
                 bbox=dict(fc=SURFACE, ec="none", pad=0.6))
        if i == 0:
            ax2.text(bs + 0.02, i, "1.00", va="center", ha="left", fontsize=FS, color=INK2, weight="bold")
            continue
        ax2.plot([sd, sd], [i - H / 2, i + H / 2 + 0.06], color=INK, lw=2.6, zorder=3)   # not into the row label
        g = sd * (1 + gate35 / 100)
        ax2.plot([g, g], [i - H / 2, i + H / 2 + 0.06], color=RED, lw=2.6, ls=(0, (2, 1.5)), zorder=3)
        val = f"{bs:.3f} = seed" if abs(bs - sd) < 5e-5 else f"{bs:.3f}, seed {sd:.3f}"
        ax2.text(g + 0.025, i, val, va="center", ha="left", fontsize=FS, color=INK2, weight="bold")
    ax2.set_ylim(len(labs) + 0.3, -2.05)
    ax2.set_xlim(0, 1.25)
    ax2.set_yticks([])
    ax2.spines["left"].set_visible(False)
    ax2.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
    ax2.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax2.tick_params(labelsize=FS)
    ax2.grid(axis="x", color=GRID, zorder=0)
    ax2.set_xlabel("Tokens per four-year $, HGX B300 = 1", fontsize=FS + 1)
    ax2.set_title(f"Fourth search: {n35} of {budget35} proposals", fontsize=FS + 2, weight="bold", color=INK,
                  loc="left", pad=8)
    ax2.text(0.0, -1.42, "newest rules (evaluator v5.4):\nevery score lower than the left", fontsize=FS,
             color=INK2, va="center", ha="left", style="italic", linespacing=1.0)
    ky = len(labs) - 0.25   # key on its own row below the last bar (r18/r19: not on the GDDR7 + LPDDR5X row)
    for x0, col, ls, txt in ((0.02, INK, "-", "seed"), (0.30, RED, (0, (2, 1.5)), f"+{gate35} % gate")):
        ax2.plot([x0, x0], [ky - 0.22, ky + 0.22], color=col, lw=2.6, ls=ls, zorder=3, clip_on=False)
        ax2.text(x0 + 0.025, ky, txt, va="center", ha="left", fontsize=FS, color=INK)
    save(fig, "fig_search_history", tight=False)
    return dict(p05=p05[-1], p10=p10[-1], p14=p14[-1], surv=surv, gddr=gddr, end05=end05, end10=end10,
                n10=n10, n05=n05, exp35=[(r[0], r[2], r[3]) for r in isl], n35=n35)


# ------------------------------------------------------------------------------------------------ feasibility bars
def r3(v):
    """Round half up to 3 decimals (0.3115 -> 0.312, as INVENTORY quotes it)."""
    return f"{math.floor(v * 1000 + 0.5) / 1000:.3f}"


def fig_search_feasibility():
    as_run = load("EXP14/analysis.json")["verdict"]
    a = v42()
    surv = load("EXP14/s3_best_survivor.json")
    gd = load("EXP14/s3_best_gddr7.json")
    reopt = load("S3/reopt_v42/summary.json")["best"]["typical edge"]
    gfam = next(r for r in a["rows"] if r["kind"] == "family" and r["family"] == "gddr7")
    pkg = load("EXP18/package_audit.json")
    typ = next(d for d in pkg["density_cases"] if d["density_tbps_per_mm"] == 0.9)
    ceil = surv["design"]["device"]["d2d_tbps_per_mm"]
    n_dies = next(r for r in a["rejected"] if r["as_run_score"] == as_run["best"])["design"]["units_per_chip"]
    c29 = load("EXP29/analysis.json")["best_custom_v5"]            # evaluator v5: package review corrections as rules
    c30 = load("EXP30/analysis.json")["best_by_split"]["2x2"]       # evaluator v5.1: logic split into 2x2 chiplets
    # (label, value, held-out, note, kind)
    # 15 Dec: labels and notes shortened so the figure fits 12.5 in at 24 pt (shown 1010 px wide; 24 pt = 27 px)
    rows = [
        ("HGX B300 (= 1)", 1.0, None, "8 GPUs, same four workloads", "b300"),
        ("Third search, as run", as_run["best"], None, f"{n_dies} dies: beyond link reach", "fail"),
        ("Re-scored, old rules", a["verdict"]["best"], a["verdict"]["best_heldout"], "now infeasible", "old"),
        ("… with design cost", surv["nre"]["NRE mid $330M"]["5,000 boxes"], None, "5,000 boxes (= one-die row)",
         "light"),
        ("… at typical links", 0.0, None,
         f"{typ['logic_mm2']:,.0f} mm² logic die > {typ['logic_cap_mm2']:g} mm²", "zero"),
        ("Custom die, typical links", reopt["score"], None, "old rules; best of a fixed grid", "old"),
        ("Package rules, one die", c29["score"]["combined_score"], c29["heldout_workloads"],
         f"{c29['design']['units_per_chip']} dies × {c29['design']['chips']} chips", "search"),
        ("Package rules, 2×2 chiplets", c30["score"]["combined_score"], c30["heldout_workloads"],
         f"{c30['point']['units']} dies × {c30['point']['chips']} chips", "search"),
        ("GDDR7 chassis", gfam["search"], gfam["heldout_workloads"], "typical inputs", "gddr"),
        ("Two memory types", a["verdict"]["second_memory"]["best_two"], None, "custom die + GDDR7", "grey"),
    ]
    close(as_run["best"], 0.903, 0.0005, "as-run leader")
    close(n_dies, 54, 0, "as-run leader dies per chip")
    close(rows[2][1], 0.739, 0.0005, "survivor")
    close(rows[2][2], 0.713, 0.0005, "survivor held out")
    close(rows[3][1], 0.593, 0.0005, "survivor with NRE")
    close(typ["logic_mm2"], 1053, 1, "typical-edge logic die")
    close(rows[5][1], 0.416, 0.0005, "typical custom die grid")
    close(rows[6][1], 0.593, 0.0006, "package rules, one die")
    close(rows[6][2], 0.544, 0.0006, "package rules, one die held out")
    close(rows[7][1], 0.645, 0.0006, "package rules, 2x2")
    close(rows[7][2], 0.594, 0.0006, "package rules, 2x2 held out")
    close(rows[8][1], 0.559, 0.0005, "GDDR7")
    close(rows[8][2], 0.523, 0.0005, "GDDR7 held out")
    close(rows[9][1], 0.312, 0.0006, "two memories")
    close(surv["score"]["combined_score"], rows[2][1], 1e-4, "survivor file vs analysis")
    close(gd["score"]["combined_score"], rows[8][1], 1e-4, "GDDR7 file vs analysis")

    apply()
    FS = 24                               # 24 pt = 27 px on the slide (12.5 in shown 1010 px wide)
    fig = plt.figure(figsize=(12.5, 6.1))
    ax = fig.add_axes([0.31, 0.135, 0.685, 0.85])
    n = len(rows)
    ys = np.arange(n)
    colour = dict(b300=ORANGE, fail=RED, search=VIOLET, old=VIOLET, light=VIOLET, zero=RED, gddr=BLUE, grey=MUTED)
    bg = dict(facecolor=SURFACE, edgecolor="none", pad=1)
    ax.axvline(1.0, color=INK2, lw=1.6, ls=(0, (4, 3)), zorder=1)
    for yv, (name, v, h, note, kind) in zip(ys, rows):
        c = colour[kind]
        if kind == "fail":
            ax.barh(yv, v, height=0.64, facecolor="none", edgecolor=RED, hatch="///", lw=2.4, zorder=2)
        elif kind != "zero":
            ax.barh(yv, v, height=0.64, color=c, alpha={"light": 0.25, "old": 0.45}.get(kind, 1.0), zorder=2)
        if h:
            ax.plot([h], [yv], marker="D", ms=11, color="white", mec=INK, mew=2.0, zorder=5)
        val = "0" if kind == "zero" else ("1" if kind == "b300" else r3(v))
        if kind == "b300":
            pass                          # its value is the axis unit; the name says "= 1"
        elif kind == "fail":
            note = f"{val} · {note}"      # value goes in the notes column, clear of the bar and the parity line
        else:
            ax.text(v + 0.012, yv, val, va="center", fontsize=FS, zorder=4, color=RED if kind == "zero" else INK,
                    weight="bold", bbox=bg)
        if h:
            note = f"held out {r3(h)} · {note}"
        ax.text(1.09, yv, note, va="center", fontsize=FS, color=RED if kind in ("fail", "zero") else INK2, zorder=4,
                weight="bold" if kind == "fail" else "normal")
    ax.set_yticks(ys, [r[0] for r in rows])
    ax.tick_params(axis="y", length=0, labelsize=FS, labelcolor=INK, pad=4)
    ax.set_ylim(n - 0.5, -0.55)
    ax.set_xlim(0, 3.3)
    ax.set_xticks([0, 0.5, 1.0])
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.spines["bottom"].set_bounds(0, 1.0)
    ax.grid(axis="x", color=GRID)
    for gl in ax.get_xgridlines():
        gl.set_zorder(0)
    ax.tick_params(axis="x", labelsize=FS, pad=3)
    fig.text(0.295, 0.005, "tokens per four-year $\n(HGX B300 = 1)", fontsize=FS, color=INK, ha="right", va="bottom",
             linespacing=1.05)
    fig.text(0.31 + 0.685 * 1.09 / 3.3, 0.03, "◇ held-out workloads", fontsize=FS, color=INK, ha="left", va="bottom")
    # fail loudly if any text runs off the figure
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    W = fig.get_figwidth() * fig.dpi
    for t in ax.texts + fig.texts + ax.get_yticklabels():
        e = t.get_window_extent(rend)
        assert e.x0 >= 2 and e.x1 <= W - 2, (t.get_text(), e.x0, e.x1, W)
    save(fig, "fig_search_feasibility", tight=False)


# ------------------------------------------------------------------------------------------------ design map
FAMILY = OrderedDict([
    ("custom", ("Custom DRAM die", VIOLET)),
    ("gddr7", ("GDDR7", BLUE)),
    ("two", ("Two memory types", MUTED)),
])


def program_family(code):
    mems = re.findall(r'"memory":\s*"(\w+)"', code)
    if len(mems) > 1 or "second_memory" in code:
        return "two"
    return "custom" if mems and mems[0] == "custom_dram" else "gddr7" if mems and mems[0] == "gddr7" else "other"


def by_id_score(progs, d):
    """As-run score of the program whose metrics are d (for the ring size)."""
    return next(p["metrics"]["combined_score"] for p in progs
                if p["metrics"].get("capacity_tb") == d["capacity_tb"] and p["metrics"].get("usd_per_gbs") ==
                d["usd_per_gbs"])


def fig_search_map():
    progdir = RES / "EXP14/openevolve/checkpoints/checkpoint_600/programs"
    progs = [json.loads(p.read_text()) for p in sorted(progdir.glob("*.json"))]
    close(len(progs), 131, 0, "checkpoint_600 programs")
    a = v42()
    rejected = {r["id"] for r in a["rejected"]}
    top_ids = {r["program_id"]: r["search"] for r in a["rows"] if "program_id" in r}
    pts = {}
    for p in progs:
        m = p["metrics"]
        if not m.get("combined_score") or not m.get("capacity_tb"):
            continue
        fam = program_family(p["code"])
        assert fam != "other", p["id"]
        key = (fam, m["capacity_tb"], m["usd_per_gbs"])
        rec = pts.setdefault(key, dict(score=0, rejected=True, v42=None))
        rec["score"] = max(rec["score"], m["combined_score"])
        rec["rejected"] = rec["rejected"] and p["id"] in rejected
        if p["id"] in top_ids:
            rec["v42"] = top_ids[p["id"]]
    # the two survivors, at their as-run position (the map plots as-run metrics) with their v4.2 score
    by_id = {p["id"]: p["metrics"] for p in progs}
    srow = next(r for r in a["rows"] if r["name"].startswith("top1"))
    grow = next(r for r in a["rows"] if r["kind"] == "family" and r["family"] == "gddr7")
    surv = dict(by_id[srow["program_id"]], combined_score=srow["search"])
    gd = dict(by_id[grow["program_id"]], combined_score=grow["search"])
    close(surv["combined_score"], 0.739, 0.0005, "survivor v4.2")
    close(gd["combined_score"], 0.559, 0.0005, "GDDR7 v4.2")
    trow = next(r for r in a["rows"] if r["kind"] == "family" and r["family"] == a["verdict"]["second_memory"]
                ["best_two_family"])
    two = dict(by_id[trow["program_id"]], combined_score=trow["search"])
    close(two["combined_score"], 0.312, 0.001, "two-memory best v4.2")
    close(a["verdict"]["second_memory"]["best_two"], two["combined_score"], 1e-4, "best_two vs family row")
    msize = lambda sc: 140 + 1100 * sc ** 2   # floor 140 pt² = 11.8 pt ≈ 16 px on the slide

    apply()
    fig, ax = plt.subplots(figsize=(17, 6.2))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(color=GRID, which="major")
    for (fam, cap, upg), r in sorted(pts.items(), key=lambda kv: kv[1]["score"]):
        name, c = FAMILY[fam]
        size = msize(r["score"])
        if r["rejected"]:
            ax.scatter(cap, upg, s=size, facecolor="none", edgecolor=c, linewidth=2.0, alpha=0.8, zorder=3)
            ax.scatter(cap, upg, s=size * 0.35, marker="x", color=RED, linewidth=2.4, zorder=4)
        else:
            ax.scatter(cap, upg, s=size, color=c, edgecolor="white", linewidth=1.8, alpha=0.9, zorder=5)
    # ring and name the labelled designs (best custom die, best GDDR7, best two-memory)
    for d, c in ((surv, VIOLET), (gd, BLUE), (two, INK2)):
        ax.scatter(d["capacity_tb"], d["usd_per_gbs"], s=max(1100, 2.2 * msize(by_id_score(progs, d))),
                   facecolor="none", edgecolor=c, linewidth=3.2, zorder=7)
    ax.annotate(f"{two['combined_score']:.2f}× (best two-memory design)", xy=(two["capacity_tb"], two["usd_per_gbs"]),
                xytext=(2.88, 1.58), fontsize=24, color=INK2, weight="bold", ha="left", va="center",
                bbox=dict(fc=SURFACE, ec="none", pad=1),
                arrowprops=dict(arrowstyle="-", color=INK2, lw=2, shrinkB=17))
    ax.annotate(f"best after re-score: {surv['combined_score']:.3f}\n(custom die, ceiling links)",
                xy=(surv["capacity_tb"], surv["usd_per_gbs"]), xytext=(0.9, 1.45), fontsize=24, color=VIOLET,
                weight="bold", ha="left", va="center",
                arrowprops=dict(arrowstyle="-", color=VIOLET, lw=2, shrinkB=19))
    ax.annotate(f"GDDR7: {gd['combined_score']:.3f}", xy=(gd["capacity_tb"], gd["usd_per_gbs"]),
                xytext=(2.36, 2.93), fontsize=24, color=BLUE, weight="bold", ha="left", va="center",
                bbox=dict(fc=SURFACE, ec="none", pad=1),
                arrowprops=dict(arrowstyle="-", color=BLUE, lw=2, shrinkB=19))
    ax.set_xlim(0.8, 5.0)
    ax.set_ylim(1.3, 8.0)
    ax.xaxis.set_major_locator(FixedLocator([1, 1.5, 2, 3, 4]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_locator(FixedLocator([1.5, 2, 3, 4, 6, 8]))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:g}"))
    ax.set_xlabel("Memory capacity per chassis, TB (log scale)")
    ax.set_ylabel("Chassis $ per GB/s\n(log scale)", linespacing=1.1)
    # direct legend, top right
    handles = [Line2D([], [], marker="o", ls="", ms=17, color=c, mec="white", label=n) for n, c in FAMILY.values()]
    handles.append(Line2D([], [], marker="x", ls="", ms=15, mew=2.6, color=RED, label="rejected by corrected rules"))
    handles.append(Line2D([], [], marker="o", ls="", ms=22, mfc="none", mec=INK2, mew=3, label="ring: labelled best, "
                          "score after re-score"))
    ax.legend(handles=handles, loc="upper left", fontsize=24, handletextpad=0.3, borderaxespad=0.2,
              labelspacing=0.35)
    ax.text(0.99, 0.97, "dot area: score as run\n(tokens per four-year $ ÷ B300)", transform=ax.transAxes,
            ha="right", va="top", fontsize=24, color=INK2)
    for xk, sc in ((0.745, 0.3), (0.835, 0.5), (0.935, 0.75)):   # size key
        ax.scatter([xk], [0.69], s=msize(sc), color=MUTED, edgecolor="white", linewidth=1.8, transform=ax.transAxes,
                   zorder=6, clip_on=False)
        ax.text(xk + 0.012 + 0.0004 * msize(sc) ** 0.5 * 2, 0.69, f"{sc:g}×", transform=ax.transAxes, va="center",
                ha="left", fontsize=24, color=INK2)
    save(fig, "fig_search_map")
    fams = {}
    for (fam, *_), r in pts.items():
        fams.setdefault(fam, [0, 0])
        fams[fam][0] += 1
        fams[fam][1] += r["rejected"]
    return dict(distinct=len(pts), families=fams)


# ------------------------------------------------------------------------------------------------ package audit
def fig_package_edge():
    pkg = load("EXP18/package_audit.json")
    cases = pkg["density_cases"]
    typ = next(d for d in cases if d["density_tbps_per_mm"] == 0.9)
    have_sq = typ["edge_at_logic_cap_mm"]
    have_rect = pkg["reticle_shape_sensitivity"]["usable_mm"]
    need = pkg["reticle_shape_sensitivity"]["required_typical_edge_mm"]
    breakeven = typ["min_density_at_logic_cap_tbps_per_mm"]
    close(typ["edge_mm"], 110.32, 0.01, "edge needed at 0.9")
    close(need, 110.32, 0.01, "edge needed (reticle block)")
    close(have_sq, 96.17, 0.01, "edge available, square 800 mm²")
    close(have_rect, 97.31, 0.01, "edge available, best rectangle")
    close(breakeven, 1.044, 0.001, "break-even density")
    close(typ["logic_mm2"], 1052.8, 0.1, "perimeter-implied area at 0.9")
    serdes = typ["serdes_edge_mm"]
    # needed edge as a function of density: memory edge ∝ 1/density, plus the fixed SerDes edge
    mem_tbps = (typ["edge_mm"] - serdes) * typ["density_tbps_per_mm"]
    dens = np.linspace(0.8, 1.9, 200)

    apply()
    fig, ax = plt.subplots(figsize=(9.5, 6.4))
    ax.grid(color=GRID)
    ax.fill_between(dens, mem_tbps / dens + serdes, have_sq, where=mem_tbps / dens + serdes > have_sq, color=RED,
                    alpha=0.10, lw=0)
    ax.plot(dens, mem_tbps / dens + serdes, color=VIOLET, lw=3.6)
    ax.axhline(have_sq, color=INK2, lw=2.6)
    ax.text(1.9, have_sq + 1.5, f"edge of an 800 mm² die: {have_sq:.1f} mm\n(best rectangle {have_rect:.1f} mm)", ha="right", va="bottom", fontsize=24,
            color=INK2)
    for d in cases:
        if d["density_tbps_per_mm"] == 0.896:
            continue
        ok = d["score"]["combined_score"] > 0
        c = VIOLET if ok else RED
        ax.plot(d["density_tbps_per_mm"], d["edge_mm"], "o", ms=17, color=c, mec="white", mew=2, zorder=5)
    ax.annotate(f"typical 0.9: needs {typ['edge_mm']:.1f} mm\n→ die must grow to {typ['logic_mm2']:,.0f} mm²",
                xy=(0.9, typ["edge_mm"]), xytext=(0.98, 121), fontsize=24, color=RED, weight="bold",
                ha="left", va="center", arrowprops=dict(arrowstyle="-", color=RED, lw=2))
    sc = {round(d["density_tbps_per_mm"], 3): d["score"]["combined_score"] for d in cases}
    ax.text(1.22, 86.5, f"1.2: {sc[1.2]:.3f}×", ha="left", va="bottom", fontsize=24, color=VIOLET)
    ax.text(1.07, 71, f"1.34: {sc[1.344]:.3f}×", ha="left", va="top", fontsize=24, color=VIOLET)
    ax.text(1.79, 59.4 + 5, f"ceiling 1.79:\n{sc[1.79]:.3f}×", ha="center", va="bottom", fontsize=24, color=VIOLET)
    ax.axvline(breakeven, color=INK2, lw=1.8, ls=(0, (3, 3)), ymax=0.56)
    ax.text(breakeven - 0.02, 64, f"break-even\n{breakeven:.2f}", fontsize=24, color=INK2, va="center", ha="right")
    ax.set_xlim(0.8, 1.9)
    ax.set_ylim(50, 130)
    ax.set_xlabel("Die-to-die link density, Tb/s per mm of edge")
    ax.set_ylabel("Logic-die edge needed, mm")
    save(fig, "fig_package_edge")
    return dict(need=typ["edge_mm"], have_sq=have_sq, have_rect=have_rect, breakeven=breakeven)


def orient(side, x, y):
    return {"north": (x, y), "south": (x, -y), "east": (y, x), "west": (-y, x)}[side]


def fig_package_layout():
    pkg = load("EXP18/package_audit.json")
    g = pkg["x32_footprint"]["geometry"]
    asg = g["illustrative_assignment"]
    hl, hp = g["logic_side_mm"] / 2, g["model_package_side_mm"] / 2
    w, dpt = g["dram_tangential_mm"], g["dram_radial_mm"]
    longest = max(s["worst_centreline_mm"] for s in asg.values())
    n_dies = sum(len(s["routes"]) for s in asg.values())
    slots = g["geometric_slot_sensitivity"][0]
    close(longest, 24.60, 0.005, "longest centreline")
    close(n_dies, 48, 0, "DRAM dies placed")
    close(slots["total_slots"], 50, 0, "slots")
    close(pkg["x32_footprint"]["logic_mm2"], 681.1, 0.1, "x32 logic area")

    apply()
    fig = plt.figure(figsize=(7.6, 6.4))
    ax = fig.add_axes([0.0, 0.0, 0.62, 1.0])
    ax.add_patch(Rectangle((-hp, -hp), 2 * hp, 2 * hp, fill=False, edgecolor=INK2, lw=2))
    ax.add_patch(Rectangle((-hl, -hl), 2 * hl, 2 * hl, facecolor=VIOLET, edgecolor="none"))
    for side, data in asg.items():
        for r in data["routes"]:
            x, rad, port = r["x_mm"], r["radial_mm"], r["port_mm"]
            y = hl + rad
            p1, p2 = orient(side, x - w / 2, y), orient(side, x + w / 2, y + dpt)
            xy = tuple(min(a, b) for a, b in zip(p1, p2))
            outer = r["ring"] >= 1
            ax.add_patch(Rectangle(xy, abs(p1[0] - p2[0]), abs(p1[1] - p2[1]), facecolor=BLUE_L if not outer else
                                   "#e3ecf8", edgecolor=BLUE, lw=1.1, zorder=1))
            diag = min(rad, abs(x - port))
            corner = (port + math.copysign(diag, x - port), hl + diag)
            pts = [orient(side, *p) for p in ((port, hl), corner, (x, y))]
            hi = math.isclose(r["centreline_mm"], longest)
            ax.plot(*zip(*pts), color=RED if hi else INK2, lw=3.6 if hi else 0.9, alpha=1 if hi else 0.45,
                    zorder=4 if hi else 2)
    ax.text(0, 0, "logic\ndie", color="white", weight="bold", ha="center", va="center", fontsize=24)
    lim = hp + 1.5
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    ax.set_aspect("equal")
    ax.axis("off")
    # side notes
    tx = fig.add_axes([0.63, 0.0, 0.37, 1.0])
    tx.axis("off")
    notes = [
        (BLUE, f"{n_dies} DRAM dies,\ntwo rings\n({slots['inner_slots']} + {slots['outer_slots']} slots)"),
        (RED, f"longest route\n{longest:.2f} mm:\npasses old\n{g['channel_reach_mm']:g} mm reach,\nfails 21.92 mm\nrule (exp. 29)"),
        (INK2, f"package {2 * hp:.1f} mm\na side; earlier\nsearch layout,\n32 GT/s links"),
    ]
    y = 0.93
    for c, s in notes:
        tx.text(0.02, y, s, color=c, fontsize=24, va="top", ha="left", weight="bold", linespacing=1.15,
                transform=tx.transAxes)
        y -= 0.063 * (s.count("\n") + 1) + 0.05
    save(fig, "fig_package_layout", tight=False)
    return dict(longest=longest, n=n_dies)


FIGS = OrderedDict([("loop", fig_search_loop), ("history", fig_search_history),
                    ("feasibility", fig_search_feasibility), ("map", fig_search_map), ("edge", fig_package_edge),
                    ("layout", fig_package_layout)])

if __name__ == "__main__":
    for k in sys.argv[1:] or FIGS:
        out = FIGS[k]()
        if out:
            print(k, out)

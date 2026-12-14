"""Family A figures (opening + question) for the decode chassis Slides deck.

  fig_answer               slide answer      dot-and-range chart, one row per reading, log ratio axis
  fig_answer_bars          slide answer      current basis only (r37): search designs, real traffic, speculation, per four-year $, B300 = 1
  fig_decode_anatomy       slide question    one decode step (bytes, FLOP, tokens) + roofline with knees
  fig_step_breakdown       slide step_time   modelled HGX B300 step at the measured 47 tok/s/user point
  fig_capacity_bandwidth   slide bandwidth   capacity vs bandwidth, lines of equal whole-memory read time
  fig_cost_per_bw          slide gddr7       chip-level $ per GB/s by memory type + best chassis ratio
  fig_chassis_diagram      slide chassis     block diagram of the best hand-designed chassis

Every plotted number is read from a file under ~/decode-chassis (results/, data/, experiments/) or computed from the
project's own model code; key values are asserted against INVENTORY.md / the orchestrator's brief (2-3 significant
figures) and the script stops on a mismatch. Result files are opened read-only.

Usage: cd /Users/kamil/decode-chassis/deck_figs && nice -n 10 python3 -B fam_a.py [fig_name ...]   (default: all)
"""
import csv
import json
import re
import sys

import matplotlib.patheffects as pe
import numpy as np
import yaml
from matplotlib.patches import FancyBboxPatch, Rectangle
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from style import (AMBER, HBM, HBM_L, BLUE, BLUE_L, GRID, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, RED, REPO, RES, SURFACE,
                   TEAL, VIOLET, apply, save)
import matplotlib.pyplot as plt

sys.path.insert(0, str(REPO))


def load(rel):
    return json.loads((RES / rel).read_text())


def check(name, got, want, tol=0.006):
    """Fail loudly when a file value disagrees with the value INVENTORY / the brief quotes (rounded)."""
    if abs(got - want) > tol * max(1.0, abs(want)) and abs(got - want) > tol:
        raise SystemExit(f"ASSERT FAILED {name}: file gives {got!r}, inventory says {want!r}")


def xfmt(v, _=None):
    return f"{v:g}×"


# ----------------------------------------------------------------------------------------------------------------
# Shared data: the central EXP06 case (DeepSeek-R1 FP4, 35 tok/s/user, GPU-equal overheads)
# ----------------------------------------------------------------------------------------------------------------
def central_case():
    c = load("EXP06/run/cases/deepseek_v3_fp4_35_gpu_equal_overheads.json")
    assert c["setting"] == "gpu_equal_overheads" and c["tok_s_user"] == 35 and c["model"] == "deepseek_v3"
    return c


def exp06_row(setting, u=35, model="deepseek_v3"):
    with open(RES / "EXP06/run/analysis.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["model"] == model and r["setting"] == setting
                and int(r["tok_s_user"]) == u]
    assert len(rows) == 1, (setting, u, len(rows))
    return {k: (float(v) if re.fullmatch(r"-?[\d.]+(e-?\d+)?", v or "") else v) for k, v in rows[0].items()}


# ----------------------------------------------------------------------------------------------------------------
# fig_answer
# ----------------------------------------------------------------------------------------------------------------
def answer_rows():
    r1 = exp06_row("gpu_equal_overheads")
    check("R1 central per purchase $", r1["per_usd"], 1.01, 0.01)
    check("R1 central throughput", r1["throughput"], 0.33, 0.01)
    check("R1 shared error per purchase $", r1["symmetric_per_usd"], 1.57)
    check("R1 shared error throughput", r1["symmetric_throughput"], 0.51)
    check("R1 central per four-year $", r1["four_year"], 0.77, 0.01)

    e7 = load("EXP07/analysis.json")
    launch_lo = next(r for r in e7["part_a"] if r["setting"] == "gpu_equal_overheads" and r["eta_attn"] == 0.078)
    check("R1 launch-day low", launch_lo["per_usd"], 0.45, 0.01)
    # The upper end of the launch-day range (L40S plain kernel at chassis batches, eta 0.201) is only in the note's
    # review table (not on the part_a grid), so it is parsed from experiments/EXP07_mla_kernel_maturity.md.
    note7 = (REPO / "experiments/EXP07_mla_kernel_maturity.md").read_text()
    m = re.search(r"L40S, our plain kernel at chassis batches \| 0\.201 \| ([\d.]+)×", note7)
    launch_hi = float(m.group(1))
    check("R1 launch-day high", launch_hi, 0.78)

    # (The serving-replay row was dropped on orchestrator review: its factors come from a no-MTP replay of a
    # different design, so multiplying them onto the MTP central ratio mixes settings; serving has its own slide.)

    e8 = [r for r in load("EXP08/summary.json")
          if r["model"] == "deepseek_v32" and r["isl"] == 131072 and r["u"] == 35 and r["setting"] == "gpu_equal_overheads"]
    assert len(e8) == 1
    v32_p = e8[0]["per_usd"]
    check("V3.2 128k per purchase $", v32_p, 1.30)
    check("V3.2 128k throughput", e8[0]["throughput"], 0.47)

    e9 = [r for r in load("EXP09/analysis.json")["rows"] if r["isl"] == 131072 and r["setting"] == "gpu_equal_overheads"]
    v32_4y = e9[0]["dram_only_4yr"]
    check("V3.2 128k per four-year $", v32_4y, 1.03)
    tier = [r["tiers"][r["best_tier"]]["ratio_4yr"] for r in e9]
    check("NAND tier low", min(tier), 0.436)
    check("NAND tier high", max(tier), 0.639)
    for r in e9:   # ratio_4yr is chassis-with-tier ÷ B300 per four-year $; gain_4yr is that ÷ the DRAM-only chassis
        t = r["tiers"][r["best_tier"]]
        check("tier ratio is vs B300", t["ratio_4yr"] / r["dram_only_4yr"], t["gain_4yr"], 0.01)

    bw = {r["scenario"]: r["result"] for r in load("EXP16/bandwidth_sensitivity.json")["rows"]}
    stress = (bw["observed_low"]["four_year"], bw["observed_high"]["four_year"])
    unstressed = bw["reference"]["four_year"]
    check("H100 stress low", stress[0], 0.23, 0.02)
    check("H100 stress high", stress[1], 0.40, 0.01)
    check("H100 stress unstressed", unstressed, 0.71, 0.01)

    s = load("EXP14/s3_best_survivor.json")
    a18 = load("EXP18/package_audit.json")
    srch = s["score"]["combined_score"]
    srch_ho = a18["survivor"]["heldout_workloads"]["combined_score"]
    srch_nre = s["nre"]["NRE mid $330M"]["5,000 boxes"]
    check("search best", srch, 0.739)
    check("search held-out", srch_ho, 0.713)
    check("search with mid NRE 5k", srch_nre, 0.593)
    assert a18["survivor"]["score"]["combined_score"] == srch
    typ = next(d for d in a18["density_cases"] if d["density_tbps_per_mm"] == 0.9)
    assert typ["score"]["combined_score"] == 0.0 and "800 mm2" in typ["score"]["error"]  # fails package test
    # Best design at typical link density: the GDDR7 family best under evaluator v4.2 (addendum §3 item 1).
    # Experiment 29 (evaluator v5, package review corrections C1-C6 as scoring rules) supersedes the archived survivor
    # as the current custom-memory standing: best custom design of the preregistered grid, typical link density.
    e29 = load("EXP29/analysis.json")
    bc = e29["best_custom_v5"]
    c29 = (bc["nre"]["NRE mid $330M"]["5,000 boxes"], bc["heldout_workloads"], bc["score"]["combined_score"])
    check("EXP29 best custom", c29[2], 0.593)
    check("EXP29 best custom held-out", c29[1], 0.544)
    check("EXP29 best custom mid NRE 5k", c29[0], 0.501)
    check("EXP29 GDDR7 leader unchanged", e29["gddr7_leader"]["score"]["combined_score"], 0.559)
    assert e29["named_designs"]["survivor_48x13"]["score"] == 0.0
    # Experiment 30 (evaluator v5.1): logic may split into chiplets; the 2x2 split is the current custom-memory best.
    b30 = load("EXP30/analysis.json")["best_by_split"]["2x2"]
    c30 = (b30["nre"]["NRE mid $330M"]["5,000 boxes"], b30["heldout_workloads"], b30["score"]["combined_score"])
    check("EXP30 2x2 best", c30[2], 0.645)
    check("EXP30 2x2 held-out", c30[1], 0.594)
    check("EXP30 2x2 mid NRE 5k", c30[0], 0.544)
    check("EXP30 one die equals EXP29", load("EXP30/analysis.json")["best_by_split"]["1x1"]["score"]["combined_score"], c29[2], 0.0005)
    g7 = next(r for r in load("EXP14/analysis_v42.json")["rows"] if r["kind"] == "family" and r["family"] == "gddr7")
    check("search GDDR7 typical", g7["search"], 0.559)
    check("search GDDR7 held-out", g7["heldout_workloads"], 0.523)
    g7_nre = e29["gddr7_leader"]["nre"]["NRE mid $200M"]["5,000 boxes"]   # GDDR7 leader with mid design cost, 5,000 chassis
    check("GDDR7 leader mid NRE 5k", g7_nre, 0.474)
    # Experiment 31 (serving check): score x slowest-attention-group factor on DeepSeek-R1 traces [sim, AISim]
    e31 = load("EXP31/analysis.json")["rows"]
    c31, g31 = e31["custom_2x2_48x16"]["corrected"], e31["gddr7_leader"]["corrected"]
    check("EXP31 2x2 corrected", c31, 0.322)
    check("EXP31 GDDR7 corrected", g31, 0.361)
    check("EXP31 2x2 score is EXP30", e31["custom_2x2_48x16"]["score"], c30[2], 0.0005)
    l31 = load("EXP31/layouts.json")   # post hoc: best layout with the busiest group charged
    c31b, g31b = l31["custom_2x2_48x16"]["corrected_best_layout"], l31["gddr7_leader"]["corrected_best_layout"]
    check("EXP31 2x2 best layout", c31b, 0.571)
    check("EXP31 GDDR7 best layout", g31b, 0.582)

    # Split decode, experts on a GDDR7 chassis beside a B300 that keeps attention; ratio = (B300 + expert chassis) ÷
    # B300 alone per four-year $, DeepSeek-R1 8k, 35 tok/s per user. Experiment 22 (robustness audit) supersedes the
    # EXP21 row: corrected central, serial batches (no ping-pong overlap) and the combined adversarial stress, each the
    # best re-optimised design (best_ratio_4yr). The preregistered admission bar is audit.json admission_ratio (1.10).
    a22 = load("EXP22/audit.json")
    w22 = next(w for w in a22["workloads"] if w["model"] == "deepseek_v3" and w["isl"] == 8192)
    assert a22["target_tok_s_per_user"] == 35 and a22["workloads_passing_admission"] == 0
    st = w22["settings"]
    split = (st["adv22"]["best_ratio_4yr"], st["s1_no_pingpong"]["best_ratio_4yr"], st["central22"]["best_ratio_4yr"])
    bar22 = a22["admission_ratio"]
    check("EXP22 combined stress", split[0], 0.659, 0.005)
    check("EXP22 serial batches", split[1], 0.843, 0.005)
    check("EXP22 corrected central", split[2], 1.230, 0.005)
    check("EXP22 admission bar", bar22, 1.10, 0.001)

    P, F = "per purchase $", "per four-year $"
    # (label, metric, kind, values, colour, value text)
    return [
        ("DeepSeek-R1 central", P, "dot", [r1["per_usd"]], BLUE, f"{r1['per_usd']:.2f}× ({r1['throughput']:.2f}×)"),
        ("R1, GPU speed-up shared", P, "dot", [r1["symmetric_per_usd"]], BLUE,
         f"{r1['symmetric_per_usd']:.2f}× ({r1['symmetric_throughput']:.2f}×)"),
        ("R1, launch-day attention", P, "range", [launch_lo["per_usd"], launch_hi], BLUE,
         f"{launch_lo['per_usd']:.2f}–{launch_hi:.2f}×"),
        ("V3.2, 128k context", P, "dot", [v32_p], BLUE, f"{v32_p:.2f}× ({e8[0]['throughput']:.2f}×)"),
        ("DeepSeek-R1 central", F, "dot", [r1["four_year"]], BLUE, f"{r1['four_year']:.2f}×"),
        ("R1 reference setting,\nH100-measured bandwidth", F, "stress", [stress[0], stress[1], unstressed], BLUE,
         f"{stress[0]:.2f}–{stress[1]:.2f}× (was {unstressed:.2f}×)"),
        ("V3.2, 128k context", F, "dot", [v32_4y], BLUE, f"{v32_4y:.2f}×"),
        ("V3.2 128k, NAND tier", F, "range", [min(tier), max(tier)], TEAL, f"{min(tier):.2f}–{max(tier):.2f}×"),
        ("Search, custom memory,\nsplit logic (package rules)", F, "search", list(c30) + [(c31, c31b)], VIOLET,
         f"{c30[2]:.2f}×; real traffic {c31:.2f}–{c31b:.2f}×\n({c30[1]:.2f}× held out, {c30[0]:.2f}× design cost)"),
        ("Search, GDDR7", F, "search", [g7_nre, g7["heldout_workloads"], g7["search"], (g31, g31b)],
         BLUE, f"{g7['search']:.2f}×; real traffic {g31:.2f}–{g31b:.2f}×\n({g7['heldout_workloads']:.2f}× held out, {g7_nre:.2f}× design cost)"),
        ("R1, experts beside B300", F, "split", list(split) + [bar22], BLUE,
         f"{split[2]:.2f}× central,\nfailed robustness test"),
    ]


def fig_answer():
    rows = answer_rows()
    apply()
    fig, ax = plt.subplots(figsize=(17, 9.9))
    n = len(rows)
    two = ["\n" in r[0] for r in rows]
    kinds = [r[2] for r in rows]
    yl, cur = [], 0.0
    for i in range(n):  # wider gaps between metric groups and before the different-ratio row; air around two-line labels
        if i:
            gap = 1.12
            if rows[i][1] != rows[i - 1][1]:
                gap += 0.45
            if kinds[i] == "split" or (kinds[i] == "search" and kinds[i - 1] != "search"):
                gap += 1.35
            if two[i] or two[i - 1]:
                gap += 0.55
            if "\n" in rows[i][5] and "\n" in rows[i - 1][5]:   # two two-line value labels in a row
                gap += 0.9
            cur -= gap
        yl.append(cur)
    ys = np.array(yl) - min(yl)
    BG = dict(boxstyle="square,pad=0.25", fc=SURFACE, ec="none")
    for y, (label, metric, kind, v, col, txt) in zip(ys, rows):
        mk = "o" if metric.endswith("purchase $") else "D"
        ms = 330 if mk == "o" else 250
        if kind == "dot":
            ax.scatter(v, [y], s=ms, marker=mk, color=col, zorder=4, edgecolors=SURFACE, linewidths=2.5)
            xr = v[0]
        elif kind == "range":
            ax.plot(v, [y, y], color=col, lw=7, solid_capstyle="round", zorder=3, alpha=0.9)
            ax.scatter(v, [y, y], s=ms * 0.7, marker=mk, color=col, zorder=4, edgecolors=SURFACE, linewidths=2)
            xr = max(v)
        elif kind == "split":
            comb, serial, mid, bar = v
            ax.plot([comb, mid], [y, y], color=col, lw=7, solid_capstyle="round", zorder=3, alpha=0.45)
            ax.scatter([comb, serial], [y, y], s=ms * 0.7, marker=mk, color=RED, zorder=4, edgecolors=SURFACE,
                       linewidths=2)
            ax.scatter([mid], [y], s=ms, marker=mk, color=col, zorder=5, edgecolors=SURFACE, linewidths=2.5)
            ax.plot([bar, bar], [y - 0.42, y + 0.42], color=RED, lw=2.6, ls=(0, (3, 2)), zorder=2)
            ax.text(bar * 1.02, y - 0.45, f"its bar {bar:.2f}×", ha="right", va="top", fontsize=24, color=RED, zorder=6,
                    bbox=BG)
            ax.text(comb / 1.06, y, f"{serial:.2f}× serial batches,\n{comb:.2f}× combined stress", ha="right",
                    va="center", fontsize=24, color=RED, linespacing=1.05, zorder=6, bbox=BG)
            xr = mid
        elif kind == "stress":
            lo, hi, before = v
            ax.plot([hi, before], [y, y], color=MUTED, lw=2, ls=(0, (2, 3)), zorder=2)
            ax.scatter([before], [y], s=ms * 0.8, marker=mk, facecolors=SURFACE, edgecolors=MUTED, linewidths=2.5, zorder=4)
            ax.plot([lo, hi], [y, y], color=col, lw=7, solid_capstyle="round", zorder=3)
            ax.scatter([lo, hi], [y, y], s=ms * 0.7, marker=mk, color=col, zorder=4, edgecolors=SURFACE, linewidths=2)
            xr = before
        elif kind == "search":
            nre, ho, best, (srv_own, srv_best) = v
            ax.scatter([srv_own, srv_best], [y - 0.32, y - 0.32], s=ms * 0.6, marker=mk, color=RED, zorder=4,
                       edgecolors=SURFACE, linewidths=2)
            ax.plot([srv_own, srv_best], [y - 0.32, y - 0.32], color=RED, lw=3, zorder=3)
            ax.plot([nre, best], [y, y], color=col, lw=7, solid_capstyle="round", zorder=3, alpha=0.45)
            ax.scatter([nre], [y], s=ms * 0.55, marker=mk, color=col, alpha=0.55, zorder=4, edgecolors=SURFACE)
            ax.scatter([ho], [y], s=ms * 0.6, marker=mk, facecolors=SURFACE, edgecolors=col, linewidths=2.5, zorder=4)
            ax.scatter([best], [y], s=ms, marker=mk, color=col, zorder=5, edgecolors=SURFACE, linewidths=2.5)
            xr = max(best, srv_best)
        # per-purchase-$ values sit in a fixed column right of the 1.5× support bar so the bar is never covered
        xt = max(1.7, xr * 1.08) if metric.endswith("purchase $") else xr * 1.06
        ax.text(xt, y, txt, va="center", ha="left", fontsize=25, color=INK, zorder=6, bbox=BG, linespacing=1.0)
    ip = [i for i, r in enumerate(rows) if r[1].endswith("purchase $")]
    isp = [i for i, r in enumerate(rows) if r[2] == "split"]
    y_top = ys[0] + 0.75
    y_p0 = ys[max(ip)] - 0.55                       # support bar spans only the per-purchase-$ rows
    y_div = ys[isp[0] - 1] - 0.85                    # divider above the different-ratio row
    ax.plot([1.0, 1.0], [y_div, y_top], color=INK2, lw=2.2, zorder=1)
    ax.plot([1.0, 1.0], [ys[-1] - 1.35, y_div], color=INK2, lw=2.2, zorder=1)
    ax.plot([1.5, 1.5], [y_p0, y_top], color=RED, lw=3.5, ls=(0, (3, 1.6)), zorder=7)
    ax.axhline(y_div, color=MUTED, lw=1.4, zorder=1)
    iss = [i for i, r in enumerate(rows) if r[2] == "search"]
    y_ds = ys[iss[0] - 1] - 0.85                     # divider above the search rows (different workload basis)
    ax.axhline(y_ds, color=MUTED, lw=1.4, zorder=1)
    from matplotlib.transforms import blended_transform_factory
    ax.text(-0.012, y_div - 0.1, "Different ratio: B300 + chassis ÷ B300 alone", ha="right", va="top", fontsize=24,
            color=INK2, style="italic", transform=blended_transform_factory(ax.transAxes, ax.transData), clip_on=False)
    ax.plot([-0.42, 0], [y_div, y_div], color=MUTED, lw=1.4, transform=blended_transform_factory(ax.transAxes,
            ax.transData), clip_on=False)
    ax.text(-0.012, y_ds - 0.1, "Search score: 4-workload mean, reference", ha="right", va="top",
            fontsize=24, color=INK2, style="italic", transform=blended_transform_factory(ax.transAxes, ax.transData),
            clip_on=False)
    ax.plot([-0.42, 0], [y_ds, y_ds], color=MUTED, lw=1.4, transform=blended_transform_factory(ax.transAxes,
            ax.transData), clip_on=False)
    ax.text(0.97, y_top, "parity", ha="right", va="bottom", fontsize=25, color=INK2)
    ax.text(1.55, y_top, "support bar 1.5×\n(purchase \\$ only)", ha="left", va="bottom", fontsize=24, color=RED,
            linespacing=1.0)
    fig.text(0.012, 0.01, "Circles: per purchase \\$ (brackets: throughput per box, chassis ÷ B300); diamonds: per "
             "four-year \\$;\nhollow grey: earlier unstressed value; hollow: held out; faint: with design cost;\n"
             "red: stresses (exp. 22) or real traffic, busiest attention group charged (exp. 31)", ha="left", va="bottom",
             fontsize=24, color=INK2, linespacing=1.05)
    ax.set_xscale("log")
    ax.set_xlim(0.2, 3.5)
    ax.xaxis.set_major_locator(FixedLocator([0.2, 0.3, 0.5, 0.7, 1, 1.5, 2]))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.xaxis.set_major_formatter(FuncFormatter(xfmt))
    ax.set_ylim(ys[-1] - 1.35, y_top + 1.45)
    ax.set_yticks(ys, [f"{lab} · {met}" for lab, met, *_ in rows], fontsize=24, linespacing=1.0)
    ax.tick_params(axis="y", length=0, pad=10)
    for t in ax.get_yticklabels():
        t.set_color(INK)
    ax.grid(axis="x", color=GRID, lw=1, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Tokens/s per \\$ (purchase or four-year: see row),\nchassis ÷ HGX B300, log scale", linespacing=1.05, fontsize=26,
                  labelpad=4)
    fig.subplots_adjust(left=0.425, right=0.975, top=0.975, bottom=0.265)
    return save(fig, "fig_answer", tight=False)


# ----------------------------------------------------------------------------------------------------------------
# fig_answer_bars: the same answer as bars normalised to the HGX B300 = 1 (Kamil's "no ratio axes" rule), with the
# experiment 35 search standing and the experiment 36 real-traffic range of the headline chassis
# ----------------------------------------------------------------------------------------------------------------
def answer_bar_rows():
    r1 = exp06_row("gpu_equal_overheads")
    check("R1 central per purchase $", r1["per_usd"], 1.01, 0.01)
    check("R1 central per four-year $", r1["four_year"], 0.77, 0.01)

    # Experiment 36: the headline chassis replayed on real DeepSeek-R1 traffic [sim, AISim]. Two readings: the pipelined
    # layout keeps its steady-state edge (1.01 x best-layout factor) or only the single-stage layout the simulator runs.
    h36 = load("EXP36/hook.json")
    check("EXP36 headline is EXP06 central", h36["headline_per_purchase_usd"], r1["per_usd"], 0.01)
    rt_hi = h36["headline_per_purchase_usd"] * h36["best_factor"]
    rt_lo = h36["corrected_headline"]
    check("EXP36 real traffic high", rt_hi, 1.11, 0.01)
    check("EXP36 real traffic low", rt_lo, 0.865, 0.005)
    check("EXP36 low = 1.01 x anchor x factor", h36["headline_per_purchase_usd"] * h36["anchor_scale"] * h36["best_factor"],
          rt_lo, 0.01)

    e7 = load("EXP07/analysis.json")
    launch_lo = next(r for r in e7["part_a"] if r["setting"] == "gpu_equal_overheads" and r["eta_attn"] == 0.078)["per_usd"]
    check("R1 launch-day low", launch_lo, 0.45, 0.01)
    note7 = (REPO / "experiments/EXP07_mla_kernel_maturity.md").read_text()   # upper end only in the note's review table
    launch_hi = float(re.search(r"L40S, our plain kernel at chassis batches \| 0\.201 \| ([\d.]+)×", note7).group(1))
    check("R1 launch-day high", launch_hi, 0.78)

    e8 = [r for r in load("EXP08/summary.json")
          if r["model"] == "deepseek_v32" and r["isl"] == 131072 and r["u"] == 35 and r["setting"] == "gpu_equal_overheads"]
    assert len(e8) == 1
    v32_p = e8[0]["per_usd"]
    check("V3.2 128k per purchase $", v32_p, 1.30)

    e9 = [r for r in load("EXP09/analysis.json")["rows"] if r["isl"] == 131072 and r["setting"] == "gpu_equal_overheads"]
    v32_4y = e9[0]["dram_only_4yr"]
    check("V3.2 128k per four-year $", v32_4y, 1.03)
    tier = [r["tiers"][r["best_tier"]]["ratio_4yr"] for r in e9]
    check("NAND tier low", min(tier), 0.436)
    check("NAND tier high", max(tier), 0.639)

    bw = {r["scenario"]: r["result"] for r in load("EXP16/bandwidth_sensitivity.json")["rows"]}
    stress = (bw["observed_low"]["four_year"], bw["observed_high"]["four_year"], bw["reference"]["four_year"])
    check("H100 stress low", stress[0], 0.23, 0.02)
    check("H100 stress high", stress[1], 0.40, 0.01)
    check("H100 stress unstressed", stress[2], 0.71, 0.01)

    # Current search standing (Phase 7 synthesis, 11 Dec): the fifth search's seeds on evaluator v5.7, replayed on real
    # DeepSeek-R1 traffic [sim, AISim hook, corrected_r1]; supersedes the experiment 35 rows (0.58 / 0.48, v5.4).
    rc = load("PHASE7/rack_carryover.json")["designs"]
    hbm3e_r1, fan_r1, g7_r1 = (rc[k]["over_b300_r1_traffic"] for k in ("hbm3e", "gddr7_fanout", "gddr7"))
    check("HBM3E per chip on R1 traffic", hbm3e_r1, 0.661, 0.001)
    check("GDDR7 via chiplets on R1 traffic", fan_r1, 0.550, 0.001)
    check("GDDR7 on the chip on R1 traffic", g7_r1, 0.469, 0.001)
    # Experiment 45 (and its review): the HBM3E design on Qwen3-235B traffic, the two qualified replays, at a seller's
    # margin of 0.5 and 0.65 [sim x model, results/EXP45/review_margin.json].
    mg = load("EXP45/review_margin.json")["by_family"]["hbm3e"]
    q = [k for k in mg["0.5"]["traffic"] if "unqualified" not in k]
    assert sorted(q) == ["bailian_coding_8k", "mooncake_chat"], q
    # Low end from the replay file itself (factor at full precision: 1.0252); review_margin.json rounds it to 1.0249.
    qw = [load("EXP45/hbm3e.json")["corrected_qwen3"], mg["0.5"]["traffic"]["bailian_coding_8k"]]
    q65 = [mg["0.65"]["traffic"][k] for k in q]
    check("Qwen3 HBM3E low at 0.5", min(qw), 1.025, 0.002)
    check("Qwen3 low matches review file", mg["0.5"]["traffic"]["mooncake_chat"], qw[0], 0.001)
    check("Qwen3 HBM3E high at 0.5", max(qw), 1.136, 0.002)
    check("Qwen3 HBM3E high at 0.65", max(q65), 0.948, 0.002)

    # 12 Dec: Qwen3 rows length-matched after the fresh review (results/EXP45/length_rescore.json, 24k-request Bailian
    # chat and coding windows, arm C; vault Decisions 11 Dec 23:33) replace the 8k-basis HBM3E range above.
    lm = load("EXP45/length_rescore.json")["families"]
    ap = load("EXP47/applied.json")["families"]          # EXP47 rule (vault Decisions 11 Dec 23:48)
    q4 = [ap["hbm4"]["bltraceA"]["applied"], ap["hbm4"]["blcoder"]["applied"]]
    q3 = [ap["hbm3e"]["bltraceA"]["applied"], ap["hbm3e"]["blcoder"]["applied"]]
    check("Qwen3 HBM4 chat, applied", q4[0], 1.106, 0.002)
    check("Qwen3 HBM4 coding, applied", q4[1], 1.523, 0.002)
    # 12 Dec 02:40 (EXP53, Fable-reviewed; vault Decisions 12 Dec 02:36): speculative decoding on both sides is primary
    # (R1 rows already had MTP); Qwen-family acceptance 0.6 [model x sim, results/EXP53/qwen3_spec.json].
    qs = load("EXP53/qwen3_spec.json")["families"]
    q4 = [qs["hbm4"]["a0.6|bltraceA"]["applied_spec"], qs["hbm4"]["a0.6|blcoder"]["applied_spec"]]
    q3 = [qs["hbm3e"]["a0.6|bltraceA"]["applied_spec"], qs["hbm3e"]["a0.6|blcoder"]["applied_spec"]]
    check("Qwen3 HBM4 with speculation, chat", q4[0], 0.828, 0.002)
    check("Qwen3 HBM4 with speculation, coding", q4[1], 0.924, 0.002)
    # 12 Dec 03:13 (EXP57, Fable-reviewed; vault Decisions 12 Dec 03:13): primary = the Qwen family's own same-layout factor
    # (1.33); the R1-factor values above are the GPU-favourable bound, shown in the label [model x sim, results/EXP57/applied.json].
    q57 = load("EXP57/applied.json")["families"]
    q4b, q3b = q4, q3
    q4 = [q57["hbm4"]["bltraceA"]["primary"], q57["hbm4"]["blcoder"]["primary"]]
    q3 = [q57["hbm3e"]["bltraceA"]["primary"], q57["hbm3e"]["blcoder"]["primary"]]
    check("Qwen3 HBM4 primary, chat", q4[0], 0.966, 0.002)
    check("Qwen3 HBM4 primary, coding", q4[1], 1.078, 0.002)
    # 12 Dec 03:58 (EXP60 ruling): the Qwen3 result is a RANGE with neither end preferred: the B300 gets R1's measured uplift
    # (x 1.546, low chassis end, EXP57 gpu_favourable_r1) or the Qwen family's lower uplift (x 1.33, high end, EXP57 primary).
    q4r = {w: (q57["hbm4"][w]["gpu_favourable_r1"], q57["hbm4"][w]["primary"]) for w in ("bltraceA", "blcoder")}
    q3r = {w: (q57["hbm3e"][w]["gpu_favourable_r1"], q57["hbm3e"][w]["primary"]) for w in ("bltraceA", "blcoder")}
    check("Qwen3 HBM4 R1-uplift chat = EXP53 value", q4r["bltraceA"][0], q4b[0], 0.002)
    check("Qwen3 HBM3E R1-uplift coding", q3r["blcoder"][0], 0.952, 0.002)

    def qrange(r):
        allv = [v for pair in r.values() for v in pair]
        return [min(allv), max(allv)]

    def qlabel(r):
        return (f"{r['bltraceA'][0]:.2f}–{r['bltraceA'][1]:.2f} chat, "
                f"{r['blcoder'][0]:.2f}–{r['blcoder'][1]:.2f} coding")

    # Llama-70B (EXP52 / EXP65 ruling): the Llama-calibrated B300 is the primary reading [estimate], 35 tok/s/user, speculation
    # on both sides (results/EXP52/central.json applied_central_spec); R1's uplift on the B300 is the GPU-favourable bound
    # (results/EXP63/llama50_spec.json bound_spec, acceptance 0.708 as EXP52).
    l52 = load("EXP52/central.json")["families"]["hbm3e"]
    lc = [l52["bltraceA|u35"]["applied_central_spec"], l52["blcoder|u35"]["applied_central_spec"]]
    c63 = load("EXP63/llama50_spec.json")["cells"]
    lb = [c63["hbm3e|bltraceA|u35|a0.708"]["bound_spec"], c63["hbm3e|blcoder|u35|a0.708"]["bound_spec"]]
    check("Llama HBM3E central chat = EXP63 cell", c63["hbm3e|bltraceA|u35|a0.708"]["central_spec"], lc[0], 0.002)
    check("Llama HBM3E central chat", lc[0], 1.65, 0.004)
    check("Llama HBM3E central coding", lc[1], 1.65, 0.004)
    check("Llama HBM3E R1-uplift bound chat", lb[0], 1.006, 0.002)
    check("Llama HBM3E R1-uplift bound coding", lb[1], 0.929, 0.002)

    # Hand design with the switch-tray cost (vault Decisions 11 Dec 23:12; results/PHASE7/hand_design_v57.json, 64f612f4)
    hd = load("PHASE7/hand_design_v57.json")
    tray_p, tray_4 = hd["headline_per_purchase_usd_with_tray"], hd["headline_per_four_year_usd_with_tray"]
    check("hand design with tray, per purchase $", tray_p, 0.882, 0.002)
    check("hand design with tray, per four-year $", tray_4, 0.708, 0.002)
    P = [("HGX B300", "b300", [1.0], ORANGE, "1.00× (reference)"),
         ("DeepSeek-R1, model", "tray", [tray_p, r1["per_usd"]], BLUE,
          f"{tray_p:.2f}× with tray ({r1['per_usd']:.2f}× without)"),
         ("R1, real traffic", "range", [rt_lo, rt_hi], BLUE, f"{rt_lo:.2f}–{rt_hi:.1f}×, no tray, not settled"),
         ("R1, launch-day attention", "range", [launch_lo, launch_hi], BLUE, f"{launch_lo:.2f}–{launch_hi:.2f}×"),
         ("V3.2, 128k context", "bar", [v32_p], BLUE, f"{v32_p:.2f}×")]
    F = [("HGX B300", "b300", [1.0], ORANGE, "1.00× (reference)"),
         ("DeepSeek-R1, model", "tray", [tray_4, r1["four_year"]], BLUE,
          f"{tray_4:.2f}× with tray ({r1['four_year']:.2f}× without)"),
         ("R1, stress (ref. setting)", "stress", list(stress), BLUE,
          f"{stress[0]:.2f}–{stress[1]:.2f}× ({stress[2]:.2f}× unstressed)"),
         ("V3.2, 128k context", "bar", [v32_4y], BLUE, f"{v32_4y:.2f}×"),
         ("V3.2 128k, NAND tier", "range", [min(tier), max(tier)], TEAL, f"{min(tier):.2f}–{max(tier):.2f}×"),
         ("HBM3E per chip, R1", "bar", [hbm3e_r1], HBM, f"{hbm3e_r1:.2f}×"),
         ("GDDR7 via chiplets, R1", "bar", [fan_r1], BLUE, f"{fan_r1:.2f}×"),
         ("GDDR7 on the chip, R1", "bar", [g7_r1], BLUE, f"{g7_r1:.2f}×"),
         ("HBM4 per chip, Qwen3", "range", qrange(q4r), HBM, qlabel(q4r)),
         ("HBM3E per chip, Qwen3", "range", qrange(q3r), HBM, qlabel(q3r)),
         ("HBM3E per chip, Llama-70B", "llama", [min(lc), max(lc), min(lb), max(lb)], HBM,
          (f"{min(lc):.2f}× [estimate]" if f"{min(lc):.2f}" == f"{max(lc):.2f}" else f"{min(lc):.2f}–{max(lc):.2f}× [estimate]",
           f"({min(lb):.2f}–{max(lb):.2f} with R1's uplift)"))]
    return P, F, {"hbm4": q4r, "hbm3e": q3r}


def fig_answer_bars():
    """r37 (reader M4): the answer on the CURRENT basis only, one panel: decode tokens per four-year $ with the HGX B300 = 1,
    the search's designs replayed on real traffic, speculative decoding on both sides, builder's margin 0.5, grouped by model.
    The hand-design rows and the per-purchase panel moved off this slide (they stay on headline, cost, speed ...).
    Qwen3 rows are split into chat and coding windows (bltraceA, blcoder), each a range: solid to the end with R1's B300
    uplift (x1.55), hatched to the end with the Qwen family's (x1.33), neither preferred."""
    _, F, QR = answer_bar_rows()
    cur = {r[0]: r for r in F[-6:]}
    assert list(cur) == ["HBM3E per chip, R1", "GDDR7 via chiplets, R1", "GDDR7 on the chip, R1", "HBM4 per chip, Qwen3",
                         "HBM3E per chip, Qwen3", "HBM3E per chip, Llama-70B"], list(cur)
    # (label, kind, values, fill, value label); kind "head" = model group header
    rows = [("HGX B300", "b300", [1.0], ORANGE, "1.00 (reference)"),
            ("DeepSeek-R1", "head", None, None, None)]
    for key, lab, fill in (("HBM3E per chip, R1", "HBM3E per chip", HBM),
                           ("GDDR7 via chiplets, R1", "GDDR7 via interface chiplets", BLUE),
                           ("GDDR7 on the chip, R1", "GDDR7 on the chip", BLUE)):
        v = cur[key][2]
        rows.append((lab, "bar", v, fill, f"{v[0]:.2f}"))
    rows.append(("Qwen3-235B", "head", None, None, None))
    for fam, lab, fill in (("hbm4", "HBM4 9 × 7 per chip", HBM_L), ("hbm3e", "HBM3E per chip", HBM)):
        for w, wl in (("bltraceA", "chat"), ("blcoder", "coding")):
            lo, hi = QR[fam][w]          # (with R1's uplift, with the Qwen family's x1.33)
            rows.append((f"{lab}, {wl}", "range", [lo, hi], fill, f"{lo:.2f}–{hi:.2f}"))
    rows.append(("Llama-70B, against a B300 calibrated on Llama", "head", None, None, None))
    rows.append(("HBM3E per chip", "llama", cur["HBM3E per chip, Llama-70B"][2], HBM, cur["HBM3E per chip, Llama-70B"][4]))

    apply()
    plt.rcParams["hatch.linewidth"] = 2.5
    FS = 27
    fig, ax = plt.subplots(figsize=(15.5, 8.8))
    H = 0.68
    y, ys = 0.0, []
    for r in rows:
        if r[1] == "head":
            y -= 0.15
        ys.append(y)
        y -= 0.85 if r[1] == "head" else 1.0
    for y, (label, kind, v, fill, txt) in zip(ys, rows):
        if kind == "head":               # bold group header, left-aligned at the figure edge
            ax.text(0.012, y, label, transform=ax.get_yaxis_transform().__class__(fig.transFigure, ax.transData),
                    ha="left", va="center", fontsize=FS, fontweight="bold", color=INK)
            continue
        edge = HBM if fill == HBM_L else fill
        lw = 2.5 if fill == HBM_L else 0
        if kind in ("b300", "bar"):
            ax.barh(y, v[0], height=H, color=fill, edgecolor=edge, lw=lw, zorder=3)
            xr = v[0]
        elif kind == "range":
            ax.barh(y, v[0], height=H, color=fill, edgecolor=edge, lw=lw, zorder=3)
            ax.barh(y, v[1] - v[0], left=v[0], height=H, color=SURFACE if fill == HBM_L else HBM_L, edgecolor=HBM,
                    lw=2.5, hatch="//", zorder=3)
            xr = v[1]
        else:                            # Llama: bar at the Llama-calibrated B300, black ticks at R1's uplift
            clo, chi, blo, bhi = v
            assert abs(chi - clo) < 0.005
            ax.barh(y, clo, height=H, color=fill, zorder=3)
            for xb in sorted({blo, bhi}):
                # r38 acc m6: R1-uplift ticks orange dashed, as on qwen_hbm and llama_speed
                ax.plot([xb, xb], [y - H * 0.72, y + H * 0.72], color=ORANGE, lw=6, ls=(0, (1.2, 0.6)), zorder=7,
                        solid_capstyle="butt", path_effects=[pe.withStroke(linewidth=11, foreground="white")])
            ax.text(clo + 0.03, y, txt[0].replace("×", ""), va="center", ha="left", fontsize=FS - 1, color=INK, zorder=6)
            bt = txt[1].strip("()").replace(" with R1's uplift", "")
            ax.text(0.02, y - 0.95, f"orange dashed ticks: {bt} with R1's uplift on the B300", va="center", ha="left",
                    fontsize=FS - 2, color=INK, zorder=6, bbox=dict(boxstyle="square,pad=0.1", fc=SURFACE, ec="none"))
            continue
        ax.text(xr + 0.03, y, txt, va="center", ha="left", fontsize=FS - 1, color=INK, zorder=6,
                bbox=dict(boxstyle="square,pad=0.1", fc=SURFACE, ec="none"))
    bars = [(y, r) for y, r in zip(ys, rows) if r[1] != "head"]
    ax.set_yticks([b[0] for b in bars], [b[1][0] for b in bars], fontsize=FS)
    for t, (_, r) in zip(ax.get_yticklabels(), bars):
        t.set_color(ORANGE if r[1] == "b300" else INK)
    ax.tick_params(axis="y", length=0, pad=10)
    ax.set_ylim(ys[-1] - 1.35, ys[0] + 0.6)
    ax.axvline(1.0, color=INK2, lw=2.2, zorder=4)
    ax.grid(axis="x", color=GRID, lw=1, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 2.4)
    ax.xaxis.set_major_locator(FixedLocator([0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    ax.tick_params(axis="x", labelsize=FS - 2)
    ax.set_xlabel("Decode tokens per four-year dollar (HGX B300 = 1)", fontsize=FS, labelpad=6)
    fig.text(0.012, 0.985, "Real traffic · speculative decoding on both sides · builder's margin 0.5", ha="left", va="top",
             fontsize=FS - 1, color=INK2)
    from matplotlib.patches import Patch
    yl = (ys[2] + ys[4]) / 2             # beside the DeepSeek-R1 rows, right of the B300 line (empty there)
    ax.legend(handles=[Patch(facecolor=HBM_L, edgecolor=HBM, hatch="//", lw=2.5,
                             label="hatched: range of the\nB300 uplift (×1.55 to\n×1.33), neither end\npreferred")],
              loc="center left", bbox_to_anchor=(1.12, yl), bbox_transform=ax.transData, fontsize=FS - 2,
              frameon=False, handlelength=1.6)
    fig.subplots_adjust(left=0.34, right=0.985, top=0.925, bottom=0.11)
    return save(fig, "fig_answer_bars", tight=False)


# ----------------------------------------------------------------------------------------------------------------
# EXP01 measured B300 point (47 tok/s/user) used by step breakdown and decode anatomy
# ----------------------------------------------------------------------------------------------------------------
def b300_point():
    with open(RES / "EXP01/points.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["hw"] == "b300" and r["model"] == "deepseek_v3"
                and r["prec"] == "fp4" and r["framework"] == "dynamo-trt"]
    # The point INVENTORY / EXP01 quote: measured 21.1 ms per token (47 tok/s/user), modelled 23.8 ms.
    r = min(rows, key=lambda x: abs(float(x["tpot_meas_ms"]) - 21.1))
    p = {k: float(r[k]) for k in ("tpot_meas_ms", "tpot_pred_ms", "t_nonexpert_ms", "t_expert_ms", "t_attn_ms",
                                  "t_comm_ms", "t_fixed_ms", "batch", "isl", "osl", "tp", "ep")}
    check("B300 measured ms", p["tpot_meas_ms"], 21.1, 0.003)
    check("B300 modelled ms", p["tpot_pred_ms"], 23.8, 0.004)
    check("expert ms", p["t_expert_ms"], 7.5, 0.01)
    check("non-expert ms", p["t_nonexpert_ms"], 2.8, 0.01)
    check("attention ms", p["t_attn_ms"], 3.3, 0.02)
    check("all-to-all data ms", p["t_comm_ms"], 1.0, 0.01)
    check("fixed ms", p["t_fixed_ms"], 9.1, 0.01)
    return p


def fixed_split(p):
    """Split the fixed term into per-layer overhead and per-all-to-all latency with EXP01's fitted parameters."""
    fit = load("EXP01/fit.json")["params"]
    from model.decode_step import W
    from model.arch import params
    m = W["models"]["deepseek_v3"]
    n_moe = params(m).n_moe_layers
    per_layer = m["layers"] * fit["tau_layer"] * 1e3
    a2a = 2 * n_moe * fit["tau_a2a"] * 1e3            # dispatch + combine per MoE layer
    check("fixed split sums", per_layer + a2a, p["t_fixed_ms"], 0.002)
    check("per-layer us", fit["tau_layer"] * 1e6, 53, 0.01)
    check("all-to-all us", fit["tau_a2a"] * 1e6, 50, 0.01)
    return per_layer, a2a, m["layers"], 2 * n_moe, fit


# ----------------------------------------------------------------------------------------------------------------
# fig_step_breakdown
# ----------------------------------------------------------------------------------------------------------------
def fig_step_breakdown():
    p = b300_point()
    per_layer, a2a, n_layers, n_a2a, fit = fixed_split(p)
    tl, ta = fit["tau_layer"] * 1e6, fit["tau_a2a"] * 1e6
    segs = [("Expert\nweights", p["t_expert_ms"], ORANGE, None),
            ("Other\nweights", p["t_nonexpert_ms"], "#f19a74", None),
            ("Attention\n(KV read)", p["t_attn_ms"], ORANGE_L, None),
            (None, p["t_comm_ms"], LIGHT, None),
            (f"Per layer\n{n_layers} × {tl:.0f} µs", per_layer, "#e4e3dc", "//"),
            (f"All-to-all wait\n{n_a2a} × {ta:.0f} µs", a2a, "#e4e3dc", "\\\\")]
    total = sum(s[1] for s in segs)
    check("segments sum to modelled", total, p["tpot_pred_ms"], 0.002)
    mem = p["t_expert_ms"] + p["t_nonexpert_ms"] + p["t_attn_ms"]
    fixed = per_layer + a2a
    check("memory share", mem / total, 0.57, 0.02)

    apply()
    fig, ax = plt.subplots(figsize=(17, 5.2))
    y, h = 0.0, 1.2
    x = 0.0
    for lab, w, col, hatch in segs:
        ax.barh(y, w, left=x, height=h, color=col, edgecolor=MUTED if hatch else SURFACE, linewidth=0,
                hatch=hatch, zorder=2)
        ax.add_patch(Rectangle((x, y - h / 2), w, h, fill=False, edgecolor=SURFACE, lw=3, zorder=3))
        cx = x + w / 2
        if lab:
            ax.text(cx, y, f"{lab}\n{w:.1f} ms", ha="center", va="center", fontsize=25, color=INK, zorder=4,
                    linespacing=1.1, bbox=dict(boxstyle="round,pad=0.15", fc=SURFACE, ec="none") if hatch else None)
        else:
            ax.text(cx, y, f"{w:.1f}", ha="center", va="center", fontsize=25, color=INK, zorder=4)
            ax.annotate(f"All-to-all data {w:.1f} ms", xy=(cx, y - h / 2), xytext=(cx, y - h / 2 - 0.45),
                        ha="center", va="top", fontsize=24, color=INK2,
                        arrowprops=dict(arrowstyle="-", color=INK2, lw=1.5))
        x += w

    def bracket(x0, x1, text, col):
        yb = y + h / 2 + 0.14
        ax.plot([x0 + 0.05, x0 + 0.05, x1 - 0.05, x1 - 0.05], [yb - 0.08, yb, yb, yb - 0.08], color=col, lw=2.5)
        ax.text((x0 + x1) / 2, yb + 0.06, text, ha="center", va="bottom", fontsize=27, color=col, fontweight="bold")
    bracket(0, mem, f"Reading memory: {mem:.1f} ms ({mem / total:.0%})", ORANGE)
    bracket(mem + p["t_comm_ms"], total, f"Fixed costs: {fixed:.1f} ms ({fixed / total:.0%})", INK2)
    tm = p["tpot_meas_ms"]
    ax.plot([tm, tm], [y - h / 2, y - h / 2 - 0.35], color=INK, lw=2.5, zorder=5)
    ax.scatter([tm], [y - h / 2 + 0.02], marker="^", s=260, color=INK, zorder=6)
    ax.text(tm, y - h / 2 - 0.42, f"measured step {tm:.1f} ms", ha="center", va="top", fontsize=25, color=INK)
    ax.text(total + 0.15, y, f"model\n{total:.1f} ms", ha="left", va="center", fontsize=25, color=INK)
    ax.set_xlim(0, total + 2.3)
    ax.set_ylim(-1.45, 1.35)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel(f"Milliseconds per decode step, HGX B300, DeepSeek-R1 FP4, batch {p['batch']:.0f} per server")
    ax.xaxis.set_major_locator(FixedLocator(list(range(0, 25, 4))))
    fig.subplots_adjust(left=0.02, right=0.99, top=0.98, bottom=0.16)
    return save(fig, "fig_step_breakdown", tight=False)


# ----------------------------------------------------------------------------------------------------------------
# fig_decode_anatomy
# ----------------------------------------------------------------------------------------------------------------
def box(ax, x, y, w, h, text, fc, ec, fs=26, tc=INK, weight="normal", lw=2.5, r=0.12):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw, zorder=2))
    if text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs, color=tc, fontweight=weight,
                zorder=3, linespacing=1.15)


def arrow(ax, x0, y0, x1, y1, col=INK2, lw=3):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0),
                arrowprops=dict(arrowstyle="-|>,head_length=0.7,head_width=0.35", color=col, lw=lw), zorder=4)


def fig_decode_anatomy():
    from model.decode_step import step_bytes, step_flops, attention_intensity
    p = b300_point()
    B, ctx = int(round(p["batch"])), int(p["isl"])
    s = step_bytes("deepseek_v3", B, ctx, "fp4")
    fl = step_flops("deepseek_v3", B, ctx)
    w_gb, kv_gb, tf = s.weight_bytes / 1e9, s.kv_bytes / 1e9, fl / 1e12
    inten = fl / s.bytes
    attn_i = attention_intensity("deepseek_v3")
    specs = yaml.safe_load((REPO / "data/specs.yaml").read_text())["gpu_systems"]["hgx_b300"]
    bw_b = specs["hbm_bw_total_tbs"]["value"]
    pf8_b = specs["fp8_dense_pflops_total"]["value"]
    pf4_b = specs["fp4_dense_pflops_total"]["value"]
    cap_b = specs["hbm_total_tb"]["value"]
    c = central_case()["best"]
    bw_c, pf_c, fpb_c = c["bw_tbs"], c["fp8_pf"], c["flop_per_byte"]
    check("chassis knee", pf_c * 1e3 / bw_c, fpb_c, 0.001)
    check("B300 64 TB/s", bw_b, 64, 0.001)
    check("decode intensity", inten, 122, 0.02)

    apply()
    fig = plt.figure(figsize=(17, 6.4))
    axd = fig.add_axes([0.0, 0.0, 0.47, 1.0])
    axd.set_xlim(0, 8.0)
    axd.set_ylim(0, 6.4)
    axd.axis("off")
    NEU = "#ecebe5"
    box(axd, 0.15, 3.75, 3.2, 1.75, f"Weights\n{w_gb:.0f} GB read", NEU, INK2, fs=27)
    box(axd, 0.15, 1.45, 3.2, 1.75, f"KV cache\n{kv_gb:.0f} GB read\n({B} users × {ctx // 1024}k)", NEU, INK2, fs=25)
    box(axd, 4.25, 2.45, 3.6, 2.2, f"Compute\n{tf:.0f} TFLOP:\n{inten:.0f} FLOP per\nbyte read", "white", INK2, fs=25)
    arrow(axd, 3.4, 4.6, 4.22, 4.05)
    arrow(axd, 3.4, 2.35, 4.22, 3.0)
    box(axd, 4.25, 0.3, 3.6, 1.25, f"{B} tokens out\n(one per user)", "white", INK2, fs=25)
    arrow(axd, 6.05, 2.42, 6.05, 1.6)
    axd.text(0.15, 6.0, f"One decode step, DeepSeek-R1, HGX B300 ({p['tpot_meas_ms']:.0f} ms)", fontsize=26,
             color=INK, va="center", fontweight="bold")
    axd.text(0.15, 0.85, "every step re-reads\nweights and KV", fontsize=24, color=INK2, va="center", linespacing=1.1)

    axr = fig.add_axes([0.575, 0.17, 0.405, 0.78])
    xi = np.logspace(0, np.log10(20000), 400)
    roof = lambda bw, pf: np.minimum(bw * xi / 1e3, pf)          # PFLOP/s
    axr.plot(xi, roof(bw_b, pf4_b), color=ORANGE, lw=3, ls=(0, (5, 3)))
    axr.plot(xi, roof(bw_c, pf_c), color=BLUE, lw=4, zorder=2)
    axr.plot(xi, roof(bw_b, pf8_b), color=ORANGE, lw=4, zorder=3)   # drawn above the near-equal chassis roof
    # label each plateau at the right edge (the FP8 roofs are only 4 % apart)
    axr.text(19000, pf4_b / 1.12, f"B300 FP4 {pf4_b:.0f}", ha="right", va="top", fontsize=24, color=ORANGE)
    axr.text(19000, pf8_b * 1.12, f"B300 FP8 {pf8_b:.0f}", ha="right", va="bottom", fontsize=24, color=ORANGE)
    axr.text(19000, pf_c / 1.12, f"chassis {pf_c:.1f}", ha="right", va="top", fontsize=24, color=BLUE)
    kb8, kb4 = pf8_b * 1e3 / bw_b, pf4_b * 1e3 / bw_b
    for k, pf, col in ((kb8, pf8_b, ORANGE), (kb4, pf4_b, ORANGE), (fpb_c, pf_c, BLUE)):
        axr.scatter([k], [pf], s=220, color=col, zorder=5, edgecolors=SURFACE, linewidths=2)
    axr.text(kb4, pf4_b * 1.25, f"{kb4:,.0f}", ha="center", va="bottom", fontsize=24, color=ORANGE)
    axr.text(kb8 * 0.88, pf8_b * 1.12, f"{kb8:.0f}", ha="right", va="bottom", fontsize=24, color=ORANGE)
    axr.text(fpb_c * 1.1, pf_c * 0.78, f"{fpb_c:.0f}", ha="left", va="top", fontsize=24, color=BLUE)
    # key in the empty lower-right corner (right of both knees, below the roofs)
    axr.text(620, 12, f"HGX B300, {bw_b:.0f} TB/s", fontsize=24, color=ORANGE, va="center")
    axr.text(620, 7.2, "solid FP8, dashed FP4", fontsize=24, color=ORANGE, va="center")
    axr.text(620, 4.3, f"Chassis, {bw_c:.0f} TB/s", fontsize=24, color=BLUE, va="center")
    axr.axvspan(inten * 0.94, inten * 1.06, ymax=0.5, color=INK2, alpha=0.45, lw=0)
    axr.text(inten / 1.1, 12, f"whole\nstep {inten:.0f}", ha="right", va="center", fontsize=24, color=INK,
             linespacing=1.05)
    axr.axvline(attn_i, ymax=0.5, color=INK2, lw=2, ls=(0, (2, 3)))
    axr.text(attn_i * 1.1, 1.0, f"attention\nonly {attn_i:.0f}", ha="left", va="bottom", fontsize=24, color=INK2,
             linespacing=1.05)
    axr.set_xscale("log")
    axr.set_yscale("log")
    axr.set_xlim(10, 20000)
    axr.set_ylim(0.8, 300)
    axr.xaxis.set_major_locator(FixedLocator([10, 100, 1000, 10000]))
    axr.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:,.0f}"))
    axr.yaxis.set_major_locator(FixedLocator([1, 10, 100]))
    axr.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
    axr.xaxis.set_minor_locator(NullLocator())
    axr.yaxis.set_minor_locator(NullLocator())
    axr.set_xlabel("FLOP per byte read (log scale)")
    axr.set_ylabel("Peak PFLOP/s (log scale)")
    axr.grid(color=GRID, lw=1)
    return save(fig, "fig_decode_anatomy", tight=False)


# ----------------------------------------------------------------------------------------------------------------
# fig_capacity_bandwidth
# ----------------------------------------------------------------------------------------------------------------
def fig_capacity_bandwidth():
    S = yaml.safe_load((REPO / "data/specs.yaml").read_text())
    g = S["gpu_systems"]
    v = lambda d, k: d[k]["value"] if isinstance(d[k], dict) else d[k]
    b300 = (v(g["hgx_b300"], "hbm_bw_total_tbs"), v(g["hgx_b300"], "hbm_total_tb"))
    h200 = (v(g["hgx_h200"], "hbm_bw_total_tbs"), v(g["hgx_h200"], "hbm_total_tb"))
    nvl = (v(g["gb300_nvl72"], "hbm_bw_total_tbs"), v(g["gb300_nvl72"], "hbm_total_tb"))
    ddr = S["memory"]["ddr5_rdimm"]
    ch_gbs = ddr["peak_gbs_per_channel"][6400]
    dimm_gb = min(ddr["capacities_gb"])
    n_ch = b300[0] * 1e3 / ch_gbs
    check("DDR5 channels for 64 TB/s", n_ch, 1250, 0.001)
    ddr_match = (b300[0], n_ch * dimm_gb / 1e3)
    dens = S["chassis_density"]["epyc_2u_2p_24dimm"]
    ch_per_u = dens["channels_per_u"]["value"]
    ru = g["hgx_b300"]["system_rack_units"]
    ru = ru["value"] if isinstance(ru, dict) else ru
    n10 = ch_per_u * ru
    ddr_10u = (n10 * ch_gbs / 1e3, n10 * dimm_gb / 1e3)
    cc = central_case()
    bm = cc["best_by_mem"]
    gd = (bm["gddr7"]["bw_tbs"], bm["gddr7"]["mem_tb"])
    lp = (bm["lpddr5x"]["bw_tbs"], bm["lpddr5x"]["mem_tb"])
    so = (bm["socamm2"]["bw_tbs"], bm["socamm2"]["mem_tb"])
    sv = load("EXP14/s3_best_survivor.json")["score"]
    srch = (sv["bandwidth_tbs"], sv["capacity_tb"])
    step_ms = cc["best"]["tpot_ms"]
    check("B300 sweep ms at peak", b300[1] / b300[0] * 1e3, 33, 0.02)
    eta = load("EXP01/fit.json")["params"]["eta_mem"]

    apply()
    fig, ax = plt.subplots(figsize=(17, 7.2))
    xs = np.logspace(0, 3.2, 50)
    BG = dict(boxstyle="square,pad=0.12", fc=SURFACE, ec="none")
    for t_ms in (10, 100, 1000, 10000):
        ax.plot(xs, xs * t_ms / 1e3, color=LIGHT, lw=1.8, zorder=1)
    # iso-line labels sit on their own line, on a background box (contour-label style)
    for t_ms, txt, x_at in ((10000, "read all memory: 10 s", 11), (1000, "1 s", 18), (100, "100 ms", 1050),
                            (10, "10 ms", 1050)):
        ax.text(x_at, x_at * t_ms / 1e3, txt, fontsize=24, color=MUTED, ha="center", va="center", zorder=2, bbox=BG)
    ax.fill_between(xs, 0.3, xs * step_ms / 1e3, color=BLUE_L, alpha=0.45, lw=0, zorder=0)
    ax.plot(xs, xs * step_ms / 1e3, color=BLUE, lw=2.5, ls=(0, (6, 3)), zorder=1)
    ax.text(1450, 0.33, f"Shaded: all memory read within one decode step\n({step_ms:.1f} ms at 35 tok/s per user)",
            fontsize=24, color=BLUE, ha="right", va="bottom", linespacing=1.05)

    DDR = MUTED   # hypothetical DDR5 builds: neutral grey (red is reserved for loss / thresholds)
    pts = [  # (bw, cap, label, colour, marker, ha, dx, dy)
        (*b300, "HGX B300", ORANGE, "o", "left", 1.12, 1.0),
        (*h200, "HGX H200", ORANGE, "o", "right", 0.88, 1.0),
        (*nvl, "GB300 NVL72 (one rack)", ORANGE, "o", "center", 1.0, 1.65),
        (*gd, "GDDR7 chassis", BLUE, "o", "center", 1.0, 0.64),
        (*lp, "LPDDR5X chassis", BLUE, "o", "left", 1.12, 1.0),
        (*so, "SOCAMM2 chassis", BLUE, "o", "left", 1.12, 1.0),
        (*srch, "Search's best (dense links)", VIOLET, "D", "left", 1.12, 1.0),
        (*ddr_match, f"DDR5-6400 at B300 bandwidth:\n{n_ch:,.0f} channels", DDR, "s", "left", 1.12, 1.0),
        (*ddr_10u, f"DDR5 in 10U of servers\n({n10:.0f} channels)", DDR, "s", "left", 1.12, 1.0),
    ]
    for bw, cap, lab, col, mk, ha, dx, dy in pts:
        ax.scatter([bw], [cap], s=300, color=col, marker=mk, zorder=5, edgecolors=SURFACE, linewidths=2.5)
        ax.text(bw * dx, cap * dy, lab, ha=ha, va="center", fontsize=24, color=INK, zorder=6, linespacing=1.05,
                bbox=BG)
    from matplotlib.lines import Line2D
    key = [("GPU systems", ORANGE, "o"), ("our chassis designs", BLUE, "o"), ("DDR5 builds (what-if)", DDR, "s"),
           ("search track", VIOLET, "D")]
    fig.legend(handles=[Line2D([], [], ls="none", marker=m, ms=16, color=c, label=l) for l, c, m in key],
               loc="lower left", bbox_to_anchor=(0.0, 0.0), ncol=4, fontsize=24, frameon=False, handletextpad=0.3,
               columnspacing=1.6, labelcolor=INK2)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(3, 1500)
    ax.set_ylim(0.3, 200)
    ax.xaxis.set_major_locator(FixedLocator([3, 10, 30, 100, 300, 1000]))
    ax.yaxis.set_major_locator(FixedLocator([1, 3, 10, 30, 100]))
    for a in (ax.xaxis, ax.yaxis):
        a.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        a.set_minor_locator(NullLocator())
    ax.set_xlabel("Peak memory bandwidth, TB/s (log scale)")
    ax.set_ylabel("Memory capacity, TB (log scale)")
    ax.grid(color=GRID, lw=1, zorder=0)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.98, bottom=0.215)
    path = save(fig, "fig_capacity_bandwidth", tight=False)
    print(f"  B300 reads {b300[1]} TB in {b300[1] / b300[0] * 1e3:.1f} ms at peak, "
          f"{b300[1] / (b300[0] * eta) * 1e3:.1f} ms at EXP01 fitted eta_mem {eta:.2f}; "
          f"DDR5 match {n_ch:.0f} ch = {ddr_match[1]:.0f} TB; 10U {n10} ch = {ddr_10u[0]:.2f} TB/s {ddr_10u[1]:.2f} TB")
    return path


# ----------------------------------------------------------------------------------------------------------------
# fig_cost_per_bw
# ----------------------------------------------------------------------------------------------------------------
def fig_cost_per_bw():
    d = load("S1/cost_per_bw_chip_level.json")
    by = {r["label"]: r for r in d["rows"]}
    # Custom-DRAM-die rows are left out: they assume 205-410 GB/s per die, which evaluator v4's column-path rule
    # superseded (INVENTORY §3 item 9; a buildable custom die is GDDR7-class).
    sel = [("GDDR7, 2 GB devices", "GDDR7, 2 GB devices", "gddr7"),
           ("GDDR7, 6 GB (clamshell)", "GDDR7, 6 GB clamshell", "gddr7"),
           ("LPDDR5X x16, 4 GB", "LPDDR5X, 4 GB", "lpddr5x"),
           ("LPDDR5X x16, 16 GB", "LPDDR5X, 16 GB", "lpddr5x"),
           ("SOCAMM2, 96 GB", "SOCAMM2, 96 GB", "socamm2"),
           ("DDR5 RDIMM 6400, 32 GB", "DDR5 RDIMM, 32 GB", "ddr5_rdimm")]
    rows = [(by[k], lab, mem) for k, lab, mem in sel]
    check("GDDR7 $/GB/s", rows[0][0]["usd_per_gbs_total"], 0.61, 0.01)
    check("DDR5 $/GB/s", rows[-1][0]["usd_per_gbs_total"], 15.8, 0.003)
    check("LPDDR5X low", rows[2][0]["usd_per_gbs_total"], 3.8, 0.01)
    check("LPDDR5X high", rows[3][0]["usd_per_gbs_total"], 13.3, 0.003)
    check("SOCAMM2", rows[4][0]["usd_per_gbs_total"], 11.1, 0.003)
    cc = central_case()
    gpu = cc["gpu_tok_s_per_kusd"]
    ratio = {m: b["tok_s_per_kusd"] / gpu for m, b in cc["best_by_mem"].items() if b}
    check("best GDDR7 chassis", ratio["gddr7"], 1.01, 0.01)
    fold = rows[-1][0]["usd_per_gbs_total"] / rows[0][0]["usd_per_gbs_total"]

    apply()
    fig, ax = plt.subplots(figsize=(17, 6.3))
    n = len(rows)
    ys = np.arange(n)[::-1]
    parts = [("usd_per_gbs_memory", "memory devices", BLUE), ("usd_per_gbs_chip", "compute-chip share", BLUE_L),
             ("usd_per_gbs_board", "board", LIGHT)]
    for y, (r, lab, mem) in zip(ys, rows):
        x = 0
        for k, _, col in parts:
            ax.barh(y, r[k], left=x, height=0.62, color=col, edgecolor=SURFACE, lw=1.5, zorder=2)
            x += r[k]
        ax.text(x + 0.18, y, f"${r['usd_per_gbs_total']:.2f}", va="center", ha="left", fontsize=26, color=INK,
                fontweight="bold")
    # Best-chassis column: one entry per memory type, a bracket spanning that type's rows, and the device size the
    # best chassis of that memory actually uses (EXP06 central case best_by_mem cap_gb; GDDR7 uses 3 GB devices,
    # between the two GDDR7 rows plotted).
    xc = 20.4
    fig.text(0.99, 0.985, "Best chassis of this memory,\nper purchase \\$ ÷ B300; its device size", ha="right",
            va="top",
            fontsize=24, color=INK2, linespacing=1.05)
    bm = cc["best_by_mem"]
    unit_word = {"gddr7": "devices", "lpddr5x": "devices", "socamm2": "modules", "ddr5_rdimm": "RDIMMs"}
    for mem in dict.fromkeys(m for _, _, m in rows):
        yy = [y for y, (_, _, m) in zip(ys, rows) if m == mem]
        top, bot = max(yy), min(yy)
        xb = 18.0
        if top != bot:
            ax.plot([xb + 0.25, xb, xb, xb + 0.25], [top + 0.28, top + 0.28, bot - 0.28, bot - 0.28], color=MUTED,
                    lw=2, clip_on=False)
        ym = (top + bot) / 2
        col = BLUE if ratio[mem] >= 1 else RED
        ax.text(xc + 0.2, ym, f"{ratio[mem]:.2f}×", ha="right", va="center", fontsize=28, color=col,
                fontweight="bold", clip_on=False)
        ax.text(xc + 0.5, ym, f"{bm[mem]['cap_gb']:g} GB", ha="left", va="center", fontsize=25, color=INK2,
                clip_on=False)
    check("GDDR7 best uses 3 GB devices", bm["gddr7"]["cap_gb"], 3, 0)
    from matplotlib.patches import Patch
    bmax = max(r["usd_per_gbs_board"] for r, _, _ in rows)
    labs = ["memory devices", "compute-chip share", f"board (thin: at most \\${bmax:.2f})"]
    ax.legend(handles=[Patch(fc=c, ec="none", label=l) for (_, _, c), l in zip(parts, labs)], loc="upper right",
              bbox_to_anchor=(1.0, 1.02), fontsize=24, handlelength=1.2, labelcolor=INK2)
    ax.text(6.0, ys[2] + 0.05, f"GDDR7: {fold:.0f}× cheaper\nper GB/s than DDR5", fontsize=26, color=BLUE,
            va="center", fontweight="bold", linespacing=1.05)
    ax.set_yticks(ys, [lab for _, lab, _ in rows])
    ax.tick_params(axis="y", length=0, pad=10)
    ax.spines["left"].set_visible(False)
    ax.set_xlim(0, 17.5)
    ax.xaxis.set_major_locator(FixedLocator([0, 4, 8, 12, 16]))
    ax.set_ylim(-0.6, n - 0.1)
    ax.grid(axis="x", color=GRID, lw=1)
    ax.set_xlabel("Dollars per GB/s of memory bandwidth, one chip with its memory and board")
    fig.subplots_adjust(left=0.255, right=0.785, top=0.86, bottom=0.15)
    return save(fig, "fig_cost_per_bw", tight=False)


# ----------------------------------------------------------------------------------------------------------------
# fig_chassis_diagram
# ----------------------------------------------------------------------------------------------------------------
def fig_chassis_diagram():
    cc = central_case()
    b = cc["best"]
    inp = yaml.safe_load((REPO / "data/chassis_inputs_v3.yaml").read_text())
    unit_gbs = inp["memories"]["gddr7"]["unit_gbs"] if "memories" in inp else None
    if unit_gbs is None:
        unit_gbs = next(v for k, v in inp.items() if isinstance(v, dict) and "gddr7" in v)["gddr7"]["unit_gbs"]
    lane_gbs = inp["fabric"]["lane_gbs"]
    specs = yaml.safe_load((REPO / "data/specs.yaml").read_text())["gpu_systems"]["hgx_b300"]
    kw_cap = specs["system_power_kw"]
    kw_cap = kw_cap["value"] if isinstance(kw_cap, dict) else kw_cap
    ru = specs["system_rack_units"]
    ru = ru["value"] if isinstance(ru, dict) else ru
    chip_gbs = b["units"] * unit_gbs
    check("chip GB/s", chip_gbs * b["chips"] / 1e3, b["bw_tbs"], 0.001)
    check("chips", b["chips"], 24, 0)
    check("units", b["units"], 16, 0)
    check("cap", b["cap_gb"], 3, 0)
    check("price", b["price_usd"], 137548, 0.0001)
    r1 = exp06_row("gpu_equal_overheads")
    thr, per = b["tok_s"] / cc["gpu_tok_s"], b["tok_s_per_kusd"] / cc["gpu_tok_s_per_kusd"]
    check("throughput ratio", thr, r1["throughput"], 0.005)
    check("per $ ratio", per, r1["per_usd"], 0.005)

    apply()
    fig = plt.figure(figsize=(17, 6.6))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, 17)
    ax.set_ylim(0, 6.6)
    ax.axis("off")

    # --- left: the chassis with its chips and the fabric
    box(ax, 0.2, 0.25, 6.2, 6.1, "", SURFACE, INK2, lw=2.5, r=0.15)
    # r37 (acc B 7): central power and the unfavourable-input provisioned power, not the cap (results/PHASE7/hand_design_v57.json)
    hd = load("PHASE7/hand_design_v57.json")
    nt = hd["v57_no_tray"]
    check("hand design central kW = EXP06 best", nt["power_kw"], b["power_kw"], 0.01)
    check("hand design central kW", nt["power_kw"], 13.0, 0.01)
    check("hand design unfavourable kW", nt["power_kw_provisioned"], 17.1, 0.01)
    tray_p = hd["headline_per_purchase_usd_with_tray"]
    check("hand design with tray, per purchase $", tray_p, 0.882, 0.002)
    assert kw_cap < nt["power_kw_provisioned"]   # over the cap at unfavourable inputs: say so, never "≤ cap"
    ax.text(0.45, 5.98, f"Chassis: {ru}U, {b['chips']} chips", fontsize=26, color=INK, fontweight="bold", va="center")
    ax.text(0.45, 5.52, f"{nt['power_kw']:.1f} kW central ({nt['power_kw_provisioned']:.1f} unfavourable)", fontsize=24,
            color=INK, va="center")
    cols, rws = 6, 4
    assert cols * rws == b["chips"]
    cw, gx, gy = 0.55, 0.42, 0.40
    x0, y0 = 0.62, 1.58
    for i in range(cols):
        for j in range(rws):
            x, y = x0 + i * (cw + gx), y0 + j * (cw + gy)
            hl = (i == cols - 1 and j == rws - 1)
            half = b["units"] // 2   # the same 16 GDDR7 devices as the zoom: half above, half below each chip
            pitch = cw / half
            for k in range(half):
                for yy in (y + cw + 0.03, y - 0.15):
                    ax.add_patch(Rectangle((x + k * pitch + 0.004, yy), pitch - 0.012, 0.12, fc=BLUE_L, ec=BLUE,
                                           lw=0.6, zorder=4))
            ax.add_patch(Rectangle((x, y), cw, cw, fc=BLUE if hl else "#7fa9e0", ec=SURFACE, lw=1.5, zorder=4))
            xb = x + cw + 0.1   # one fabric line per column, every chip tapped onto it
            ax.plot([x + cw, xb], [y + cw / 2, y + cw / 2], color=INK2, lw=1.6, zorder=3)
            if j == rws - 1:
                ax.plot([xb, xb], [y + cw / 2, 1.15], color=INK2, lw=1.6, zorder=3)
    box(ax, 0.45, 0.45, 5.7, 0.7, "Scale-up fabric: Ethernet switches", "#ecebe5", INK2, fs=24)

    # --- middle: one chip enlarged
    hx, hy = x0 + (cols - 1) * (cw + gx) + cw, y0 + (rws - 1) * (cw + gy)
    cx0, cy0, cwid, chei = 7.35, 2.0, 3.2, 2.1
    ax.plot([hx, cx0 - 0.1], [hy + cw, cy0 + chei + 0.85], color=BLUE, lw=1.5, ls=(0, (3, 3)), zorder=3)
    ax.plot([hx, cx0 - 0.1], [hy, cy0 - 0.85], color=BLUE, lw=1.5, ls=(0, (3, 3)), zorder=3)
    ax.text(6.85, 5.88, "One chip and its memory", fontsize=26, color=INK, fontweight="bold", va="center")
    for k in range(8):
        for yy in (cy0 + chei + 0.25, cy0 - 0.25 - 0.6):
            ax.add_patch(Rectangle((cx0 + 0.03 + k * 0.4, yy), 0.34, 0.6, fc=BLUE_L, ec=BLUE, lw=1.5, zorder=3))
    ax.add_patch(Rectangle((cx0, cy0), cwid, chei, fc=BLUE, ec=SURFACE, lw=2, zorder=3))
    ax.text(cx0 + cwid / 2, cy0 + chei / 2,
            f"Compute chip\n{b['die_mm2']:.0f} mm², {b['chip_w']:.0f} W\n{b['fp8_pf'] / b['chips']:.2f} PFLOP/s FP8\n"
            f"({b['flop_per_byte']:.0f} FLOP per byte)", ha="center", va="center", fontsize=24, color="white",
            zorder=4, linespacing=1.12)
    ax.text(cx0 + cwid / 2, cy0 + chei + 1.0, f"{b['units'] // 2} GDDR7 devices above,", ha="center",
            va="bottom", fontsize=24, color=BLUE)
    ax.text(cx0 + cwid / 2, cy0 - 1.0, f"{b['units'] // 2} below: {b['units']} × {b['cap_gb']:g} GB = "
            f"{b['units'] * b['cap_gb']:g} GB,\n{chip_gbs / 1e3:.2f} TB/s per chip", ha="center", va="top", fontsize=24,
            color=BLUE, linespacing=1.05)
    for k in range(4):
        yy = cy0 + 0.35 + k * 0.47
        arrow(ax, cx0 + cwid + 0.05, yy, cx0 + cwid + 0.7, yy, col=INK2, lw=2)
    ax.text(cx0 + cwid + 0.8, cy0 + chei / 2, f"{b['lanes']} fabric\nlinks,\n{b['lanes'] * lane_gbs:.0f} GB/s\neach way",
            ha="left", va="center", fontsize=24, color=INK2, linespacing=1.08)

    # --- right: numbers card
    box(ax, 12.95, 0.25, 3.9, 6.1, "", "white", BLUE, lw=2.5, r=0.15)
    lines = [("Whole chassis", INK, "bold"),
             (f"{b['mem_tb']:.2f} TB, {b['bw_tbs']:.0f} TB/s", INK, "normal"),
             (f"{b['fp8_pf']:.1f} PFLOP/s FP8", INK, "normal"),
             (f"{b['power_kw']:.1f} kW", INK, "normal"),
             (f"\\${b['price_usd'] / 1e3:.0f}k (B300: \\${cc['gpu_price_usd'] / 1e3:.0f}k)", INK, "normal"),
             ("DeepSeek-R1 at", INK2, "bold"),
             (f"{cc['tok_s_user']} tok/s per user:", INK2, "bold"),
             (f"{b['tok_s']:,.0f} tok/s", INK, "normal"),
             (f"= {thr:.2f}× B300", INK, "normal"),
             (f"{per:.2f}× per purchase \\$", BLUE, "bold"),
             (f"({tray_p:.2f}× with tray)", BLUE, "normal")]
    y = 5.85
    for txt, col, wt in lines:
        ax.text(13.15, y, txt, fontsize=25, color=col, fontweight=wt, va="center")
        y -= 0.53
    return save(fig, "fig_chassis_diagram", tight=False)


FIGS = {f.__name__: f for f in (fig_answer, fig_answer_bars, fig_decode_anatomy, fig_step_breakdown, fig_capacity_bandwidth,
                                fig_cost_per_bw, fig_chassis_diagram)}

if __name__ == "__main__":
    names = sys.argv[1:] or list(FIGS)
    for nm in names:
        FIGS[nm]()

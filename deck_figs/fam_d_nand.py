"""Family D, NAND figures: fig_nand_mechanism, fig_nand_life, fig_nand_tier.

Run: cd /Users/kamil/decode-chassis/deck_figs && nice -n 10 python3 -B fam_d_nand.py [mechanism life tier]
Inputs (read-only): results/P5/nand_lifetime.json (54 rows: type, case, rd, pe, pages_per_block, steps_per_s, op,
f_max_5y, life_all_read_days); docs/nand_lifetime.md (the "34 days" check and its parameters);
results/EXP09/analysis.json (rows[].tiers[type].gain_4yr, dram_only_4yr), results/EXP09/summary_sens.json
(favourable-flash sensitivity: best_by_tier[*].ratio ÷ best.ratio).
"""
import json
import math
import sys
from collections import OrderedDict

import numpy as np
from matplotlib.ticker import FixedLocator, FuncFormatter, NullLocator

from fam_d_common import arrow, box, canvas, close, grab, label, load, text
from style import GRID, INK, INK2, LIGHT, MUTED, RED, REPO, SURFACE, TEAL, apply, plt, save

TEAL_M = "#5fb3ad"
TEAL_L = "#a9d6d2"
YEAR_S = 3.156e7
TYPES = OrderedDict([("slc", ("SLC (XL-FLASH class)", TEAL)), ("pslc_on_3d_tlc", ("pSLC on 3D TLC", TEAL_M)),
                     ("tlc_3d", ("3D TLC", "#7fa9a6"))])


def life_rows():
    """The 27 rows at the base over-provisioning (op = 0.28, the doc's table); the other 27 are op = 1.0."""
    rows = load("P5/nand_lifetime.json")
    close(len(rows), 54, 0, "lifetime rows")
    op = grab(r"\(op = ([0-9.]+), wa = 1\)", text(REPO / "docs/nand_lifetime.md"), "base op")
    base = [r for r in rows if r["op"] == op]
    close(len(base), 27, 0, "lifetime rows at base op")
    return base


def f_max(pe, rd, op, years, s, n, wa=1.0):
    """Largest share of the tier's pages readable per step for a life of `years` (docs/nand_lifetime.md)."""
    return pe * rd * (1 + op) / (years * YEAR_S * s * n * wa)


# ------------------------------------------------------------------------------------------------ mechanism
def fig_nand_mechanism():
    rows = life_rows()
    slc = {r["case"]: r for r in rows if r["type"] == "slc" and r["steps_per_s"] == 35}
    typ = slc["typical"]
    # the formula reproduces the file (5-year share, SLC typical, 35 steps/s)
    close(f_max(typ["pe"], typ["rd"], typ["op"], 5, 35, typ["pages_per_block"]), typ["f_max_5y"], 1e-4,
          "lifetime formula vs nand_lifetime.json")
    doc = text(REPO / "docs/nand_lifetime.md")
    step_ms = grab(r"every page read\s+every (\d+) ms step", doc, "check step ms", int)
    check_n = grab(r"([\d,]+) pages per block, 10⁵ P/E and no over-provisioning", doc, "check pages/block", int)
    pess = slc["pessimistic"]
    close(check_n, pess["pages_per_block"], 0, "check pages per block = SLC pessimistic")
    life_days = pess["pe"] / ((1000 / step_ms) * 1.0 * check_n / pess["rd"]) / 86400
    close(life_days, 34, 0.5, "every-page-every-step life (days)")
    close(typ["f_max_5y"] * 100, 9.1, 0.05, "SLC typical 5-year share at 35 steps/s (%)")

    apply()
    fig, ax = canvas(1700, 600)
    rd_e, pe_e = int(round(math.log10(typ["rd"]))), int(round(math.log10(typ["pe"])))
    sup = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")
    close(pess["rd"], typ["rd"], 0, "SLC rd same in check and typical")
    close(pess["pe"], typ["pe"], 0, "SLC P/E same in check and typical")
    rd_e_p = str(int(round(math.log10(pess["rd"])))).translate(sup)
    pe_e_p = str(int(round(math.log10(pess["pe"])))).translate(sup)
    steps = [
        ("Decode reads", "each step reads a\nshare f of the\ntier's pages", TEAL),
        ("Read disturb", "every page read\nslightly disturbs\nthe rest of its block", TEAL),
        ("Refresh", f"after 10{str(rd_e).translate(sup)} reads (SLC)\nthe controller\nrewrites the block", TEAL),
        ("Wear", f"each rewrite uses\n1 of 10{str(pe_e).translate(sup)} P/E cycles\n(SLC): the tier ages", RED),
    ]
    w, gap, x = 375, 55, 10
    for k, (t, b, c) in enumerate(steps):
        box(ax, x, 15, w, 215, c, t, b, body_size=24)
        if k < 3:
            arrow(ax, (x + w + 4, 122), (x + w + gap - 4, 122), color=INK2)
        x += w + gap
    label(ax, 850, 262, "A read does not wear a cell; the refresh it triggers does.", size=26, color=INK,
          weight="bold")
    box(ax, 10, 300, 880, 290, INK2, "Life condition for Y years", None, title_color=INK)
    ax.text(30, 395, "f ≤ P/E · rd · (1 + op) ÷ (Y years · s · n)", fontsize=28, color=INK, va="top")
    ax.text(30, 455, "f = share of the tier read per step,  s = steps per second\nn = pages per block,  op = spare capacity "
            f"({typ['op']:g})\nrd = reads before refresh,  P/E = rewrites a cell survives", fontsize=24,
            color=INK2, va="top", linespacing=1.25)
    box(ax, 930, 300, 760, 290, INK2, f"Check (SLC, FLINT's inputs: 10{rd_e_p} reads,\n10{pe_e_p} P/E, {check_n:,} pages per block, no spare)",
        f"all pages read each {step_ms} ms step → {life_days:.0f} days\nTypical SLC ({typ['pages_per_block']} pages per "
        f"block,\n{typ['op']:g} spare, 35 steps/s): {100 * typ['f_max_5y']:.1f} % per step\nfor a 5-year life",
        body_size=24, title_size=25, title_color=INK, rule_color=RED)
    save(fig, "fig_nand_mechanism", tight=False)
    return dict(life_days=life_days, f_typ=typ["f_max_5y"])


# ------------------------------------------------------------------------------------------------ lifetime shares
def fig_nand_life():
    rows = life_rows()
    want = {("slc", "pessimistic"): 2.3, ("slc", "typical"): 9.1, ("slc", "optimistic"): 36,
            ("pslc_on_3d_tlc", "pessimistic"): 0.012, ("pslc_on_3d_tlc", "typical"): 0.057,
            ("pslc_on_3d_tlc", "optimistic"): 1.2, ("tlc_3d", "pessimistic"): 0.001,
            ("tlc_3d", "typical"): 0.0034, ("tlc_3d", "optimistic"): 0.13}
    for (t, c), v in want.items():
        r = next(r for r in rows if r["type"] == t and r["case"] == c and r["steps_per_s"] == 35)
        close(r["f_max_5y"] * 100, v, v * 0.06, f"5-year share {t} {c} at 35 steps/s (%)")
    apply()
    fig, ax = plt.subplots(figsize=(17, 6.0))
    ax.set_yscale("log")
    ax.grid(axis="y", color=GRID)
    sps = sorted({r["steps_per_s"] for r in rows})
    for t, (name, c) in TYPES.items():
        get = lambda case: [100 * next(r["f_max_5y"] for r in rows if r["type"] == t and r["case"] == case
                                       and r["steps_per_s"] == s) for s in sps]
        lo, mid, hi = get("pessimistic"), get("typical"), get("optimistic")
        ax.fill_between(sps, lo, hi, color=c, alpha=0.18, lw=0)
        ax.plot(sps, mid, color=c, lw=4, marker="o", ms=14, mec="white", mew=2)
        ax.text(sps[-1] + 0.8, mid[-1], f"{name}", color=c, fontsize=25, weight="bold", va="center")
        i35 = sps.index(35)
        ax.text(35 + 0.6, mid[i35] * 1.5, f"{mid[i35]:.2g} %", color=c, fontsize=24, va="bottom", ha="left")
    ax.axhline(100, color=RED, lw=2.6)
    ax.text(15.3, 100 * 1.25, "weights and live KV cache: about all of it is read every step", color=RED,
            fontsize=25, va="bottom", ha="left")
    lo_ax = (math.log10(1e-3) - math.log10(1.5e-4)) / (math.log10(600) - math.log10(1.5e-4))  # stop at 0.001 %
    ax.axvline(35, color=INK2, lw=1.6, ls=(0, (3, 3)), ymin=lo_ax, ymax=0.84)
    ax.text(15.3, 2.2e-4, "shaded: pessimistic to optimistic inputs; line: typical", fontsize=24, color=INK2,
            va="bottom")
    ax.set_xlim(15, 66)
    ax.set_ylim(1.5e-4, 600)
    ax.set_xticks(sps)
    ax.spines["bottom"].set_bounds(15, 50)
    ticks = [1e-3, 1e-2, 1e-1, 1, 10, 100]
    ax.yaxis.set_major_locator(FixedLocator(ticks))
    ax.yaxis.set_minor_locator(NullLocator())
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g} %"))
    ax.set_xlabel("Decode steps per second (35 = the deck's 35 tok/s per user)")
    ax.set_ylabel("Share of the tier read per\nstep, 5-year life (log)", linespacing=1.1)
    save(fig, "fig_nand_life")


# ------------------------------------------------------------------------------------------------ NAND tier gain
def fig_nand_tier():
    a = load("EXP09/analysis.json")
    assert a["verdict"] == "does not pay", a["verdict"]
    sens = load("EXP09/summary_sens.json")
    sel = lambda isl, st: sorted((r for r in a["rows"] if r["isl"] == isl and r["setting"] == st),
                                 key=lambda r: r["d_tokens"])
    main = sel(131072, "gpu_equal_overheads")
    ds = [r["d_tokens"] for r in main]
    g = {t: [r["tiers"][t]["gain_4yr"] for r in main] for t in ("ll_slc", "slc", "pslc")}
    g64 = [r["tiers"]["ll_slc"]["gain_4yr"] for r in sel(65536, "gpu_equal_overheads")]
    dram = main[0]["dram_only_4yr"]
    close(dram, 1.03, 0.001, "DRAM-only V3.2 128k GPU-equal per four-year $")
    for v, w in zip(g["ll_slc"], (0.423, 0.589, 0.62, 0.62)):
        close(v, w, 0.006, "low-latency SLC tier gain")
    close(max(g["slc"]), 0.19, 0.006, "planar SLC best gain")
    fav = {}
    for r in sens:
        if r["setting"] != "gpu_equal_overheads":
            continue
        ratios = [v["ratio"] / r["best"]["ratio"] for k, v in r["best_by_tier"].items() if k.startswith("ll_slc")]
        fav[r["d_tokens"]] = (min(ratios), max(ratios))
    close(fav[4096][0], 0.87, 0.006, "favourable sensitivity low")
    close(fav[65536][1], 0.98, 0.006, "favourable sensitivity high")

    apply()
    fig, ax = plt.subplots(figsize=(17, 6.0))
    ax.set_xscale("log", base=2)
    ax.grid(axis="y", color=GRID)
    ax.axhline(1.0, color=INK2, lw=2.6)
    ax.text(ds[0] * 0.92, 1.03, f"DRAM-only GDDR7 chassis ({dram:.2f}× B300 per four-year $)", fontsize=25,
            color=INK2, va="bottom")
    ax.plot(ds, g["ll_slc"], color=TEAL, lw=4.2, marker="o", ms=16, mec="white", mew=2, zorder=4)
    ax.plot(ds, g64, color=TEAL, lw=3, ls=(0, (5, 3)), marker="o", ms=11, mec="white", mew=1.5, zorder=3)
    ax.plot(ds, g["pslc"], color=TEAL_M, lw=3.4, marker="o", ms=13, mec="white", mew=2)
    ax.plot(ds, g["slc"], color="#7fa9a6", lw=3.4, marker="o", ms=13, mec="white", mew=2)
    xr = ds[-1] * 1.12
    ax.text(xr, g["ll_slc"][-1], "low-latency SLC, 128k", color=TEAL, fontsize=25, weight="bold", va="center")
    ax.text(xr, g64[-1] - 0.02, "same, 64k", color=TEAL, fontsize=24, va="center")
    ax.text(xr, g["pslc"][-1] + 0.02, "pSLC, 128k", color=TEAL_M, fontsize=24, va="center")
    ax.text(xr, g["slc"][-1] - 0.03, "planar SLC, 128k", color="#7fa9a6", fontsize=24, va="center")
    for d, (lo, hi) in fav.items():
        ax.plot([d, d], [lo, hi], color=TEAL, lw=9, alpha=0.35, solid_capstyle="round")
        ax.plot([d, d], [lo, hi], ls="", marker="D", ms=12, mfc="white", mec=TEAL, mew=2.4)
    ax.text(fav and 4096 * 1.12, np.mean(fav[4096]), "every flash input favourable,\n4 tokens per page: "
            f"{min(v[0] for v in fav.values()):.2f}–{max(v[1] for v in fav.values()):.2f}×", fontsize=24, color=TEAL,
            va="center")
    ax.annotate("writes bind", xy=(ds[0], g["ll_slc"][0]), xytext=(ds[0] * 1.08, 0.30), fontsize=24, color=INK2,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=1.6))
    ax.text(ds[2], g["ll_slc"][2] + 0.04, "random reads per second bind", fontsize=24, color=INK2, ha="center",
            va="bottom")
    ax.set_xlim(ds[0] * 0.85, ds[-1] * 4.6)
    ax.spines["bottom"].set_bounds(ds[0], ds[-1])
    ax.set_xticks(ds)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v / 1024:g}k"))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_ylim(0, 1.12)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
    ax.set_xlabel("Decode tokens per KV write, D (log scale)", x=0.3)
    ax.set_ylabel("Tokens per four-year $,\nwith NAND tier ÷ DRAM only", linespacing=1.1)
    save(fig, "fig_nand_tier")
    return dict(g=g, g64=g64, fav=fav)


FIGS = OrderedDict([("mechanism", fig_nand_mechanism), ("life", fig_nand_life), ("tier", fig_nand_tier)])

if __name__ == "__main__":
    for k in sys.argv[1:] or FIGS:
        out = FIGS[k]()
        if out:
            print(k, out)

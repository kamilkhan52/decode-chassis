"""fig_tornado (slide 20, risks): what moves the DeepSeek-R1 ratio most.

Drawn in real units since 14 Dec 2026 (Kamil's "No ratio axes" rule): x = the chassis's tokens/s per $1M of purchase price
(log), the HGX B300's value as an orange reference line (a thin orange bar where the B300's own price moves), 1.5 x the
B300 as the support bar; the chassis ÷ B300 ratios are only labels. Conversion to real units: see the block after R.sort.

Metric: tokens/s per PURCHASE $, chassis ÷ HGX B300, DeepSeek-R1 FP4, 35 tok/s per user, MTP both sides. Central case:
GPU-equal overheads, as fitted, 1.01x (results/EXP06/run/analysis.csv). Each row is a low–high range read from a file;
two rows come from runs whose own central case is not 1.01 (marked with a hollow diamond at that base, and named in the
row label): MTP acceptance (reference setting, 0.89) and chassis part prices (experiment 4, design case, 1.03).

Rows and sources (all [model] unless stated):
- attention software at launch: results/EXP07/analysis.json part_a (eta 0.078 -> 0.45; eta 0.318 -> 1.01) and the EXP07
  note's review table (eta 0.201 -> 0.78, parsed from experiments/EXP07_*.md); public SGLang kernel 0.31:
  results/EXP07/sglang_followup.json NVIDIA_H100_NVL.per_usd_gpu_equal[0]. Kernel ratios R are [measured].
- memory bandwidth achieved: GPU-equal uses the EXP01-fitted HBM efficiency 0.76 (results/EXP01/fit.json); the reference
  setting is identical except efficiency 0.62 (tools/run_exp02.py SETTINGS) -> 0.89 (EXP06 analysis.csv); EXP16's
  H100-measured whole-model stress (efficiency 0.23–0.32) -> results/EXP16/bandwidth_sensitivity.json rows[].result.per_usd
  (0.29 / 0.51; same reference chassis held fixed). Per four-year $ that stress is 0.23–0.40 (not plotted: other metric).
- HGX B300 price: ratio x price / $425k (per purchase $ is exactly linear in the GPU price); $400k = tools/run_exp02.py
  GPU_PRICE low; $650k = vault assets/prices_notes.md "HGX B300 8-GPU, server only" high (street).
- design cost (NRE): ratio x P / (P + NRE / boxes), P = EXP06 GPU-equal design price_usd; NRE = commodity-memory design mid
  $200M (tools/s3_sensitivity.py NRE_USD, from docs/lit/H_nre_custom_chip_and_dram.md [estimate]); boxes 20,000 / 5,000 /
  1,000 (same file, VOLUMES). Computed here, the same adder S3 applies to four-year cost.
- GPU's unexplained measured speed-up shared by the chassis: EXP06 analysis.csv symmetric_per_usd (1.57).
- fixed per-layer and fabric costs: EXP06 settings optimistic_overheads (8 µs per layer, 0.5x collective latency, 1.23)
  and base / design case (20 µs, 1.08) vs GPU-equal 53 µs.
- MTP acceptance alpha 0.62–0.79: EXP06 reference_alpha_low / _high (0.74 / 1.09) around reference 0.89.
- chassis part prices low / high: results/EXP04/analysis.csv cheap_parts / dear_parts (2.13 / 0.40) around base 1.03.
Usage: cd deck_figs && python3 -B fam_c_tornado.py
"""
import ast
import csv
import glob
import json
import re
from pathlib import Path

from style import apply, save, BLUE, ORANGE, RED, INK, INK2, MUTED, GRID, SURFACE, LIGHT, RES, REPO
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, NullLocator

VAULT = Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis")


def csv_rows(path):
    return {r["setting"]: r for r in csv.DictReader(open(path))
            if r["model"] == "deepseek_v3" and float(r["tok_s_user"]) == 35}


e6 = csv_rows(RES / "EXP06" / "run" / "analysis.csv")
e4 = csv_rows(RES / "EXP04" / "analysis.csv")
base = float(e6["gpu_equal_overheads"]["per_usd"])
P = float(e6["gpu_equal_overheads"]["price_usd"])

# attention software
e7 = json.loads((RES / "EXP07" / "analysis.json").read_text())
pa = {r["eta_attn"]: r["per_usd"] for r in e7["part_a"] if r["setting"] == "gpu_equal_overheads"}
note7 = Path(glob.glob(str(REPO / "experiments" / "EXP07_*.md"))[0]).read_text()
k_hi = float(re.search(r"\|\s*0\.201\s*\|\s*([0-9.]+)×", note7).group(1))
sgl = json.loads((RES / "EXP07" / "sglang_followup.json").read_text())["NVIDIA_H100_NVL"]["per_usd_gpu_equal"][0]
# memory bandwidth achieved
eta_fit = json.loads((RES / "EXP01" / "fit.json").read_text())["params"]["eta_mem"]
bw = {r["scenario"]: r for r in json.loads((RES / "EXP16" / "bandwidth_sensitivity.json").read_text())["rows"]}
ref = float(e6["reference"]["per_usd"])
# B300 price
src = (REPO / "tools" / "run_exp02.py").read_text()
gp = ast.literal_eval(re.search(r"GPU_PRICE = (\{[^}]*\})", src).group(1))
m = re.search(r"\| HGX B300 8-GPU, server only \| (\d+) K \| (\d+) K \| (\d+) K \|", (VAULT / "assets" / "prices_notes.md").read_text())
street_hi = float(m.group(3)) * 1e3
# NRE
s3 = (REPO / "tools" / "s3_sensitivity.py").read_text()
nre_src = re.search(r"NRE_USD = (\{.*\})\n", s3).group(1)
NRE = eval(nre_src, {"dict": dict})            # literal dicts of numbers only
VOL = ast.literal_eval(re.search(r"VOLUMES = (\([^)]*\))", s3).group(1))
nre_mid = NRE["commodity"]["mid"]
nre = {n: base * P / (P + nre_mid / n) for n in VOL}

# settings table of experiments 4-6 (per-layer overhead µs, collective factor, memory efficiency) and per-hardware alpha
src4 = (REPO / "tools" / "run_exp04.py").read_text()
ST = ast.literal_eval(re.search(r"SETTINGS = (\{.*?\n\})", src4, re.S).group(1))
a_hw = json.loads((RES / "EXP03" / "mtp_fit.json").read_text())["alpha_per_hw"]   # reference_alpha_low/high = b200 / gb300
eta_lo, eta_hi = bw["observed_low"]["assumed_eta_mem"], bw["observed_high"]["assumed_eta_mem"]
gfac = float(e6["gpu_equal_overheads"]["gpu_factor"])
b4 = float(e4["base"]["per_usd"])


def pct(v):
    return f"{100 * v:.0f} %"


R = [  # label (name|detail), low, high, own base, -, -, internal points
    (f"Chassis part prices, low–high|◇ earlier run; B300 \\$500k / \\$400k",
     float(e4["dear_parts"]["per_usd"]), float(e4["cheap_parts"]["per_usd"]), b4, "", "", []),
    (f"Memory bandwidth (◇ reference {ref:.2f})|H100-measured {100 * eta_lo:.0f}–{pct(eta_hi)} of spec",
     bw["observed_low"]["result"]["per_usd"], ref, ref,
     "", "", [(bw["observed_high"]["result"]["per_usd"], "")]),
    ("Attention software at launch|dark: measured; ○ SGLang kernel", pa[0.078], base, base, "", "", [(k_hi, "")]),
    (f"Design cost (\\${nre_mid / 1e6:.0f}M one-time) per box|over " + " / ".join(f"{n:,}" for n in sorted(VOL, reverse=True))
     + " boxes", nre[min(VOL)], base, base, "", "", [(nre[n], "") for n in VOL if n != min(VOL)]),
    (f"HGX B300 price (orange bar)|\\${gp['low'] / 1e3:.0f}k (model low) to \\${street_hi / 1e3:.0f}k (street)",
     base * gp["low"] / gp["mid"], base * street_hi / gp["mid"], base, "", "", []),
    (f"GPU's measured speed-up shared|chassis also gets the {gfac:.2f}× gap", base,
     float(e6["gpu_equal_overheads"]["symmetric_per_usd"]), base, "", "", []),
    (f"Speculative decoding acceptance|{a_hw['b200']:.2f}–{a_hw['gb300']:.2f}; ◇ base: reference {ref:.2f}",
     float(e6["reference_alpha_low"]["per_usd"]), float(e6["reference_alpha_high"]["per_usd"]), ref, "", "", []),
    (f"Per-layer and fabric overheads|{ST['gpu_equal_overheads'][1]} µs (GPU-equal), {ST['base'][1]} µs, "
     f"{ST['optimistic_overheads'][1]} µs", base, float(e6["optimistic_overheads"]["per_usd"]), base,
     "", "", [(float(e6["base"]["per_usd"]), "")]),
]
assert ST["gpu_equal_overheads"][1] == 53 and ST["base"][1] == 20 and ST["optimistic_overheads"][1] == 8
assert ST["reference"][3] == 0.62 and round(a_hw["b200"], 2) == 0.62 and round(a_hw["gb300"], 2) == 0.79

# Values INVENTORY / notes quote
def near(a, b, tol=0.006):
    return abs(a - b) <= tol


assert near(gfac, 1.55)
assert near(base, 1.01, 0.006) and near(ref, 0.89) and near(pa[0.078], 0.45) and near(k_hi, 0.78) and near(sgl, 0.31)
assert near(eta_fit, 0.76) and bw["reference"]["assumed_eta_mem"] == 0.62 and near(bw["reference"]["result"]["per_usd"], ref, 0.001)
assert near(bw["observed_low"]["result"]["per_usd"], 0.29) and near(bw["observed_high"]["result"]["per_usd"], 0.51)
assert near(bw["observed_low"]["result"]["four_year"], 0.23) and near(bw["observed_high"]["result"]["four_year"], 0.40)
assert gp == {"low": 400e3, "mid": 425e3, "high": 500e3} and street_hi == 650e3
assert NRE["commodity"] == {"low": 80e6, "mid": 200e6, "high": 450e6} and tuple(VOL) == (1000, 5000, 20000)
assert near(float(e6["gpu_equal_overheads"]["symmetric_per_usd"]), 1.57) and near(float(e6["optimistic_overheads"]["per_usd"]), 1.23)
assert near(float(e6["reference_alpha_low"]["per_usd"]), 0.74) and near(float(e6["reference_alpha_high"]["per_usd"]), 1.09)
assert near(float(e4["cheap_parts"]["per_usd"]), 2.13) and near(float(e4["dear_parts"]["per_usd"]), 0.40)
assert near(float(e4["base"]["per_usd"]), 1.03)

R.sort(key=lambda r: r[2] / r[1], reverse=True)       # widest (log) span on top

# Real units (Kamil 6 Dec, DECK_RULES "No ratio axes"): every row is drawn as the chassis's tokens/s per $1M of purchase
# price (= tokens/s per $1,000, so "thousand tokens/s per $1M"). ratio x the B300's own value in the run the ratio comes
# from. Experiments 6, 7 and 16 share one B300 (EXP06 case file: gpu_tok_s / gpu_price_usd); experiment 4's part-price
# cases price the B300 differently (cheap parts with a $400k B300, dear parts with $500k: their case files), and the
# B300-price row moves the B300, not the chassis. Ratios stay as labels.
c6 = json.loads((RES / "EXP06" / "run" / "cases" / "deepseek_v3_fp4_35_gpu_equal_overheads.json").read_text())
G = c6["gpu_tok_s_per_kusd"]                                   # HGX B300, tokens/s per $1,000 = thousand per $1M
assert near(G, c6["gpu_tok_s"] / c6["gpu_price_usd"] * 1e3, 1e-9) and c6["gpu_price_usd"] == gp["mid"]
assert all(abs(r["result"]["gpu_tok_s"] - c6["gpu_tok_s"]) < 1e-6 for r in bw.values())          # EXP16: same B300
near6 = abs(c6["best"]["tok_s_per_kusd"] / G - base) < 0.0006
assert near6, (c6["best"]["tok_s_per_kusd"] / G, base)
c4 = {k: json.loads((RES / "EXP04" / "cases" / f"deepseek_v3_fp4_35_{k}.json").read_text())
      for k in ("base", "cheap_parts", "dear_parts")}
for k, c in c4.items():                                         # case files reproduce the analysis.csv ratios
    assert abs(c["best"]["tok_s_per_kusd"] / c["gpu_tok_s_per_kusd"] - float(e4[k]["per_usd"])) < 0.0006, k
assert c4["cheap_parts"]["gpu_price_usd"] == 400e3 and c4["dear_parts"]["gpu_price_usd"] == 500e3
assert c4["base"]["gpu_price_usd"] == 425e3


def row_abs(r):
    """-> dict with chassis low/high/base and inner points in thousand tokens/s per $1M, and a B300 range if it moves."""
    lab, lo, hi, b0, _, _, extra = r
    d = dict(lab=lab, rlo=lo, rhi=hi, rb=b0, lo=lo * G, hi=hi * G, b0=b0 * G, extra=[v * G for v, _ in extra],
             gpu=None)
    if lab.startswith("Chassis part prices"):
        d.update(lo=c4["dear_parts"]["best"]["tok_s_per_kusd"], hi=c4["cheap_parts"]["best"]["tok_s_per_kusd"],
                 b0=c4["base"]["best"]["tok_s_per_kusd"],
                 gpu=(c4["dear_parts"]["gpu_tok_s_per_kusd"], c4["cheap_parts"]["gpu_tok_s_per_kusd"]))
    if lab.startswith("HGX B300 price"):                       # chassis fixed; the B300 moves with its price
        d.update(lo=base * G, hi=base * G, gpu=(G * gp["mid"] / street_hi, G * gp["mid"] / gp["low"]))
    return d


A = [row_abs(r) for r in R]
apply()
fig, ax = plt.subplots(figsize=(17, 8.4))   # 7.7 -> 8.4 in: a second header line (B300 reference, label key)
import matplotlib.transforms as mtr
tr = mtr.blended_transform_factory(ax.transAxes, ax.transData)
ax.set_xscale("log")
ax.axvline(G, color=ORANGE, lw=3.0, zorder=1)
ax.axvline(1.5 * G, color=RED, lw=2.2, ls=(0, (6, 4)), zorder=1)
ax.grid(axis="x", color=GRID, lw=1)
H = 0.44
GREEN = "#2E7D32"   # better than central (orchestrator: blue is reserved for chassis)


def rlab(x, y, r, side, **kw):
    kw.setdefault("color", INK)
    kw.setdefault("fontsize", 25)
    if side == "left":
        ax.text(x / 1.035, y, f"{r:.2f}×", ha="right", va="center", **kw)
    else:
        ax.text(x * 1.035, y, f"{r:.2f}×", ha="left", va="center", bbox=dict(fc=SURFACE, ec="none", pad=1),
                zorder=6, **kw)


for y, d in enumerate(A):
    lab, lo, hi, b0 = d["lab"], d["lo"], d["hi"], d["b0"]
    if d["gpu"]:                                               # thin orange bar: the B300 where its price moves
        gy = y + 0.30 if not lab.startswith("HGX") else y
        ax.barh(gy, d["gpu"][1] - d["gpu"][0], left=d["gpu"][0], height=0.13 if gy != y else 0.30, color=ORANGE,
                zorder=2, edgecolor="none")
    if lo < b0 - 1e-9:
        ax.barh(y, b0 - lo, left=lo, height=H, color=RED, alpha=0.78, zorder=2, edgecolor="none")
    if hi > b0 + 1e-9:
        ax.barh(y, hi - b0, left=b0, height=H, color=GREEN, alpha=0.85, zorder=2, edgecolor="none")
    if lab.startswith("Attention"):      # the measured at-launch range, darker; public SGLang kernel beyond it
        ax.barh(y, k_hi * G - lo, left=lo, height=H, color="#b3261e", zorder=3, edgecolor="none")
        ax.scatter(sgl * G, y, s=150, facecolors=SURFACE, edgecolors=RED, linewidths=2.5, zorder=4)
        rlab(sgl * G, y, sgl, "left", fontsize=24, color=RED)
    for v in d["extra"]:
        ax.plot([v, v], [y - H / 2, y + H / 2], color=SURFACE, lw=3, zorder=4)
    own = abs(d["rb"] - base) > 0.01
    ax.scatter(b0, y, s=170 if own else 120, marker="D" if own else "o", facecolors=SURFACE if own else INK,
               edgecolors=INK, linewidths=2.2, zorder=5)
    if lab.startswith("HGX"):                                  # ratios at the B300's two prices
        rlab(d["gpu"][0], y, base * street_hi / gp["mid"], "left")
        rlab(d["gpu"][1], y, base * gp["low"] / gp["mid"], "right")
    else:
        if lo < b0 - 1e-9 and not lab.startswith("Attention"):
            rlab(lo, y, d["rlo"], "left")
        if lab.startswith("Attention"):
            ax.text(lo * 1.03, y, f"{d['rlo']:.2f}×", ha="left", va="center", fontsize=24, color="white")
        if hi > b0 + 1e-9:
            rlab(max(hi, d["gpu"][1]) if d["gpu"] else hi, y, d["rhi"], "right")
    name, detail = lab.split("|")
    ax.text(-0.015, y + 0.02, name, transform=tr, ha="right", va="bottom", fontsize=24.5, color=INK)
    ax.text(-0.015, y + 0.04, detail, transform=tr, ha="right", va="top", fontsize=24, color=INK2)
ax.set_yticks([])
ax.set_ylim(len(R) - 0.5, -1.45)
ax.set_xlim(21, 360)
ticks = [30, 50, 70, 100, 150, 200, 300]
ax.xaxis.set_major_locator(FixedLocator(ticks))
ax.xaxis.set_minor_locator(NullLocator())
ax.set_xticklabels([f"{t:g}" for t in ticks])
ax.set_xlabel("Thousand tokens/s per \\$1M purchase price (log scale)")
ax.spines["left"].set_visible(False)
# header rows
ax.text(G / 1.02, -0.62, f"HGX B300 (\\${gp['mid'] / 1e3:.0f}k): {G:.0f}", ha="right", va="center", fontsize=25,
        color=ORANGE, weight="bold")
ax.text(1.5 * G * 1.02, -0.62, f"1.5 × B300 = {1.5 * G:.0f}", ha="left", va="center", fontsize=25, color=RED)
ax.text(0.005, -1.15, "labels: chassis ÷ B300 at that point", transform=tr, ha="left", va="center", fontsize=24,
        color=INK2)
ax.text(0.995, -1.15, f"● chassis, central: {base * G:.0f} ({base:.2f}×)", transform=tr, ha="right", va="center",
        fontsize=24, color=INK, bbox=dict(fc=SURFACE, ec="none", pad=2), zorder=6)
fig.text(0.012, 0.071, "red / green: chassis worse /", ha="left", va="center", fontsize=24, color=INK)
fig.text(0.012, 0.030, "better than its central value", ha="left", va="center", fontsize=24, color=INK)
fig.subplots_adjust(left=0.37, right=0.985, top=0.978, bottom=0.113)
save(fig, "fig_tornado", tight=False)
for d in A:
    print(f"{d['lab'].split('|')[0]:45s} chassis {d['lo']:.1f}-{d['hi']:.1f} base {d['b0']:.1f} "
          f"B300 {[round(v, 1) for v in d['gpu']] if d['gpu'] else round(G, 1)} ratio {d['rlo']:.2f}-{d['rhi']:.2f}")
print("SGLang", sgl, "NRE", {n: round(v, 3) for n, v in nre.items()}, "P", P)

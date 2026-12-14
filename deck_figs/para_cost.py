"""Slide 'para_cost' figure (13 Dec, paradigm section): where the money goes, HGX B300 server against our two HBM designs.

Left: four-year cost in $k as stacked bars: purchase price split into the evaluator's own items, plus four years of energy
and facility at provisioned power (kW x search/evaluator.py PER_KW_4YR = $6,297 per kW). The B300 is one bar: the project
prices it at $425k server-only (model/split_decode.py GPU_PRICE['mid']); no sourced split of that price into GPUs with
NVIDIA's margin and the rest exists in the repo or the vault price notes (docs/final_report.md: "NVIDIA's margin is inside
it; the evaluator does not separate it"), so it is drawn whole and labelled so.
Chassis items (search/evaluator.py build_design -> model/chassis.py build, evaluator v5.7, mid inputs) [model]:
  parts['chips'] = n x (logic die + package) / (1 - silicon_margin); parts['memory'] = in-package HBM, which carries the same
  margin (evaluator MEMORY_MARGIN, _in_package); so build cost = (chips + memory) x (1 - m) and the seller's margin is the rest.
  HBM stacks at cost = memory x (1 - m); logic dies = n x die_usd; package and interposer = n x package_usd (after _in_package:
  substrate, interposer area, stack attach, scrap at assembly yield); host, links, board/power/enclosure from parts;
  integrator markup = price - bill of materials (oem_margin 0.13).
Designs: HBM3E 9 chips x 8 stacks (search/seeds/v57/a_hbm3e.py = results/PHASE7/rack_carryover.json 'hbm3e'), and HBM4
9 chips x 6 stacks, 175 FLOP/byte (results/EXP54/partB.json q1_hbm4_9x6_175_torus).
Right: for scale, one B200 GPU: Epoch AI's build-cost estimate against its reported sale price (vault assets/prices.csv rows
"NVIDIA B200 manufacturing cost (Epoch AI)" and "NVIDIA B200 sale price per chip (as cited by Epoch AI)") [analyst estimate];
a B200, not a B300 (no public B300 split exists).
data() also returns the Qwen3 coding per-dollar and per-box values used by deck_figs/para_value.py (r34 split).
Run: python3 -B deck_figs/para_cost.py   (from ~/decode-chassis)
"""
import copy
import json
import re
import sys
import csv
from pathlib import Path

from matplotlib.patches import Patch, Rectangle

from style import GRID, HBM, HBM_L, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, REPO, RES, SURFACE, apply, plt, save

sys.path.insert(0, str(REPO))
from search import evaluator as E  # noqa: E402
from model.split_decode import GPU_KW, GPU_PRICE  # noqa: E402
import model.chassis as Ch  # noqa: E402

FS = 22
PLUM_GREY = "#b9a3b6"  # logic dies + package (r34: mid plum is reserved for one meaning per slide)
GREY_D, GREY_M, GREY_L = "#7e7b74", "#b8b5ad", "#d9d6ce"   # host / links, board, power, case / integrator markup
GREY_E = "#f0efe9"    # energy fill
VAULT = Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis/assets")


def close(got, want, tol, what):
    if abs(got - want) > tol:
        raise SystemExit(f"ASSERT FAILED {what}: file/model gives {got!r}, expected {want!r} +- {tol}")


def itemise(d):
    d = E.validate(copy.deepcopy(d))
    b, I = E.build_design(copy.deepcopy(d), "mid")
    s = E.score(copy.deepcopy(d))
    n, m = d["chips"], I["silicon"]["silicon_margin"]["mid"]
    P = b["parts"]
    assert E.MEMORY_MARGIN and I["memory"][d["memory"]]["package"]["memory_margin"], "HBM must carry the seller's margin"
    assert set(P) == {"chips", "memory", "boards", "fabric", "host", "power_cooling", "mechanical"}, P.keys()
    dies, pkg = n * b["die_usd"], n * I["silicon"]["package_usd"]["mid"]
    close(dies + pkg, P["chips"] * (1 - m), 1, "dies + package = chips x (1 - m)")
    hbm = P["memory"] * (1 - m)
    raw = Ch.load_inputs(3)["memory"][d["memory"]]["usd_per_gb"]["mid"]      # $/GB before scrap and margin
    close(hbm, n * d["units_per_chip"] * d["capacity_gb_per_unit"] * raw / b["package_yield"], 1, "HBM at cost")
    margin = (P["chips"] + P["memory"]) * m
    items = dict(hbm=hbm, logic=dies + pkg, margin=margin, host=P["host"],
                 rest=P["fabric"] + P["boards"] + P["power_cooling"] + P["mechanical"],
                 oem=b["price_usd"] - b["bom_usd"])
    close(sum(items.values()), b["price_usd"], 1, "items sum to price")
    close(s["price_usd"], b["price_usd"], 1, "score price = build price")
    energy = s["power_kw_provisioned"] * E.PER_KW_4YR
    return dict(d=d, b=b, s=s, m=m, items=items, links=P["fabric"], dies=dies, pkg=pkg, raw=raw,
                energy=energy, c4=b["price_usd"] + energy, oem_rate=I["system"]["oem_margin"]["mid"],
                accel_cost=(P["chips"] + P["memory"]) * (1 - m) / n, accel_sell=(P["chips"] + P["memory"]) / n)


def data():
    rc = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())["designs"]
    p54 = json.loads((RES / "EXP54" / "partB.json").read_text())["q1_hbm4_9x6_175_torus"]
    e3, e4 = itemise(rc["hbm3e"]["design"]), itemise(p54["design"])
    # identity of the designs (brief / slide spec_redesign)
    assert (e3["d"]["chips"], e3["d"]["units_per_chip"], e3["d"]["capacity_gb_per_unit"], e3["d"]["logic_dies"]) == (9, 8, 24, 2)
    assert (e4["d"]["chips"], e4["d"]["units_per_chip"], e4["d"]["flop_per_byte"], e4["d"]["fabric"]) == (9, 6, 175, "torus2d")
    close(e3["b"]["price_usd"] / 1e3, 148.2, 0.1, "HBM3E price $k (EXP43 v57 refine, $148k)")
    close(e4["b"]["price_usd"] / 1e3, 180.4, 0.1, "HBM4 9x6 price $k (EXP54 partB, $180k)")
    close(e4["b"]["mem_gb_total"], 1296, 1, "HBM4 9x6 capacity GB")
    close(e4["b"]["bw_total_tbs"], 110.6, 0.1, "HBM4 9x6 TB/s")
    sp = json.loads((RES / "PHASE7" / "spec_price.json").read_text())["families"]["hbm3e"]
    close(e3["c4"], sp["c4_usd"], 2, "HBM3E four-year cost vs PHASE7 spec_price")
    close(e3["s"]["power_kw_provisioned"], sp["power_kw_provisioned"], 0.01, "HBM3E provisioned kW")
    mp = json.loads((RES / "EXP67" / "merchant_price.json").read_text())["families"]["hbm3e"]
    close(e3["accel_cost"], mp["accel_build_cost_usd"], 1, "HBM3E accelerator build cost (EXP67)")
    close(e3["accel_sell"], mp["accel_price_at_m05_usd"], 1, "HBM3E accelerator price at m 0.5 (EXP67)")
    assert e3["m"] == 0.5 and e3["oem_rate"] == 0.13 and E.PER_KW_4YR == 6297
    close(e3["raw"], 15, 0, "HBM3E $/GB mid")
    close(e4["raw"], 32, 0, "HBM4 $/GB mid (2027 press level)")
    b300 = dict(price=GPU_PRICE["mid"], energy=GPU_KW * E.PER_KW_4YR)
    b300["c4"] = b300["price"] + b300["energy"]
    assert (GPU_PRICE["mid"], GPU_KW) == (425e3, 14.0)
    rep = (REPO / "docs" / "final_report.md").read_text()
    assert "NVIDIA's margin is inside it; the" in rep and "evaluator does not separate it" in rep, "B300 split statement moved"
    # Qwen3 coding per four-year $ (speculation on both sides, margin 0.5)
    q = json.loads((RES / "EXP57" / "applied.json").read_text())["families"]["hbm3e"]["blcoder"]
    a4 = p54["applied"]["blcoder"]
    per_usd = {"hbm3e": (q["gpu_favourable_r1"], q["primary"]), "hbm4": (a4["applied_r1_bound"], a4["applied_primary"])}
    close(per_usd["hbm3e"][0], 0.952, 0.001, "HBM3E Qwen3 coding low"); close(per_usd["hbm3e"][1], 1.111, 0.001, "high")
    close(per_usd["hbm4"][0], 0.920, 0.001, "HBM4 9x6 Qwen3 coding low"); close(per_usd["hbm4"][1], 1.073, 0.001, "high")
    close(sp["workloads"]["qwen3_coding"]["standing"]["lo"], per_usd["hbm3e"][0], 1e-9, "spec_price standing = EXP57")
    k3, k4 = e3["c4"] / b300["c4"], e4["c4"] / b300["c4"]
    per_box = {"hbm3e": tuple(v * k3 for v in per_usd["hbm3e"]), "hbm4": tuple(v * k4 for v in per_usd["hbm4"])}
    close(per_box["hbm3e"][0], 0.42, 0.006, "HBM3E per box low (final report 2.4: 0.42-0.49)")
    close(per_box["hbm3e"][1], 0.49, 0.006, "HBM3E per box high")
    return e3, e4, b300, per_usd, per_box, (k3, k4)


def b200():
    rows = list(csv.DictReader(open(VAULT / "prices.csv")))
    cost = next(r for r in rows if r["item"].startswith("NVIDIA B200 manufacturing cost (Epoch AI)"))
    sale = next(r for r in rows if r["item"].startswith("NVIDIA B200 sale price per chip (as cited by Epoch AI)"))
    out = dict(cost=float(cost["mid_usd"]), sale_lo=float(sale["low_usd"]), sale_hi=float(sale["high_usd"]),
               sale_mid=float(sale["mid_usd"]))
    assert (out["cost"], out["sale_lo"], out["sale_hi"]) == (6250, 30000, 40000), out
    assert "epoch.ai" in cost["source_url"] and cost["source_type"] == "teardown_bom", cost
    return out


def rng(lo, hi):
    return f"{lo:.2f}" if hi - lo < 0.005 else f"{lo:.2f}–\n{hi:.2f}"


def main(name="para_cost"):
    e3, e4, b300, per_usd, per_box, (k3, k4) = data()
    bb = b200()
    apply()
    plt.rcParams["hatch.linewidth"] = 2.0
    fig = plt.figure(figsize=(17.2, 6.0))
    ax = fig.add_axes([0.068, 0.17, 0.30, 0.77])       # stacked bars
    tx = fig.add_axes([0.385, 0.02, 0.37, 0.96])      # drawn table
    sx = fig.add_axes([0.845, 0.17, 0.145, 0.56])     # for scale: one B200
    tx.axis("off")

    # stack order: HBM and the margin first, so "HBM + margin" is one contiguous block for the bracket
    segs = [("hbm", "HBM stacks at cost (\\$15 / \\$32 per GB)", HBM, None),
            ("margin", "builder's margin 0.5 (price = 2 × build)", "white", "xx"),
            ("logic", "logic dies + package, at cost", PLUM_GREY, None),
            ("host", "host CPUs and NICs", GREY_D, None),
            ("rest", "links, board, power supplies, case", GREY_M, None),
            ("oem", "integrator (server builder) markup 13 %", GREY_L, None)]
    bw = 0.55
    ax.bar(0, b300["price"] / 1e3, bw, color=ORANGE, edgecolor=ORANGE)
    ax.bar(0, b300["energy"] / 1e3, bw, bottom=b300["price"] / 1e3, color=GREY_E, edgecolor=MUTED, hatch="..", lw=1.2)
    ax.text(0, b300["price"] / 2e3, "no\npublic\nsplit", ha="center", va="center", fontsize=FS - 4,
            color="white", fontweight="bold", linespacing=1.1)
    shares = []
    for x, e in ((1.15, e3), (2.3, e4)):
        y = 0.0
        for key, _, col, hat in segs:
            v = e["items"][key] / 1e3
            if key == "hbm" and e is e4:                # r37 G5: HBM4 light plum with a plum edge, HBM3E dark plum
                ax.bar(x, v, bw, bottom=y, color=HBM_L, edgecolor=HBM, lw=1.6)
                y += v
                continue
            ax.bar(x, v, bw, bottom=y, color=col, edgecolor=HBM if key == "margin" else (MUTED if key == "oem" else "white"),
                   hatch=hat, lw=1.4 if key == "margin" else 0.8)
            y += v
        ax.bar(x, e["energy"] / 1e3, bw, bottom=y, color=GREY_E, edgecolor=MUTED, hatch="..", lw=1.2)
        # bracket over HBM + margin, as a share of the purchase price
        top = (e["items"]["hbm"] + e["items"]["margin"]) / 1e3
        share = top * 1e3 / e["b"]["price_usd"]
        shares.append(share)
        xb = x + bw / 2 + 0.05
        ax.plot([xb, xb + 0.05, xb + 0.05, xb], [0.5, 0.5, top, top], color=INK, lw=1.8, clip_on=False)
        ax.text(xb + 0.09, top / 2, f"{100 * share:.0f} %", ha="left", va="center", fontsize=FS - 4, color=INK)
    for x, price, c4 in ((0, b300["price"], b300["c4"]), (1.15, e3["b"]["price_usd"], e3["c4"]), (2.3, e4["b"]["price_usd"], e4["c4"])):
        ax.plot([x - bw / 2 - 0.06, x + bw / 2 + 0.06], [price / 1e3] * 2, color=INK, lw=3, solid_capstyle="butt")
        ax.text(x + bw / 2 + 0.08, price / 1e3, f"${price / 1e3:.0f}k" + (" est." if x == 0 else ""), ha="left",
                va="center", fontsize=FS - 4, color=INK, fontweight="bold")
        ax.text(x, c4 / 1e3 + 8, f"4 yr ${c4 / 1e3:.0f}k", ha="center", va="bottom", fontsize=FS - 4, color=INK2)
    ax.set_xticks([0, 1.15, 2.3], ["HGX\nB300", "HBM3E\n9 chips ×\n8 stacks", "HBM4\n9 chips ×\n6 stacks"], fontsize=FS - 4)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylim(0, 580)
    ax.set_yticks([0, 100, 200, 300, 400, 500], ["0", "100", "200", "300", "400", "500"], fontsize=FS - 3)
    ax.set_ylabel("$k  (line = purchase price)", fontsize=FS - 4)
    ax.grid(axis="y", color=GRID, lw=1)
    ax.set_xlim(-0.42, 3.2)
    close(shares[0], 0.52, 0.005, "HBM3E: HBM + margin share of price")
    rows = [("4 years of power + site, $6,297 per kW", GREY_E, "..", e3["energy"], e4["energy"])]
    rows += [(lab, col, hat, e3["items"][k], e4["items"][k]) for k, lab, col, hat in segs[::-1]]
    rows += [("purchase price", None, None, e3["b"]["price_usd"], e4["b"]["price_usd"]),
             ("four-year cost", None, None, e3["c4"], e4["c4"])]
    share_row = ("HBM + margin, % of price", shares)
    n = len(rows)
    tx.set_xlim(0, 1); tx.set_ylim(-1.4, n + 0.7)
    cols_x = (0.835, 0.985)
    tx.text(0.0, n + 0.15, "$k", ha="left", va="center", fontsize=FS - 3, color=INK2, fontweight="bold")
    for cx, h in zip(cols_x, ("HBM3E", "HBM4")):
        tx.text(cx, n + 0.15, h, ha="right", va="center", fontsize=FS - 3, color=INK2, fontweight="bold")
    for i, (lab, col, hat, v3, v4) in enumerate(rows):
        y = n - 1 - i
        if col == HBM:                                   # r37 G5: split swatch, HBM3E dark plum | HBM4 light plum
            tx.add_patch(Rectangle((0.0, y - 0.3), 0.025, 0.6, facecolor=HBM, edgecolor=HBM, lw=1.4))
            tx.add_patch(Rectangle((0.025, y - 0.3), 0.025, 0.6, facecolor=HBM_L, edgecolor=HBM, lw=1.4))
        elif col is not None:
            tx.add_patch(Rectangle((0.0, y - 0.3), 0.05, 0.6, facecolor=col, hatch=hat,
                                   edgecolor=HBM if hat == "xx" else (MUTED if (hat or col == GREY_L) else col), lw=1.4))
        elif lab == "purchase price":
            tx.plot([0, 1], [y + 0.5, y + 0.5], color=LIGHT, lw=1.5)
        tx.text(0.07, y, lab, ha="left", va="center", fontsize=FS - 4, color=INK,
                fontweight="bold" if col is None else "normal")
        for cx, v in zip(cols_x, (v3, v4)):
            tx.text(cx, y, f"{v / 1e3:.0f}", ha="right", va="center", fontsize=FS - 3,
                    color=INK, fontweight="bold" if col is None else "normal")
    tx.text(0.07, -1, share_row[0], ha="left", va="center", fontsize=FS - 4, color=INK)
    for cx, v in zip(cols_x, share_row[1]):
        tx.text(cx, -1, f"{100 * v:.0f} %", ha="right", va="center", fontsize=FS - 3, color=INK)

    # for scale: one B200 GPU, build cost against sale price [analyst estimate]
    sx.bar(0, bb["cost"] / 1e3, 0.62, color="white", edgecolor=ORANGE, lw=2.5)
    sx.bar(1, bb["sale_mid"] / 1e3, 0.62, color=ORANGE, edgecolor=ORANGE)
    sx.plot([1, 1], [bb["sale_lo"] / 1e3, bb["sale_hi"] / 1e3], color=INK, lw=2.5)
    for yy in (bb["sale_lo"], bb["sale_hi"]):
        sx.plot([0.88, 1.12], [yy / 1e3, yy / 1e3], color=INK, lw=2.5)
    sx.text(0, bb["cost"] / 1e3 + 1, f"≈{bb['cost'] / 1e3:.0f}", ha="center", va="bottom", fontsize=FS - 3, color=INK)
    sx.text(1, bb["sale_hi"] / 1e3 + 1, f"{bb['sale_lo'] / 1e3:.0f}–{bb['sale_hi'] / 1e3:.0f}", ha="center",
            va="bottom", fontsize=FS - 3, color=INK)
    sx.set_xticks([0, 1], ["build\ncost", "sold\nfor"], fontsize=FS - 4)
    sx.tick_params(axis="x", length=0, pad=6)
    sx.set_ylim(0, 48)
    sx.set_yticks([0, 20, 40], ["0", "20", "40"], fontsize=FS - 4)
    sx.set_ylabel("$k per GPU", fontsize=FS - 4)
    sx.set_xlim(-0.55, 1.55)
    fig.text(0.79, 0.97, "For scale: one B200 GPU\n(not a B300) [analyst est.];\nwhisker = reported range", fontsize=FS - 4, color=INK,
             va="top", ha="left", fontweight="bold", linespacing=1.15)
    save(fig, name, tight=False)
    for lab, e in (("HBM3E", e3), ("HBM4 9x6", e4)):
        print(lab, {k: round(v) for k, v in e["items"].items()}, "dies", round(e["dies"]), "pkg", round(e["pkg"]),
              "links", round(e["links"]), "energy", round(e["energy"]), "c4", round(e["c4"]), "kW prov",
              e["s"]["power_kw_provisioned"], "accel cost/sell", round(e["accel_cost"]), round(e["accel_sell"]),
              "margin per chassis incl. markup", round(e["items"]["margin"] * (1 + e["oem_rate"])))
    print("B200 for scale", bb)
    print("B300", b300, "k3 k4", round(k3, 3), round(k4, 3), "per_box", per_box, "per_usd", per_usd)


if __name__ == "__main__":
    main()

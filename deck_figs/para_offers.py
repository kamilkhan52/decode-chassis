"""Slide 'para_offers' figure (13 Dec, paradigm section): what the custom-accelerator shape offers against the HGX B300 server,
and what it gives up.

Left: decode tokens per four-year $ with the HGX B300 = 1 (B300 bar drawn), speculation on both sides, 35 tok/s per user.
HBM3E 9 x 8 chassis (the design merchant prices can be tested on, results/EXP67) at the seller's margin the report assumes (0.5:
a hyperscaler building for itself or a volume buyer's price) and at a merchant's 0.6-0.75 (EXP67 reviewed band) [model x sim]:
  DeepSeek-R1   results/PHASE7/spec_price.json families.hbm3e.workloads.r1_traffic.standing (EXP44 hook corrected_r1)
  Qwen3 coding  results/EXP57/applied.json families.hbm3e.blcoder gpu_favourable_r1 .. primary
  Llama-70B chat results/EXP63/llama50_spec.json cells 'hbm3e|bltraceA|u35|a0.708' bound_spec (B300 with DeepSeek-R1's
                advantage, GPU-favourable) .. central_spec (Llama-calibrated B300, chassis with TensorRT-LLM-class overheads,
                1.65 [estimate]) - the values final_readings.py plots
  merchant      ratio(m) = ratio(0.5) x spec_price.json families.hbm3e.margin_cost_factor[m], m = 0.75 (low end) .. 0.6 (high end)
                (cost-only rescaling, checked there; reproduces its at_margin values and EXP67's merchant_price.json ratios)
Against Rubin (15 Dec: drafts on both sides, results/EXP48/rubin_spec.json, EXP48 addendum reviewed; the before-speculation
numbers below are printed at the bottom): results/EXP48/rubin.json, HGX Rubin NVL8 modelled with an analyst-
based price; Rubin's tokens per four-year $ relative to the B300 = Rubin/B300 tokens x B300 four-year cost / Rubin four-year cost
(mid inputs; whisker over the 54-row input band); the HBM4 chassis (9 x 7 stacks, EXP44 seed) at results/EXP47/applied.json
hbm4 blcoder applied (1.52), so chassis / Rubin = designs.hbm4.mid.qwen3_coding (0.97).
Right panel with drafts (15 Dec, deck rule): both bars are ranges, solid to the B300-with-R1's-uplift end (EXP57 hbm4 blcoder
gpu_favourable_r1; rubin_spec designs.hbm4.mid.coding_gpu_favourable_r1), hatched to the x1.33 end (primary; coding_primary);
the Rubin whisker spans Rubin HBM 250-288 GB over both ends (mid_by_cap 288 R1 end .. 250 x1.33 end).
Right: a drawn scorecard. Gains: seller's margin 0.5 (evaluator silicon_margin) in place of NVIDIA's ~0.75 company gross margin
(docs/final_report.md, public filings [estimate]); compute per byte 300 FLOP/byte (HBM3E design) against the B300's
36 PFLOP/s dense FP8 / 64 TB/s (data/specs.yaml); nine chips on direct links, $9k (evaluator parts['fabric']).
Losses: GPU software x1.55 and nine chips on a torus vs eight on a switch x1.33 (results/EXP68/analysis.json hbm3e qwen3_coding:
r1_end reference / B300 model, factor E); tokens per 10U box = per-$ ratio x chassis four-year cost / B300's (R1 .. Llama);
Rubin cuts the ratio by 1 - 1 / (Rubin per four-year $ vs B300) on Qwen3 coding, chat and R1 (rubin.json); a $300M design is
recovered from the 0.5 margin (incl. integrator markup) after $300M / margin per chassis (HBM3E 9 x 8 and HBM4 9 x 7, as the report).
Run: python3 -B deck_figs/para_offers.py   (from ~/decode-chassis)
"""
import copy
import json
import math
import re
import sys

import yaml
from matplotlib.patches import Circle, Patch

from style import SURFACE, GRID, HBM, HBM_L, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, RED, REPO, RES, apply, plt, save

sys.path.insert(0, str(REPO))
from search import evaluator as E  # noqa: E402
from model.split_decode import GPU_KW, GPU_PRICE  # noqa: E402

FS = 22
HBM_M = "#c98bbb"
GREEN = "#2e7d32"


def close(got, want, tol, what):
    if abs(got - want) > tol:
        raise SystemExit(f"ASSERT FAILED {what}: file/model gives {got!r}, expected {want!r} +- {tol}")


def chassis(d):
    d = E.validate(copy.deepcopy(d))
    b, I = E.build_design(copy.deepcopy(d), "mid")
    s = E.score(copy.deepcopy(d))
    m, oem = I["silicon"]["silicon_margin"]["mid"], I["system"]["oem_margin"]["mid"]
    return dict(d=d, b=b, m=m, c4=b["price_usd"] + s["power_kw_provisioned"] * E.PER_KW_4YR,
                margin_box=(b["parts"]["chips"] + b["parts"]["memory"]) * m * (1 + oem), links=b["parts"]["fabric"])


def data():
    sp = json.loads((RES / "PHASE7" / "spec_price.json").read_text())["families"]["hbm3e"]
    mcf = sp["margin_cost_factor"]
    f60, f75 = mcf["0.6"], mcf["0.75"]
    r1 = sp["workloads"]["r1_traffic"]["standing"]["lo"]
    q = json.loads((RES / "EXP57" / "applied.json").read_text())["families"]["hbm3e"]["blcoder"]
    ll = json.loads((RES / "EXP63" / "llama50_spec.json").read_text())["cells"]["hbm3e|bltraceA|u35|a0.708"]
    cases = [("DeepSeek-R1", r1, r1), ("Qwen3 coding", q["gpu_favourable_r1"], q["primary"]),
             ("Llama-70B chat*", ll["bound_spec"], ll["central_spec"])]
    close(r1, 0.66, 0.006, "R1 HBM3E"); close(cases[1][1], 0.95, 0.006, "Qwen3 coding lo"); close(cases[1][2], 1.11, 0.006, "hi")
    close(ll["central_spec"], 1.65, 0.006, "Llama central (final_readings 1.65)"); close(ll["bound_spec"], 1.01, 0.006, "Llama bound")
    out = []
    for lab, lo, hi in cases:
        out.append((lab, (lo, hi), (lo * f75, hi * f60)))
    llama = dict(reading=ll["central_spec"], bound=ll["bound_spec"], m_lo=ll["central_spec"] * f75,
                 m_hi=ll["central_spec"] * f60, m_bound=ll["bound_spec"] * f75)
    close(llama["m_lo"], 1.13, 0.006, "Llama merchant low (EXP67 1.13)"); close(llama["m_hi"], 1.48, 0.006, "Llama 1.48")
    # merchant rescaling reproduces spec_price's own at_margin values and EXP67's reviewed ranges
    w = sp["workloads"]
    close(out[0][2][0], w["r1_traffic"]["at_margin_lo"]["0.75"], 0.001, "R1 at 0.75")
    close(out[0][2][1], w["r1_traffic"]["at_margin_lo"]["0.6"], 0.001, "R1 at 0.6")
    close(out[1][2][0], w["qwen3_coding"]["at_margin_lo"]["0.75"], 0.001, "Qwen3 coding at 0.75")
    close(out[1][2][1], w["qwen3_coding"]["at_margin_hi"]["0.6"], 0.001, "Qwen3 coding at 0.6")
    close(out[2][2][1], w["llama_chat_u35"]["at_margin_hi"]["0.6"], 0.001, "Llama central at 0.6")
    for (lab, _, mr), (lo, hi) in zip(out, ((0.45, 0.59), (0.65, 1.00))):
        close(mr[0], lo, 0.006, f"{lab} merchant low (EXP67)"); close(mr[1], hi, 0.006, f"{lab} merchant high (EXP67)")
    mp = json.loads((RES / "EXP67" / "merchant_price.json").read_text())["families"]["hbm3e"]["cases"]
    assert 0.6 <= mp["low"]["implied_margin"] <= 0.65 and abs(mp["mid"]["implied_margin"] - 0.75) < 0.005, mp["mid"]
    close(mp["mid"]["ratios"]["r1_traffic"]["lo"], r1 * f75, 0.003, "EXP67 mid-case R1 ~ margin 0.75")
    # Rubin (before speculation)
    ru = json.loads((RES / "EXP48" / "rubin.json").read_text())
    inp = ru["inputs"]
    c_b = inp["b300_price"] + inp["b300_kw"] * inp["per_kw_4yr"]
    assert inp["b300_price"] == GPU_PRICE["mid"] and inp["b300_kw"] == GPU_KW and inp["per_kw_4yr"] == E.PER_KW_4YR

    def rubin_vs_b300(bwk, fk, pk, kk, tr):
        t = ru["tokens"][f"bw_{bwk}|fp8_{fk}"][tr]["ratio"]
        return t * c_b / (inp["b300_price"] * inp["price_x"][pk] + inp["kw"][kk] * inp["per_kw_4yr"])
    rmid = rubin_vs_b300("mid", "mid", "mid", "mid", "qwen3|coding")
    rows = [rubin_vs_b300(a, b, c, d, "qwen3|coding") for a in inp["bw"] for b in inp["fp8"] for c in inp["price_x"]
            for d in inp["kw"]]
    ch4 = json.loads((RES / "EXP47" / "applied.json").read_text())["families"]["hbm4"]["blcoder"]["applied"]
    close(ch4 / rmid, ru["designs"]["hbm4"]["mid"]["qwen3_coding"], 1e-6, "chassis / Rubin mid")
    close(ch4, 1.52, 0.006, "HBM4 vs B300 before speculation (final report 1.52)")
    band = ru["designs"]["hbm4"]["band"]["qwen3_coding"]
    close(ch4 / max(rows), band[0], 1e-6, "band low"); close(ch4 / min(rows), band[1], 1e-6, "band high")
    cuts = [1 - 1 / rubin_vs_b300("mid", "mid", "mid", "mid", tr) for tr in ("qwen3|coding", "qwen3|chat")]
    r1x = math.sqrt(rubin_vs_b300("mid", "mid", "mid", "mid", "r1|conv") * rubin_vs_b300("mid", "mid", "mid", "mid", "r1|tool"))
    cuts.append(1 - 1 / r1x)
    close(min(cuts), 0.36, 0.006, "Rubin cut low"); close(max(cuts), 0.39, 0.006, "Rubin cut high")
    rubin = dict(mid=rmid, lo=min(rows), hi=max(rows), chassis=ch4, vs=ch4 / rmid, band=band, cuts=(min(cuts), max(cuts)))
    # scorecard numbers
    rc = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())["designs"]
    e3, e4 = chassis(rc["hbm3e"]["design"]), chassis(rc["hbm4"]["design"])
    close(e3["c4"], sp["c4_usd"], 2, "HBM3E four-year cost")
    b300_c4 = GPU_PRICE["mid"] + GPU_KW * E.PER_KW_4YR
    k3 = e3["c4"] / b300_c4
    per_box = (r1 * k3, ll["central_spec"] * k3)
    close(per_box[0], 0.29, 0.006, "R1 per box"); close(per_box[1], 0.72, 0.006, "Llama per box")
    n_design = sorted(300e6 / e["margin_box"] for e in (e3, e4))
    close(e3["margin_box"] / 1e3, 52, 0.5, "HBM3E margin per chassis $k"); close(e4["margin_box"] / 1e3, 80, 0.5, "HBM4 $k")
    rep = (REPO / "docs" / "final_report.md").read_text()
    assert "a $300M design is recovered after about 4,000–6,000" in rep.replace("\n", " ").replace("  ", " ") or \
        "about 4,000–6,000" in rep, "design-cost statement moved"
    assert round(n_design[0], -3) == 4000 and round(n_design[1], -3) == 6000, n_design
    assert re.search(r"NVIDIA's company gross margin, near 0\.75", rep), "NVIDIA gross margin statement moved"
    hx = yaml.safe_load((REPO / "data" / "specs.yaml").read_text())["gpu_systems"]["hgx_b300"]
    b300_fpb = hx["fp8_dense_pflops_total"]["value"] * 1e15 / (hx["hbm_bw_total_tbs"]["value"] * 1e12)
    close(b300_fpb, 562.5, 0.1, "B300 FLOP/byte")
    g = json.loads((RES / "EXP68" / "analysis.json").read_text())["designs"]["hbm3e"]["cases"]["qwen3_coding"]
    sw = g["by_reference"]["r1_end"]["b300_reference_tok_per_tbs"] / g["b300_model_tok_per_tbs"]
    close(sw, 1.546, 0.001, "GPU software factor"); close(g["factor"]["E"], 1.333, 0.0005, "nine chips factor")
    a68 = json.loads((RES / "EXP68" / "analysis.json").read_text())["designs"]["hbm3e"]["cases"]
    nine_chat, nine_r1 = a68["qwen3_chat"]["factor"]["E"], a68["r1"]["factor"]["E"]
    close(nine_chat, 1.49, 0.006, "nine chips, Qwen3 chat"); close(nine_r1, 1.16, 0.006, "nine chips, R1")
    acc = yaml.safe_load((REPO / "data" / "accelerators_public.yaml").read_text())
    nv_gm = acc["nvidia"]["gross_margin_pct"]["value"]
    assert nv_gm == 74.8 and "quarter to 25 Oct 2026" in acc["nvidia"]["gross_margin_pct"]["note"]
    b300_tb = acc["hgx_b300_server"]["hbm_tb_total"]["value"]
    assert b300_tb == 2.3 and acc["hgx_b300_server"]["price_usd"]["tag"] == "estimate"
    p54 = json.loads((RES / "EXP54" / "partB.json").read_text())["q1_hbm4_9x6_175_torus"]["design"]
    e46 = chassis(p54)
    mem_tb = (e46["b"]["mem_gb_total"] / 1e3, e3["b"]["mem_gb_total"] / 1e3)
    close(mem_tb[0], 1.30, 0.005, "HBM4 9x6 TB"); close(mem_tb[1], 1.73, 0.005, "HBM3E TB")
    sc = dict(m=e3["m"], fpb=e3["d"]["flop_per_byte"], b300_fpb=b300_fpb, links=e3["links"], sw=sw, nine=g["factor"]["E"],
              nine_chat=nine_chat, nine_r1=nine_r1, nv_gm=nv_gm, b300_tb=b300_tb, mem_tb=mem_tb,
              per_box=per_box, cuts=rubin["cuts"], n_design=n_design, margin_box=(e3["margin_box"], e4["margin_box"],
                                                                                   e46["margin_box"]))
    assert sc["m"] == 0.5 and sc["fpb"] == 300 and sc["links"] == 9216
    return out, rubin, sc, llama


# r37 G5: light plum now means HBM4 on every slide, so the merchant-margin bars of the HBM3E chassis are drawn outline only
MERCH = SURFACE


def hbar(ax, y, lo, hi, fill, edge, h=0.68):
    ax.barh(y, lo, h, color=fill, edgecolor=edge, lw=2.6 if fill == MERCH else 1.5)
    if hi > lo + 0.005:
        ax.barh(y, hi - lo, h, left=lo, color="white", edgecolor=edge, hatch="//", lw=1.5)


def main(name="para_offers"):
    cases, ru, sc, ll = data()
    q4 = json.loads((RES / "EXP57" / "applied.json").read_text())["families"]["hbm4"]["blcoder"]
    spec4 = (q4["gpu_favourable_r1"], q4["primary"])          # 9 x 7 HBM4 design, Qwen3 coding, speculation basis
    close(spec4[0], 0.92, 0.006, "9x7 HBM4 spec low"); close(spec4[1], 1.08, 0.006, "9x7 HBM4 spec high")
    cut_coding = 1 - 1 / ru["mid"]          # Rubin per four-year $ vs B300 on Qwen3 coding, mid inputs
    close(cut_coding, ru["cuts"][0], 1e-9, "Qwen3-coding cut is the low end")
    # 15 Dec (EXP48 addendum, reviewed): Rubin with drafts on both sides, computed (replaces the "cut carries over" derivation)
    rs = json.loads((RES / "EXP48" / "rubin_spec.json").read_text())["designs"]["hbm4"]
    q4c = json.loads((RES / "EXP57" / "applied.json").read_text())["families"]["hbm4"]["bltraceA"]["primary"]
    # 15 Dec (deck rule, EXP60 ruling): both the B300 and the Rubin readings are ranges, solid to the B300-with-R1's-uplift end
    # (x1.546, gpu_favourable_r1), hatched to the Qwen family's x1.33 end (primary); neither end preferred.
    sv = dict(chassis=spec4, vs=(rs["mid"]["coding_gpu_favourable_r1"], rs["mid"]["coding_primary"]),
              # whisker: Rubin HBM 250-288 GB over both ends (288 GB R1-uplift end .. 250 GB x1.33 end), mid other inputs
              cap=(rs["mid_by_cap"]["288"]["coding_gpu_favourable_r1"], rs["mid_by_cap"]["250"]["coding_primary"]))
    close(sv["vs"][1], 0.965, 0.006, "HBM4 vs Rubin with drafts, coding, 250 GB, x1.33 end")
    close(sv["vs"][0], 0.828, 0.006, "HBM4 vs Rubin with drafts, coding, 250 GB, R1-uplift end")
    assert rs["mid"]["coding_primary"] == rs["mid_by_cap"]["250"]["coding_primary"]
    sv["cut"] = 1 - sv["vs"][1] / sv["chassis"][1]
    close(sv["cut"], 1 - sv["vs"][0] / sv["chassis"][0], 0.005, "cut the same at both ends")
    q4c_r1 = json.loads((RES / "EXP57" / "applied.json").read_text())["families"]["hbm4"]["bltraceA"]["gpu_favourable_r1"]
    sv["cut_chat"] = 1 - rs["mid"]["chat_primary"] / q4c
    sv["cut_hi"] = 1 - rs["mid_by_cap"]["288"]["chat_primary"] / q4c
    close(sv["cut_hi"], 1 - rs["mid_by_cap"]["288"]["chat_gpu_favourable_r1"] / q4c_r1, 0.005, "chat cut same at both ends")
    apply()
    plt.rcParams["hatch.linewidth"] = 2.0
    fig = plt.figure(figsize=(17.2, 5.35))
    ax = fig.add_axes([0.235, 0.1, 0.375, 0.80])     # B300 = 1
    rx = fig.add_axes([0.725, 0.36, 0.265, 0.44])    # Rubin drop
    fs = FS - 3
    rows = [("HGX B300 ($425k est.)", 1.0, 1.0, ORANGE, ORANGE, "1")]
    for lab, (lo, hi), (mlo, mhi) in cases:
        if lab.startswith("Llama"):
            rows.append(("Llama-70B chat*, margin 0.5", ll["bound"], ll["reading"], HBM, HBM,
                         f"{ll['bound']:.2f}–{ll['reading']:.2f} open estimate"))
            rows.append(("merchant margin 0.6–0.75", ll["m_bound"], ll["m_hi"], MERCH, HBM, f"{ll['m_bound']:.2f}–{ll['m_hi']:.2f}"))
        else:
            rows.append((f"{lab}, margin 0.5", lo, hi, HBM, HBM, f"{lo:.2f}" if hi - lo < 0.005 else f"{lo:.2f}–{hi:.2f}"))
            rows.append(("merchant margin 0.6–0.75", mlo, mhi, MERCH, HBM, f"{mlo:.2f}–{mhi:.2f}"))
    n = len(rows)
    for i, (lab, lo, hi, fill, edge, txt) in enumerate(rows):
        y = n - 1 - i
        hbar(ax, y, lo, hi, fill, edge)
        ax.text(hi + 0.03, y, txt, va="center", ha="left", fontsize=fs, color=INK,
                bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))
    for yy in (n - 1.5, n - 3.5, n - 5.5):
        ax.axhline(yy, color=LIGHT, lw=1.2, ls=":")
    ax.set_yticks(range(n), [r[0] for r in rows][::-1], fontsize=fs)
    ax.tick_params(axis="y", length=0)
    ax.axvline(1.0, color=INK2, lw=1.5, zorder=0)
    ax.set_xlim(0, 2.45)
    ax.set_ylim(-0.6, n - 0.4)
    ax.set_xticks([0, 0.5, 1, 1.5], ["0", "0.5", "1", "1.5"], fontsize=fs)
    ax.set_title("tokens per four-year $, HGX B300 = 1, HBM3E chassis; hatched = range", fontsize=FS - 3, color=INK, loc="right", pad=8)
    # Rubin: the same 9 x 7 HBM4 design against each GPU, each group with its reference bar drawn (drafts on both sides)
    w = 0.36
    for g, (ref_lab, ref_col, (lo, hi)) in enumerate((("HGX B300", ORANGE, sv["chassis"]), ("HGX Rubin", ORANGE_L, sv["vs"]))):
        rx.bar(g - w / 2, 1.0, w * 0.92, color=ref_col, edgecolor=ORANGE, lw=1.5)
        rx.bar(g + w / 2, lo, w * 0.92, color=HBM_L, edgecolor=HBM, lw=2)     # r37 G5: HBM4 light plum; solid = R1-uplift end
        rx.bar(g + w / 2, hi - lo, w * 0.92, bottom=lo, color=SURFACE, edgecolor=HBM, lw=2, hatch="//")   # to the x1.33 end
    rx.plot([1 + w / 2] * 2, sv["cap"], color=INK, lw=2.5)
    for yy in sv["cap"]:
        rx.plot([1 + w / 2 - 0.06, 1 + w / 2 + 0.06], [yy, yy], color=INK, lw=2.5)
    rx.text(w / 2, sv["chassis"][1] + 0.03, f"{sv['chassis'][0]:.2f}–\n{sv['chassis'][1]:.2f}", ha="center", va="bottom",
            fontsize=fs, color=INK, linespacing=1.0)
    rx.text(1 + w / 2 + 0.24, sv["vs"][1], f"{sv['vs'][0]:.2f}–\n{sv['vs'][1]:.2f}", ha="left",
            va="center", fontsize=fs, color=INK, linespacing=1.05,
            bbox=dict(facecolor=SURFACE, edgecolor="none", pad=1))
    rx.annotate("", xy=(1 + w / 2 - 0.13, sv["vs"][1] + 0.08), xytext=(w / 2 + 0.24, sv["chassis"][1] + 0.08),
                arrowprops=dict(arrowstyle="-|>", color=RED, lw=2.5, mutation_scale=22))
    rx.text(0.62, 1.82, f"Rubin cuts Qwen3 by\nabout {100 * sv['cut']:.0f}–{100 * sv['cut_hi']:.0f} %", ha="center",
            va="bottom", fontsize=fs, color=RED, fontweight="bold", linespacing=1.05)
    rx.set_xticks([0, 1], ["vs HGX B300", "vs HGX Rubin"], fontsize=fs)
    rx.tick_params(axis="x", length=0, pad=6)
    rx.set_xlim(-0.45, 2.1)
    for g in (0, 1):
        rx.plot([g - w, g + w], [1.0, 1.0], color=INK2, lw=1.2, zorder=0)
    rx.set_ylim(0, 2.45)
    rx.set_yticks([0, 0.5, 1, 1.5, 2], ["0", "0.5", "1", "1.5", "2"], fontsize=fs)
    rx.set_ylabel("GPU = 1", fontsize=fs)
    fig.text(0.665, 0.985, "9 × 7: an HBM4 variant with 7 stacks per chip;\nQwen3 coding, drafts on both sides,\nRubin with 250 GB HBM (whisker 250–288 GB)",
             fontsize=FS - 3, color=INK, va="top", ha="left", linespacing=1.1)
    fig.text(0.665, 0.02, f"Before speculation: {ru['chassis']:.2f} vs B300,\n{ru['vs']:.2f} vs Rubin "
             f"(cut {100 * ru['cuts'][0]:.0f}–{100 * ru['cuts'][1]:.0f} %): drafts lift\nthe B300 more; Rubin runs out of memory",
             fontsize=FS - 2, color=INK2, va="bottom", ha="left", linespacing=1.1)
    save(fig, name, tight=False)
    print("cases", cases)
    print("rubin", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in ru.items()})
    print("scorecard", sc)


if __name__ == "__main__":
    main()

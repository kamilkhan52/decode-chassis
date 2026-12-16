"""Family D, plan and operations figures: fig_split_decode, fig_split_results, fig_plan, fig_operations.

Run: cd /Users/kamil/decode-chassis/deck_figs && nice -n 10 python3 -B fam_d_plan.py [split results plan ops]
(no argument = all four).
Inputs (read-only): experiments/EXP21_attention_chassis_beside_b300.md (Method and Result text, Result tables);
results/EXP21/summary.json, reverse_summary.json, cases/*_35_central_neteq.json, reverse_cases/*_35_*.json;
vault Decode_Chassis_Plan.md (checkboxes), Decode_Chassis_Compute_Ledger.md (CPU-h and GPU-h columns),
Decode_Chassis_Operations.md (watchdog interval, session cap, back-off).
"""
import json
import re
import sys
from collections import OrderedDict

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

from fam_d_common import VAULT, arrow, box, canvas, close, grab, label, pill, text
from style import (AMBER, BLUE, BLUE_L, GRID, INK, INK2, LIGHT, MUTED, ORANGE, ORANGE_L, RED, REPO, RES, SURFACE,
                   TEAL, VIOLET, apply, plt, save)

EXP21_NOTE = REPO / "experiments/EXP21_attention_chassis_beside_b300.md"
WL = [("deepseek_v3", 8192, "DeepSeek-R1, 8k"), ("deepseek_v32", 32768, "DeepSeek-V3.2, 32k"),
      ("deepseek_v32", 131072, "DeepSeek-V3.2, 128k"), ("qwen3_235b", 8192, "Qwen3-235B, 8k"),
      ("llama31_70b", 8192, "Llama-3.1-70B, 8k")]
NOTE_ROW = {"DeepSeek-R1 8k": 0, "DeepSeek-V3.2 32k": 1, "DeepSeek-V3.2 128k": 2, "Qwen3-235B 8k": 3,
            "Llama-3.1-70B 8k": 4}


# ------------------------------------------------------------------------------------------------ EXP21 data
def exp21_ratios(u=35):
    """{split: {workload index: {setting: ratio}}} from the result files, cross-checked with the note's tables."""
    out = {}
    for split, summ, sub in (("attention", "summary.json", "cases"), ("experts", "reverse_summary.json",
                                                                       "reverse_cases")):
        rows = json.loads((RES / "EXP21" / summ).read_text())
        d = {}
        for i, (mk, isl, _) in enumerate(WL):
            got = {r["setting"]: r["ratio_4yr"] for r in rows if r["model"] == mk and r["isl"] == isl and r["u"] == u}
            if not got:
                continue
            neteq = RES / "EXP21" / sub / f"{mk}_{isl // 1024}k_{u}_central_neteq.json"
            got["neteq"] = json.loads(neteq.read_text())["ratio_4yr"]
            d[i] = got
        out[split] = d
    # the note's two Result tables (central, favourable, adversarial, network at GPU collective efficiency)
    note = text(EXP21_NOTE)
    res = note[note.index("## Result"):]
    tables = re.split(r"\*\*Experts on the chassis", res)
    for split, chunk in zip(("attention", "experts"), tables):
        n = 0
        for m in re.finditer(r"^\| (DeepSeek-R1 8k|DeepSeek-V3\.2 32k|DeepSeek-V3\.2 128k|Qwen3-235B 8k|"
                             r"Llama-3\.1-70B 8k) \| ([^|]+)\| ([^|]+)\| ([^|]+)\| ([^|]+)\|", chunk, re.M):
            i = NOTE_ROW[m.group(1)]
            vals = [float(re.sub(r"[*×\s]", "", g)) for g in m.groups()[1:]]
            for k, v in zip(("central", "favourable", "adversarial", "neteq"), vals):
                what = f"EXP21 {split} {m.group(1)} {k} (file vs note table)"
                close(out[split][i][k], v, 0.02, what)
                if abs(out[split][i][k] - v) > 0.0051:   # plotted from the file; reported in FIGURES_D.md
                    print(f"NOTE {what}: file {out[split][i][k]:.4f}, note {v}")
            n += 1
        assert n == len(out[split]), (split, n)
    want = {"attention": [0.96, 0.77, 1.29, 0.64, 1.02], "experts": [1.25, 1.27, 1.09, 1.46]}
    for split, vals in want.items():
        for i, v in enumerate(vals):
            close(out[split][i]["central"], v, 0.0051, f"EXP21 {split} central {WL[i][2]}")
    return out


def exp21_facts():
    note = text(EXP21_NOTE)
    f = dict(
        mla_kb=grab(r"\((\d+) KB per token per layer for\s+MLA", note, "MLA crossing bytes", int),
        moe_kb=grab(r"\(~(\d+) KB for DeepSeek\)", note, "MoE dispatch+combine bytes", int),
        nics=grab(r"B300's eight ConnectX-8 NICs give (\d+) × \d+ GB/s", note, "NIC count", int),
        nic_gbs=grab(r"ConnectX-8 NICs give \d+ × (\d+) GB/s", note, "NIC GB/s", int),
        attained=grab(r"at an attained ([0-9.]+) \[estimate\]", note, "attained share"),
        lat=grab(r"Latency is (\d+) µs per crossing", note, "latency", int),
        lat_range=re.search(r"per crossing \((\d+–\d+)\)", note).group(1),
        neteq=grab(r"fitted EXP01 link efficiency of ([0-9.]+)", note, "GPU collective efficiency"),
        b300_usd=grab(r"against the \$(\d+)k, \d+ kW B300", note, "B300 price k$", int),
        b300_kw=grab(r"against the \$\d+k, (\d+) kW B300", note, "B300 kW", int),
    )
    # the expert chassis at 35 tok/s, central: chips, price, power from the case files
    chips, usd, kw = [], [], []
    for mk, isl, _ in WL[:4]:
        b = json.loads((RES / "EXP21/reverse_cases" / f"{mk}_{isl // 1024}k_35_central.json").read_text())["best"]
        chips.append(int(re.match(r"(\d+) chips", b["design"]).group(1)))
        usd.append(b["chassis_price_usd"])
        kw.append(b["chassis_kw"])
    f.update(chips=(min(chips), max(chips)), usd=(min(usd), max(usd)), kw=(min(kw), max(kw)))
    close(f["mla_kb"], 82, 0, "MLA KB per token per layer")
    close(f["moe_kb"], 18, 0, "MoE KB per token")
    close(f["nics"] * f["nic_gbs"], 800, 0, "B300 NIC GB/s")
    close(f["usd"][0] / 1e3, 61, 0.5, "expert chassis low $k")
    close(f["usd"][1] / 1e3, 93, 0.5, "expert chassis high $k")
    close(f["chips"][0], 16, 0, "expert chassis chips low")
    close(f["chips"][1], 32, 0, "expert chassis chips high")
    return f


# ------------------------------------------------------------------------------------------------ split diagram
def fig_split_decode():
    f = exp21_facts()
    has_result = "## Result" in text(EXP21_NOTE)
    assert has_result, "EXP21 note has no Result section: the diagram must say 'preregistered, not yet run'"

    apply()
    fig, ax = canvas(1700, 640)
    panels = [
        (0, "Attention on the chassis",
         ("HGX B300", "projections,\ndense layers,\nexperts; HBM\nholds weights\nonly"),
         ("Attention\nchassis (×N)", "KV cache and\nattention; B300\nbatch no longer\ncapped by KV"),
         ("query +\nnew KV", "attention\noutput"),
         f"2 crossings per layer: {f['mla_kb']} KB per\ntoken per layer for DeepSeek's MLA"),
        (865, "Experts on the chassis",
         ("HGX B300", "attention, its\nKV cache, other\nweights"),
         ("Expert\nchassis (×1)",
          f"routed experts;\n{f['chips'][0]}–{f['chips'][1]} GDDR7\nchips, ${f['usd'][0] / 1e3:.0f}–{f['usd'][1] / 1e3:.0f}k,\n"
          f"{f['kw'][0]:.1f}–{f['kw'][1]:.1f} kW"),
         ("dispatch\n(FP8)", "combine\n(BF16)"),
         f"1 dispatch + 1 combine per MoE layer:\n~{f['moe_kb']} KB per token for DeepSeek"),
    ]
    for x0, title, gpu, chas, (out_l, back_l), note in panels:
        ax.text(x0 + 5, 24, title, fontsize=28, weight="bold", color=INK, va="center")
        box(ax, x0 + 5, 55, 320, 310, ORANGE, gpu[0], gpu[1], body_size=24)
        box(ax, x0 + 500, 55, 325, 310, BLUE, chas[0], chas[1], body_size=24)
        arrow(ax, (x0 + 330, 175), (x0 + 495, 175), color=INK2, lw=3.4)
        arrow(ax, (x0 + 495, 315), (x0 + 330, 315), color=INK2, lw=3.4)
        label(ax, x0 + 412, 128, out_l, size=24, color=INK, bg=False, linespacing=1.05)
        label(ax, x0 + 412, 268, back_l, size=24, color=INK, bg=False, linespacing=1.05)
        ax.text(x0 + 5, 380, note, fontsize=24, color=BLUE, va="top", weight="bold", linespacing=1.2)
    ax.plot([848, 848], [8, 455], color=LIGHT, lw=2)
    box(ax, 5, 470, 1690, 165, INK2,
        "Network in both splits (B300's own NICs, through one switch)",
        f"{f['nics']} ConnectX-8 NICs × {f['nic_gbs']} GB/s at {f['attained']:g} of peak, {f['lat']} µs per crossing "
        f"({f['lat_range']}) [estimate];\nchecked again at B300's own collective efficiency ({f['neteq']:g}); "
        f"B300 alone: ${f['b300_usd']}k, {f['b300_kw']} kW", title_color=INK, body_size=24, title_size=26)
    save(fig, "fig_split_decode", tight=False)
    return f


# ------------------------------------------------------------------------------------------------ split results
EXP22_AUDIT = RES / "EXP22" / "audit.json"


def exp22_serial():
    """Serial batches (no batch overlap, preregistered stress s1): {workload index: ratio} from EXP22's audit."""
    a = json.loads(EXP22_AUDIT.read_text())
    out = {}
    for w in a["workloads"]:
        i = next(k for k, (mk, isl, _) in enumerate(WL) if mk == w["model"] and isl == w["isl"])
        out[i] = w["settings"]["s1_no_pingpong"]["best_ratio_4yr"]
    for i, v in zip(range(4), (0.843, 0.891, 0.879, 0.977)):   # r1_decisions.md A1 / ORCH_NOTES
        close(out[i], v, 0.0051, f"EXP22 serial batches {WL[i][2]}")
    return out


def exp21_absolute(u=35):
    """Tokens/s per $1,000 of four-year cost, B300 alone and B300 + chassis, from the EXP21 case files.

    {split: {workload index: dict(b300, central, neteq)}}. Central and network-check cases share one B300 reference
    (asserted); the adversarial case also strengthens the B300, so it has no place on a shared absolute axis."""
    out = {}
    for split, sub in (("attention", "cases"), ("experts", "reverse_cases")):
        d = {}
        for i, (mk, isl, _) in enumerate(WL):
            f = RES / "EXP21" / sub / f"{mk}_{isl // 1024}k_{u}_central.json"
            if not f.exists():
                continue
            c = json.loads(f.read_text())
            n = json.loads((RES / "EXP21" / sub / f"{mk}_{isl // 1024}k_{u}_central_neteq.json").read_text())
            close(n["b300"]["per_4yr_usd"], c["b300"]["per_4yr_usd"], 1e-9, f"EXP21 {split} {WL[i][2]} B300 reference")
            close(c["best"]["per_4yr_usd"] / c["b300"]["per_4yr_usd"], c["ratio_4yr"], 1e-6, "EXP21 ratio check")
            d[i] = dict(b300=1e3 * c["b300"]["per_4yr_usd"], central=1e3 * c["best"]["per_4yr_usd"],
                        neteq=1e3 * n["best"]["per_4yr_usd"], r_central=c["ratio_4yr"], r_neteq=n["ratio_4yr"])
        out[split] = d
    return out


def fig_split_results():
    R = exp21_ratios()            # cross-checks the files against the note's tables
    A = exp21_absolute()
    S = exp22_serial()
    for split in A:
        for i in A[split]:
            close(A[split][i]["r_central"], R[split][i]["central"], 0.0006, f"{split} {i} central ratio")
    # EXP22 serial batches: same B300 reference as EXP21 (asserted through the fixed design's absolute value)
    a22 = {next(k for k, (mk, isl, _) in enumerate(WL) if mk == w["model"] and isl == w["isl"]): w
           for w in json.loads(EXP22_AUDIT.read_text())["workloads"]}
    for i, w in a22.items():
        s1 = w["settings"]["s1_no_pingpong"]
        close(1e3 * s1["fixed"]["per_4yr_usd"] / s1["fixed_ratio_4yr"], A["experts"][i]["b300"], 0.005 * A["experts"][i]["b300"],
              f"EXP22 B300 reference {WL[i][2]}")
    apply()
    fig, axes = plt.subplots(1, 2, figsize=(13.4, 6.78), sharey=True, gridspec_kw=dict(wspace=0.05))  # r39: text >= 24 px at 976 px
    xmax = max(max(v["b300"], v["central"], v["neteq"]) for d in A.values() for v in d.values())
    XL = xmax * 1.42
    H = 0.27
    for ax, (split, title) in zip(axes, (("attention", "Attention on the chassis"),
                                         ("experts", "Experts on the chassis"))):
        d = A[split]
        ax.grid(axis="x", color=GRID, zorder=0)
        for i in range(len(WL)):
            if i not in d:
                ax.text(XL * 0.02, i, "dense model: no experts", va="center", fontsize=24, color=MUTED, zorder=6)
                continue
            v = d[i]
            rows = [(-H, v["b300"], ORANGE, ORANGE, None),
                    (0.0, v["central"], BLUE, BLUE, f"{v['r_central']:.2f}×")]
            if split == "experts":
                rows.append((H, S[i] * v["b300"], "white", RED, None))   # r40: red labels collided at 976 px; values in the lead
            for off, val, fc, ec, lab in rows:
                ax.barh(i + off, val, height=H * 0.9, color=fc, edgecolor=ec, lw=2.6, zorder=3)
                if lab:
                    xl = max(val, v["neteq"]) if off == 0.0 else val
                    ax.text(xl + XL * 0.05, i + off, lab, va="center", ha="left", fontsize=24,
                            color=RED if fc == "white" else INK, weight="bold", zorder=6)
            ax.plot([v["neteq"]], [i], marker="D", ms=13, mfc="white", mec=INK, mew=2.4, zorder=5, ls="")
        ax.set_title(title, fontsize=28, weight="bold", color=INK, loc="left", pad=8)
        ax.set_xlim(0, XL)
        ax.tick_params(axis="y", length=0)
    axes[0].set_yticks(range(len(WL)), [w[2] for w in WL])
    axes[0].tick_params(axis="y", labelsize=24, labelcolor=INK)
    axes[0].set_ylim(len(WL) - 0.5, -0.55)
    axes[1].spines["left"].set_visible(False)
    fig.supxlabel("tokens/s per $1,000 of four-year cost, 35 tok/s per user", fontsize=26, x=0.64, y=0.005)
    handles = [plt.Rectangle((0, 0), 1, 1, fc=ORANGE, ec=ORANGE, label="B300 alone"),
               plt.Rectangle((0, 0), 1, 1, fc=BLUE, ec=BLUE, label="B300 + chassis, central"),
               plt.Rectangle((0, 0), 1, 1, fc="white", ec=RED, lw=2.6, label="B300 + chassis, serial batches (exp. 22)"),
               Line2D([], [], marker="D", ls="", ms=13, mfc="white", mec=INK, mew=2.2,
                      label="network at B300's own collective efficiency")]
    fig.legend(handles=handles, loc="upper left", ncol=2, fontsize=24, bbox_to_anchor=(0.005, 1.0),
               handlelength=1.6, handletextpad=0.6, columnspacing=1.6, labelspacing=0.3)
    axes[0].text(XL * 0.985, 3.55, "bar labels:\n(B300 + chassis)\n÷ B300 alone", ha="right", va="center",
                 fontsize=24, color=INK2, linespacing=1.15)
    fig.subplots_adjust(left=0.285, right=0.99, top=0.72, bottom=0.175)   # r39: smaller canvas, labels clear
    save(fig, "fig_split_results", tight=False)
    return dict(abs={k: {i: {kk: round(vv, 2) for kk, vv in v.items()} for i, v in d.items()} for k, d in A.items()},
                serial=S)


# ------------------------------------------------------------------------------------------------ plan progress
PHASE_NAMES = OrderedDict([
    ("Phase 0", "0 Set-up"), ("Phase 1", "1 Sources and prices"), ("Phase 2", "2 Analytical model"),
    ("Phase 3", "3 First answer"), ("Phase 4", "4 Serving simulation"), ("Phase 5", "5 Memory media"),
    ("Phase 6", "6 Hardware calibration"), ("Phase 7", "7 Design synthesis"), ("Search track", "Discovery search"),
    ("Phase 8", "8 Write-up"),
])


def dec13_status(num, txt):
    """15 Dec: how the Plan records completion of a 13 Dec direction (numbered items, no checkbox of their own).
    Done when the item says "Done 20..", or "Direction N closed" (item 1: "Direction 1 closed; deck slides cxl_box, cxl_tier"),
    or its status bracket lists stages that are each "done" or "deprioritised", at least one stage per sub-bullet (item 2:
    "[stage 1 done ...; ✅ stage 2(a) done ...; ✅ stage 2(b) part 1 done ...; part 2 replay deprioritised]", three sub-bullets).
    Sub-bullet [x] boxes alone no longer count: item 1 had [x] parts long before the direction closed."""
    if re.search(rf"\bDone 20\d\d|\bDirection {num} closed\b", txt):
        return True, "closed"
    br = re.search(r"\[(stage .*?)\]", txt, re.S)
    if br:
        clauses = [c.strip() for c in br.group(1).split(";") if c.strip()]
        stages = set(re.findall(r"stage (\S+?)(?: part \d)? done", br.group(1)))
        bullets = len(re.findall(r"^\s+- ", txt, re.M))
        if clauses and all(re.search(r"stage \S+( part \d)? done|deprioritised", c) for c in clauses) and len(stages) >= bullets:
            return True, "stages " + ", ".join(sorted(stages))
    return False, "open"


def parse_plan():
    src = (VAULT / "Decode_Chassis_Plan.md").read_text()
    sections, cur = [], None
    for line in src.splitlines():
        if line.startswith("## "):
            cur = dict(head=line[3:], items=[])
            sections.append(cur)
        elif cur is not None and re.match(r"^- \[( |x)\]", line):
            done = line[3] == "x"
            m = re.match(r"^- \[.\] \*\*([^*]+)\*\*", line)
            cur["items"].append(dict(done=done, name=m.group(1) if m else line[6:60],
                                     superseded="superseded" in line.lower(), text=line))
        elif cur is not None and cur["items"] and line.startswith("  "):
            cur["items"][-1]["text"] += " " + line.strip()   # continuation lines of the item
    # every "Kamil's directions" section (6 Dec deck comments K1-K3 sit above the 5 Dec G1-G5); show G first, then K
    gs = [s for s in sections if s["head"].startswith("Kamil's directions")]
    # r37 (accuracy A M8): the 13 Dec directions are a numbered list without checkboxes. Read each "N. **title**" item
    # with its indented lines; an item counts as done only when its own text says "Done 20.." or carries "[x]".
    dec13 = []
    sec = next((s for s in sections if s["head"].startswith("Kamil's directions, 2026-12-13")), None)
    if sec is not None:
        body = src[src.index("## " + sec["head"]):]
        body = body[len("## " + sec["head"]):]
        body = body[:body.index("\n## ")] if "\n## " in body else body
        for m in re.finditer(r"^(\d+)\. \*\*(.+?)\*\*(.*?)(?=^\d+\. \*\*|\Z)", body, re.M | re.S):
            txt = m.group(2) + m.group(3)
            done, how = dec13_status(int(m.group(1)), txt)
            dec13.append(dict(num=int(m.group(1)), name=m.group(2), text=txt, done=done, how=how,
                              refuted=done and bool(re.search(r"\brefuted\b", txt))))
    g = dict(items=sorted([it for s in gs for it in s["items"]], key=lambda it: it["name"][0] != "G"))
    phases = []
    for key, short in PHASE_NAMES.items():
        s = next(s for s in sections if s["head"].startswith(key))
        phases.append((short, s["items"]))
    return g["items"], phases, dec13


# fig_plan is drawn 17 in wide and shown 1112 px wide (scale 0.654): 1 pt = 1.389 x 0.654 = 0.91 slide px.
CHIP_FS = 28     # 25.4 px
LAB_FS = 29      # 26.3 px (phase-row labels and counts, row titles)
FIG_H = 8.6      # shown at 1112 x 563 px


def fig_plan():
    gitems, phases, dec13 = parse_plan()
    assert gitems and all(re.match(r"[GK]\d", it["name"]) for it in gitems), [it["name"] for it in gitems]
    apply()
    fig = plt.figure(figsize=(17, FIG_H))   # 15 Dec: 7.6 -> 8.6 in so 29 pt phase rows do not overlap
    # top strip: Kamil's directions as chips (5-6 Dec rows, then a 13 Dec row)
    from matplotlib.patches import FancyBboxPatch
    axg = fig.add_axes([0.0, 1 - 3.88 / FIG_H, 1.0, 3.88 / FIG_H])   # 388 px strip, 1 in = 100 px
    axg.set_xlim(0, 1700)
    axg.set_ylim(388, 0)
    axg.axis("off")
    # plain words, no codes (r1_visual 35); in plan order. G1b's outcome (EXP22: fails the robustness test)
    # is asserted from the plan line so the chip cannot outlive the result.
    short = {"G1 ": "split decode", "G1b": "harden the expert split", "G2 ": "memory over SerDes/CXL",
             "G3 ": "calibrated simulators", "G4 ": "simulator-checked scoring", "G5 ": "next search",
             "G5b": "read its results", "K1 ": "switchless fabrics", "K2 ": "faster DRAM die",
             "K3 ": "layout and routing", "K3b": "switch tray, link model"}  # Kamil 6 Dec deck comments
    item = {it["name"][:3]: it for it in gitems}
    if item["G1b"]["done"]:
        short["G1b"] = "harden the expert split: failed"
    # outcomes asserted from the plan text, so a chip cannot outlive its result (8 Dec, experiments 35, 37, 38)
    if item["G5b"]["done"]:
        assert "keeps GDDR7 ahead" in item["G5b"]["text"], item["G5b"]["text"]
        short["G5b"] = "GDDR7 ahead"
    if item["K1 "]["done"]:
        assert "switched reference remains" in item["K1 "]["text"], item["K1 "]["text"]
        short["K1 "] = "switchless fabrics: lost"
    if item["K2 "]["done"]:
        assert "fail reach" in item["K2 "]["text"], item["K2 "]["text"]
        short["K2 "] = "faster DRAM die: failed"
    if item["K3 "]["done"]:
        assert "screen in at central inputs" in item["K3 "]["text"], item["K3 "]["text"]
        short["K3 "] = "routing: cables pass"
    if item["K3b"]["done"]:   # EXP40 (11 Dec): links pass the link-level check; the tray costs 6-9 %
        assert "COM" in item["K3b"]["text"], item["K3b"]["text"]
        short["K3b"] = "switch tray, link check"
    # r18: studies that failed or lost are drawn in the loss colour; the search and its reading share one chip
    lost = {k for k in ("G1b", "K1 ", "K2 ") if item[k]["done"]}
    if item["G5b"]["done"]:
        short["G5 "] = "next search: GDDR7 ahead"
        gitems = [it for it in gitems if it["name"][:3] != "G5b"]
    first_open = next((it["name"][:3] for it in gitems if not it["done"] and it["name"].startswith("K")), None)
    if first_open:
        short[first_open] = "next: " + short[first_open]
    axg.text(10, 150, "Your\ndirections\n(first):", fontsize=LAB_FS, weight="bold", color=INK, va="center",
             linespacing=1.1)
    x, y = 235, 45
    rend = fig.canvas.get_renderer()
    for k, it in enumerate(gitems):
        nm = short[it["name"][:3]]  # fails loudly on a new direction: add its plain name
        mark = ("✗ " if it["name"][:3] in lost else "✓ ") if it["done"] else "○ "   # r37 visual B m1: ✗ on failed
        t = axg.text(0, y, mark + nm, fontsize=CHIP_FS, va="center",
                     color="white" if it["done"] else INK, weight="bold" if it["done"] else "normal", zorder=3)
        w = t.get_window_extent(rend).width / fig.dpi * 100 + 28   # measured text width in slide px + padding
        if x + w > 1690:
            x, y = 235, y + 72
        t.set_position((x + 14, y))
        c = (RED if it["name"][:3] in lost else BLUE) if it["done"] else "white"
        axg.add_patch(FancyBboxPatch((x, y - 30), w, 60, boxstyle="round,pad=0,rounding_size=10", facecolor=c,
                                     edgecolor=c if it["done"] else BLUE, lw=2.4, zorder=2))
        x += w + 14
    assert y <= 45 + 216, "G strip needs a fifth row"
    # 13 Dec directions: one row of tiles under a divider. Plain names keyed on the start of each item's bold title
    # (fails loudly on a new item). Item 3, the bottleneck slide and video scene, is deck and video work in the attended
    # session, not a research study, so it gets no tile (Plan: "do not duplicate").
    short13 = {"CXL Type-3 near-memory": "CPU-less CXL near-memory chassis", "Packaging and space model": "packaging and space model"}
    skip13 = ("Bottleneck analysis slide",)
    y13 = y + 88
    axg.plot([10, 1690], [y13 - 44, y13 - 44], color=LIGHT, lw=1.5)
    axg.text(10, y13, "13 Dec:", fontsize=LAB_FS, weight="bold", color=INK, va="center")
    x = 235
    tiles13 = []
    for it in dec13:
        if it["name"].startswith(skip13):
            continue
        key = next(k for k in short13 if it["name"].startswith(k))
        nm = short13[key]
        if it["refuted"]:      # the Plan text says "refuted" (item 1: EXP71 refuted, EXP72 rule met only on a cell no server offers)
            nm += ": refuted"
        t = axg.text(0, y13, (("✗ " if it["refuted"] else "✓ ") if it["done"] else "○ ") + nm, fontsize=CHIP_FS, va="center",
                     color="white" if it["done"] else INK, weight="bold" if it["done"] else "normal", zorder=3)
        w = t.get_window_extent(rend).width / fig.dpi * 100 + 28
        t.set_position((x + 14, y13))
        c = (RED if it["refuted"] else BLUE) if it["done"] else "white"
        axg.add_patch(FancyBboxPatch((x, y13 - 30), w, 60, boxstyle="round,pad=0,rounding_size=10", facecolor=c,
                                     edgecolor=c if it["done"] else BLUE, lw=2.4, zorder=2))
        x += w + 14
        tiles13.append((nm, it["done"], it["how"]))
    assert len(tiles13) == 2 and x <= 1690, tiles13
    # phase bars
    ax = fig.add_axes([0.255, 0.015, 0.735, (FIG_H - 3.88 - 0.2) / FIG_H])
    n = len(phases)
    for i, (name, items) in enumerate(phases):
        done = sum(it["done"] for it in items)
        sup = sum((not it["done"]) and it["superseded"] for it in items)
        open_ = len(items) - done - sup
        ax.barh(i, done, color=BLUE, height=0.64)
        ax.barh(i, sup, left=done, color=LIGHT, height=0.64)
        ax.barh(i, open_, left=done + sup, facecolor="white", edgecolor=BLUE, lw=2, height=0.64)
        txt = f"{done} of {len(items)} done" + (f", {sup} superseded" if sup else "")
        ax.text(len(items) + 0.2, i, txt, va="center", fontsize=LAB_FS, color=INK2)
    ax.set_yticks(range(n), [p[0] for p in phases])
    ax.tick_params(axis="y", length=0, labelsize=LAB_FS, labelcolor=INK)
    ax.set_ylim(n - 0.5, -0.6)
    mx = max(len(p[1]) for p in phases)
    ax.set_xlim(0, mx + 7.6)
    ax.set_xticks([])
    for sp in ("left", "bottom"):
        ax.spines[sp].set_visible(False)
    save(fig, "fig_plan", tight=False)
    return dict(g=[(it["name"][:4], it["done"]) for it in gitems], dec13=tiles13,
                phases=[(p[0], sum(i["done"] for i in p[1]), len(p[1])) for p in phases])


# ------------------------------------------------------------------------------------------------ operations
def ledger_totals():
    src = (VAULT / "Decode_Chassis_Compute_Ledger.md").read_text()
    cpu = gpu = 0.0
    rows = 0
    for line in src.splitlines():
        cells = [c.strip() for c in line.split("|")]
        if len(cells) < 9 or not re.match(r"20\d\d-", cells[1]):
            continue
        rows += 1
        for k, tgt in ((5, "cpu"), (6, "gpu")):
            m = re.search(r"([0-9]*\.?[0-9]+)", cells[k])
            v = float(m.group(1)) if m else 0.0
            if tgt == "cpu":
                cpu += v
            else:
                gpu += v
    return cpu, gpu, rows


def fig_operations():
    cpu, gpu, rows = ledger_totals()
    # the ledger only grows: check plausibility, not a snapshot (INVENTORY's 45 CPU-h was 6 Dec; 59 on 8 Dec)
    assert 45 <= cpu <= 400, f"ledger CPU-hours {cpu}: outside 45-400, check the ledger parse"
    assert 1.0 <= gpu <= 24 * 8, f"ledger GPU-hours {gpu}: outside 1-192, check the ledger parse"
    ops = (VAULT / "Decode_Chassis_Operations.md").read_text()
    every = grab(r"every (\d+) minutes", ops, "watchdog interval", int)
    killed = grab(r"runs past (\d+) hours is killed", ops, "session cap", int)
    agents = text(REPO / "AGENTS.md")
    gpu_cap = grab(r"at most ~(\d+) GPU-hours per week", agents, "GPU cap", int)
    workers = grab(r"at most (\d+) parallel workers", agents, "Mac workers", int)

    apply()
    fig, ax = canvas(1700, 616)
    box(ax, 10, 145, 300, 300, INK2, "Watchdog",            # r37 visual B m20: taller, text wrapped a word earlier
        f"launchd, every\n{every} min; keeps\none session per\nlane; kills past\n{killed} h", title_color=INK,
        body_size=24)
    box(ax, 390, 20, 520, 255, BLUE, "Research lane",
        "Claude Opus 5.5, nightly\n23:00–05:00 PT, Claude only\n(since 10 Dec); one 2–4 h\nwork unit per session",
        body_size=24)
    box(ax, 390, 320, 520, 210, BLUE, "Deck lane (Claude only)",
        "whole-deck review daily,\nchange-only review when\nslides changed", body_size=24)
    for y0 in (148, 425):
        arrow(ax, (310, 295), (390, y0), color=INK2, rad=0.0)
    outs = [(20, "Repo", "code and results;\ngit, every hour"),
            (205, "Vault notes", "status, plan, log,\ndecisions, ledger"),
            (390, "This deck", "claude.ai Slides,\n≤ 24 h old")]
    for y0, t, b in outs:
        box(ax, 990, y0, 320, 160, INK2, t, b, title_color=INK, body_size=24, title_size=25)
    for (y_from, targets) in ((148, (100, 285)), (425, (285, 470))):
        for yt in targets:
            arrow(ax, (910, y_from), (990, yt), color=INK2, lw=2.6, ms=24)
    box(ax, 1360, 20, 330, 530, INK2, "Compute used",
        f"≈ {cpu:.0f} CPU-hours\non the Mac (≤ {workers}\nworkers) and\nCashew\n\n≈ {gpu:.1f} GPU-hours\nof ~{gpu_cap} allowed\nper week\n\nno money spent", body_size=24,
        title_color=INK)
    label(ax, 10, 591, f"[measured] totals summed from {rows} rows of the compute ledger (several are upper bounds)",
          size=24, color=INK2, ha="left")
    save(fig, "fig_operations", tight=False)
    return dict(cpu=cpu, gpu=gpu, rows=rows)


FIGS = OrderedDict([("split", fig_split_decode), ("results", fig_split_results), ("plan", fig_plan),
                    ("ops", fig_operations)])

if __name__ == "__main__":
    for k in sys.argv[1:] or FIGS:
        out = FIGS[k]()
        if out:
            print(k, out)

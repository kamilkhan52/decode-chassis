"""EXP53 figure (12 Dec): speculative decoding on both sides. Left: decode tokens/s per system on Qwen3-235B coding traffic
lengths (5,836 in / 796 out) at 35 tok/s per user, without and with speculation (alpha 0.6, depth <= 3) [model]
(results/EXP53/throughput_qwen3.json). Right: draft acceptance per position that makes our model match measured MTP runs,
run by run, InferenceX disaggregated 8k/1k groups on Blackwell [model against measured] (results/EXP53/alpha_check.json).
Run: python3 -B deck_figs/exp53_speculation.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, INK2, ORANGE, ORANGE_L, RES, apply, plt, save


def main(name="exp53_speculation"):
    apply()
    t = json.loads((RES / "EXP53" / "throughput_qwen3.json").read_text())["blcoder"]
    a = json.loads((RES / "EXP53" / "alpha_check.json").read_text())
    q57 = json.loads((RES / "EXP57" / "applied.json").read_text())
    fig, (l, r) = plt.subplots(1, 2, figsize=(16.0, 5.6), gridspec_kw=dict(width_ratios=[1.2, 1.0]))
    sys_ = [("b300", "HGX B300", ORANGE), ("hbm4", "HBM4\nper chip", HBM_L), ("hbm3e", "HBM3E\nper chip", HBM),
            ("gddr7_fanout", "GDDR7 via\nchiplets", BLUE)]
    w = 0.38
    for i, (k, lab, col) in enumerate(sys_):
        for j, (kk, hatch, fc) in enumerate((("nospec", "//", "white"), ("spec", None, col))):
            v = t[k][kk] / 1e3
            x = i + (j - 0.5) * w
            if k == "b300" and kk == "spec":   # r30 (EXP60 ruling): a range, neither end preferred: solid to the x 1.33 value
                vb = v                         # (EXP57 f_primary), cross-hatched up to the R1-uplift value (x 1.546)
                v = vb * q57["f_primary"] / q57["f_r1"]
                l.bar(x, vb - v, w * 0.92, bottom=v, facecolor=ORANGE_L, edgecolor=ORANGE, linewidth=2, hatch="xx")
                l.text(x, vb + 1.2, f"{vb:.0f}", ha="center", va="bottom", fontsize=19, color=INK)
            l.bar(x, v, w * 0.92, color=fc, edgecolor=col if k != "hbm4" else HBM, linewidth=2, hatch=hatch)
            if not (k == "b300" and kk == "spec"):
                l.text(x, v + 1.2, f"{v:.0f}", ha="center", va="bottom", fontsize=19, color=INK)
            else:
                l.text(x, v - 1.5, f"{v:.0f}", ha="center", va="top", fontsize=19, color="white")
    l.set_xticks(range(4), [s[1] for s in sys_], fontsize=19)
    l.set_ylabel("decode tokens/s per system\n(thousands)", fontsize=22)
    l.set_ylim(0, 100)
    l.set_title("Qwen3-235B coding, 35 tok/s per user", fontsize=22, color=INK2, loc="left")
    from matplotlib.patches import Patch
    l.legend(handles=[Patch(facecolor="white", edgecolor=INK, hatch="//", label="hatched: without"),
                      Patch(facecolor=INK2, edgecolor=INK2, label="solid: with, both sides"),
                      Patch(facecolor=ORANGE_L, edgecolor=ORANGE, hatch="xx",
                            label="B300 uplift range\n(× 1.33 to × 1.55)")], loc="upper right", fontsize=19,
             frameon=False, labelcolor=INK)
    rows = [(k, v) for k, v in a.items() if k.split("|")[0] in ("b300", "gb300") or "qwen35" in k
            or k.startswith("b200|dynamo-sglang|deepseek_v3")]   # r27: SGLang rows for both families
    rows.sort(key=lambda kv: (kv[0].split("|")[2] != "deepseek_v3", kv[0]))
    labs, vals, cols = [], [], []
    for k, v in rows:
        hw, fw, mk, pr = k.split("|")
        labs.append(f"{'R1' if mk == 'deepseek_v3' else 'Qwen3.5'} {hw.upper()} {pr.upper()}"
                    + ("" if fw.endswith("trt") else " SGLang"))
        vals.append(v["alpha_match"])
        cols.append(ORANGE if mk == "deepseek_v3" else ORANGE_L)   # r27: GPU runs in GPU colours
    y = range(len(rows))
    r.barh(list(y), vals, 0.7, color=cols, edgecolor=ORANGE, linewidth=2)
    for i, v, c in zip(y, vals, cols):   # r30: value at the bar base, clear of the 0.6 line
        r.text(0.015, i, f"{v:.2f}", va="center", ha="left", fontsize=19, color="white" if c == ORANGE else INK, zorder=5)
    r.axvline(0.6, color=INK, lw=2, ls="--")
    r.text(0.612, -0.75, "0.6 used for Qwen", fontsize=19, color=INK, ha="left")
    r.set_yticks(list(y), labs, fontsize=19)
    r.set_ylim(len(rows) - 0.5, -1.2)
    r.set_xlim(0, 0.85)   # r30 minor f: from 0 so bar length is proportional to acceptance
    r.set_xticks([0, 0.2, 0.4, 0.6, 0.8])
    r.set_xlabel("draft acceptance fitted to measured runs", fontsize=20)
    save(fig, name)


if __name__ == "__main__":
    main()

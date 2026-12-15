"""Slide 'bottleneck' figure (13 Dec 2026): what fills each system's decode step, per model, and the tokens it yields.

Left: stacked horizontal bars of milliseconds per output token per user (= step time / tokens accepted per step, speculation
on both sides) split into weight reads, KV reads, compute beyond memory, chip-to-chip exchange, fixed latencies and draft
passes, against the 28.6 ms budget (35 tokens/s per user); users per box and the binding limit written on each bar.
Right: decode tokens/s per box as modelled; the B300 bar adds its measured advantage over our model as its own hatched
segment (R1: x1.546 measured on R1; Qwen3: x1.33 to x1.546, borrowed; Llama: none, calibrated on Llama runs); labels give
tokens per four-year dollar against the B300 on real traffic (the deck's headline basis) where a replay exists.
Every number is read from results/BOTTLENECK/analysis.json (tools/bottleneck.py, which asserts each steady ratio and
real-traffic ratio against results/EXP44, EXP53, EXP47, EXP57, EXP52, EXP63); nothing is typed in.
Run: python3 -B deck_figs/bottleneck.py
"""
import json

from matplotlib.patches import Patch

from style import BLUE, HBM, INK, INK2, ORANGE, ORANGE_L, RED, RES, apply, plt, save

A = json.loads((RES / "BOTTLENECK" / "analysis.json").read_text())
BUDGET = A["meta"]["budget_ms"]
COMP = [("weights", "weight reads", "#52514e"), ("kv", "KV-cache reads", "#1f8a84"),
        ("compute", "compute beyond memory", "#6250d6"), ("exchange", "chip-to-chip exchange", "#8fcfc9"),
        ("fixed", "fixed latencies", "#c9c8bf"), ("draft", "draft passes", "#cbc3f3")]
SYS = [("b300", "HGX B300", ORANGE), ("gddr7", "GDDR7 32 chips", BLUE), ("hbm3e", "HBM3E 9×8", HBM),
       ("hbm4", "HBM4 9×7", HBM)]
CASES = [("r1", "DeepSeek-R1, 8k in"), ("qwen3_coding", "Qwen3-235B, coding"), ("llama_chat", "Llama-3.1-70B, chat")]
FS = 21


def per_dollar(r):
    """Label: tokens per four-year $ ÷ B300's, real traffic where replayed (the headline basis), else steady with *."""
    if "ratio_real_traffic_qwen_factor" in r:
        return f"{r['ratio_real_traffic']:.2f}–{r['ratio_real_traffic_qwen_factor']:.2f}×"
    if "ratio_real_traffic" in r:
        return f"{r['ratio_real_traffic']:.2f}×"
    return f"{r['ratio_steady']:.2f}×*"


def main(name="bottleneck"):
    apply()
    rows = []
    for ck, title in CASES:
        rows.append(("title", title, None, None))
        for sk, lab, col in SYS:
            r = A["cases"][ck]["systems"][sk]
            assert "error" not in r, (ck, sk)
            rows.append(("bar", lab, col, r))
    # y positions: titles take less room than bars
    ys, y = [], 0.0
    for kind, *_ in rows:
        y -= 0.78 if kind == "title" else 1.0
        ys.append(y)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(17.4, 7.1), gridspec_kw=dict(width_ratios=[1.55, 1], wspace=0.04))
    H = 0.72
    for (kind, lab, col, r), y in zip(rows, ys):
        if kind == "title":
            a1.text(0, y - 0.08, lab, ha="left", va="center", fontsize=FS, fontweight="bold", color=INK)
            continue
        cost = r["cost_4yr_usd"] / 1e3
        a1.text(-0.6, y, f"{lab} · ${cost:.0f}k", ha="right", va="center", fontsize=FS, color=col)
        x = 0.0
        pt = r["ms"]["per_token_parts"]
        for k, _, c in COMP:
            a1.barh(y, pt[k], left=x, height=H, color=c, edgecolor="white", lw=0.8, zorder=3)
            x += pt[k]
        assert abs(x - r["tpot_ms"]) < 1e-3, (lab, x, r["tpot_ms"])
        lim = "KV full" if r["kv_limited"] else "budget"
        a1.text(BUDGET + 0.5, y, f"{r['users_per_box']:,.0f} users · {lim}",
                ha="left", va="center", fontsize=FS - 2, color=RED if r["kv_limited"] else INK)
        # right panel: tokens/s per box (thousands)
        if r["system"] == "b300":
            m = r["tok_s_box_model"] / 1e3
            a2.barh(y, m, height=H, color=ORANGE, zorder=3)
            f = r["measured_factor"]
            end = m
            if f > 1.0001:
                fq = A["meta"]["f_qwen"]
                if r is A["cases"]["qwen3_coding"]["systems"]["b300"]:
                    a2.barh(y, m * fq - m, left=m, height=H, color=ORANGE_L, edgecolor=ORANGE, lw=1.5, zorder=3)
                    a2.barh(y, m * f - m * fq, left=m * fq, height=H, color=ORANGE_L, edgecolor=ORANGE, lw=1.5,
                            hatch="//", zorder=3)
                    txt = f"{m:.1f}k → {m * fq:.0f}–{m * f:.0f}k"
                else:
                    a2.barh(y, m * f - m, left=m, height=H, color=ORANGE_L, edgecolor=ORANGE, lw=1.5, hatch="//",
                            zorder=3)
                    txt = f"{m:.1f}k → {m * f:.1f}k"
                end = m * f
            else:
                txt = f"{m:.1f}k, calibrated"
            a2.text(end + 1.2, y, txt, ha="left", va="center", fontsize=FS - 2, color=INK)
        else:
            t = r["tok_s_box"] / 1e3
            a2.barh(y, t, height=H, color=col, zorder=3)
            a2.text(t + 1.2, y, f"{t:.1f}k · {per_dollar(r)} per $", ha="left", va="center", fontsize=FS - 2, color=INK)
    for a in (a1, a2):
        a.set_ylim(ys[-1] - 0.6, ys[0] + 0.45)
        a.set_yticks([])
        a.spines["left"].set_visible(False)
        a.tick_params(axis="x", labelsize=FS - 1)
    a1.axvline(BUDGET, color=RED, lw=2.6, ls=(0, (4, 2)), zorder=5)
    a1.text(BUDGET + 0.5, ys[0] - 0.08, f"budget {BUDGET:.1f} ms", ha="left", va="center", fontsize=FS - 2, color=RED)
    a1.set_xlim(0, 44)
    a1.set_xticks([0, 10, 20, 28.57], ["0", "10", "20", "28.6"])
    a1.set_xlabel("ms per output token per user (step ÷ tokens per step)", fontsize=FS - 1)
    a2.set_xlim(0, 135)
    a2.set_xticks([0, 25, 50, 75])
    a2.set_xlabel("decode tokens/s per box (thousands)", fontsize=FS - 1)
    h1 = [Patch(facecolor=c, edgecolor="white", label=l) for _, l, c in COMP]
    h2 = [Patch(facecolor=ORANGE, label="B300 as our model"),
          Patch(facecolor=ORANGE_L, edgecolor=ORANGE, hatch="//", label="B300 measured advantage our model cannot explain")]
    fig.legend(handles=h1 + h2, loc="upper center", ncol=4, fontsize=FS - 2, frameon=False,
               bbox_to_anchor=(0.5, 1.0), handlelength=1.4, columnspacing=1.2, labelcolor=INK2)
    fig.subplots_adjust(left=0.205, right=0.985, top=0.86, bottom=0.105)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()

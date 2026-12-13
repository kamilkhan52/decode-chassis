"""EXP62 figure (12 Dec): are the two Qwen3-matching HBM4 designs Qwen3 specialists? Tokens per four-year $ with the HGX B300 = 1,
speculative decoding on both sides, 35 tok/s per user, for the HBM4 seed (9 chips x 7 stacks, 150 FLOP/byte) and the two EXP54
part B designs, on Qwen3-235B (chat, coding windows; B300 with the lower uplift x 1.33; results/EXP59/applied_bound.json,
results/EXP54/partB.json), DeepSeek-R1 (stage 1: model estimate scaled from the seed's real-traffic 0.59;
results/EXP62/stage1_r1.json; the 9-chip design replaced by its AISim replay, results/EXP62/stage2_r1.json) and Llama-3.1-70B (stage 2: AISim replay factor x stage-1 estimate; results/EXP62/stage2_llama.json).
Run: python3 -B deck_figs/exp62_other_models.py
"""
import json

from matplotlib.patches import Patch

from style import HBM, HBM_L, INK, LIGHT, MUTED, ORANGE, RES, SURFACE, apply, plt, save

DES = [("seed_hbm4_9x7_150", "seed: 9 chips × 7 stacks\n150 FLOP/byte, $205k"),
       ("q1_hbm4_9x6_175_torus", "9 chips × 6 stacks\n175 FLOP/byte, $180k"),
       ("q2_hbm4_6x6_200_l8", "6 chips × 6 stacks\n200 FLOP/byte, $132k")]


def main(name="exp62_other_models"):
    apply()
    # r30 (EXP60 ruling, 12 Dec 03:58): the Qwen3 result is a range, neither end preferred: B300 with R1's uplift (x 1.546; seed
    # results/EXP59/applied_bound.json r1_bound, designs results/EXP54/partB.json applied_r1_bound) to the lower uplift (x 1.33;
    # primary / applied_primary). Every bar is an HBM4 design, so every bar is light plum; the workload is shown by hatch.
    ab = json.loads((RES / "EXP59" / "applied_bound.json").read_text())["families"]["hbm4"]
    pb = json.loads((RES / "EXP54" / "partB.json").read_text())
    r1 = json.loads((RES / "EXP62" / "stage1_r1.json").read_text())["designs"]
    ll = json.loads((RES / "EXP62" / "stage2_llama.json").read_text())
    r2 = json.loads((RES / "EXP62" / "stage2_r1.json").read_text())["applied"]["applied_r1"]
    # Seed on Llama-70B: Llama-calibrated B300, speculation on both sides, 35 tok/s (results/EXP52/central.json)
    lc = json.loads((RES / "EXP52" / "central.json").read_text())["families"]["hbm4"]
    vals, lows, model_est = {}, {}, set()
    for k, _ in DES:
        if k.startswith("seed"):
            q = (ab["bltraceA"]["primary"], ab["blcoder"]["primary"])
            qlo = (ab["bltraceA"]["r1_bound"], ab["blcoder"]["r1_bound"])
        else:
            pa = pb[k]["applied"]
            q = (pa["bltraceA"]["applied_primary"], pa["blcoder"]["applied_primary"])
            qlo = (pa["bltraceA"]["applied_r1_bound"], pa["blcoder"]["applied_r1_bound"])
        # The 6-chip design's best Llama layout (6 pipeline stages) cannot be replayed: bars show its replayed single-stage
        # layout; the pipelined reading is written above the group.
        key = "applied_single_stage" if ll.get(k, {}).get("table", {}).get("single_stage_fallback") else "applied"
        la = ((lc["bltraceA|u35"]["applied_central_spec"], lc["blcoder|u35"]["applied_central_spec"]) if k.startswith("seed")
              else (ll[k]["applied"]["chat"][key], ll[k]["applied"]["coding"][key]))
        if k == "q1_hbm4_9x6_175_torus":
            rr = r2                                            # AISim replay
        else:
            rr = r1[k]["estimate"]["r1_traffic"]               # seed: real traffic; others: stage-1 model estimate
            if not k.startswith("seed"):
                model_est.add((k, 2))
        vals[k] = [q[0], q[1], rr, la[0], la[1]]
        lows[k] = {0: qlo[0], 1: qlo[1]}
    bars = [("Qwen3 chat", None), ("Qwen3 coding", "//"), ("DeepSeek-R1 (real traffic)", ".."),
            ("Llama-70B chat", "xx"), ("Llama-70B coding", "\\\\")]
    fig, ax = plt.subplots(figsize=(16.0, 6.2))
    w = 0.16
    for i, (k, _) in enumerate(DES):
        for j, (lab, hat) in enumerate(bars):
            x = i + (j - 2) * w
            y = vals[k][j]
            lo = lows[k].get(j)
            if (k, j) in model_est:      # model estimate, not a replay: grey outline, lighter fill
                ax.bar(x, y, w * 0.92, facecolor=SURFACE, edgecolor=MUTED, linewidth=2.5, hatch=hat)
                ax.text(x, y + 0.03, f"{y:.2f}\nmodel", ha="center", va="bottom", fontsize=22, color=INK, rotation=90,
                        linespacing=1.0)
                continue
            if lo is not None:           # Qwen3 range: solid to the R1-uplift end, pale dashed top up to the x 1.33 end
                ax.bar(x, lo, w * 0.92, color=HBM_L, edgecolor=HBM, linewidth=2, hatch=hat)
                ax.bar(x, y - lo, w * 0.92, bottom=lo, facecolor=SURFACE, edgecolor=HBM, linewidth=2, hatch=hat,
                       linestyle=(0, (3, 1.5)))
                txt = f"{lo:.2f}–{y:.2f}"
            else:
                ax.bar(x, y, w * 0.92, color=HBM_L, edgecolor=HBM, linewidth=2, hatch=hat)
                txt = f"{y:.2f}"
            ax.text(x, 0.04, txt, ha="center", va="bottom", fontsize=22, color=INK, rotation=90, zorder=5,
                    bbox=dict(boxstyle="square,pad=0.08", fc=HBM_L, ec="none"))
    k2 = DES[2][0]
    a2 = ll[k2]["applied"]
    xb = len(DES) - 0.35
    # r30: between the 1.0 and 1.5 gridlines, clear of both (r31: 22 pt, lowered to stay under 1.5)
    ax.text(xb + 0.14, 1.13, f"6 × 6 on Llama, layout over 6 pipeline stages\n(not replayable): {a2['chat']['applied']:.2f} chat, "
            f"{a2['coding']['applied']:.2f} coding", ha="right", va="bottom", fontsize=22, color=INK, zorder=5,
            linespacing=1.05)
    ax.bar(xb, 1.0, 0.28, color=ORANGE)
    ax.text(xb, 0.96, "1.00", ha="center", va="top", fontsize=22, color="white")
    ax.axhline(1.0, color=ORANGE, lw=3, zorder=0)
    ax.set_xticks(list(range(len(DES))) + [xb], [d[1] for d in DES] + ["HGX\nB300"], fontsize=22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=22)
    ax.set_ylim(0, 2.2)
    ax.set_yticks([0, 0.5, 1.0, 1.5])
    ax.tick_params(axis="y", labelsize=22)
    ax.grid(axis="y", color=LIGHT, lw=1, zorder=0)
    hs = [Patch(facecolor=HBM_L, edgecolor=HBM, hatch=h, label=l) for l, h in bars]
    hs.append(Patch(facecolor=SURFACE, edgecolor=MUTED, linewidth=2.5, label="grey outline: model estimate"))
    leg = ax.legend(handles=hs, loc="upper left", fontsize=22, ncol=3, frameon=False, bbox_to_anchor=(-0.01, 1.04),
                    handlelength=1.5, labelcolor=INK, columnspacing=1.2, handletextpad=0.5)
    ax.add_artist(leg)
    leg.set_in_layout(False)    # r31: the 22 pt legend fits inside the figure; keep it from narrowing the axes
    leg2 = ax.legend(handles=[Patch(facecolor=SURFACE, edgecolor=HBM, linestyle=(0, (3, 1.5)), linewidth=2,
                             label="Qwen3, pale dashed top: range of the B300's uplift (R1's × 1.55 to × 1.33), "
                                   "neither end preferred")],
              loc="upper left", fontsize=22, frameon=False, bbox_to_anchor=(-0.01, 0.865), handlelength=1.5, labelcolor=INK,
              handletextpad=0.5)
    leg2.set_in_layout(False)
    save(fig, name)


if __name__ == "__main__":
    main()

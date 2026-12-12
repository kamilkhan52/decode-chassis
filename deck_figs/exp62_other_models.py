"""EXP62 figure (12 Dec): are the two Qwen3-matching HBM4 designs Qwen3 specialists? Tokens per four-year $ with the HGX B300 = 1,
speculative decoding on both sides, 35 tok/s per user, for the HBM4 seed (9 chips x 7 stacks, 150 FLOP/byte) and the two EXP54
part B designs, on Qwen3-235B (chat, coding windows; B300 with the lower uplift x 1.33; results/EXP59/applied_bound.json,
results/EXP54/partB.json), DeepSeek-R1 (stage 1: model estimate scaled from the seed's real-traffic 0.59;
results/EXP62/stage1_r1.json; the 9-chip design replaced by its AISim replay, results/EXP62/stage2_r1.json) and Llama-3.1-70B (stage 2: AISim replay factor x stage-1 estimate; results/EXP62/stage2_llama.json).
Run: python3 -B deck_figs/exp62_other_models.py
"""
import json

from matplotlib.patches import Patch

from style import HBM, HBM_L, INK, LIGHT, MUTED, ORANGE, RES, apply, plt, save

DES = [("seed_hbm4_9x7_150", "seed: 9 chips × 7 stacks\n150 FLOP/byte, $205k"),
       ("q1_hbm4_9x6_175_torus", "9 chips × 6 stacks\n175 FLOP/byte, $180k"),
       ("q2_hbm4_6x6_200_l8", "6 chips × 6 stacks\n200 FLOP/byte, $132k")]


def main(name="exp62_other_models"):
    apply()
    ab = json.loads((RES / "EXP59" / "applied_bound.json").read_text())["families"]["hbm4"]
    pb = json.loads((RES / "EXP54" / "partB.json").read_text())
    r1 = json.loads((RES / "EXP62" / "stage1_r1.json").read_text())["designs"]
    ll = json.loads((RES / "EXP62" / "stage2_llama.json").read_text())
    r2 = json.loads((RES / "EXP62" / "stage2_r1.json").read_text())["applied"]["applied_r1"]
    vals = {}
    for k, _ in DES:
        q = ((ab["bltraceA"]["primary"], ab["blcoder"]["primary"]) if k.startswith("seed") else
             (pb[k]["applied"]["bltraceA"]["applied_primary"], pb[k]["applied"]["blcoder"]["applied_primary"]))
        # The 6-chip design's best Llama layout (6 pipeline stages) cannot be replayed: bars show its replayed single-stage
        # layout; the pipelined reading is written above the group.
        key = "applied_single_stage" if ll.get(k, {}).get("table", {}).get("single_stage_fallback") else "applied"
        la = (1.24, 1.00) if k.startswith("seed") else (ll[k]["applied"]["chat"][key], ll[k]["applied"]["coding"][key])
        rr = r2 if k == "q1_hbm4_9x6_175_torus" else r1[k]["estimate"]["r1_traffic"]
        vals[k] = [q[0], q[1], rr, la[0], la[1]]
    bars = [("Qwen3 chat", HBM_L, None), ("Qwen3 coding", HBM_L, "//"), ("DeepSeek-R1 (real traffic)", "white", ".."),
            ("Llama-70B chat", HBM, None), ("Llama-70B coding", HBM, "//")]
    fig, ax = plt.subplots(figsize=(16.0, 5.4))
    w = 0.16
    for i, (k, _) in enumerate(DES):
        for j, (lab, col, hat) in enumerate(bars):
            x = i + (j - 2) * w
            y = vals[k][j]
            ax.bar(x, y, w * 0.92, color=col, edgecolor="white" if col == HBM else HBM, linewidth=2, hatch=hat)
            ax.text(x, y + 0.03, f"{y:.2f}" + (" model" if (k, j) == ("q2_hbm4_6x6_200_l8", 2) else ""), ha="center", va="bottom", fontsize=17, color=INK, rotation=90)
    k2 = DES[2][0]
    a2 = ll[k2]["applied"]
    ax.text(2 + 1.5 * w, 1.22, f"Llama, layout over 6 pipeline\nstages (not replayable):\n{a2['chat']['applied']:.2f} chat, "
            f"{a2['coding']['applied']:.2f} coding", ha="center", va="bottom", fontsize=15, color=MUTED)
    ax.axhline(1.0, color=ORANGE, lw=3, zorder=0)
    ax.set_xticks(range(len(DES)), [d[1] for d in DES], fontsize=18)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=21)
    ax.set_ylim(0, 1.75)
    ax.tick_params(axis="y", labelsize=20)
    ax.grid(axis="y", color=LIGHT, lw=1, zorder=0)
    from matplotlib.lines import Line2D
    ax.legend([Patch(facecolor=c, edgecolor="white" if c == HBM else HBM, hatch=h, label=l) for l, c, h in bars]
              + [Line2D([], [], color=ORANGE, lw=3)], [b[0] for b in bars] + ["HGX B300 = 1"],
              loc="upper center", fontsize=16, ncol=6, frameon=False, bbox_to_anchor=(0.5, 1.13), handlelength=1.6,
              labelcolor=MUTED)
    save(fig, name)


if __name__ == "__main__":
    main()

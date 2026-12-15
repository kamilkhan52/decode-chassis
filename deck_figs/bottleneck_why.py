"""Slide 'bottleneck_why' figure (r38 rebuild, 15 Dec 2026): the chain from the time budget to users, per output token,
worked for DeepSeek-R1 on the HGX B300 and our HBM3E 9 x 8 (speculative decoding on both sides, 35 tokens/s per user).

  time budget per token 28.6 ms - shared time (weight reads, overheads) = spare time;
  spare time / time per user (KV reads, compute, chip exchange; box-wide) = users, unless KV memory fills first.
Per-token values = per-step values / tokens accepted per step (1.71 on both here).
Numbers from results/BOTTLENECK/analysis.json (tools/bottleneck.py). Run: python3 -B deck_figs/bottleneck_why.py
"""
import json

from para_ours import box
from style import HBM, INK, INK2, ORANGE, RES, apply, plt, save

A = json.loads((RES / "BOTTLENECK" / "analysis.json").read_text())
B = A["meta"]["budget_ms"]
FS = 22


def per_token(r):
    m = r["ms"]
    k = m["accept"]
    shared = (m["weights"] + m["fixed"] + m["draft"] + m["group"]) / k
    pu = (m["kv"] + m["compute"] + m["exchange"]) / k / r["users_per_box"] * 1e3
    spare = B - shared
    assert abs(spare / pu * 1e3 - r["users_per_box"]) / r["users_per_box"] < 2e-3
    return shared, spare, pu


def main(name="bottleneck_why"):
    apply()
    c = A["cases"]["r1"]["systems"]
    g, h = c["b300"], c["hbm3e"]
    sg, pg, ug = per_token(g)
    sh, ph, uh = per_token(h)
    cols = [
        ("time budget", "per token\n(35 tok/s per user)", f"{B:.1f} ms", f"{B:.1f} ms"),
        ("− shared time", "weight reads,\noverheads", f"{sg:.1f} ms", f"{sh:.1f} ms"),
        ("= spare time", "for users", f"{pg:.1f} ms", f"{ph:.1f} ms"),
        ("÷ time per user", "KV reads, compute,\nchip exchange", f"{ug:.1f} μs", f"{uh:.1f} μs"),
        ("= users", "unless KV memory\nfills first", f"{g['users_per_box']:.0f} (KV: {g['kv_room_users_per_replica']:,.0f})",
         f"{h['users_per_box']:.0f} (KV: {h['kv_room_users_per_replica']:,.0f})"),
    ]
    W_, H_ = 17.0, 2.55
    fig = plt.figure(figsize=(W_, H_))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_)
    ax.set_ylim(0, H_)
    ax.axis("off")
    ax.text(0.05, 0.95, "B300", ha="left", va="center", fontsize=FS, color=ORANGE, fontweight="bold")
    ax.text(0.05, 0.42, "HBM3E", ha="left", va="center", fontsize=FS, color=HBM, fontweight="bold")
    x0 = 1.25
    widths = [2.95, 2.75, 2.45, 3.25, 4.15]
    gap = (W_ - 0.05 - x0 - sum(widths)) / (len(widths) - 1)
    x = x0
    for (t, sub, vg, vh), w in zip(cols, widths):
        box(ax, x, 0.08, w, H_ - 0.14, "white", "#c3c2b7", lw=1.6, r=0.1)
        ax.add_patch(plt.Rectangle((x + 0.06, H_ - 0.12), w - 0.12, 0.05, color="#1f5fad", zorder=4))
        ax.text(x + w / 2, H_ - 0.36, t, ha="center", va="center", fontsize=FS, fontweight="bold", color=INK, zorder=5)
        ax.text(x + w / 2, H_ - 0.95, sub, ha="center", va="center", fontsize=FS, color=INK2, linespacing=1.0, zorder=5)
        ax.text(x + w / 2, 0.95, vg, ha="center", va="center", fontsize=FS, color=ORANGE, zorder=5)
        ax.text(x + w / 2, 0.42, vh, ha="center", va="center", fontsize=FS, color=HBM, zorder=5)
        x += w + gap
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()

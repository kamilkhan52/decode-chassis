"""Slide 'bottleneck_why' figure (13 Dec 2026): the chain from step time to tokens per dollar, worked for DeepSeek-R1 on the
HGX B300 and on our HBM3E 9 x 8 design (speculation on both sides, 35 tokens/s per user).

  step budget (tokens per step x 28.6 ms) - shared time (weight reads, fixed latencies, draft passes)
  = room for users;  / time per user (KV reads, compute beyond memory, exchange) = users (capped by KV room)
  x 35 tok/s = tokens/s (B300: x its measured advantage) / four-year cost -> tokens per $ against the B300 (x real traffic).

Shared / per-user is an accounting split at the operating point (expert reads also grow slowly with users).
Numbers from results/BOTTLENECK/analysis.json (tools/bottleneck.py; ratios asserted against results/EXP44/hook/hook.jsonl).
Run: python3 -B deck_figs/bottleneck_why.py
"""
import json

from para_ours import box
from style import HBM, INK, INK2, ORANGE, RES, apply, plt, save

A = json.loads((RES / "BOTTLENECK" / "analysis.json").read_text())
FS = 21


def parts(r):
    m = r["ms"]
    shared = m["weights"] + m["fixed"] + m["draft"]
    room = m["kv"] + m["compute"] + m["exchange"]
    assert abs(shared + room + m["group"] - m["step"]) < 1e-4
    return m["accept"] * A["meta"]["budget_ms"], m["step"], shared, room, room / r["users_per_replica"] * 1e3


def main(name="bottleneck_why"):
    apply()
    c = A["cases"]["r1"]["systems"]
    g, h = c["b300"], c["hbm3e"]
    bg, sg, shg, rg, ug = parts(g)
    bh, sh, shh, rh, uh = parts(h)
    assert g["layout"]["replicas"] == 1 and h["layout"]["replicas"] == 1
    f = g["measured_factor"]
    cols = [
        ("Step budget", f"{g['ms']['accept']:.2f} tokens per step\n× 28.6 ms per token",
         f"B300 {bg:.1f} ms", f"HBM3E {bh:.1f} ms"),
        ("− shared time", "weight reads, fixed\nlatencies, drafts", f"{shg:.1f} ms", f"{shh:.1f} ms"),
        ("÷ time per user", "KV reads, compute\nbeyond memory,\nexchange", f"{ug:.0f} µs", f"{uh:.0f} µs"),
        ("= users", "if under the\nKV room", f"{g['users_per_box']:.0f} (room {g['kv_room_users_per_replica']:,.0f})",
         f"{h['users_per_box']:.0f} (room {h['kv_room_users_per_replica']:,.0f})"),
        ("× 35 tok/s", "= tokens/s per box", f"{g['tok_s_box_model'] / 1e3:.1f}k ×{f:.2f} = {g['tok_s_box_reference'] / 1e3:.1f}k",
         f"{h['tok_s_box'] / 1e3:.1f}k"),
        ("÷ four-year cost", "vs B300, then\nreal traffic", f"${g['cost_4yr_usd'] / 1e3:.0f}k",
         f"${h['cost_4yr_usd'] / 1e3:.0f}k → {h['ratio_steady']:.2f}×\nreal traffic ×{h['traffic_factor']:.2f} = {h['ratio_real_traffic']:.2f}×"),
    ]
    W_, H_ = 17.4, 3.55
    fig = plt.figure(figsize=(W_, H_))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_)
    ax.set_ylim(0, H_)
    ax.axis("off")
    widths = [2.75, 2.5, 2.55, 2.75, 3.05, 3.15]
    gap = (W_ - 0.1 - sum(widths)) / (len(widths) - 1)
    x = 0.05
    for (t, sub, vg, vh), w in zip(cols, widths):
        box(ax, x, 0.08, w, H_ - 0.16, "white", "#c3c2b7", lw=1.6, r=0.12)
        ax.add_patch(plt.Rectangle((x + 0.06, H_ - 0.16), w - 0.12, 0.06, color="#1f5fad", zorder=4))
        ax.text(x + w / 2, H_ - 0.45, t, ha="center", va="center", fontsize=FS + 1, fontweight="bold", color=INK, zorder=5)
        ax.text(x + w / 2, H_ - 1.12, sub, ha="center", va="center", fontsize=FS - 2, color=INK2, linespacing=1.05,
                zorder=5)
        ax.text(x + w / 2, 1.32, vg, ha="center", va="center", fontsize=FS - 2, color=ORANGE, fontweight="bold", zorder=5)
        ax.text(x + w / 2, 0.62, vh, ha="center", va="center", linespacing=1.1, fontsize=FS - 2, color=HBM, fontweight="bold", zorder=5)
        x += w + gap
    save(fig, name, tight=False)
    print(dict(b300=(bg, shg, rg, ug), hbm3e=(bh, shh, rh, uh)))


if __name__ == "__main__":
    main()

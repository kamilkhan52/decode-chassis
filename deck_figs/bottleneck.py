"""Slide 'bottleneck' figure (r38 rebuild, 15 Dec 2026): why each system serves the users it does.

Per output token (speculative decoding on both sides, 35 tokens/s per user, so a time budget of 28.6 ms per token):
  * left, shared time per token = (weight reads + overheads: fixed latencies and draft passes) / tokens accepted per step,
    then the spare time up to the 28.6 ms budget (outlined);
  * right, time per user per token, box-wide = (KV reads + compute + chip exchange) per step / tokens per step / users per
    box: the time each user adds to the box's budget (with several model copies, users spread over them);
  * text: spare time / time per user = users per box, or "KV memory full" where capacity stops first.
"Compute" = compute time beyond the reads (each kernel costs max(read time, compute time)).
One plain line per model names the hardware or layout cause (from the same file and the design files).
Every number from results/BOTTLENECK/analysis.json (tools/bottleneck.py; sums asserted against the model's step).
Run: python3 -B deck_figs/bottleneck.py
"""
import json

from matplotlib.patches import Rectangle

from style import BLUE, HBM, INK, INK2, ORANGE, RED, RES, apply, plt, save

A = json.loads((RES / "BOTTLENECK" / "analysis.json").read_text())
BUDGET = A["meta"]["budget_ms"]
FS = 22                      # 22 pt = 30.5 px on the slide (1 inch = 100 px)
HBM4C = "#c06aa9"
SHARED = [("weights", "weight reads", "#52514e"), ("over", "overheads (fixed, drafts)", "#c9c8bf")]
PERUSER = [("kv", "KV reads", "#8a9a2b"), ("compute", "compute", "#a5682a"), ("exchange", "chip exchange", "#e3c98f")]
SYS = [("b300", "HGX B300", ORANGE), ("gddr7", "GDDR7 32 chips", BLUE), ("hbm3e", "HBM3E 9×8", HBM),
       ("hbm4", "HBM4 9×7", HBM4C)]


def why():
    c = A["cases"]
    pf = {k: c["r1"]["systems"][k]["box_pf_fp8"] for k in ("hbm3e", "hbm4")}
    b300_pf = 36.0                           # 8 x 4.5 PF dense FP8 (model/gpu_step.py HW["b300"])
    q = c["qwen3_coding"]["systems"]["hbm4"]
    assert q["kv_limited"] and q["layout"]["width"] == 3
    assert c["qwen3_coding"]["systems"]["hbm3e"]["layout"]["width"] == 3
    assert c["qwen3_coding"]["systems"]["b300"]["dominant"] == "kv"
    assert c["llama_chat"]["systems"]["gddr7"]["layout"]["width"] == 2
    return {
        "r1": ("DeepSeek-R1", f"attention compute: B300 {b300_pf:.0f} PF FP8, HBM3E {pf['hbm3e']:.0f} PF, HBM4 {pf['hbm4']:.0f} PF"),
        "qwen3_coding": ("Qwen3 coding", f"B300: KV reads · ours: 3-chip groups read ⅓ more experts, exchange · "
                                         f"HBM4: KV full at {q['users_per_replica']:.0f}/copy"),
        "llama_chat": ("Llama-70B chat", "checking drafts multiplies dense work: compute · GDDR7 2-chip copies read all weights"),
    }


def main(name="bottleneck"):
    apply()
    W_, rowh, grph = 17.0, 0.355, 0.45
    top = 0.9
    n = 3
    H_ = top + n * (grph + 4 * rowh) + 0.5
    fig = plt.figure(figsize=(W_, H_))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W_)
    ax.set_ylim(0, H_)
    ax.axis("off")
    L0, L1 = 2.45, 8.25                      # left panel: 0 .. 28.6 ms
    R0, R1_ = 9.0, 12.5                    # right panel: 0 .. 50 us
    T0 = 12.85                                # text column
    sx = (L1 - L0) / BUDGET
    ux = (R1_ - R0) / 50.0
    # legend (top row) and panel titles
    y = H_ - 0.24
    x = 0.05
    for _, lab, c in SHARED + PERUSER:
        ax.add_patch(Rectangle((x, y - 0.11), 0.34, 0.22, color=c))
        ax.text(x + 0.44, y, lab, ha="left", va="center", fontsize=FS, color=INK2)
        x += 0.44 + len(lab) * 0.152 + 0.3
    ax.add_patch(Rectangle((x, y - 0.11), 0.34, 0.22, facecolor="white", edgecolor="#8a877d", lw=1.3))
    ax.text(x + 0.44, y, "spare time", ha="left", va="center", fontsize=FS, color=INK2)
    y = H_ - 0.68
    ax.text(L0, y, "shared + spare time per token (ms)", ha="left", va="center", fontsize=FS, color=INK, fontweight="bold")
    ax.text(R0, y, "time per user (μs/token)", ha="left", va="center", fontsize=FS, color=INK, fontweight="bold")
    ax.text(T0, y, "spare ÷ per user = users", ha="left", va="center", fontsize=FS, color=INK, fontweight="bold")
    ybot = 0.5
    # grid and budget line
    for v in (0, 10, 20):
        ax.plot([L0 + v * sx] * 2, [ybot, H_ - 0.9], color="#e1e0d9", lw=1, zorder=0)
        if v < 20:
            ax.text(L0 + v * sx, ybot - 0.22, f"{v}", ha="center", va="center", fontsize=FS, color=INK2)
    ax.plot([L1] * 2, [ybot, H_ - 0.9], color=RED, lw=2.6, ls=(0, (4, 2)), zorder=5)
    ax.text(L1 + 0.05, ybot - 0.22, "budget 28.6", ha="right", va="center", fontsize=FS, color=RED)
    for v in (0, 10, 20, 30, 40, 50):
        ax.plot([R0 + v * ux] * 2, [ybot, H_ - 0.9], color="#e1e0d9", lw=1, zorder=0)
        ax.text(R0 + v * ux, ybot - 0.22, f"{v}", ha="center", va="center", fontsize=FS, color=INK2)
    W = why()
    yc = H_ - top
    bh = 0.27
    for ck in ("r1", "qwen3_coding", "llama_chat"):
        mname, cause = W[ck]
        yc -= grph / 2 + 0.02
        bb = dict(boxstyle="square,pad=0.08", fc="#FBFBF8", ec="none")
        ax.text(0.05, yc, mname, ha="left", va="center", fontsize=FS, color=INK, fontweight="bold", zorder=6, bbox=bb)
        ax.text(0.05 + 0.162 * len(mname) + 0.25, yc, cause, ha="left", va="center", fontsize=FS, color=INK2, zorder=6,
                bbox=bb)
        yc -= grph / 2 - 0.02
        for sk, lab, col in SYS:
            r = A["cases"][ck]["systems"][sk]
            m, k, users = r["ms"], r["ms"]["accept"], r["users_per_box"]
            yc -= rowh / 2
            ax.text(L0 - 0.12, yc, lab, ha="right", va="center", fontsize=FS, color=col)
            parts = dict(weights=m["weights"] / k, over=(m["fixed"] + m["draft"] + m["group"]) / k)
            x = L0
            for key, _, c in SHARED:
                ax.add_patch(Rectangle((x, yc - bh / 2), parts[key] * sx, bh, color=c, zorder=3))
                x += parts[key] * sx
            spare = BUDGET - sum(parts.values())
            ax.add_patch(Rectangle((x, yc - bh / 2), spare * sx, bh, facecolor="white", edgecolor="#8a877d", lw=1.3,
                                   zorder=2))
            pu = {key: m[key] / k / users * 1e3 for key, _, _ in PERUSER}
            x = R0
            for key, _, c in PERUSER:
                ax.add_patch(Rectangle((x, yc - bh / 2), pu[key] * ux, bh, color=c, zorder=3))
                x += pu[key] * ux
            tot = sum(pu.values())
            if r["kv_limited"]:
                txt, tc = f"KV memory full: {users:,.0f} users", RED
                assert spare / tot * 1e3 > users * 1.2
            else:
                txt, tc = f"{spare:.1f} ms ÷ {tot:.1f} μs = {users:,.0f}", INK
                assert abs(spare / tot * 1e3 - users) / users < 2e-3, (ck, sk, spare / tot * 1e3, users)
            ax.text(T0, yc, txt, ha="left", va="center", fontsize=FS, color=tc)
            yc -= rowh / 2
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()

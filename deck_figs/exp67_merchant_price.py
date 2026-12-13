"""Slide 'merchant_price' figure (13 Dec, research; EXP67): what merchant HBM accelerators sell for per TB/s of HBM bandwidth,
against the price the chassis study assumes for its accelerators (build cost x 2, seller's margin 0.5) and the price at which
Qwen3 coding would break even. Module prices from results/EXP67/prices_used.json [press report, analyst estimate, Intel list];
chassis prices and bandwidth from results/EXP67/merchant_price.json [model]; break-even margins from results/PHASE7/spec_price.json.
Run: python3 -B deck_figs/exp67_merchant_price.py
"""
import json

from style import BLUE, HBM, HBM_L, INK, LIGHT, MUTED, ORANGE, RES, SURFACE, apply, plt, save

FS = 22


def main(name="exp67_merchant_price"):
    apply()
    pu = json.loads((RES / "EXP67" / "prices_used.json").read_text())["products"]
    mp = json.loads((RES / "EXP67" / "merchant_price.json").read_text())
    sp = json.loads((RES / "PHASE7" / "spec_price.json").read_text())["families"]
    rows = []   # (label, low, mid, high, colour, hatch)
    for k, p in pu.items():
        m = p["module_usd"]
        t = p["hbm_tbs"]
        short = k.replace("AMD Instinct ", "").replace(" (kit/8, incl. baseboard; high only)", " kit ÷ 8*")
        if "mid" in m:
            rows.append((short, m["low"] / t, m["mid"] / t, m["high"] / t, ORANGE, None))
        else:
            rows.append((short, None, m["high"] / t, None, ORANGE, "//"))
    for fam, lab in (("hbm3e", "Chassis HBM3E\naccelerator"), ("hbm4", "Chassis HBM4\naccelerator")):
        f = mp["families"][fam]
        cost, bw = f["accel_build_cost_usd"], f["accel_hbm_tbs"]
        w = sp[fam]["workloads"]["qwen3_coding"]
        be = [cost / (1 - w[f"margin_break_even_{e}"]) / bw for e in ("lo", "hi")]
        rows.append((lab, min(be), f["accel_price_at_m05_usd"] / bw, max(be), HBM, None))
    fig, ax = plt.subplots(figsize=(12, 6.6))
    for i, (lab, lo, mid, hi, col, hat) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.barh(y, mid, 0.62, color=SURFACE if hat else col, edgecolor=col, linewidth=2.5, hatch=hat)
        if lo is not None:
            ax.plot([lo, hi], [y, y], color=INK, lw=3)
            ax.plot([lo, lo], [y - 0.18, y + 0.18], color=INK, lw=3)
            ax.plot([hi, hi], [y - 0.18, y + 0.18], color=INK, lw=3)
        ax.text(max(mid, hi or 0) + 80, y, f"${mid:,.0f}", va="center", fontsize=FS, color=INK)
    ax.axvline(mp["per_tbs_band"]["mid"], color=MUTED, lw=2, ls="--")
    ax.text(mp["per_tbs_band"]["mid"] + 60, len(rows) - 0.45, "merchant median", fontsize=FS - 2, color=MUTED)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows][::-1], fontsize=FS)
    ax.set_xlabel("selling price per accelerator ÷ its HBM bandwidth ($ per TB/s)", fontsize=FS)
    ax.tick_params(axis="x", labelsize=FS)
    ax.set_xlim(0, 5200)
    fig.text(0.02, 0.01, "Orange: public prices, bar = mid, whisker = low–high.   * Intel list kit of 8 on a baseboard ÷ 8.\n"
             "Plum: price the study assumes (bar) and the Qwen3 coding break-even (whisker).", fontsize=FS - 3, color=INK)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.24)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()

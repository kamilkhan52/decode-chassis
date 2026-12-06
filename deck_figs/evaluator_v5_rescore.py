"""EXP29: the custom-memory survivor and the GDDR7 leader before and after the review's corrections (evaluator v5)."""

import argparse
import json
from pathlib import Path

from style import BLUE, BLUE_L, GRID, INK, INK2, ORANGE, RED, RES, SURFACE, VIOLET, apply, plt


def rows():
    a = json.loads((RES / "EXP29/analysis.json").read_text())
    s3 = json.loads((RES / "EXP14/s3_best_survivor.json").read_text())
    g3 = json.loads((RES / "EXP14/s3_best_gddr7.json").read_text())
    review = {"46x13": 0.721, "16gts": 0.674}          # independent review, results/EXP18/independent_review_2026-12-06.md
    best = a["best_custom_v5"]
    d = best["design"]
    nre_c = best["nre"]["NRE mid $330M"]["5,000 boxes"]
    g = a["gddr7_leader"]
    nre_g = g["nre"]["NRE mid $200M"]["5,000 boxes"]
    s3_nre = s3["nre"]["NRE mid $330M"]["5,000 boxes"]
    g3_nre = g3["nre"]["NRE mid $200M"]["5,000 boxes"]
    st = a["stretch_32gts_best"]
    lab = f"{d['units_per_chip']} dies × {d['chips']} chips, {d['device']['link_rate_gts']} GT/s"
    return [
        ("Custom memory as searched (48 dies × 13 chips)", s3["score"]["combined_score"], s3_nre, VIOLET, "old"),
        ("Review: 46 dies × 13 (reach only)", review["46x13"], None, VIOLET, "review"),
        ("Review: 16 GT/s fallback (38 × 16)", review["16gts"], None, VIOLET, "review"),
        (f"Custom memory, all corrections: {lab}", best["score"]["combined_score"], nre_c, BLUE, "new"),
        (f"Same, if a 32 GT/s memory-die link existed ({st['units']} × {st['chips']})", st["score"], None, BLUE_L, "new"),
        ("GDDR7 leader (unchanged by the corrections)", g["score"]["combined_score"], nre_g, ORANGE, "new"),
    ], a


def plot(output: Path, mobile: bool) -> None:
    data, a = rows()
    apply()
    size = 12 if mobile else 24
    plt.rcParams.update({"svg.fonttype": "none", "svg.hashsalt": "decode-exp29-v5",
                         "font.size": size, "axes.labelsize": size, "xtick.labelsize": size})
    fig, ax = plt.subplots(figsize=(4.75, 5.6) if mobile else (15.6, 6.4))
    n = len(data)
    for i, (label, v, nre, color, kind) in enumerate(data):
        y = n - 1 - i
        ax.barh(y, v, height=0.55, color=color, alpha=0.55 if kind == "review" else 1.0)
        ax.text(v + 0.006, y, f"{v:.3f}", va="center", color=INK)
        if nre is not None:
            ax.plot([nre], [y], marker="D", color=INK, ms=6 if mobile else 11, zorder=3)
        ax.text(0.005, y + 0.40, label, va="bottom", ha="left", color=INK, fontsize=size * (0.9 if mobile else 0.85))
    g = a["gddr7_leader"]["score"]["combined_score"]
    ax.axvline(g, color=RED, lw=1.5, ls="--")
    ax.set(xlim=(0, 0.85), ylim=(-0.6, n - 0.1), yticks=[],
           xlabel="Tokens per four-year dollar ÷ HGX B300 (◆ = with mid design cost over 5,000 chassis)")
    ax.grid(axis="x", color=GRID)
    ax.tick_params(axis="x", colors=INK2)
    for spine in ax.spines.values():
        spine.set_visible(False)
    fig.set_facecolor(SURFACE)
    fig.subplots_adjust(left=0.02, right=0.98, top=0.98, bottom=0.14 if not mobile else 0.12)
    metadata = {"Date": None} if output.suffix == ".svg" else None
    fig.savefig(output, dpi=200, metadata=metadata)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args()
    plot(args.output, args.mobile)

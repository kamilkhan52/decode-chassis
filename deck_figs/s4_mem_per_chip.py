"""Slide 's4_winners' figure (12 Dec, research): why the searches converged on few chips with much memory each.
Four EXP44 seeds (evaluator v5.7), ordered by memory bandwidth per compute chip; tokens per four-year $ with the HGX B300 = 1:
steady four-workload score [model; results/PHASE7/sensitivity.json] and DeepSeek-R1 on real traffic [sim, AISim hook,
results/EXP44/hook/hook.jsonl corrected_r1]. Bandwidth per chip from search/evaluator.py (bandwidth_tbs / chips).
Run: python3 -B deck_figs/s4_mem_per_chip.py
"""
import json
import sys

from style import BLUE, HBM, HBM_L, INK, INK2, LIGHT, ORANGE, RES, SURFACE, apply, plt, save

sys.path.insert(0, str(RES.parent))
from search import evaluator as E  # noqa: E402

NAMES = {"gddr7": "GDDR7 on the chip", "gddr7_fanout": "GDDR7 via chiplets", "hbm3e": "HBM3E per chip", "hbm4": "HBM4 per chip"}
# r32: bars carry the deck's memory-family colours (fill, edge); the workload is told apart by fill (solid / hatched).
FAM_COL = {"gddr7": (BLUE, BLUE), "gddr7_fanout": (BLUE, BLUE), "hbm3e": (HBM, HBM), "hbm4": (HBM_L, HBM)}
# Shown 1,300 px wide from a 15.5 in figure: 1.165 px per pt, so 24 px needs 20.6 pt; every text element is 22 pt.
FS = 22


def main(name="s4_mem_per_chip"):
    apply()
    rc = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())["designs"]
    sens = json.loads((RES / "PHASE7" / "sensitivity.json").read_text())
    hook = [json.loads(l) for l in (RES / "EXP44" / "hook" / "hook.jsonl").read_text().splitlines() if l.strip()]
    rows = []
    for f, x in rc.items():
        d = E.validate(x["design"])
        bw = E.score(d)["bandwidth_tbs"] / d["chips"]
        r1 = next(h["corrected_r1"] for h in hook if h.get("design") == x["design"] and h.get("corrected_r1"))
        rows.append((bw, f, d["chips"], sens[f]["search_score"], r1))
    rows.sort()
    plt.rcParams["hatch.linewidth"] = 2.5
    fig, ax = plt.subplots(figsize=(15.5, 6.6))
    w = 0.27
    for i, (bw, f, n, st, r1) in enumerate(rows):
        col, edge = FAM_COL[f]
        ax.bar(i - w, st, w * 0.92, color=col, edgecolor=edge, linewidth=2)
        ax.bar(i, r1, w * 0.92, color=HBM_L if f == "hbm4" else SURFACE, edgecolor=edge, linewidth=2, hatch="//")
        ax.bar(i + w, 1.0, w * 0.92, color=ORANGE, edgecolor=ORANGE)
        for x, v in ((i - w, st), (i, r1)):
            ax.text(x, v + 0.03, f"{v:.2f}", ha="center", va="bottom", fontsize=FS, color=INK)
    ax.axhline(1.0, color=LIGHT, lw=2, zorder=0)
    ax.set_xticks(range(len(rows)), [f"{NAMES[f]}\n{n} chips × {bw:.1f} TB/s" for bw, f, n, _, _ in rows], fontsize=FS)
    ax.set_ylim(0, 1.25)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(axis="y", labelsize=FS + 2)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 = 1)", fontsize=FS)
    from matplotlib.patches import Patch
    h = [Patch(facecolor=INK2, edgecolor=INK2, linewidth=2, label="solid: steady model, four workloads"),
         Patch(facecolor=SURFACE, edgecolor=INK2, linewidth=2, hatch="//", label="hatched: DeepSeek-R1, real traffic"),
         Patch(facecolor=ORANGE, edgecolor=ORANGE, label="HGX B300")]
    fig.legend(handles=h, loc="upper center", fontsize=FS, ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.0),
               labelcolor=INK, handlelength=1.6, columnspacing=1.4)
    fig.text(0.06, 0.01, "bar colour = memory family (GDDR7 blue, HBM3E dark plum, HBM4 light plum) · margin 0.5\n"
             "bandwidth per compute chip rises left to right · steady score without drafts on Qwen3 and Llama", fontsize=FS, color=INK)
    fig.tight_layout()
    fig.subplots_adjust(top=0.87, bottom=0.28)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()

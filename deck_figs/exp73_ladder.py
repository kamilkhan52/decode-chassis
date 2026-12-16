"""EXP73 addendum 2 figure (15 Dec): the HBM3E 9-chip torus from the search score to a 4U liquid box with a shared front end,
then real traffic and a lean-host B300; tokens per four-year $ with the HGX B300 = 1 (its bar shown), full mesh as diamonds.
results/EXP73/frontend_route.json, stage2_nvl72.json.  [model; traffic and lean-host steps model x sim / estimate]
Run: python3 -B deck_figs/exp73_ladder.py
"""
import json

from style import HBM, HBM_L, INK, INK2, ORANGE, ORANGE_L, RES, apply, plt, save


def main(name="exp73_ladder"):
    apply()
    f = json.loads((RES / "EXP73" / "frontend_route.json").read_text())["designs"]
    n = json.loads((RES / "EXP73" / "stage2_nvl72.json").read_text())["designs"]
    T, Tr = f["hbm3e_torus9_330|as_is"], f["hbm3e_torus9_330|_rr"]
    M, Mr = f["hbm3e_mesh8_330|as_is"], f["hbm3e_mesh8_330|_rr"]
    tr = lambda r: (min(r["traffic"].values()), max(r["traffic"].values()))
    ln = lambda r: (min(r["lean_b300"].values()), max(r["lean_b300"].values()))
    steps = [("Search\nscore, 10U", (T["score_10u"],) * 2, M["score_10u"]),
             ("4U liquid\nbox", (T["per_box_4u"],) * 2, M["per_box_4u"]),
             ("+ shared\nfront end", (Tr["per_box_4u"],) * 2, Mr["per_box_4u"]),
             ("× Qwen3\ntraffic", tr(Tr), None),
             ("vs lean-\nhost B300", ln(Tr), None),
             ("rack vs\nNVL72 rack", (n["hbm3e_torus9_330"]["mid"]["per_four_year_usd_gm"],) * 2,
              n["hbm3e_mesh8_330"]["mid"]["per_four_year_usd_gm"])]
    steps = [("HGX\nB300", (1.0, 1.0), None)] + steps
    fig, ax = plt.subplots(figsize=(16.0, 6.0))
    for i, (lab, (lo, hi), m) in enumerate(steps):
        if i == 0:
            ax.bar(i, 1.0, 0.6, color=ORANGE_L, edgecolor=ORANGE, linewidth=2)
            ax.text(i, 0.95, "1.00", ha="center", va="top", fontsize=24, color=INK)
            continue
        ax.bar(i, lo, 0.6, color=HBM_L if i > 1 else HBM, edgecolor=HBM, linewidth=2)
        if hi > lo:
            ax.errorbar(i, lo, yerr=[[0], [hi - lo]], color=INK, capsize=8, lw=2.5)
        ax.text(i, lo - 0.05, f"{lo:.2f}" + (f"–\n{hi:.2f}" if hi > lo else ""), ha="center", va="top", fontsize=24,
                color="white" if i == 1 else INK)
        if m:
            ax.plot(i + 0.22, m, marker="D", color="white", markeredgecolor=INK, markersize=12, markeredgewidth=2)
    ax.axhline(1.0, color=ORANGE, lw=1.5, ls="--", zorder=0)
    ax.set_xticks(range(len(steps)), [s[0] for s in steps], fontsize=22)
    ax.set_ylabel("tokens per four-year $\n(HGX B300 or NVL72 = 1)", fontsize=21)
    ax.set_ylim(0, 1.1)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(axis="y", labelsize=20)
    ax.plot([], [], marker="D", ls="", color="white", markeredgecolor=INK, markersize=12, markeredgewidth=2,
            label="8-chip full mesh (its lead over the torus was not seen in replay)")
    fig.legend(loc="lower center", fontsize=20, frameon=False)
    fig.text(0.01, 0.985, "HBM3E 9-chip torus, four workloads, drafts on both sides; whiskers: traffic factor or B300 host range",
             fontsize=18, color=INK2, va="top")
    fig.subplots_adjust(left=0.1, right=0.99, top=0.88, bottom=0.27)
    save(fig, name, tight=False)


if __name__ == "__main__":
    main()

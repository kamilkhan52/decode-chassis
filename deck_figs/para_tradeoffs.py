"""Slide 'para_tradeoffs' figure and card values (13 Dec, paradigm section; split from para_offers in deck review r35).

Figure: what direct wiring buys, priced by the evaluator [model; switch and link prices are estimates]. Purchase price of the
HBM3E chassis (9 chips x 8 stacks x 24 GB, 64 SerDes lanes per chip) as built (2-D torus of direct copper links) and the same
box with fabric='switch' (64 lanes per chip into switch trays; model/chassis.py paid_switch_lanes: 576 lanes exceed one 1U
tray, so two trays of whole 256-lane switch chips, 1,024 paid lanes x $139), against the HGX B300's $425k [estimate].
search/evaluator.py build_design, mid inputs, evaluator v5.7. The switched box is priced only; its tokens are not claimed here.
Card values (printed and asserted) come from deck_figs/para_offers.py data() and the same files it reads.
Run: python3 -B deck_figs/para_tradeoffs.py   (from ~/decode-chassis)
"""
import copy
import json

from para_offers import E, GPU_PRICE, close, data
from style import HBM, INK, INK2, LIGHT, ORANGE, RES, apply, plt, save

FS = 20


def price(d):
    v = E.validate(copy.deepcopy(d))
    b, _ = E.build_design(copy.deepcopy(v), "mid")
    assert b is not None, d
    return b


def main(name="para_tradeoffs"):
    rc = json.loads((RES / "PHASE7" / "rack_carryover.json").read_text())["designs"]["hbm3e"]["design"]
    torus = price(rc)
    sw64 = price(dict(rc, fabric="switch"))
    sw32 = price(dict(rc, fabric="switch", serdes_lanes=32))
    oem = 0.13
    close(torus["price_usd"] / 1e3, 148.2, 0.1, "torus box price")
    close(torus["parts"]["fabric"], 9216, 1, "direct links $")
    close(sw64["parts"]["fabric"], 1024 * 139, 1, "64-lane switch ports + cables $ (1,024 paid lanes x $139)")
    close(sw64["price_usd"] / 1e3, 299.6, 0.1, "64-lane switched box")
    close(sw32["parts"]["fabric"], 288 * 139, 1, "32-lane switch ports + cables $ (288 lanes x $139)")
    close(sw32["price_usd"] / 1e3, 182.6, 0.1, "32-lane switched box (accuracy review r36: $182.6k)")
    close((sw32["price_usd"] - torus["price_usd"]) / 1e3, 34.4, 0.1, "32-lane switch adds")
    for b in (sw64, sw32):
        for k in ("memory", "host"):
            assert b["parts"][k] == torus["parts"][k], k
        assert abs(b["parts"]["chips"] / torus["parts"]["chips"] - 1) < 0.02     # 32 lanes: a slightly smaller die (-$0.4k)
    # the rest of the box: price minus the links and their integrator markup; the fabric segment of each bar is the
    # remainder (ports, cables, their markup and the small power-supply / tray difference)
    rest = torus["price_usd"] - torus["parts"]["fabric"] * (1 + oem)
    apply()
    fig, ax = plt.subplots(figsize=(7.9, 3.35))
    rows = [("HGX B300", GPU_PRICE["mid"], "\\$425k est."),
            ("switch, 64 lanes\n(worst case)", sw64["price_usd"], None),
            ("switch, 32 lanes", sw32["price_usd"], None),
            ("our box,\ndirect links", torus["price_usd"], None)]
    for y, (lab, p, txt) in enumerate(rows[::-1]):
        if txt is not None:
            ax.barh(y, p / 1e3, 0.58, color=ORANGE)
            ax.text(p / 2e3, y, "no public split", va="center", ha="center", fontsize=FS - 2, color="white",
                    fontweight="bold")
        else:
            ax.barh(y, rest / 1e3, 0.58, color=HBM)
            ax.barh(y, (p - rest) / 1e3, 0.58, left=rest / 1e3, color=LIGHT, edgecolor=INK2, lw=1.2)
            txt = f"\\${p / 1e3:.0f}k" + ("" if y == 0 else f" (+\\${(p - torus['price_usd']) / 1e3:.0f}k)")
        ax.text(p / 1e3 + 6, y, txt, va="center", ha="left", fontsize=FS - 2, color=INK)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows][::-1], fontsize=FS - 2)
    ax.tick_params(axis="y", length=0)
    ax.set_xlim(0, 720)
    ax.set_xticks([0, 200, 400], ["0", "200", "400"], fontsize=FS - 2)
    ax.set_xlabel("same nine chips: price, $k (grey = links or switch)", fontsize=FS - 2)
    fig.tight_layout(pad=0.3)
    save(fig, name, tight=False)
    print("switch 64", round(sw64["price_usd"]), sw64["parts"]["fabric"], "switch 32", round(sw32["price_usd"]),
          sw32["parts"]["fabric"], "rest", round(rest))
    cases, ru, sc, ll = data()
    import para_cost
    _, e4, _, _, per_box_q, _ = para_cost.data()
    fpb4 = e4["d"]["flop_per_byte"]
    assert fpb4 == 175 and sc["fpb"] == 300
    qbox = (min(v[0] for v in per_box_q.values()), max(v[1] for v in per_box_q.values()))
    close(qbox[0], 0.42, 0.006, "Qwen3 coding per box low"); close(qbox[1], 0.54, 0.006, "high")
    a68 = json.loads((RES / "EXP68" / "analysis.json").read_text())["designs"]["hbm3e"]["cases"]
    close(a68["r1"]["factor"]["A"], 1.68, 0.006, "compute per byte worth on R1")
    close(a68["qwen3_coding"]["factor"]["A"], 1.14, 0.006, "compute per byte worth, Qwen3 coding with speculation")
    import para_cost as PC
    e3c, e4c = PC.data()[0], PC.data()[1]
    n_chip = sorted(300e6 / e["items"]["margin"] for e in (e3c, e4c))
    assert round(n_chip[0], -2) == 5000 and round(n_chip[1], -2) == 6500, n_chip
    print("design cost, chip margin only (HBM3E, HBM4 9x6):", [round(x) for x in n_chip],
          [round(e["items"]["margin"]) for e in (e3c, e4c)])
    print("compute per byte", fpb4, sc["fpb"], "vs", sc["b300_fpb"], "Qwen3 coding per box", qbox)
    print("cards", {k: sc[k] for k in ("nv_gm", "fpb", "b300_fpb", "sw", "nine", "nine_chat", "nine_r1", "mem_tb", "b300_tb",
                                        "per_box", "cuts", "n_design")})


if __name__ == "__main__":
    main()

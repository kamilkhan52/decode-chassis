"""Shared loaders and drawing helpers for the drawn paradigm slides (para_shapes, para_fabric, para_design; 13 Dec 2026).

Numbers, read-only, never typed in:
  * Our designs: the evaluator's own build (search/evaluator.py build_design, model/chassis.py, model/fabric.py) of the
    designs named in the result files, asserted equal to what the files record:
      - HBM3E 9 x 8 stacks, two logic dies, 300 FLOP/byte, 64-lane torus: results/EXP43/v57_refine.json hbm3e.best
        (price_usd, bandwidth_tbs, power_kw, power_kw_provisioned, die_mm2);
      - HBM4 9 x 6 stacks, one logic die, 175 FLOP/byte, 64-lane torus: results/EXP54/partB.json
        q1_hbm4_9x6_175_torus.design (the file records no price or power; experiments/EXP54_redesign_with_speculation.md
        quotes "$180k, 9.2 kW", checked here to the nearest $1k and 0.1 kW);
      - GDDR7 32 chips x 16 devices on a switch: results/EXP37/analysis.json gddr7.switch.design.
    Accelerator selling prices at the seller's margin 0.5: results/EXP67/merchant_price.json families.hbm3e
    (accel_price_at_m05_usd = chips + in-package memory parts / chips, reproduced here, then applied to the HBM4 9 x 6).
  * HGX B300: data/specs.yaml gpu_systems.hgx_b300 [vendor spec / benchmark site], data/chassis_inputs_v3.yaml
    (stacks per GPU, HBM3E stack footprint), data/tech_envelope.yaml (die area from the OCP table quote, 12-high stack),
    tools/run_exp02.py GPU_PRICE (the $425k server price the project uses), search/evaluator.py GPU_KW.
Run from the repo root; the figure scripts import this module.
"""
import math
import re
import sys

import yaml

from fam_e_common import close, load
from style import REPO

sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "tools"))
from search import evaluator as E   # noqa: E402

DATA = REPO / "data"


def _build(d):
    b, I = E.build_design(d, "mid")
    assert b is not None, f"design no longer builds: {d}"
    prov_box, prov_chip = E.provisioned_power_w(d, per_chip=True)
    return b, I, prov_box, prov_chip


def ours():
    """Our three designs, as dicts of plain numbers (TB/s, GB, W, $, mm2)."""
    out = {}
    # HBM3E 9 x 8 (evaluator v5.7 best) ---------------------------------------------------------------------------
    rec = load("EXP43/v57_refine.json")["hbm3e"]["best"]
    d = dict(rec["design"])
    b, I, pb, pc = _build(d)
    close(b["bw_total_tbs"], rec["bandwidth_tbs"], 0.01, "HBM3E box TB/s")
    close(b["price_usd"], rec["price_usd"], 1.0, "HBM3E price")
    close(b["power_w"] / 1e3, rec["power_kw"], 0.01, "HBM3E kW")
    close(pb / 1e3, rec["power_kw_provisioned"], 0.01, "HBM3E provisioned kW")
    close(b["die_mm2"], rec["die_mm2"], 0.1, "HBM3E logic mm2")
    out["hbm3e"] = _pack(d, b, I, pb, pc)
    # price per accelerator at margin 0.5, the way EXP67 counts it (chips + in-package memory per chip)
    m = load("EXP67/merchant_price.json")["families"]["hbm3e"]
    close(out["hbm3e"]["accel_usd"], m["accel_price_at_m05_usd"], 1.0, "HBM3E accelerator price (EXP67)")
    close(out["hbm3e"]["tbs"], m["accel_hbm_tbs"], 0.005, "HBM3E TB/s per chip (EXP67)")
    assert out["hbm3e"]["gb"] == m["accel_hbm_gb"]
    out["hbm3e"]["accel_build_usd"] = m["accel_build_cost_usd"]

    # HBM4 9 x 6 (experiment 54 part B, replayed) -------------------------------------------------------------------
    d = dict(load("EXP54/partB.json")["q1_hbm4_9x6_175_torus"]["design"])
    assert (d["memory"], d["chips"], d["units_per_chip"], d["flop_per_byte"], d["serdes_lanes"], d["fabric"]) == \
        ("hbm4", 9, 6, 175.0, 64, "torus2d") and "logic_dies" not in d          # one logic die
    b, I, pb, pc = _build(d)
    note = (REPO / "experiments/EXP54_redesign_with_speculation.md").read_text()
    mo = re.search(r"HBM4, 9 chips × 6 stacks, 175 FLOP/byte.*?\| \$(\d+)k, ([\d.]+) kW", note)
    close(b["price_usd"] / 1e3, float(mo.group(1)), 1.0, "HBM4 9x6 price vs EXP54 note")
    close(b["power_w"] / 1e3, float(mo.group(2)), 0.05, "HBM4 9x6 kW vs EXP54 note")
    out["hbm4"] = _pack(d, b, I, pb, pc)
    out["hbm4"]["accel_build_usd"] = out["hbm4"]["accel_usd"] / 2          # margin 0.5, as EXP67

    # GDDR7 32-chip switched (where we started; experiment 37 design) ------------------------------------------------
    g = load("EXP37/analysis.json")["gddr7"]["switch"]
    d = dict(g["design"])
    b, I, pb, pc = _build(d)
    close(g["hardware"]["lane_peak_gbs"], I["fabric"]["lane_gbs"], 1e-9, "lane GB/s")
    out["gddr7"] = _pack(d, b, I, pb, pc)
    out["gddr7"]["unit_mm"] = (14.0, 12.0)            # chassis_inputs_v3 gddr7.board_mm2_per_unit note "14 x 12 mm device"
    assert "14 x 12 mm device" in I["memory"]["gddr7"]["board_mm2_per_unit"]["note"]
    return out


def _pack(d, b, I, pb, pc):
    M = I["memory"][d["memory"]]
    n, chips = d["units_per_chip"], d["chips"]
    r = dict(design=d, chips=chips, units=n, unit_gb=d["capacity_gb_per_unit"], unit_tbs=M["unit_gbs"] / 1e3,
             tbs=b["device"]["bw"] / 1e12, gb=b["device"]["cap"] / 1e9, fp8_pf=b["device"]["fp8"] / 1e15,
             fpb=d["flop_per_byte"], box_tbs=b["bw_total_tbs"], box_gb=b["mem_gb_total"], box_pf=b["fp8_total_pf"],
             kw=b["power_w"] / 1e3, kw_prov=pb / 1e3, chip_w=b["chip_w"], chip_w_prov=pc, price=b["price_usd"],
             parts=b["parts"], die_mm2=b["die_mm2"], logic_dies=b.get("logic_dies", 1), lanes=d["serdes_lanes"],
             lane_gbs=I["fabric"]["lane_gbs"], fabric=b["device"].get("fabric"), link_gbs=b["device"]["link"] / 1e9,
             package_mm2=b.get("package_mm2"), accel_usd=(b["parts"]["chips"] + b["parts"]["memory"]) / chips)
    close(r["tbs"] * chips, r["box_tbs"], 1e-6, "per-chip x chips = box TB/s")
    close(r["units"] * r["unit_tbs"], r["tbs"], 1e-6, "units x unit TB/s = chip TB/s")
    close(r["units"] * r["unit_gb"], r["gb"], 1e-6, "units x unit GB = chip GB")
    close(r["fp8_pf"] * 1e3 / r["tbs"], r["fpb"], 1e-6, "FLOP per byte")
    close(r["lanes"] * r["lane_gbs"], r["link_gbs"], 1e-6, "lanes x lane GB/s")
    pk = M.get("package")
    if pk:
        f = (r["package_mm2"] / 1.2 - n * pk["footprint_mm2_per_unit"])        # logic silicon incl. die-to-die area
        r["logic_mm2_on_pkg"] = f
        r["stack_mm2"] = pk["footprint_mm2_per_unit"]
        r["stack_edge_mm"] = pk["adjacent_mm_per_unit"]
        r["serdes_mm_per_lane"] = I["fabric"]["serdes_shoreline_mm"]["mid"]
    return r


def b300():
    """HGX B300 per GPU and per server, every value from a repo file (tags as there)."""
    S = yaml.safe_load((DATA / "specs.yaml").read_text())["gpu_systems"]["hgx_b300"]
    gpus = S["gpus"]
    r = dict(gpus=gpus, tbs=S["hbm_bw_per_gpu_tbs"]["value"], gb_marketed=S["hbm_per_gpu_gb_marketed"]["value"],
             box_tb=S["hbm_total_tb"]["value"], box_tbs=S["hbm_bw_total_tbs"]["value"],
             fp8_pf=S["fp8_dense_pflops_total"]["value"] / gpus, box_pf=S["fp8_dense_pflops_total"]["value"],
             nvlink_gbs_dir=S["nvlink_per_gpu_tbs"]["value"] * 1e3 / 2, kw=S["system_power_kw"]["value"],
             units_u=S["system_rack_units"]["value"], tdp_w=S["tdp_per_gpu_w"]["value"])
    assert "900 GB/s per direction" in S["nvlink_per_gpu_tbs"]["note"]
    close(r["tbs"] * gpus, r["box_tbs"], 1e-9, "B300 box TB/s")
    close(r["fp8_pf"], 4.5, 1e-9, "B300 FP8 dense per GPU")
    r["fpb"] = r["fp8_pf"] * 1e3 / r["tbs"]
    # stacks per GPU: the comment on chassis_inputs_v3.yaml hbm3e.max_units_per_chip
    txt = (DATA / "chassis_inputs_v3.yaml").read_text()
    mo = re.search(r"hbm3e:.*?max_units_per_chip: (\d+)\s+# B300 and MI355X carry 8 stacks", txt, re.S)
    r["stacks"] = int(mo.group(1))
    r["stack_gb"] = r["gb_marketed"] / r["stacks"]
    env = (DATA / "tech_envelope.yaml").read_text()
    assert "12 stacked (12Hi) 24 Gb DRAM dies" in env
    close(r["stack_gb"], 12 * 24 / 8, 1e-9, "B300 stack = 12 x 24 Gb")
    mo = re.search(r'quote: "Blackwell Ultra 2025 (\d+) (\d+) [\d.]+ \(p\)/\(r\) vendor spec, reported die"', env)
    r["pkg_w"], r["die_mm2"] = int(mo.group(1)), int(mo.group(2))          # OCP Thermal Boundaries table, 2026-10
    assert "2 dies, about 1600 mm2 reported" in env
    from run_exp02 import GPU_PRICE
    r["price"] = GPU_PRICE["mid"]
    assert r["price"] == 425e3 and E.GPU_KW == r["kw"]
    r["dies"] = 2
    # data/accelerators_public.yaml (docs/lit/L_custom_accelerator_paradigm.md, 13 Dec) wins where it adds or corrects:
    # server memory 2.3 TB (NVIDIA's "2.1 TB" is TiB) and the number of NVLink switch chips; the rest must agree.
    P = yaml.safe_load((DATA / "accelerators_public.yaml").read_text())
    g, sv = P["b300_gpu"], P["hgx_b300_server"]
    assert (g["hbm_stacks"]["value"], g["hbm_gb"]["value"], g["hbm_tbs"]["value"], g["fp8_pflops"]["value"],
            g["compute_dies"]["value"], g["scaleup_tbs"]["value"]) == \
        (r["stacks"], r["gb_marketed"], r["tbs"], r["fp8_pf"], r["dies"], S["nvlink_per_gpu_tbs"]["value"])
    assert (sv["gpus"]["value"], sv["power_kw"]["value"], sv["height_u"]["value"], sv["price_usd"]["value"],
            sv["hbm_tbs_total"]["value"]) == (gpus, r["kw"], r["units_u"], r["price"], r["box_tbs"])
    r["box_tb"] = sv["hbm_tb_total"]["value"]
    close(r["box_tb"], gpus * r["gb_marketed"] / 1e3, 0.05, "2.3 TB = 8 x 288 GB")
    r["nvswitch_chips"] = sv["nvswitch_chips"]["value"]
    return r


# ---------------------------------------------------------------- drawing helpers (inch coordinates, equal aspect)
from matplotlib.patches import FancyBboxPatch, Rectangle  # noqa: E402


def box(ax, x, y, w, h, fc, ec, lw=1.5, z=3, r=0.0, ls="-"):
    """Rectangle with lower-left (x, y)."""
    if r:
        p = FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", facecolor=fc, edgecolor=ec,
                           lw=lw, zorder=z, ls=ls)
    else:
        p = Rectangle((x, y), w, h, facecolor=fc, edgecolor=ec, lw=lw, zorder=z, ls=ls)
    ax.add_patch(p)
    return p


def hbm_package(ax, cx, cy, s, *, dies, die_w, die_h, n_stacks, st_w, st_h, die_fc, die_ec, st_fc, st_ec,
                interposer=1.2, serdes=True, serdes_c="#1d1d1b", d2d=True):
    """Draw a 2.5-D package centred at (cx, cy), s inches per mm. Logic dies side by side (each die_w x die_h mm),
    stacks in two rows above and below (st_w along the die edge, st_h away from it), interposer outline whose area is
    `interposer` x the silicon it carries (the model's 1.2 rule). Returns geometry in inches."""
    W = dies * die_w
    per_row = [math.ceil(n_stacks / 2), n_stacks // 2]
    H = die_h + 2 * st_h
    k = math.sqrt(interposer) if interposer else 1.0
    IW, IH = W * k, H * k
    g = {}
    if interposer:
        g["interposer"] = box(ax, cx - IW * s / 2, cy - IH * s / 2, IW * s, IH * s, "#efeee8", "#8a877d", lw=1.6, z=1)
    g["outline"] = (cx - IW * s / 2, cy - IH * s / 2, IW * s, IH * s)
    x0, y0 = cx - W * s / 2, cy - die_h * s / 2
    g["dies"] = []
    for i in range(dies):
        g["dies"].append(box(ax, x0 + i * die_w * s, y0, die_w * s, die_h * s, die_fc, die_ec, lw=1.6, z=3))
    if dies > 1 and d2d:
        for i in range(1, dies):
            xm = x0 + i * die_w * s
            ax.plot([xm, xm], [y0 + 0.12 * die_h * s, y0 + 0.88 * die_h * s], color="white", lw=2.2, ls=(0, (2, 1.5)),
                    zorder=4)
    g["stacks"] = []
    for row, n in enumerate(per_row):
        if not n:
            continue
        gap = (W - n * st_w) / n
        ys = y0 + die_h * s if row == 0 else y0 - st_h * s
        for j in range(n):
            xs = x0 + (gap / 2 + j * (st_w + gap)) * s
            g["stacks"].append(box(ax, xs, ys, st_w * s, st_h * s, st_fc, st_ec, lw=1.4, z=3))
    if serdes:                       # SerDes strip on the two free (left, right) edges of the logic silicon
        for side in (-1, 1):
            xe = cx + side * W * s / 2
            xl = xe - serdes * s if side > 0 else xe
            ax.add_patch(Rectangle((xl, y0 + 0.06 * die_h * s), serdes * s, 0.88 * die_h * s, facecolor=serdes_c,
                                   edgecolor="none", zorder=5))
    g["x0"], g["y0"], g["W"], g["H"], g["die_h"] = x0, y0, W * s, H * s, die_h * s
    return g

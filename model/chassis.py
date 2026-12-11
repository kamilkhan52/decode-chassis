"""Chassis design-space generator (Plan 2.2) and its decode evaluation (EXP02).

A design is: memory type, memory units per chip (x16 LPDDR5X channels, x32 GDDR7 devices, RDIMM channels or
SOCAMM2 modules), capacity per unit, compute per chip (as FP8 FLOP per byte of the chip's memory bandwidth),
scale-up SerDes lanes per chip, and the number of chips in the box. `build()` sizes the die, prices the box bottom-up
and checks the envelope (rack units via board area, power). `evaluate()` times it with the same step model as the
GPU (model/gpu_step.py, EXP01 efficiencies and overheads) and finds the best parallel layout at a per-user speed.

Numbers come from data/chassis_inputs.yaml; `scen` picks the low / mid / high value of every input at once, where
"low" means cheap and favourable to the chassis and "high" means expensive (see `_pick`).
"""
from __future__ import annotations

import itertools
import json
from functools import lru_cache
import math
import pathlib
from dataclasses import dataclass, asdict, replace

import yaml

from model import fabric, memory_attach
from model.gpu_baseline import fitted_params
from model.gpu_step import Params, max_batch, step_time

ROOT = pathlib.Path(__file__).resolve().parents[1]
INPUTS = yaml.safe_load((ROOT / "data" / "chassis_inputs.yaml").read_text())   # v2: EXP02 and EXP03 used this


def load_inputs(version: int = 2) -> dict:
    """Chassis inputs by version: 2 = data/chassis_inputs.yaml (EXP02, EXP03), 3 = data/chassis_inputs_v3.yaml
    (checked against the sourced technology envelope, Plan 3.5, EXP04 onward)."""
    name = "chassis_inputs.yaml" if version == 2 else f"chassis_inputs_v{version}.yaml"
    return yaml.safe_load((ROOT / "data" / name).read_text())


def use_inputs(version: int) -> None:
    """Switch this process's default inputs in place (build/evaluate/design_space default to INPUTS)."""
    new = load_inputs(version)
    INPUTS.clear()
    INPUTS.update(new)


def _pick(x, scen: str):
    """Value of an input under a scenario. Scalars pass through."""
    if isinstance(x, dict) and "mid" in x:
        return x[scen]
    return x


@dataclass(frozen=True)
class Design:
    mem: str
    units: int
    cap_gb: float
    flop_per_byte: float
    lanes: int
    chips: int
    nand: tuple | None = None          # (kind, channels per chip, dies per channel): NAND latent-KV tier (EXP09)
    # Second memory type for the KV cache (search S1 system-level widening, 2026-12-05 session 8):
    # (memory, units per chip, GB per unit, placement "kv" | "latent"). The first memory then holds the weights only.
    mem2: tuple | None = None
    serial: memory_attach.SerialAttach | None = None
    fabric: str = "switch"

    def label(self) -> str:
        t = f", NAND {self.nand[0]} {self.nand[1]} ch x {self.nand[2]} dies" if self.nand else ""
        if self.mem2:
            t += f", KV on {self.mem2[1]} {self.mem2[0]} units of {self.mem2[2]:g} GB ({self.mem2[3]})"
        if self.serial:
            t += f", {self.serial.profile} ({self.serial.dimms_per_endpoint} DIMMs per endpoint)"
        if self.fabric != "switch":
            t += f", {self.fabric}"
        return (f"{self.chips} chips x {self.units} {self.mem} units of {self.cap_gb:g} GB, "
                f"{self.flop_per_byte:g} FLOP/B, {self.lanes} lanes{t}")


def build(d: Design, scen: str = "mid", I: dict = INPUTS, *,
          serial_inputs: dict | None = None, link_scen: str | None = None,
          energy_scen: str | None = None) -> dict | None:
    """Size, price and power one design. Returns None if it violates a hard limit."""
    M = I["memory"][d.mem]
    S, F, Y, E = I["silicon"], I["fabric"], I["system"], I["envelope"]
    g = lambda x: _pick(x, scen)
    port = None
    if d.serial:
        if d.mem != "ddr5_rdimm" or d.mem2 or d.nand:
            return None
        port = memory_attach.size(d.serial, d.units, d.cap_gb, serial_inputs or memory_attach.load_inputs(),
                                  scen, link_scen=link_scen, energy_scen=energy_scen)
        if port is None:
            return None
        bw = port["endpoints"] * port["dram_gbs_per_endpoint"] * 1e9
        memory_phy_mm2, memory_edge_mm = port["host_area_mm2"], port["host_edge_mm"]
    else:
        if d.units > M["max_units_per_chip"]:
            return None
        bw = d.units * M["unit_gbs"] * 1e9                   # B/s per chip
        memory_phy_mm2, memory_edge_mm = d.units * g(M["phy_mm2"]), d.units * g(M["shoreline_mm"])
    bw2, u2, M2 = 0.0, 0, None
    if d.mem2:                                                # second memory type (KV cache)
        if d.nand:
            return None
        M2, u2 = I["memory"][d.mem2[0]], d.mem2[1]
        if u2 < 1 or u2 > M2["max_units_per_chip"]:
            return None
        bw2 = u2 * M2["unit_gbs"] * 1e9
    fp8 = d.flop_per_byte * (bw + bw2)                        # FLOP/s per chip (per byte/s of all its memory)
    lanes = d.lanes if d.chips > 1 else 0
    direct = None
    if d.fabric != "switch":
        if d.fabric not in fabric.OPTIONS:
            return None
        direct = fabric.build(d.fabric, d.chips, lanes, F, scen)
        if direct is None:
            return None
    area = (g(S["base_mm2"]) + memory_phy_mm2 + lanes * g(F["serdes_mm2_per_lane"])
            + fp8 / 1e12 / g(S["fp8_tflops_per_mm2"]))
    # Pad-limited dies: memory interfaces and SerDes need die edge. Grow the die until its usable perimeter fits.
    shore = memory_edge_mm + lanes * g(F["serdes_shoreline_mm"])
    if M2:
        area += u2 * g(M2["phy_mm2"])
        shore += u2 * g(M2["shoreline_mm"])
    kv, nx = None, dict(usd=0.0, mm2=0.0, shore_mm=0.0, board_mm2=0.0, w=0.0)
    if d.nand:                                                 # NAND latent-KV tier (model/nand_tier.py, EXP09)
        from model import nand_tier as NT
        ts = d.nand[3] if len(d.nand) > 3 else scen            # optional: tier scenario and clustering (sensitivity)
        kv = NT.tier(d.nand[0], d.nand[1], d.nand[2], ts, cluster=d.nand[4] if len(d.nand) > 4 else 1.0)
        nx = NT.cost_power_area(kv, ts)
        area += nx["mm2"]
        shore += nx["shore_mm"]
    side_min = shore / (4 * S["usable_perimeter"])
    pad_limited = side_min ** 2 > area
    area = max(area, side_min ** 2)
    if area > S["max_die_mm2"]:
        return None
    # Die cost: gross dies per 300 mm wafer, Poisson yield.
    r = 150.0
    dpw = math.pi * r * r / area - math.pi * 2 * r / math.sqrt(2 * area)
    yld = math.exp(-area / 100 * g(S["defect_per_cm2"]))
    die_usd = g(S["wafer_usd"]) / (dpw * yld)
    chip_usd = (die_usd + g(S["package_usd"])) / (1 - g(S["silicon_margin"]))
    mem_gb = d.units * d.cap_gb
    mem2_gb = u2 * d.mem2[2] if M2 else 0.0
    mem_usd = mem_gb * g(M["usd_per_gb"]) + nx["usd"] + (mem2_gb * g(M2["usd_per_gb"]) if M2 else 0.0)
    # Power at full load: compute, memory traffic at peak, SerDes both directions, 20 W misc per chip.
    p_compute = fp8 / 1e12 * g(S["fp8_w_per_tflops"])
    p_mem = bw * 8 * g(M["io_pj_per_bit"]) * 1e-12 + (bw2 * 8 * g(M2["io_pj_per_bit"]) * 1e-12 if M2 else 0.0)
    remote_w = 0.0
    if port:
        p_mem = port["host_phy_w"] + port["host_protocol_w"]
        remote_w = port["endpoint_w"] + port["dram_w"]
    per_lane_w = 2 * F["lane_gbs"] * 1e9 * 8 * g(F["serdes_pj_per_bit"]) * 1e-12
    p_link = (direct.max_degree * direct.lanes_per_link if direct else lanes) * per_lane_w
    chip_w = p_compute + p_mem + p_link + 20 + nx["w"]
    # Board area: package (die + 25 mm margin each side) plus memory footprint.
    pkg_mm2 = (math.sqrt(area) + 50) ** 2
    board_mm2 = pkg_mm2 + d.units * g(M["board_mm2_per_unit"]) + nx["board_mm2"] + (u2 * g(M2["board_mm2_per_unit"]) if M2 else 0.0)
    if port:
        board_mm2 += port["board_mm2"]
    n = d.chips
    switch_lanes = 0 if direct else n * lanes
    direct_lane_links = direct.links * direct.lanes_per_link if direct else 0
    # Identical chips carry the worst-case package rating. Chassis power counts both endpoints of each live link.
    chip_total_w = n * (chip_w + remote_w)
    if direct:
        chip_total_w += 2 * direct_lane_links * per_lane_w - n * p_link
    power = chip_total_w + switch_lanes * g(F["switch_w_per_lane"]) + g(Y["host_w"])
    board_m2 = n * board_mm2 / 1e6
    if power > E["power_w"] or board_m2 > E["rack_units"] * g(E["board_m2_per_u"]):
        return None
    parts = dict(
        chips=n * chip_usd,
        memory=n * mem_usd,
        boards=board_m2 * g(Y["board_usd_per_m2"]) + n * (chip_w + remote_w) * g(Y["vrm_usd_per_w"]),
        fabric=(direct_lane_links * g(F["direct"]["copper_usd_per_lane_link"]) if direct
                else paid_switch_lanes(switch_lanes, F) * g(F["switch_usd_per_lane"])),
        host=g(Y["host_usd"]),
        power_cooling=power * g(Y["psu_cooling_usd_per_w"]),
        mechanical=g(Y["mechanical_usd"]) * (1 + SWITCH_TRAY_MECH_FRAC * extra_switch_trays(switch_lanes, F)),
    )
    if port:
        parts["memory_controllers"] = n * port["endpoint_usd"]
    bom = sum(parts.values())
    price = bom * (1 + g(Y["oem_margin"]))
    dev = dict(bw=bw, cap=mem_gb * 1e9, fp4=2 * fp8, fp8=fp8, bf16=fp8 / 2,
               link=max(lanes, 1) * F["lane_gbs"] * 1e9, scaleout=max(lanes, 1) * F["lane_gbs"] * 1e9,
               nvl_domain=n, hopper=False)
    if direct:
        dev["fabric"] = direct
    if kv:
        dev["kv_tier"] = kv
    if M2:
        dev["pool2"] = dict(bw=bw2, cap=mem2_gb * 1e9, placement=d.mem2[3])
    if port:
        dev["memory_bw_cap"] = port["endpoints"] * min(port["payload_gbs_per_endpoint"],
                                                      port["window_gbs_per_endpoint"]) * 1e9
    return dict(design=d, scen=scen, die_mm2=area, pad_limited=pad_limited, die_usd=die_usd, chip_usd=chip_usd, chip_w=chip_w,
                mem_gb_total=n * (mem_gb + mem2_gb), bw_total_tbs=n * (bw + bw2) / 1e12, fp8_total_pf=n * fp8 / 1e15,
                power_w=power, board_m2=board_m2, parts=parts, bom_usd=bom, price_usd=price, device=dev,
                memory_edge_mm=memory_edge_mm, die_edge_mm=shore, serial=port)


def chassis_params(scen: str = "mid", tau_layer_us: float | None = None, coll_factor: float | None = None,
                   eta_mem: float | None = None, I: dict = INPUTS) -> Params:
    """EXP01 efficiencies, with the chassis's per-layer overhead, fabric latency factor and (optionally) attained
    memory efficiency (0.49 = what the RTX PRO 6000 attains in InferenceX, docs/anchor_rtx_pro_6000.md)."""
    P = fitted_params()
    tl = _pick(I["system"]["tau_layer_us"], scen) if tau_layer_us is None else tau_layer_us
    cf = _pick(I["fabric"]["coll_latency_factor"], scen) if coll_factor is None else coll_factor
    P = replace(P, tau_layer=tl * 1e-6, tau_coll=P.tau_coll * cf, tau_a2a=P.tau_a2a * cf)
    return replace(P, eta_mem=eta_mem) if eta_mem else P


def _widths(n: int):
    w, out = 1, []
    while w <= n:
        out.append(w)
        w *= 2
    if n not in out:
        out.append(n)
    return out


@lru_cache(maxsize=None)
def expected_max_normal(g: int) -> float:
    """E[max of g independent standard normals] (m_2 = 0.564, m_4 = 1.029, m_8 = 1.424, m_16 = 1.766)."""
    if g <= 1:
        return 0.0
    n, lo, hi = 4000, -10.0, 10.0
    h = (hi - lo) / n
    tot = 0.0
    for i in range(n + 1):
        x = lo + i * h
        cdf = 0.5 * (1 + math.erf(x / math.sqrt(2)))
        pdf = math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
        w = 1 if i in (0, n) else (4 if i % 2 else 2)
        tot += w * x * g * pdf * cdf ** (g - 1)
    return tot * h / 3


def skew_extra(t_attn: float, width: int, dpattn: bool, attn_tp, batch: float, cv: float) -> float:
    """EXP32: extra step time from waiting for the busiest data-parallel attention group.
    Each group holds n = batch / G sequences; its KV exceeds the mean by about cv * m_G * sqrt(n) contexts, so the step
    adds t_attn * cv * m_G / sqrt(n). Tensor-parallel attention (no groups) and separate replicas add nothing."""
    if cv <= 0 or not dpattn:
        return 0.0
    groups = width // (attn_tp or 1)
    if groups < 2:
        return 0.0
    n = max(batch / groups, 1.0)
    return t_attn * cv * expected_max_normal(groups) / math.sqrt(n)


# EXP40 (Plan K3b(a), 2026-12-10): switch-tray rule, used when inputs["fabric"]["switch_tray_rule"] is true (evaluator
# v5.5 sets it). EXP39 found that one 1U switch tray terminating 384 lanes needs 768 twinax pairs, 1.33x a GB200 NVL72
# switch tray (576). Above SWITCH_TRAY_PAIRS pairs the fabric is split over extra 1U trays (the host moves onto a compute
# tray), each with its own switch chip; chips are bought whole in SWITCH_CHIP_LANES-lane (25.6 Tb/s) steps and each
# extra tray adds SWITCH_TRAY_MECH_FRAC of the enclosure allowance. Off (default) reproduces every earlier score.
SWITCH_TRAY_PAIRS = 576
SWITCH_CHIP_LANES = 256
SWITCH_TRAY_MECH_FRAC = 0.10


def extra_switch_trays(switch_lanes: int, F: dict) -> int:
    if not F.get("switch_tray_rule") or switch_lanes <= 0:
        return 0
    return max(0, math.ceil(2 * switch_lanes / SWITCH_TRAY_PAIRS) - 1)


def paid_switch_lanes(switch_lanes: int, F: dict) -> int:
    if extra_switch_trays(switch_lanes, F) == 0:
        return switch_lanes
    trays = extra_switch_trays(switch_lanes, F) + 1
    per_tray = math.ceil(switch_lanes / trays)
    return trays * SWITCH_CHIP_LANES * math.ceil(per_tray / SWITCH_CHIP_LANES)


EXCESS_TABLE = ROOT / "results" / "EXP32" / "excess_table.json"


@lru_cache(maxsize=None)
def _excess_tables() -> tuple:
    """EXP32 form-2 tables e(G, n) per trace, as ({(G, n): e}, sorted Gs, sorted ns) tuples."""
    out = []
    for t in json.loads(EXCESS_TABLE.read_text())["tables"].values():
        e = {tuple(int(x) for x in k.split(",")): v for k, v in t["e"].items()}
        out.append((e, sorted({g for g, _ in e}), sorted({n for _, n in e})))
    return tuple(out)


def _excess_one(e: dict, gs: list, ns: list, g: int, n: float) -> float:
    """As tools/exp32_form2.py e_of: linear in n (clamped to the table), linear in log G between tabulated G."""
    def at_g(gg):
        n_ = min(max(n, ns[0]), ns[-1])
        j = max(k for k in range(len(ns)) if ns[k] <= n_)
        if j == len(ns) - 1:
            return e[(gg, ns[j])]
        f = (n_ - ns[j]) / (ns[j + 1] - ns[j])
        return e[(gg, ns[j])] * (1 - f) + e[(gg, ns[j + 1])] * f
    g = min(max(g, gs[0]), gs[-1])
    if g in gs:
        return at_g(g)
    lo, hi = max(x for x in gs if x <= g), min(x for x in gs if x >= g)
    f = (math.log(g) - math.log(lo)) / (math.log(hi) - math.log(lo))
    return at_g(lo) * (1 - f) + at_g(hi) * f


def trace_excess(groups: int, n: float) -> float:
    """Expected excess of the busiest of `groups` groups of n in-flight sequences over the mean group, in units of the
    mean context; mean of the two Mooncake traces (EXP32 form 2, EXP34)."""
    tabs = _excess_tables()
    return sum(_excess_one(e, gs, ns, groups, n) for e, gs, ns in tabs) / len(tabs)


def group_extra(t_attn: float, width: int, dpattn: bool, attn_tp, batch: float, P: Params) -> float:
    """Busiest-group step-time charge for the term selected in P (skew_form "trace": EXP34 form 3; else EXP32 form 1)."""
    if P.skew_form != "trace":
        return skew_extra(t_attn, width, dpattn, attn_tp, batch, P.skew_cv)
    if not dpattn:
        return 0.0
    groups = width // (attn_tp or 1)
    if groups < 2:
        return 0.0
    n = max(batch / groups, 1.0)
    return t_attn * trace_excess(groups, n) / n


def below_group_floor(width: int, dpattn: bool, attn_tp, batch: float, P: Params) -> bool:
    """EXP34 form 3: a data-parallel attention layout needs at least P.group_floor sequences per group."""
    if P.group_floor <= 0 or not dpattn:
        return False
    groups = width // (attn_tp or 1)
    return groups >= 2 and batch / groups < P.group_floor


def layout_widths(dev: dict, chips: int) -> list[int]:
    """Switched candidates use the historical widths; direct replicas and subgroups must tile."""
    if not dev.get("fabric"):
        return _widths(chips)
    return [width for width in range(1, chips + 1) if chips % width == 0]


def layout_ok(dev: dict, width: int, dpattn: bool, attn_tp: int | None, pp: int = 1) -> bool:
    direct = dev.get("fabric")
    return direct is None or direct.layout_ok(width, (attn_tp or 1) if dpattn else width, pp)


def evaluate(b: dict, model_key: str, prec: str, isl: int, osl: int, tpot_target: float, P: Params,
             moe: bool | None = None, drafts: tuple = (0,), d_tokens: float | None = None, *, single_stage: bool = False) -> dict | None:
    """Best layout of one built design at a per-user speed. Returns tokens/s for the whole chassis.
    drafts: MTP draft depths to try (EXP03); the best depth wins for each layout.
    d_tokens: with a NAND latent-KV tier, decode tokens per write of a sequence's KV (EXP09; default 1,024)."""
    dev, n = b["device"], b["design"].chips
    if dev.get("kv_tier") and d_tokens:
        dev = {**dev, "kv_tier": {**dev["kv_tier"], "d_tokens": d_tokens}}
    ctx, ctx_max = isl + osl / 2, isl + osl
    if moe is None:
        moe = model_key not in ("llama31_70b", "llama31_405b")
    best = None
    if dev.get("pool2"):
        # A chip with two memories may run each layout with or without two-microbatch overlap (model/gpu_step.py);
        # the serving software picks whichever is faster, as it picks the MTP depth.
        evs = [evaluate({**b, "device": {**dev, "pool2": {**dev["pool2"], "overlap": ov}}}, model_key, prec, isl, osl,
                        tpot_target, P, moe, drafts, d_tokens, single_stage=single_stage) for ov in (False, True)] if "overlap" not in dev["pool2"] else None
        if evs is not None:
            evs = [dict(e, overlap=ov) for e, ov in zip(evs, (False, True)) if e]
            return max(evs, key=lambda e: e["tok_s"]) if evs else None
    for gw in layout_widths(dev, n):
        groups = n // gw
        opts = [(1, False, None)]
        if moe and gw > 1:
            opts += [(gw, False, None)] + [(gw, True, a) for a in layout_widths(dev, gw) if a < gw]
        for ep, dp, a in opts:
            # Replicas of width gw if the model fits in gw chips; otherwise pipeline the layers over all groups.
            stages = [1] if single_stage or dev.get("fabric") else sorted({1, groups})
            for pp, dr in itertools.product(stages, drafts):
                if not layout_ok(dev, gw, dp, a, pp):
                    continue
                bmax = max_batch(dev, model_key, prec, gw, dp, ctx_max, pp=pp, attn_tp=a)
                if dev.get("kv_tier"):
                    bmax = min(bmax, _tier_life_batch(dev, model_key, prec, gw, ep, dp, a, ctx, tpot_target, P, dr))
                if bmax < 1:
                    continue
                hop = (pp - 1) * P.tau_coll if pp > 1 else 0.0

                def t(B, dr=dr, hop=hop, pp=pp):
                    s = step_time(dev, model_key, prec, gw, ep, dp, B, ctx, P, attn_tp=a, draft=dr)
                    # MTP drafting runs on the last pipeline stage, so with pp microbatches in flight it adds
                    # (pp - 1) x t_draft to the cycle (EXP03 independent review, finding 7; applies from EXP06).
                    return (s.t_step + group_extra(s.t_attn, gw, dp, a, B, P) + hop + (pp - 1) * s.t_draft) / s.accept
                if t(1) > tpot_target:
                    continue
                lo, hi = 1.0, float(bmax)
                if t(hi) <= tpot_target:
                    lo = hi
                else:
                    for _ in range(30):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if t(mid) <= tpot_target else (lo, mid)
                if below_group_floor(gw, dp, a, lo, P):
                    continue
                tp = t(lo)
                # pp stages each hold one microbatch of lo sequences; replicas each run lo sequences.
                tok_s = groups * lo / tp
                if best is None or tok_s > best["tok_s"]:
                    s = step_time(dev, model_key, prec, gw, ep, dp, lo, ctx, P, attn_tp=a, draft=dr)
                    best = dict(tok_s=tok_s, draft=dr, accept=round(s.accept, 3), width=gw, ep=ep, dpattn=dp, attn_tp=a or (1 if dp else gw), pp=pp, groups=groups, batch=lo,
                                tpot_ms=tp * 1e3, kv_limited=lo >= bmax - 1e-6,
                                ms=dict(nonexpert=s.t_nonexpert * 1e3, expert=s.t_expert * 1e3,
                                        attn=s.t_attn * 1e3, comm=s.t_comm * 1e3, fixed=s.t_fixed * 1e3,
                                        draft=s.t_draft * pp * 1e3, pp_hops=hop * 1e3))
    return best


def _tier_life_batch(dev, model_key, prec, gw, ep, dp, a, ctx, tpot_target, P, dr) -> float:
    """Largest batch per microbatch whose NAND writes and read reclaims the tier survives (model/nand_tier.py)."""
    from model import nand_tier as NT
    from model.arch import index_bytes_per_token, kv_bytes_per_token
    from model.gpu_step import W, _attn_width, precision_plan
    m = W["models"][model_key]
    if not m.get("index_topk"):
        return float("inf")
    pr = precision_plan(model_key, prec, dev)
    latent_tok = kv_bytes_per_token(m, pr.kv_b, int(ctx)) - index_bytes_per_token(m)
    acc = step_time(dev, model_key, prec, gw, ep, dp, 1.0, ctx, P, attn_tp=a, draft=dr).accept
    u = 1 / tpot_target
    s_max = NT.max_seqs_lifetime(dev["kv_tier"], latent_tok * ctx,
                                 m["layers"] * min(ctx, m["index_topk"]) / dev["kv_tier"].get("cluster", 1.0), u / acc, u)
    aw = _attn_width(gw, dp, a)
    return s_max * gw / aw                        # per-device sequences = batch x attention width / group width


def design_space(I: dict = INPUTS):
    """Coarse grid of designs; chips counts up to the envelope are filtered by build()."""
    units = {"lpddr5x": [16, 32, 48, 64], "gddr7": [4, 8, 12, 16], "ddr5_rdimm": [4, 8, 12], "socamm2": [2, 4, 6, 8]}
    fpb = I.get("grid", {}).get("flop_per_byte", [60, 120, 250, 500])   # v3 inputs extend this to 1,000
    chips = [1, 2, 4, 8, 12, 16, 24, 32, 48, 64, 96, 128]
    for mem, us in units.items():
        for u, cap, r, lanes, n in itertools.product(us, I["memory"][mem]["cap_gb_options"], fpb,
                                                     I["fabric"]["lane_options"], chips):
            if n == 1 and lanes != I["fabric"]["lane_options"][0]:
                continue
            yield Design(mem, u, cap, r, lanes, n)


def as_row(b: dict, ev: dict | None) -> dict:
    d = asdict(b["design"])
    if d["serial"] is None:
        del d["serial"]
    row = dict(**d, scen=b["scen"], die_mm2=round(b["die_mm2"], 1), pad_limited=b["pad_limited"], chip_usd=round(b["chip_usd"]),
               chip_w=round(b["chip_w"]), mem_tb=round(b["mem_gb_total"] / 1e3, 3),
               bw_tbs=round(b["bw_total_tbs"], 2), fp8_pf=round(b["fp8_total_pf"], 2), power_kw=round(b["power_w"] / 1e3, 2),
               board_m2=round(b["board_m2"], 2), price_usd=round(b["price_usd"]),
               **{f"usd_{k}": round(v) for k, v in b["parts"].items()})
    if ev:
        row.update(tok_s=round(ev["tok_s"], 1), tok_s_per_kusd=round(ev["tok_s"] / b["price_usd"] * 1e3, 3),
                   draft=ev.get("draft", 0), accept=ev.get("accept", 1.0), width=ev["width"], ep=ev["ep"], dpattn=ev["dpattn"], attn_tp=ev["attn_tp"], pp=ev["pp"], batch=round(ev["batch"], 1),
                   tpot_ms=round(ev["tpot_ms"], 2), kv_limited=ev["kv_limited"],
                   **{f"ms_{k}": round(v, 2) for k, v in ev["ms"].items()})
    return row

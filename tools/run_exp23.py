#!/usr/bin/env python3
"""Run the fixed EXP23 pairs, sensitivity cases and native-design replacement bounds."""
from __future__ import annotations

import argparse
import copy
import json
import math
import subprocess
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from model import chassis, memory_attach
from model.gpu_baseline import drafts_for
from model.gpu_step import attained_memory_bw
from search import evaluator as ev


DESIGNS = {
    "direct_ddr5": (chassis.Design("ddr5_rdimm", 12, 16, 0, 16, 8), 120),
    "cxl_gen5": (chassis.Design("ddr5_rdimm", 12, 16, 0, 16, 8,
                               serial=memory_attach.SerialAttach("cxl_gen5", 4)), 120),
    "cxl_gen6": (chassis.Design("ddr5_rdimm", 12, 16, 0, 16, 8,
                               serial=memory_attach.SerialAttach("cxl_gen6", 4)), 120),
    "omi_power10": (chassis.Design("ddr5_rdimm", 12, 16, 0, 16, 8,
                                   serial=memory_attach.SerialAttach("omi_power10", 1)), 120),
    "direct_lpddr5x": (chassis.Design("lpddr5x", 24, 8, 0, 16, 8), 120),
    "direct_gddr7": (chassis.Design("gddr7", 16, 6, 0, 8, 16), 60),
}
DRAM_EFFICIENCY = ev.SETTING[3]
WINDOW_KIB = (4, 16, 64)
GATE = 0.9


def chassis_inputs() -> dict:
    inputs = chassis.load_inputs(3)
    inputs["memory"]["gddr7"]["unit_gbs"] = 112  # 32 data pins at 28 Gb/s in clamshell
    return inputs


def tco(box: dict) -> float:
    return box["price_usd"] + box["power_w"] / 1000 * ev.PER_KW_4YR


def run_pair(design: chassis.Design, fixed_tflops: float, serial_inputs: dict, *,
             scen: str = "mid", link_scen: str = "mid", energy_scen: str = "mid",
             run_layouts: bool = False) -> dict:
    inputs = chassis_inputs()
    # Move power inputs without moving central dimensions or price in the energy-only case.
    if energy_scen != scen:
        ev._set_energy(inputs, scen, energy_scen)
    mem = inputs["memory"][design.mem]
    port = None
    if design.serial:
        port = memory_attach.size(design.serial, design.units, design.cap_gb, serial_inputs,
                                  scen, link_scen=link_scen, energy_scen=energy_scen)
        nominal_gbs = port["endpoints"] * port["dram_gbs_per_endpoint"]
        memory_edge = port["host_edge_mm"]
    else:
        nominal_gbs = design.units * mem["unit_gbs"]
        memory_edge = design.units * mem["shoreline_mm"][scen]
    design = replace(design, flop_per_byte=fixed_tflops * 1000 / nominal_gbs)
    silicon = inputs["silicon"]
    fabric_edge = design.lanes * inputs["fabric"]["serdes_shoreline_mm"][scen]
    row = dict(
        design=asdict(design), nominal_dram_gbs_per_chip=nominal_gbs,
        capacity_gb=design.chips * design.units * design.cap_gb, fp8_tflops=design.chips * fixed_tflops,
        fabric_lanes=design.chips * design.lanes, memory_edge_mm_per_chip=memory_edge,
        edge_mm_per_chip=memory_edge + fabric_edge,
        allowed_edge_mm_per_chip=4 * silicon["usable_perimeter"] * math.sqrt(silicon["max_die_mm2"]),
        edge_implied_die_mm2=((memory_edge + fabric_edge) / (4 * silicon["usable_perimeter"])) ** 2,
    )
    if port:
        limits = memory_attach.read_limits(port, DRAM_EFFICIENCY)
        row["port"] = {**port, **limits, "nominal_bytes_in_flight": memory_attach.read_limits(port, 1)["bytes_in_flight"]}
        attained = limits["attained_gbs"] * port["endpoints"]
    else:
        attained = nominal_gbs * DRAM_EFFICIENCY
    row.update(attained_gbs_per_chip=attained, attained_tbs_box=attained * design.chips / 1000)
    # Repeat with only the chassis power capped removed if necessary, so that failures retain geometry and provisioned W.
    box = chassis.build(design, scen, inputs, serial_inputs=serial_inputs, link_scen=link_scen, energy_scen=energy_scen)
    row["feasible"] = box is not None
    if box is None:
        uncapped = copy.deepcopy(inputs)
        uncapped["envelope"]["power_w"] = math.inf
        box = chassis.build(design, scen, uncapped, serial_inputs=serial_inputs,
                            link_scen=link_scen, energy_scen=energy_scen)
        if box is None:
            row["failure"] = ("die edge" if row["edge_mm_per_chip"] > row["allowed_edge_mm_per_chip"] else "die area or board")
            return row
        row["failure"] = "chassis power"
    assert math.isclose(attained_memory_bw(box["device"], DRAM_EFFICIENCY) / 1e9, attained)
    row.update({key: box[key] for key in ("die_mm2", "pad_limited", "chip_w", "power_w", "price_usd", "parts", "board_m2")})
    row["four_year_usd"] = tco(box)
    row["four_year_usd_per_attained_gbs"] = tco(box) / (attained * design.chips)
    if run_layouts and row["feasible"]:
        P = chassis.chassis_params("mid", tau_layer_us=ev.SETTING[1], coll_factor=ev.SETTING[2],
                                   eta_mem=DRAM_EFFICIENCY, I=inputs)
        cases = {}
        for workload in ev.SEARCH:
            model, prec, u, isl = ev._case(workload)
            key = ev._case_key(model, u, isl)
            result = chassis.evaluate(box, model, prec, isl, ev.OSL, 1 / u, P, drafts=drafts_for(model, True))
            gpu = ev.gpu_reference(model, prec, u, "mid", isl)
            throughput = result["tok_s"] if result else 0
            gpu_tco = gpu["price_usd"] + ev.GPU_KW * ev.PER_KW_4YR
            cases[key] = dict(
                layout=result, tok_s=throughput, ratio_b300_value=(throughput / tco(box)) / (gpu["tok_s"] / gpu_tco),
                gpu_tok_s=gpu["tok_s"], gpu_four_year_usd=gpu_tco,
            )
        row["workloads"] = cases
    return row


def attach_bounds(native: dict, reference_score: float, serial_inputs: dict) -> dict:
    """A lower bound on die edge needed to supply the native capacity and installed streaming rate."""
    box, inputs = ev.build_design(native)
    if box is None:
        raise ValueError("Archived native anchor failed to build")
    dev = box["device"]
    pool = dev.get("pool2", {"bw": 0.0, "cap": 0.0})
    bw_needed = (attained_memory_bw(dev, DRAM_EFFICIENCY) + attained_memory_bw(pool, DRAM_EFFICIENCY)) / 1e9
    capacity_needed = (dev["cap"] + pool["cap"]) / 1e9
    lanes = native["serdes_lanes"]
    fabric = inputs["fabric"]
    fabric_edge = lanes * fabric["serdes_shoreline_mm"]["mid"]
    silicon = inputs["silicon"]
    die_edge_cap = 4 * silicon["usable_perimeter"] * math.sqrt(silicon["max_die_mm2"])
    base_power_w_per_chip = (
        dev["fp8"] / 1e12 * silicon["fp8_w_per_tflops"]["mid"] + 20
        + lanes * (2 * fabric["lane_gbs"] * 8 * fabric["serdes_pj_per_bit"]["mid"] / 1000
                   + fabric["switch_w_per_lane"]["mid"])
    )
    bounds = {}
    for name, p in serial_inputs["profiles"].items():
        slots = p["dram_channels"] * p["dimms_per_channel"]
        # Full 1DPC gives an upper bound on per-port streaming. Max 2DPC capacity is a separate,
        # optimistic bound even when it can't be reached together with the 1DPC rate.
        attach = memory_attach.SerialAttach(name, p["dram_channels"])
        port = memory_attach.size(attach, p["dram_channels"], 16, serial_inputs, "mid")
        read_cap = memory_attach.read_limits(port, DRAM_EFFICIENCY)["attained_gbs"]
        endpoints = max(math.ceil(bw_needed / read_cap), math.ceil(capacity_needed / (max(p["module_cap_gb"]) * slots)))
        edge = fabric_edge + endpoints * port["host_edge_mm"]
        endpoint_stack_w = port["host_phy_w"] + port["host_protocol_w"] + port["endpoint_w"]
        minimum_power = native["chips"] * (base_power_w_per_chip + endpoints * endpoint_stack_w)
        minimum_power += inputs["system"]["host_w"]["mid"]
        bounds[name] = dict(min_endpoints=endpoints, min_host_lanes=endpoints * p["lanes_per_endpoint"],
                            min_total_edge_mm=edge, passes_edge_bound=edge <= die_edge_cap,
                            min_power_before_dimms_w=minimum_power,
                            passes_power_bound=minimum_power <= inputs["envelope"]["power_w"])
    for name in ("ddr5_rdimm", "lpddr5x", "gddr7"):
        # Use technology defaults for the alternatives, not the native candidate's potentially changed pin rate.
        base = chassis.load_inputs(3)["memory"][name]
        max_units = base["max_units_per_chip"]
        units = max(math.ceil(bw_needed / (base["unit_gbs"] * DRAM_EFFICIENCY)),
                    math.ceil(capacity_needed / max(base["cap_gb_options"])))
        edge = fabric_edge + units * base["shoreline_mm"]["mid"]
        bounds[name] = dict(min_units=units, max_units=max_units, min_total_edge_mm=edge,
                            passes_edge_bound=edge <= die_edge_cap, passes_unit_bound=units <= max_units)
    return dict(native=native, native_b300_value=reference_score, native_die_edge_mm=box["die_edge_mm"],
                local_capacity_gb=capacity_needed, attained_gbs_per_chip=bw_needed,
                maximum_usable_edge_mm=die_edge_cap, replacement_bounds=bounds)


def report(serial_inputs: dict) -> dict:
    pairs = {name: run_pair(d, compute, serial_inputs, run_layouts=True)
             for name, (d, compute) in DESIGNS.items()}
    reference = pairs["direct_ddr5"]
    sensitivities = {}
    for name, (design, compute) in DESIGNS.items():
        row = pairs[name]
        row["bandwidth_vs_ddr5"] = row["attained_tbs_box"] / reference["attained_tbs_box"]
        values = {}
        for case, anchor in reference["workloads"].items():
            if anchor["ratio_b300_value"] > 0:
                values[case] = row["workloads"][case]["ratio_b300_value"] / anchor["ratio_b300_value"]
        row["value_vs_ddr5"] = values
        if not design.serial:
            continue
        row["passes_primary_substitution"] = (
            row["feasible"] and row["memory_edge_mm_per_chip"] < reference["memory_edge_mm_per_chip"]
            and row["bandwidth_vs_ddr5"] >= GATE and bool(values) and min(values.values()) >= GATE
        )
        sweeps = {
            f"window_{kib}_kib": run_pair(replace(design, serial=replace(design.serial, window_bytes=kib * 1024)),
                                         compute, serial_inputs)
            for kib in WINDOW_KIB
        }
        for scenario in ("low", "high"):
            sweeps[f"link_{scenario}"] = run_pair(design, compute, serial_inputs, link_scen=scenario)
            sweeps[f"all_{scenario}"] = run_pair(design, compute, serial_inputs, scen=scenario,
                                                link_scen=scenario, energy_scen=scenario)
        sweeps["energy_high"] = run_pair(design, compute, serial_inputs, energy_scen="high")
        sensitivities[name] = sweeps

    pressure = {
        scenario: {
            name: run_pair(replace(d, lanes=64), compute, serial_inputs, scen=scenario,
                           link_scen=scenario, energy_scen=scenario)
            for name, (d, compute) in DESIGNS.items() if d.mem == "ddr5_rdimm"
        }
        for scenario in ("mid", "high")
    }
    archived = json.loads((ROOT / "results" / "EXP14" / "analysis_v42.json").read_text())
    rows = archived["rows"]
    anchors = {
        "custom_dram": max((r for r in rows if r["family"] == "custom_dram:standard"), key=lambda r: r["search"]),
        "gddr7": max((r for r in rows if r["family"] == "gddr7"), key=lambda r: r["search"]),
        "two_memory": max((r for r in rows if r["design"].get("second_memory")), key=lambda r: r["search"]),
    }
    native = {name: attach_bounds(row["design"], row["search"], serial_inputs) for name, row in anchors.items()}

    # A link-only Gen7 bound reuses the 12 fully occupied DDR5-6400 channels from the Gen6 comparison.
    gen6 = pairs["cxl_gen6"]["port"]
    ddr_per_endpoint = gen6["dram_attained_gbs"]
    port_count = gen6["endpoints"]
    link_bound = {}
    for generation, raw in (("gen5", 64), ("gen6", 128), ("gen7", 256)):
        payload = raw * 0.85
        raw_read_gbs = min(ddr_per_endpoint, payload) * port_count
        link_bound[generation] = dict(raw_gbs_per_endpoint=raw, payload_gbs_per_endpoint=payload,
                                      attained_gbs_per_chip=raw_read_gbs)
    link_bound["payload_gbs_per_endpoint_for_90_percent_ddr5"] = reference["attained_gbs_per_chip"] * GATE / port_count
    link_bound["gen6_payload_fraction_for_90_percent_ddr5"] = reference["attained_gbs_per_chip"] * GATE / port_count / 128
    return dict(model_commit=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                draft_policy="same as EXP14", dram_efficiency=DRAM_EFFICIENCY,
                pairs=pairs, sensitivity=sensitivities, edge_pressure=pressure, native_bounds=native,
                same_ddr5_topology_link_only=link_bound)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", default=ROOT / "results" / "EXP23" / "comparison.json")
    args = parser.parse_args()
    result = report(memory_attach.load_inputs())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2, allow_nan=False) + "\n")
    temporary.replace(args.output)

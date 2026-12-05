"""Fixed-candidate package and link sensitivity for EXP18.

An edge-to-edge centreline is geometrical accounting. Signal escape, endpoint
bump offsets, layer assignment, loss and skew require a routed substrate.
"""
from copy import deepcopy
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from search import device, evaluator  # noqa: E402

ARCHIVE = ROOT / "results/EXP14"
SOURCE = {
    "ucie_1_1": "https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0011.pdf",
    "ucie_2_0": "https://tmng-al.uspto.gov/resting2/api/casedoc/cms/case/99231699/tmdocument/20250612064611159321SPE0012.pdf",
    "ayar_hc2025": "https://hc2025.hotchips.org/assets/program/conference/day2/83_Ayar_Labs_Stojanovic_final.pdf",
    "on_package_memory": "https://arxiv.org/abs/2510.06513",
    "ucie_4_0_white_paper": "https://www.uciexpress.org/_files/ugd/0c1418_55e50874214047c3b5474016aa5a4784.pdf",
    "asml_nxe3400b_exposure_field": "https://www.asml.com/en/en/products/euv-lithography-systems/twinscan-nxe3400b",
}
X16_WIDTH_MM = 0.5715  # Normalized stacked x32 geometry, UCIe 1.1 Table 5-1.
X32_DEPTH_MM = 1.54
X32_SIGNALS = dict(data_toward_logic=32, data_toward_dram=32, clock_wires=8,
                   valid=4, track=4, sideband=8, repair=0)


def read_json(name):
    return json.loads((ARCHIVE / name).read_text())


def replay_program(analysis_row, checkpoint):
    program = checkpoint / "programs" / (analysis_row["program_id"] + ".json")
    source = json.loads(program.read_text())["code"]
    with TemporaryDirectory() as tmpdir:
        path = Path(tmpdir) / "candidate.py"
        path.write_text(source)
        design = evaluator.validate(evaluator.load_design(str(path)))
    assert design == analysis_row["design"], program
    return {
        "program": str(program.relative_to(ROOT)),
        "source_sha256": sha256(source.encode()).hexdigest(),
        "iteration": analysis_row["iteration"],
        "island": analysis_row["island"],
        "design": design,
        "score": evaluator.score(design),
        "heldout_workloads": evaluator.score(design, evaluator.HELDOUT),
    }


def density_case(design, density):
    d = deepcopy(design)
    d["device"]["d2d_tbps_per_mm"] = density
    units = d["units_per_chip"]
    memory = device.memory_entry(d["device"], evaluator.envelope())
    b, inputs = evaluator.build_design(d)
    silicon = inputs["silicon"]
    fabric = inputs["fabric"]
    serdes_edge = evaluator._reserved_edge(d, inputs, "mid")
    logic_phy = memory["memory"]["phy_mm2"]["mid"] * units
    bw_gbs = units * d["device"]["bandwidth_per_die_gbs"]
    tensor = bw_gbs * d["flop_per_byte"] / 1000 / silicon["fp8_tflops_per_mm2"]["mid"]
    base = silicon["base_mm2"]["mid"]
    serdes_phy = d["serdes_lanes"] * fabric["serdes_mm2_per_lane"]["mid"]
    circuit_area = tensor + base + serdes_phy + logic_phy
    edge = units * memory["edge_mm"] + serdes_edge
    perimeter_fraction = silicon["usable_perimeter"]
    pad_area = (edge / (4 * perimeter_fraction)) ** 2
    cap = silicon["max_die_mm2"]
    logic_area = max(pad_area, circuit_area)
    if b:
        assert math.isclose(logic_area, b["die_mm2"])
    floorplan = device.floorplan(logic_area, units, memory["dram_die_mm2"]["mid"],
                                 d["device"]["package"], memory["edge_mm"], serdes_edge)
    return dict(density_tbps_per_mm=density, tensor_mm2=tensor, base_mm2=base, serdes_phy_mm2=serdes_phy,
                memory_phy_mm2=logic_phy, circuit_mm2=circuit_area, edge_mm=edge, serdes_edge_mm=serdes_edge,
                memory_edge_per_die_mm=memory["edge_mm"], perimeter_area_mm2=pad_area, logic_mm2=logic_area,
                logic_cap_mm2=cap, usable_perimeter_mm=4 * math.sqrt(logic_area) * perimeter_fraction,
                edge_at_logic_cap_mm=4 * math.sqrt(cap) * perimeter_fraction,
                min_density_at_logic_cap_tbps_per_mm=units * 16 * d["device"]["bandwidth_per_die_gbs"] / 1000
                / (4 * math.sqrt(cap) * perimeter_fraction - serdes_edge),
                dram_die_mm2=memory["dram_die_mm2"]["mid"], modeled_link_pj_per_bit=memory["link_pj"],
                floorplan=floorplan, score=evaluator.score(d))


def distance(radial, lateral):
    return max(radial, lateral) + (math.sqrt(2) - 1) * min(radial, lateral)


def ring_slots(logic_side, tangential, radial, rings):
    for ring in range(rings):
        gap = device.GAP_MM
        r = gap + ring * (radial + gap)
        side = logic_side + 2 * ring * (radial + gap)
        pitch = tangential + gap
        for i in range(int(side // pitch)):
            x = -side / 2 + (i + 0.5) * pitch
            yield dict(ring=ring, x_mm=x, radial_mm=r)


def model_ring_counts(slots, logic_side, tangential, reserve, extra_reach, reach):
    counts = [0, 0]
    for slot in slots:
        overhang = max(0.0, abs(slot["x_mm"]) - tangential / 2 - logic_side / 2)
        if distance(slot["radial_mm"], overhang) + extra_reach <= reach:
            counts[slot["ring"]] += 4
    counts[0] = max(0, counts[0] - math.ceil(reserve / (tangential + device.GAP_MM) - 1e-9))
    return counts


def allocate_side(slots, logic_side, usable, reserve, port_count):
    """Assign packed x32-width landing windows inside the central usable edge.

    On a reserved side the usable strip gives its high-x end to SerDes and we
    vacate the last inner-ring slot. Pick the shortest worst centreline among
    ordered assignments to evenly spaced landing windows of that side.
    """
    lo = -logic_side * usable / 2
    hi = logic_side * usable / 2 - reserve
    pitch = (hi - lo) / port_count
    if pitch < 2 * X16_WIDTH_MM:
        return None
    ports = [lo + (i + 0.5) * pitch for i in range(port_count)]
    ordered = sorted(slots, key=lambda s: s["x_mm"])
    if reserve:
        last_inner = next(s for s in reversed(ordered) if s["ring"] == 0)
        ordered.remove(last_inner)
    best = None
    for occupied in combinations(ordered, port_count):
        routes = [
            dict(slot, port_mm=port, centreline_mm=distance(slot["radial_mm"], abs(slot["x_mm"] - port)))
            for slot, port in zip(occupied, ports)
        ]
        worst = max(r["centreline_mm"] for r in routes)
        if best is None or worst < best[0]:
            best = (worst, routes)
    return best


def endpoint_geometry(design, density, usable):
    fp = density["floorplan"]
    assert fp["ok"] and fp["rings"] == 2, fp
    logic_side = math.sqrt(density["logic_mm2"])
    tangential = math.sqrt(density["dram_die_mm2"] / fp["aspect"])
    radial = tangential * fp["aspect"]
    slots = list(ring_slots(logic_side, tangential, radial, fp["rings"]))
    reserve = density["serdes_edge_mm"]
    reach = device.REACH_MM["standard"]
    rows = []
    for extra in (0.0, 0.5, 1.0, 2.0):
        counts = model_ring_counts(slots, logic_side, tangential, reserve, extra, reach)
        rows.append(dict(additional_length_mm=extra, inner_slots=counts[0], outer_slots=counts[1],
                         total_slots=sum(counts)))

    count = design["units_per_chip"] // 4
    assert count * 4 == design["units_per_chip"]
    assignment = {}
    for side in ("north", "south", "east", "west"):
        reserved = reserve / 2 if side in ("north", "south") else 0.0
        best = allocate_side(slots, logic_side, usable, reserved, count)
        if best is not None:
            worst, routes = best
            assignment[side] = dict(serdes_reserve_mm=reserved, worst_centreline_mm=worst, routes=routes)

    outer_min_dies = max(0, design["units_per_chip"] - rows[0]["inner_slots"])
    return dict(logic_side_mm=logic_side, dram_tangential_mm=tangential, dram_radial_mm=radial,
                model_package_side_mm=fp["side_mm"], channel_reach_mm=reach,
                outer_min_radial_mm=min(s["radial_mm"] for s in slots if s["ring"] == 1),
                geometric_slot_sensitivity=rows, illustrative_assignment=assignment,
                outer_ring_min_dies=outer_min_dies, signal_conductors_total={
                    name: n * design["units_per_chip"] for name, n in X32_SIGNALS.items()
                }, outer_ring_signal_conductors_lower_bound={
                    name: n * outer_min_dies for name, n in X32_SIGNALS.items()
                })


def integer_modules(design, density):
    bw = design["device"]["bandwidth_per_die_gbs"]
    units = design["units_per_chip"]
    rows = []
    for rate in (16, 24, 32):
        lane_bytes_gbs = rate / 8
        modules = math.ceil(bw / (16 * lane_bytes_gbs))
        width = modules * X16_WIDTH_MM
        raw = modules * 16 * lane_bytes_gbs
        rows.append(dict(rate_gts=rate, x16_modules_per_die=modules, raw_gbs_per_direction=raw,
                         min_payload_fraction=bw / raw, ave_width_per_die_mm=width,
                         lower_bound_edge_mm=width * units + density["serdes_edge_mm"],
                         whole_x32_footprint_edge_mm=math.ceil(modules / 2) * 2 * X16_WIDTH_MM * units
                         + density["serdes_edge_mm"]))
    return rows


def main():
    checkpoint = ARCHIVE / "openevolve/checkpoints/checkpoint_600"
    corrected = [row for row in read_json("analysis_v42.json")["rows"] if row["kind"] == "top"]
    original = next(row for row in read_json("analysis.json")["rows"] if row["kind"] == "top")
    survivor = replay_program(corrected[0], checkpoint)
    rejected = replay_program(original, checkpoint)
    alternative = replay_program(corrected[1], checkpoint)
    design = survivor["design"]
    assert design == read_json("best_survivor.json") == read_json("s3_best_survivor.json")["design"]
    assert all(design[k] == v for k, v in alternative["design"].items() if k != "device")
    assert survivor["score"]["combined_score"] == corrected[0]["search"]
    assert survivor["heldout_workloads"]["combined_score"] == corrected[0]["heldout_workloads"]
    assert rejected["score"]["combined_score"] == 0

    densities = [density_case(design, density) for density in (0.896, 0.9, 1.2, 1.344, 1.79)]
    end = densities[-1]
    built, inputs = evaluator.build_design(design)
    usable = inputs["silicon"]["usable_perimeter"]
    geometry = endpoint_geometry(design, end, usable)
    modules = integer_modules(design, end)
    ref_module = modules[-1]
    ref_width = ref_module["ave_width_per_die_mm"]
    real_edge = ref_module["lower_bound_edge_mm"]
    logic_phy = design["units_per_chip"] * ref_width * X32_DEPTH_MM
    ref_area = max(end["circuit_mm2"] - end["memory_phy_mm2"] + logic_phy,
                   (real_edge / (4 * usable)) ** 2)
    dram_array = design["device"]["die_capacity_gbit"] / design["device"]["bit_density_gbit_mm2"]
    dram_ref_area = dram_array + ref_width * X32_DEPTH_MM * device.DRAM_PHY_AREA_FACTOR
    ref_floorplan = device.floorplan(ref_area, design["units_per_chip"], dram_ref_area,
                                     design["device"]["package"], ref_width, end["serdes_edge_mm"])
    ref_geometry = endpoint_geometry(design, dict(end, logic_mm2=ref_area, dram_die_mm2=dram_ref_area,
                                                   floorplan=ref_floorplan), usable)

    cap_w = inputs["envelope"]["power_w"]
    provisioned_w, package_w = evaluator.provisioned_power_w(design, per_chip=True)
    peak_payload_tbps = built["bw_total_tbs"] * 8  # Tb/s times pJ/bit gives W.
    background_w = design["chips"] * design["units_per_chip"] * 0.1
    power_rows = []
    # UCIe 1.1 Table 1-3 at 32 GT/s, by supply, and the evaluator's own assumption.
    for link in (0.75, end["modeled_link_pj_per_bit"], 1.25):
        link_increment_w = (link - end["modeled_link_pj_per_bit"]) * peak_payload_tbps
        power_rows.append(dict(link_pj_per_bit=link, power_w=provisioned_w + link_increment_w,
                               power_including_standby_w=provisioned_w + link_increment_w + background_w))

    # Maximum rectangle perimeter is at a boundary, since x + area/x is
    # convex. This aspect-ratio sensitivity is separate from the square model.
    field = (26.0, 33.0)
    area_cap = end["logic_cap_mm2"]
    long_edge = max(field)
    short_edge = area_cap / long_edge
    assert short_edge <= min(field) and area_cap >= min(field) ** 2
    rectangular_perimeter = 2 * (long_edge + short_edge)
    typical = next(r for r in densities if r["density_tbps_per_mm"] == 0.9)

    output = dict(
        sources=SOURCE, frozen_evaluator="c3b1c4e", checkpoint=str(checkpoint.relative_to(ROOT)),
        survivor=survivor, original_leader_rejected=rejected, alternative=alternative, density_cases=densities,
        geometry=geometry, module_cases=modules, x32_phy_depth_mm=X32_DEPTH_MM,
        reticle_shape_sensitivity=dict(field_mm=field, max_perimeter_rectangle_mm=(short_edge, long_edge),
                                      usable_mm=rectangular_perimeter * usable,
                                      required_typical_edge_mm=typical["edge_mm"],
                                      min_usable_fraction_at_typical=typical["edge_mm"] / rectangular_perimeter),
        x32_footprint=dict(logic_mm2=ref_area, dram_die_mm2=dram_ref_area, geometry=ref_geometry),
        geometry_is_centreline_only=True,
        original_substrate_model_chassis_board_area_m2=built["board_m2"],
        board_area_extra_if_square_package_replaces_placeholder_m2=design["chips"] * (
            built["package_mm2"] - (math.sqrt(built["die_mm2"]) + 50) ** 2
        ) / 1e6,
        board_area_cap_m2=inputs["envelope"]["rack_units"] * inputs["envelope"]["board_m2_per_u"]["mid"],
        power=dict(rows=power_rows, provisioned_w=provisioned_w, package_provisioned_w=package_w,
                   assumed_standby_w=background_w, cap_w=cap_w,
                   power_at_1_25_raw_pj_and_93_75_pct_payload_w=provisioned_w + background_w
                   + (1.25 / 0.9375 - end["modeled_link_pj_per_bit"]) * peak_payload_tbps,
                   link_energy_limit_with_standby_pj_per_bit=end["modeled_link_pj_per_bit"]
                   + (cap_w - provisioned_w - background_w) / peak_payload_tbps),
    )
    path = ROOT / "results/EXP18/package_audit.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(output, indent=2) + "\n")
    print(path.relative_to(ROOT))


if __name__ == "__main__":
    main()

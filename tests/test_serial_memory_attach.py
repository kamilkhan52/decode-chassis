from dataclasses import replace

import pytest

from model import chassis, memory_attach
from model.gpu_step import attained_memory_bw, step_time


INPUTS = memory_attach.load_inputs()
DDR5 = chassis.Design("ddr5_rdimm", 12, 16, 200, 16, 8)
GEN5 = memory_attach.SerialAttach("cxl_gen5", 4)


def test_cxl_port_counts_raw_read_rate_and_window():
    port = memory_attach.size(replace(GEN5, window_bytes=4096), 12, 16, INPUTS, "mid")
    assert port["endpoints"] == 3
    assert port["host_lanes"] == 48
    assert port["dram_gbs_per_endpoint"] == pytest.approx(76.8)
    assert port["raw_gbs_per_endpoint"] == 64
    assert port["dram_mtps"] == 4800
    limits = memory_attach.read_limits(port, 0.62)
    assert limits["attained_gbs"] == pytest.approx(4096 / 239)
    assert limits["bytes_in_flight"] == 11381
    assert limits["reads_64b_in_flight"] == 178


def test_serial_build_charges_all_costs_and_caps_both_timing_paths():
    inputs = chassis.load_inputs(3)
    built = chassis.build(replace(DDR5, serial=GEN5), I=inputs, serial_inputs=INPUTS)
    dev = built["device"]
    port = built["serial"]
    assert built["mem_gb_total"] == 1536
    assert built["memory_edge_mm"] == pytest.approx(11.52)
    assert built["parts"]["memory_controllers"] == 8 * 3 * 150
    assert built["parts"]["memory"] == 1536 * 24
    assert port["host_phy_w"] == pytest.approx(3 * 512 * 7 / 1000)
    assert built["power_w"] == pytest.approx(
        8 * (built["chip_w"] + port["endpoint_w"] + port["dram_w"]) + 128 * 1.5 + 1200
    )
    assert dev["memory_bw_cap"] == 3 * 52e9
    assert attained_memory_bw(dev, 0.62) == pytest.approx(3 * 76.8e9 * 0.62)
    assert attained_memory_bw(dev, 0.9) == 3 * 52e9

    P = chassis.chassis_params(eta_mem=0.9)
    uncapped = {key: value for key, value in dev.items() if key != "memory_bw_cap"}
    for draft in (0, 1):
        durations = [
            step_time(hw, "deepseek_v3", "fp4", 8, 1, False, 1, 8192, P, draft=draft)
            for hw in (dev, uncapped)
        ]
        assert durations[0].t_nonexpert > durations[1].t_nonexpert
        if draft:
            assert durations[0].t_draft > durations[1].t_draft


def test_serial_endpoint_topology_and_edge_limits():
    inputs = chassis.load_inputs(3)
    gen6 = memory_attach.SerialAttach("cxl_gen6", 4)
    assert memory_attach.size(GEN5, 11, 16, INPUTS, "mid") is None
    assert memory_attach.size(replace(GEN5, dimms_per_endpoint=6), 12, 16, INPUTS, "mid") is None
    assert chassis.build(replace(DDR5, lanes=64), "high", I=inputs) is None
    assert chassis.build(replace(DDR5, lanes=64, serial=gen6), "high", I=inputs, serial_inputs=INPUTS)
    assert chassis.build(replace(DDR5, serial=gen6, mem2=("gddr7", 6, 4, "latent")), I=inputs) is None


def test_gen6_and_omi_use_independent_lane_and_dram_limits():
    gen6 = memory_attach.size(memory_attach.SerialAttach("cxl_gen6", 4), 12, 16, INPUTS, "mid")
    omi = memory_attach.size(memory_attach.SerialAttach("omi_power10", 1), 12, 16, INPUTS, "mid")
    assert gen6["raw_gbs_per_endpoint"] == 128
    assert gen6["dram_gbs_per_endpoint"] == pytest.approx(204.8)
    assert memory_attach.read_limits(gen6, 0.62)["attained_gbs"] == pytest.approx(108.8)
    assert omi["raw_gbs_per_endpoint"] == 32
    assert omi["dram_gbs_per_endpoint"] == pytest.approx(25.6)
    assert memory_attach.read_limits(omi, 0.62)["attained_gbs"] == pytest.approx(15.872)

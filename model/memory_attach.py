"""Endpoint sizing for serial-attached memory (Plan G2, EXP23)."""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class SerialAttach:
    profile: str
    dimms_per_endpoint: int
    window_bytes: int = 64 * 1024  # outstanding payload budget for each independent endpoint


def load_inputs() -> dict:
    return yaml.safe_load((Path(__file__).resolve().parents[1] / "data/serial_memory_attach.yaml").read_text())


def size(attach: SerialAttach, dimms: int, cap_gb: float, inputs: dict, scen: str,
         link_scen: str | None = None, energy_scen: str | None = None) -> dict | None:
    """Size a balanced integer population of identical endpoints, per compute chip."""
    p = inputs["profiles"].get(attach.profile)
    per_endpoint = attach.dimms_per_endpoint
    if not p or cap_gb not in p["module_cap_gb"] or attach.window_bytes < 64:
        return None
    if not 1 <= per_endpoint <= p["dram_channels"] * p["dimms_per_channel"]:
        return None
    endpoints, leftovers = divmod(dimms, per_endpoint)
    if endpoints < 1 or leftovers:
        return None
    energy_scen = energy_scen or scen
    link_scen = link_scen or scen

    # Stripe one DIMM per channel first. At 2DPC use the lower shared clock on that endpoint.
    dram_channels = min(per_endpoint, p["dram_channels"])
    rate = p["dram_mtps_1dpc"] if per_endpoint == dram_channels else p["dram_mtps_2dpc"][link_scen]
    dram_gbs = dram_channels * p["dram_data_bits"] * rate / 8000
    lanes = p["lanes_per_endpoint"]
    raw_gbps = p["lane_gbps"] * lanes
    payload_gbs = raw_gbps / 8 * p["link_payload_fraction"][link_scen]
    added_ns = p["added_latency_ns"][link_scen]
    rtt_ns = inputs["local_ddr_latency_ns"] + added_ns
    window_gbs = attach.window_bytes / rtt_ns

    edge = lanes * p["host_edge_mm_per_lane"][scen]
    return dict(
        endpoints=endpoints, dimms_per_endpoint=per_endpoint, dram_channels_per_endpoint=dram_channels,
        dram_mtps=rate, dram_gbs_per_endpoint=dram_gbs, raw_gbs_per_endpoint=raw_gbps / 8,
        payload_gbs_per_endpoint=payload_gbs, window_gbs_per_endpoint=window_gbs,
        raw_tbps_per_mm=raw_gbps / 1000 / edge, payload_tbps_per_mm=payload_gbs * 8 / 1000 / edge,
        added_latency_ns=added_ns, rtt_ns=rtt_ns, window_bytes=attach.window_bytes,
        host_lanes=endpoints * lanes, host_edge_mm=endpoints * edge,
        host_area_mm2=endpoints * (lanes * p["host_phy_mm2_per_lane"][scen] + p["host_protocol_mm2"][scen]),
        host_phy_pj_per_bit=p["host_pj_per_bit"][energy_scen],
        host_phy_w=endpoints * raw_gbps * p["host_pj_per_bit"][energy_scen] / 1000,
        host_protocol_w=endpoints * p["host_protocol_w"][energy_scen],
        endpoint_w=endpoints * p["endpoint_w"][energy_scen],
        dram_w=dimms * p["dram_w_per_module"][energy_scen],
        endpoint_usd=endpoints * p["endpoint_usd"][scen],
        board_mm2=endpoints * p["endpoint_board_mm2"][scen],
    )


def read_limits(port: dict, dram_efficiency: float) -> dict:
    """Streaming limits per endpoint. A GB/s × ns is one byte in flight."""
    dram_gbs = port["dram_gbs_per_endpoint"] * dram_efficiency
    unconstrained_gbs = min(dram_gbs, port["payload_gbs_per_endpoint"])
    attained_gbs = min(unconstrained_gbs, port["window_gbs_per_endpoint"])
    bytes_in_flight = math.ceil(unconstrained_gbs * port["rtt_ns"])
    return dict(dram_attained_gbs=dram_gbs, unconstrained_gbs=unconstrained_gbs, attained_gbs=attained_gbs,
                bytes_in_flight=bytes_in_flight, reads_64b_in_flight=math.ceil(bytes_in_flight / 64))

"""EXP37 regression checks for physical lanes, placement, routing and decode timing."""
from dataclasses import replace

import pytest

from model import chassis, fabric
from model.gpu_step import Params, step_time
from search.evaluator import validate


INPUTS = chassis.load_inputs(3)
F = INPUTS["fabric"]


def topology(kind, chips=16, lanes=24):
    return fabric.build(kind, chips, lanes, F, "mid")


def test_grid_inventory_lanes_and_reach():
    torus, mesh = topology("torus2d"), topology("mesh2d")
    assert torus.shape == mesh.shape == (4, 4)
    assert (torus.links, mesh.links) == (32, 24)
    assert torus.lanes_per_link == mesh.lanes_per_link == 6
    assert torus.max_route_m == pytest.approx(0.66)
    assert mesh.max_route_m == pytest.approx(0.22)
    assert topology("torus2d", 48).shape == (6, 8)
    assert topology("torus2d", 23) is None
    assert topology("mesh2d", lanes=3) is None


def test_tile_wrap_and_bisection():
    torus, mesh = topology("torus2d"), topology("mesh2d")
    sw = 24 * 12.5e9
    assert torus.collective(16, 16).reduce_bytes_s == sw
    assert torus.collective(16, 16).reduce_steps == 12
    assert sw / torus.collective(16, 16).shuffle_bytes_s == pytest.approx(32 / 15)
    assert sw / mesh.collective(16, 16).shuffle_bytes_s == pytest.approx(64 / 15)
    assert torus.collective(16, 16).bisection_bytes_s == 2 * mesh.collective(16, 16).bisection_bytes_s
    cropped = torus.collective(8, 2)
    assert cropped.reduce_bytes_s == 6 * 12.5e9       # no wrap across the subgroup's edge
    assert cropped.diameter == 3
    assert not torus.layout_ok(6, 2)
    assert not torus.layout_ok(8, 3)
    assert not torus.layout_ok(8, 2, pp=2)
    dev = {"fabric": topology("mesh2d", 12)}
    assert chassis.layout_widths(dev, 12) == [1, 2, 3, 4, 6, 12]
    assert chassis.layout_ok(dev, 6, True, 3)


def test_clique_cannot_use_another_groups_ports():
    clique = topology("fullmesh_groups", 32, 12)
    assert clique.links == 4 * 28
    assert clique.lanes_per_link == 1
    assert not clique.layout_ok(16, 8)
    assert clique.layout_ok(8, 2)
    assert clique.collective(8, 2).reduce_bytes_s == 12.5e9
    assert clique.collective(8, 8).shuffle_bytes_s == 7 * 12.5e9
    assert topology("fullmesh_groups", 16, 6) is None
    assert topology("fullmesh_groups", 18) is None


def test_direct_counts_cables_once_and_power_at_both_ends():
    base = chassis.Design("gddr7", 16, 4, 300, 12, 16)
    sw = chassis.build(base, I=INPUTS)
    direct = chassis.build(replace(base, fabric="mesh2d"), I=INPUTS)
    assert direct["parts"]["fabric"] == 24 * 3 * 32
    assert sw["parts"]["fabric"] == 16 * 12 * 139
    assert sw["power_w"] - direct["power_w"] == pytest.approx(16 * 12 * 1.5 + (16 * 12 - 2 * 24 * 3))
    assert sw["die_edge_mm"] == direct["die_edge_mm"]


def test_decode_timing_keeps_switch_and_charges_direct_startup_and_cut():
    base = chassis.Design("gddr7", 16, 4, 300, 24, 16)
    sw = chassis.build(base, I=INPUTS)["device"]
    torus = chassis.build(replace(base, fabric="torus2d"), I=INPUTS)["device"]
    p = Params()
    tcp = dict(model_key="deepseek_v3", prec="fp4", tp=16, ep=1, dpattn=False, batch=16, ctx=8192, P=p)
    a = step_time(sw, **tcp)
    b = step_time(torus, **tcp)
    assert b.t_comm - a.t_comm == pytest.approx(2 * 61 * 12 * 0.8e-6)
    shuffle = {**tcp, "ep": 16, "dpattn": True}
    assert step_time(torus, **shuffle).t_comm > 2 * step_time(sw, **shuffle).t_comm
    assert a.t_fixed == b.t_fixed


def test_search_default_stays_canonical():
    d = dict(memory="gddr7", pin_rate_gbps=30, capacity_gb_per_unit=4, units_per_chip=16,
             serdes_lanes=24, chips=16, flop_per_byte=300)
    assert validate(d) == validate({**d, "fabric": "switch"})
    assert validate({**d, "fabric": "mesh2d"})["fabric"] == "mesh2d"
    with pytest.raises(ValueError, match="fabric"):
        validate({**d, "fabric": "magic"})

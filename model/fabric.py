"""Direct scale-up link inventory and collective limits (EXP37)."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import isqrt

OPTIONS = ("switch", "torus2d", "mesh2d", "fullmesh_groups")


def _axes(shape, wraps):
    """Degree and edge count on each independent one-dimensional line."""
    for k, wrap in zip(shape, wraps):
        degree = 0 if k == 1 else (1 if k == 2 else 2)
        yield degree, k if wrap else k - 1


@lru_cache(maxsize=1024)
def _tile(shape: tuple[int, int], width: int) -> tuple[int, int] | None:
    """Partition a rectangular array into equal contiguous rectangles."""
    options = [(r, width // r) for r in range(1, min(width, shape[0]) + 1)
               if width % r == 0 and shape[0] % r == 0 and shape[1] % (width // r) == 0]
    return min(options, key=lambda s: (max(s) / min(s), s)) if options else None


@dataclass(frozen=True)
class Fabric:
    kind: str
    shape: tuple[int, int]          # rows and columns, or (number of cliques, chips per clique)
    lanes_per_link: int
    max_degree: int
    links: int
    max_route_m: float
    loss_db: float
    lane_bytes_s: float
    hop_s: float

    def layout_ok(self, width: int, attention_width: int, pp: int = 1) -> bool:
        if pp != 1 or width % attention_width:
            return False
        if self.kind == "fullmesh_groups":
            return self.shape[1] % width == 0
        replica = _tile(self.shape, width)
        return replica is not None and _tile(replica, attention_width) is not None

    def collective(self, width: int, group_width: int):
        """Active reduce ports and expert shuffle limits for an admitted layout."""
        return _collective(self, width, group_width)


@dataclass(frozen=True)
class Collective:
    reduce_bytes_s: float
    reduce_steps: int
    shuffle_bytes_s: float
    diameter: int
    bisection_bytes_s: float | None


def build(kind: str, chips: int, lanes: int, F: dict, scen: str) -> Fabric | None:
    direct = F.get("direct")
    if not direct or kind not in OPTIONS[1:] or chips < 2:
        return None
    pitch = direct["grid_pitch_m"]
    if kind == "fullmesh_groups":
        group = min(8, chips)
        if group not in (2, 4, 8) or chips % group:
            return None
        shape = (chips // group, group)
        degree, links = group - 1, chips * (group - 1) // 2
        reach = direct["clique_max_route_m"]
    else:
        rows = next(r for r in range(isqrt(chips), 0, -1) if chips % r == 0)
        shape = (rows, chips // rows)
        wraps = tuple(kind == "torus2d" and k >= 3 for k in shape)
        (dr, er), (dc, ec) = _axes(shape, wraps)
        degree = dr + dc
        links = er * shape[1] + ec * shape[0]
        reach = pitch * max(k - 1 if wrap else 1 for k, wrap in zip(shape, wraps))
    width = lanes // degree
    loss = direct["end_loss_db"] + reach * direct["cable_db_per_m"]
    if not width or reach > direct["max_route_m"] or loss > direct["max_loss_db"]:
        return None
    return Fabric(kind, shape, width, degree, links, reach, loss, F["lane_gbs"] * 1e9,
                  direct["hop_us"][scen] * 1e-6)


@lru_cache(maxsize=4096)
def _collective(fabric: Fabric, width: int, group_width: int) -> Collective:
    if not fabric.layout_ok(width, group_width):
        raise ValueError("collective layout does not tile the direct fabric")
    link = fabric.lanes_per_link * fabric.lane_bytes_s
    if fabric.kind == "fullmesh_groups":
        return Collective(max(1, group_width - 1) * link, 2 if group_width > 1 else 0,
                          max(1, width - 1) * link, int(width > 1), (width // 2) * ((width + 1) // 2) * link)
    replica = _tile(fabric.shape, width)
    group = _tile(replica, group_width)
    group_wrap = tuple(fabric.kind == "torus2d" and a == k and k >= 3 for a, k in zip(group, fabric.shape))
    rep_wrap = tuple(fabric.kind == "torus2d" and a == k and k >= 3 for a, k in zip(replica, fabric.shape))
    # A wrapped axis has two ports even at its least-connected rank. A finite line has one at its endpoint.
    reduce_ports = sum(2 if wrap else 1 for k, wrap in zip(group, group_wrap) if k > 1)
    if width == 1:
        return Collective(link, 0, link, 0, None)
    rep_ports = sum(2 if wrap else 1 for k, wrap in zip(replica, rep_wrap) if k > 1)
    # Each rank sends equally to the other width-1 ranks. For a line, a central directed edge sees
    # floor(k/2)*ceil(k/2) source/destination pairs per transverse destination. A wrap spreads the
    # same volume over two directed paths; equal-length routes split their traffic.
    loads = [((k // 2) * ((k + 1) // 2)) * (width // k) / ((width - 1) * (2 if wrap else 1))
             for k, wrap in zip(replica, rep_wrap) if k > 1]
    diameter = sum(k // 2 if wrap else k - 1 for k, wrap in zip(replica, rep_wrap))
    cuts = [(2 if wrap else 1) * (width // k) * link
            for k, wrap in zip(replica, rep_wrap) if k > 1]
    return Collective(max(1, reduce_ports) * link, 2 * sum(k - 1 for k in group),
                      min(rep_ports, 1 / max(loads)) * link, diameter, min(cuts))

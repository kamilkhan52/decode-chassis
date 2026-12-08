"""EXP39 routing model: package reproduction, lane conservation, folded rings and the overlay control."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import exp39_routing as R  # noqa: E402

SRC = json.loads(R.SOURCE.read_text())


def test_folded_ring_spans_at_most_two_positions():
    for k in (3, 4, 5, 8):
        pos = R.folded(k)
        assert sorted(pos) == list(range(k))
        assert max(abs(pos[i] - pos[(i + 1) % k]) for i in range(k)) <= 2


def test_package_reproduces_archived_centreline_and_control_overlay_is_clean():
    pkg = R.package_study(SRC["custom_dram"]["switch"]["design"])
    assert pkg["reproduces"]
    assert abs(pkg["worst_centreline_mm"] - 21.202) <= 1e-3
    assert len(pkg["sites"]) == 40
    assert pkg["overlay_control_same_dies"]["overlapping_pairs"] == 0
    assert pkg["overlay_control_same_dies"]["spacing_violations"] == 0
    assert pkg["overlay_110"]["overlapping_pairs"] > 0


def test_every_topology_conserves_exp37_lanes():
    depth = {"gddr7": R.C["gddr7_package_side_mm"], "custom_dram": 79.234}
    for fam in R.FAMS:
        for kind in ("switch", "mesh2d", "torus2d", "fullmesh_groups"):
            rows, _ = R.topology_routes(fam, SRC[fam], kind, depth[fam])
            chk = R.lanes_check(fam, SRC[fam], kind, rows)
            assert chk["ok"], (fam, kind, chk)
            if kind == "switch":
                assert chk["switch_fits"] and chk["integer_fanout"]


def test_pcb_only_is_never_shorter_than_cabled_host_traces():
    rows, _ = R.topology_routes("gddr7", SRC["gddr7"], "torus2d", R.C["gddr7_package_side_mm"])
    assert all(r["pcb_only_mm"] > r["host_pcb_mm"] for r in rows)
    assert all(r["pcb_only_loss_mid_db"] >= r["loss_mid_db"] - 1e-9 or not r["crosses_trays"] for r in rows)

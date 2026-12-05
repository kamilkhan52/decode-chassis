"""NAND read tier: the lifetime rule and deliverable bandwidth (device level v2 building block; Plan 5.1).

Mechanism (Kamil's ruling, Decisions 2026-12-04): a read does not wear a cell, but each page read applies a pass voltage to
the other wordlines of its block and slowly shifts their charge (read disturb). After `rd_limit` page reads to a block the
controller relocates the data (read reclaim), and that rewrite costs one program/erase (P/E) cycle. So reads drive P/E
cycles, and P/E endurance bounds the service life of a block that is read every decode step.

Envelope rule (data/tech_envelope.yaml, evaluator_rules): steps/s x pages read per block per step / read-disturb limit x
refresh P/E <= P/E endurance over the service life. Here, with read fraction f (share of the tier's pages read per step,
spread evenly over its blocks), over-provisioning op (spare blocks share the reclaim writes) and write amplification wa:

    P/E per block per second = steps_per_s * f * pages_per_block / rd_limit * wa / (1 + op)
    life (s)                 = pe_endurance / that

Units: seconds and years (365.25 days). Every input is a plain float, so the search evaluator and sweeps can share it.
"""
from __future__ import annotations

YEAR_S = 365.25 * 24 * 3600

# Envelope values (data/tech_envelope.yaml, flash_read_tier) by NAND type: read-disturb limit (page reads per block before
# reclaim) and P/E endurance, as (low, typical, high). Pages per block are [estimate]: planar SLC 64 x 4 KB (Kioxia
# 4 Gb SLC: 256 KB blocks, vendor spec), FLINT's HBF assumption 1,024 x 4 KB, 3D TLC/pSLC about 1,000-3,000 x 16 KB.
TYPES = {
    "slc":            dict(rd=(1e6, 1e6, 1e6), pe=(1e5, 1e5, 1e5), ppb=(64, 256, 1024)),
    "pslc_on_3d_tlc": dict(rd=(5.456e4, 1e5, 5.1842e5), pe=(3e4, 5e4, 1e5), ppb=(1024, 2048, 3072)),
    "tlc_3d":         dict(rd=(5.456e4, 1e5, 5.1842e5), pe=(2.5e3, 3e3, 1.1e4), ppb=(1024, 2048, 3072)),
}


def pe_per_block_per_s(steps_per_s: float, read_frac: float, pages_per_block: float, rd_limit: float,
                       op: float = 0.28, wa: float = 1.0) -> float:
    return steps_per_s * read_frac * pages_per_block / rd_limit * wa / (1.0 + op)


def lifetime_years(steps_per_s: float, read_frac: float, pages_per_block: float, rd_limit: float, pe_endurance: float,
                   op: float = 0.28, wa: float = 1.0) -> float:
    r = pe_per_block_per_s(steps_per_s, read_frac, pages_per_block, rd_limit, op, wa)
    return float("inf") if r <= 0 else pe_endurance / r / YEAR_S


def max_read_fraction(service_years: float, steps_per_s: float, pages_per_block: float, rd_limit: float,
                      pe_endurance: float, op: float = 0.28, wa: float = 1.0) -> float:
    """Largest share of the tier's pages that may be read every step and still last `service_years`."""
    return pe_endurance * rd_limit * (1.0 + op) / (service_years * YEAR_S * steps_per_s * pages_per_block * wa)


def deliverable_bw_gbs(planes: float, page_kb: float, t_r_us: float, channel_gtps: float, dies_per_channel: float,
                       channel_eff: float = 0.75) -> float:
    """Envelope rule: NAND bandwidth per die = min(planes x page / tR, channel rate x ~0.75 / dies sharing the channel)."""
    array = planes * page_kb * 1024 / (t_r_us * 1e-6) / 1e9
    return min(array, channel_gtps * channel_eff / dies_per_channel)

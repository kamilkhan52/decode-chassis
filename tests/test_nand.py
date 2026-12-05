import math

from search import nand


def test_flint_month():
    # Decisions 2026-12-04: every page read each step, 30 ms steps, FLINT's 1e6 reads/block, 1,024 pages, 1e5 P/E -> about a month
    y = nand.lifetime_years(1 / 0.030, 1.0, 1024, 1e6, 1e5, op=0.0)
    assert 0.07 < y < 0.12          # 26-44 days


def test_inverse_consistency():
    f = nand.max_read_fraction(4, 20, 512, 1e6, 1e5)
    assert math.isclose(nand.lifetime_years(20, f, 512, 1e6, 1e5), 4, rel_tol=1e-9)


def test_monotone():
    a = nand.lifetime_years(20, 0.1, 512, 1e6, 1e5)
    assert nand.lifetime_years(20, 0.2, 512, 1e6, 1e5) < a < nand.lifetime_years(20, 0.1, 512, 1e6, 1e5, op=1.0)


def test_bandwidth_rule():
    # XL-FLASH-like: 16 planes x 4 KB / 4 us = 16.4 GB/s array, channel 3.6 GT/s x 0.75 = 2.7 GB/s -> channel-limited
    assert math.isclose(nand.deliverable_bw_gbs(16, 4, 4, 3.6, 1), 2.7)
    assert nand.deliverable_bw_gbs(2, 16, 45, 3.6, 1) < 1.5

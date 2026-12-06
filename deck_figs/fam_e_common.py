"""Shared loaders and checks for the family-E deck figures (results that arrived after the deck was built, 2026-12-06).

Every plotted number is read from a result file under results/ (read-only). `close()` fails loudly when a file
value no longer matches the number the research hand-off (slides_deck/PENDING_FROM_RESEARCH.md) quotes.
"""
import json

from style import RES


def close(value, expected, tol, what):
    if abs(value - expected) > tol:
        raise AssertionError(f"{what}: file gives {value!r}, hand-off quotes {expected!r} (tolerance {tol})")
    return value


def load(rel):
    return json.loads((RES / rel).read_text())

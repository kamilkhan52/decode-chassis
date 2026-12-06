"""Shared loaders, checks and diagram helpers for the family-D deck figures (search, NAND, plan and operations).

Every plotted number is read from a file (results/, data/, docs/, experiments/, search/ source constants, or a vault
note), read-only. `close()` fails loudly when a file value no longer matches the number INVENTORY.md /
INVENTORY_ADDENDUM.md quotes, so a rerun of an experiment cannot silently change a slide.
"""
import ast
import json
import re
from pathlib import Path

from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from style import INK, INK2, REPO, RES, SURFACE, plt

VAULT = Path("/Users/kamil/hermes-memories/20_Research/Decode_Chassis")


def close(value, expected, tol, what):
    """Assert |value - expected| <= tol; fail loudly with both numbers."""
    if abs(value - expected) > tol:
        raise AssertionError(f"{what}: file gives {value!r}, INVENTORY quotes {expected!r} (tolerance {tol})")
    return value


def load(rel):
    return json.loads((RES / rel).read_text())


def text(path):
    return Path(path).read_text()


def grab(pattern, src, what, cast=float, flags=0):
    """First regex group from a text, cast; fail loudly when the prose no longer carries the number."""
    m = re.search(pattern, src, flags)
    if not m:
        raise AssertionError(f"{what}: pattern {pattern!r} not found")
    return cast(m.group(1).replace(",", ""))


def module_constants(path, names):
    """Literal module-level constants from a Python source file (no import, no execution)."""
    tree = ast.parse(Path(path).read_text())
    out = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and t.id in names:
                    try:
                        out[t.id] = ast.literal_eval(node.value)
                    except ValueError:
                        pass
    missing = set(names) - set(out)
    if missing:
        raise AssertionError(f"{path}: constants {missing} not found")
    return out


# ---------------------------------------------------------------- diagram helpers (coordinates in slide px)
def canvas(w_px, h_px):
    """A figure whose data coordinates are slide pixels (1 inch = 100 px), origin top-left."""
    fig = plt.figure(figsize=(w_px / 100, h_px / 100))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w_px)
    ax.set_ylim(h_px, 0)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, color, title=None, body=None, fill="white", title_size=27, body_size=25, lw=2.6,
        rule=True, align="left", body_color=INK2, title_color=None, pad=18, radius=12, z=2, rule_color=None):
    """White card with a coloured border and an optional coloured top rule; title + body text inside."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={radius}", facecolor=fill,
                                edgecolor=color, linewidth=lw, zorder=z))
    if rule:
        ax.add_patch(FancyBboxPatch((x, y), w, 9, boxstyle=f"round,pad=0,rounding_size={min(radius, 4)}",
                                    facecolor=rule_color or color, edgecolor="none", zorder=z + 0.1))
    tx = x + pad if align == "left" else x + w / 2
    ha = "left" if align == "left" else "center"
    ty = y + pad + (6 if rule else 0)
    if title:
        t = ax.text(tx, ty, title, fontsize=title_size, weight="bold", color=title_color or color, ha=ha, va="top",
                    zorder=z + 1, linespacing=1.15)
        ty += (title.count("\n") + 1) * title_size * 1.39 * 1.15 + 6
    if body:
        ax.text(tx, ty, body, fontsize=body_size, color=body_color, ha=ha, va="top", zorder=z + 1, linespacing=1.25)


def arrow(ax, p0, p1, color=INK2, lw=3.2, style="-|>", ms=28, rad=0.0, z=3, ls="-"):
    ax.add_patch(FancyArrowPatch(p0, p1, arrowstyle=style, mutation_scale=ms, color=color, linewidth=lw, zorder=z,
                                 connectionstyle=f"arc3,rad={rad}", linestyle=ls, shrinkA=0, shrinkB=0))


def label(ax, x, y, s, size=25, color=INK2, ha="center", va="center", weight="normal", bg=True, z=5, **kw):
    bbox = dict(facecolor=SURFACE, edgecolor="none", pad=3) if bg else None
    return ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, weight=weight, bbox=bbox, zorder=z, **kw)


def pill(ax, x, y, s, color, size=24, ha="left"):
    return ax.text(x, y, s, fontsize=size, color="white", weight="bold", ha=ha, va="center", zorder=6,
                   bbox=dict(boxstyle="round,pad=0.35,rounding_size=0.8", facecolor=color, edgecolor="none"))


def fmt_x(v, nd=2):
    return f"{v:.{nd}f}×"


INK_ = INK  # re-export for scripts that only import from here

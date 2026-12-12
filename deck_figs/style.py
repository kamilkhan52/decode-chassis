"""Shared figure style for the decode chassis Slides deck (house style of the Vidur paper deck plots).

Figures are static PNGs at 200 dpi, sized in inches so that 1 inch = 100 px on the 1920-px slide; a 26 pt label is
~36 px on the slide (the deck's main-text minimum) and nothing is under 18 pt (= 25 px). Labels here are 26–30 pt.
Colour meanings are fixed across the deck and match project/deck.css:
  chassis designs = BLUE, GPU baseline (B300 / H200 / GB300) = ORANGE, loss / risk / threshold = RED,
  search track = VIOLET, NAND = TEAL, neutral = greys. Parity (ratio 1) is a solid INK2 line.
Every plotted number is read from a result file in ~/decode-chassis/results, data/ or an experiment note;
nothing is typed in by hand. Run scripts with `python3 -B deck_figs/<script>.py` from the repo root.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path("/Users/kamil/decode-chassis")
RES = REPO / "results"
OUT = Path(__import__("os").environ.get("DECK_FIG_OUT", "/Users/kamil/hermes-memories/20_Research/Decode_Chassis/slides_deck/figs"))

SURFACE = "#FBFBF8"   # slide background
INK = "#0b0b0b"
INK2 = "#52514e"
MUTED = "#898781"
LIGHT = "#c9c8bf"
GRID = "#e1e0d9"
BLUE = "#2a78d6"      # chassis
ORANGE = "#eb6834"    # GPU baseline
RED = "#e34948"       # loss, risk, thresholds
VIOLET = "#6250d6"    # search track
TEAL = "#1f8a84"      # NAND
AMBER = "#e9a23b"     # highlight / interim
HBM = "#a23b8c"       # chassis designs with HBM stacks per chip (r24: amber read as the GPU orange)
HBM_L = "#e8cfe1"
BLUE_L = "#cfe0f5"
ORANGE_L = "#fadccd"


def apply():
    plt.rcParams.update({
        "font.family": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 28, "axes.labelsize": 28, "xtick.labelsize": 26, "ytick.labelsize": 26, "legend.fontsize": 26,
        "axes.titlesize": 28, "axes.edgecolor": "#c3c2b7", "axes.labelcolor": INK, "xtick.color": INK2,
        "ytick.color": INK2, "axes.facecolor": SURFACE, "figure.facecolor": SURFACE, "savefig.facecolor": SURFACE,
        "axes.spines.top": False, "axes.spines.right": False, "axes.axisbelow": True,
        "axes.grid": False, "grid.color": GRID, "grid.linewidth": 1.0, "lines.linewidth": 3.5,
        "lines.markersize": 13, "legend.frameon": False,
    })


def save(fig, name, tight=True):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    if tight:
        fig.tight_layout()
    fig.savefig(path, dpi=200)
    plt.close(fig)
    print("wrote", path)
    return path

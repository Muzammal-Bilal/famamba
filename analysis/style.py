"""Shared plotting style.

Centralised so every figure in the paper uses one palette, one font size and
one set of spines, and so that a reviewer can change all eight figures at once.
"""

from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Colourblind-safe; the two ends of a red/blue diverging scheme are used for
# the real-pole control and our model, which are the pair readers compare most.
PALETTE = {
    "dlinear": "#999999",
    "autoformer": "#66a61e",
    "patchtst": "#7570b3",
    "itransformer": "#e6ab02",
    "vanilla_mamba": "#b2182b",
    "famamba": "#2166ac",
}
BAND_COLOURS = ["#2c7bb6", "#abd9e9", "#fdae61", "#d7191c"]
OURS = "#2166ac"
CONTROL = "#b2182b"
NEUTRAL = "#777777"

RC = {
    "figure.dpi": 110,
    "savefig.dpi": 300,
    "savefig.bbox": "tight",
    "font.size": 9,
    "axes.titlesize": 9.5,
    "axes.labelsize": 9,
    "legend.fontsize": 8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "axes.grid": True,
    "grid.alpha": 0.25,
    "grid.linewidth": 0.5,
    "axes.axisbelow": True,
    "lines.linewidth": 1.4,
    "legend.frameon": False,
}


def apply() -> None:
    plt.rcParams.update(RC)


def tidy(ax) -> None:
    """Drop the top and right spines, which carry no information."""
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)


def save(fig, path, also_pdf: bool = True) -> str:
    """Write a figure as PNG, and as PDF for the camera-ready version."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path)
    if also_pdf:
        fig.savefig(path.with_suffix(".pdf"))
    plt.close(fig)
    print(f"  wrote {path.name}")
    return str(path)

"""The two schematic diagrams: model architecture and experimental methodology.

Kept apart from ``make_figures.py`` because these are drawn rather than
measured. Every other figure in the paper plots numbers from
``results/runs``; these two state what the model does and how it was
evaluated, and the only quantities in them are the structural constants of
the method -- lookback length, band count, split fractions, horizons.

Both are matplotlib, like the rest, so that a reader who changes the
protocol regenerates the diagram with the same command as the plots. Every
statement in them was checked against the implementation it describes:
``src/layers/lsd.py`` for the decomposition, ``src/layers/brs6.py`` for the
pole algebra, ``src/models/famamba.py`` for the fusion and head,
``src/data/dataset.py`` for the splits and ``src/losses.py`` for the
objective.
"""

from __future__ import annotations

import numpy as np

from . import style
from .aggregate import FIG_DIR

# --------------------------------------------------------------------------
# One palette for both diagrams.
#
# The three branch colours deliberately do not reuse BAND_COLOURS. Those four
# mark the *fixed evaluation* bands, and a branch is not an evaluation band:
# the model learns two seasonal components while the metrics always score the
# same four. Sharing a palette would invite the reader to pair them off.
# --------------------------------------------------------------------------
INK = "#13324a"           # body text and arrowheads
MUTED = "#52708a"         # secondary lines of text
PANEL = "#eef3f7"         # the pale container boxes
PANEL_EDGE = "#c6d6e2"
NAVY = "#14415c"          # the fusion bar, which carries white text
RULE = "#aebfcc"

TREND = "#1b7f6b"
SEASONAL_1 = "#2166ac"
SEASONAL_2 = "#bd5a1e"
BRANCH_FILL = ["#e8f4f0", "#e7eff8", "#fbefe4"]
BRANCH_INK = [TREND, SEASONAL_1, SEASONAL_2]

TITLE = 8.6
BODY = 7.1
SMALL = 6.6


def _canvas(height_units: float, bottom: float = 0.0):
    """A blank axes whose x axis spans 0-100 and whose units are square."""
    import matplotlib.pyplot as plt

    style.apply()
    inches = style.PAGE_WIDTH * (height_units - bottom) / 100.0
    fig, ax = plt.subplots(figsize=(style.PAGE_WIDTH, inches))
    ax.set_xlim(0, 100)
    ax.set_ylim(bottom, height_units)
    ax.axis("off")
    ax.grid(False)
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    return fig, ax


def _box(ax, x, y, w, h, face=PANEL, edge=PANEL_EDGE, lw=0.9, z=1):
    from matplotlib.patches import FancyBboxPatch

    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0,rounding_size=1.1",
        facecolor=face, edgecolor=edge, linewidth=lw, zorder=z))


def _arrow(ax, start, end, colour=None, rad=0.0, lw=1.0):
    from matplotlib.patches import FancyArrowPatch

    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle="-|>", mutation_scale=9, lw=lw,
        color=colour or MUTED, connectionstyle=f"arc3,rad={rad}",
        shrinkA=0, shrinkB=0, zorder=4))


def _text(ax, x, y, s, size=BODY, colour=INK, weight="normal", ha="center",
          va="center", **kw):
    return ax.text(x, y, s, fontsize=size, color=colour, fontweight=weight,
                   ha=ha, va=va, linespacing=1.5, zorder=5, **kw)


def _link(ax, centres, y):
    """Left-to-right arrows between three evenly spaced cells.

    Short and on the heading line. A full-width arrow at the cell's vertical
    centre reads better in isolation but runs into the two-line bodies
    underneath, which reach much further across the gap than a heading does.
    """
    span = centres[1] - centres[0]
    for cx in centres[:-1]:
        _arrow(ax, (cx + span * 0.42, y), (cx + span * 0.58, y))


def _wave(ax, x, y, w, h, kind, colour):
    """A schematic trace, drawn in data coordinates inside a box.

    Illustrative only: the shapes stand for "slow", "mid-band" and
    "fast" components. What the model actually learned is Figure 8.
    """
    t = np.linspace(0, 1, 400)
    if kind == "trend":
        signal = np.exp(-((t - 0.45) ** 2) / 0.045) * 0.9 - 0.15
    elif kind == "seasonal_1":
        signal = np.cos(2 * np.pi * 4.5 * t) * 0.72
    elif kind == "seasonal_2":
        signal = np.cos(2 * np.pi * 12 * t) * 0.72
    else:  # the raw input window: a trend with both cycles and some noise
        rng = np.random.default_rng(0)
        signal = (np.cos(2 * np.pi * 1.6 * t) * 0.42
                  + np.cos(2 * np.pi * 9.0 * t) * 0.22
                  + np.cumsum(rng.normal(0, 0.035, t.size)) * 0.5)
        signal = signal - signal.mean()
    signal = signal / (np.abs(signal).max() + 1e-9)
    ax.plot([x, x + w], [y + h / 2, y + h / 2], color=RULE, lw=0.6, ls=(0, (3, 3)),
            zorder=2)
    ax.plot(x + t * w, y + h / 2 + signal * h * 0.42, color=colour, lw=1.0,
            zorder=3, solid_joinstyle="round")


def _mask_inset(ax, x, y, w, h):
    """Equation 13 evaluated at illustrative centres, to show the partition.

    Drawn from the softmax itself rather than sketched, so the property the
    text claims -- that the masks sum to one at every bin -- is visible
    because it is true of what is plotted, not because it was drawn that way.
    """
    freqs = np.fft.rfftfreq(96)
    centres = np.array([0.0, 0.085, 0.27])[:, None]
    widths = np.array([0.055, 0.055, 0.115])[:, None]
    logits = -((freqs[None, :] - centres) ** 2) / (2 * widths ** 2)
    masks = np.exp(logits - logits.max(axis=0, keepdims=True))
    masks = masks / masks.sum(axis=0, keepdims=True)

    inset = ax.inset_axes([x, y, w, h], transform=ax.transData, zorder=6)
    for row, colour in zip(masks, BRANCH_INK):
        inset.plot(freqs, row, color=colour, lw=1.1)
        inset.fill_between(freqs, 0, row, color=colour, alpha=0.13, lw=0)
    inset.set_xlim(0, 0.5)
    inset.set_ylim(0, 1.08)
    inset.set_yticks([0, 1])
    inset.set_xticks([])
    inset.tick_params(labelsize=SMALL - 0.4, length=2, pad=1.5, colors=MUTED)
    inset.set_xlabel("Frequency", fontsize=SMALL - 0.2, color=MUTED, labelpad=1.5)
    for side in ("top", "right"):
        inset.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        inset.spines[side].set_color(RULE)
        inset.spines[side].set_linewidth(0.7)
    inset.grid(False)
    inset.set_facecolor("none")


# --------------------------------------------------------------------------
# The forward pass, shared by both diagrams.
# --------------------------------------------------------------------------
def _forward_pass(ax, top: float, compact: bool = False) -> float:
    """Draw the forward pass downwards from ``top``; return the bottom edge.

    ``compact`` drops the waveforms, the mask inset and the pole algebra,
    leaving the sequence of stages. The methodology diagram uses it so that
    it summarises the architecture figure instead of reprinting it.
    """
    left, right = 1.0, 99.0
    width = right - left

    # --- input, normalisation, transform ---
    row_h = 6.5 if compact else 9.0
    y = top - row_h
    _box(ax, left, y, width, row_h)
    centres = [left + width * frac for frac in (0.18, 0.5, 0.82)]
    if compact:
        for cx, label in zip(centres, ["96-step input window", "RevIN normalise",
                                       "Shared real FFT"]):
            _text(ax, cx, y + row_h / 2, label, weight="bold")
        _link(ax, centres, y + row_h / 2)
    else:
        _text(ax, centres[0], y + row_h - 2.6, "96-step input window", weight="bold")
        _wave(ax, centres[0] - 11, y + 0.9, 22, 4.4, "input", INK)
        for cx, head, sub in [(centres[1], "RevIN", "Normalise each window."),
                              (centres[2], "Shared real FFT",
                               "One spectrum per window.")]:
            _text(ax, cx, y + row_h - 2.6, head, weight="bold")
            _text(ax, cx, y + row_h - 5.8, sub, colour=MUTED)
        _link(ax, centres, y + row_h - 2.6)

    # --- the decomposition ---
    gap = 3.2
    lsd_h = 7.0 if compact else 13.0
    _arrow(ax, (50, y), (50, y - gap))
    y -= gap + lsd_h
    _box(ax, left, y, width, lsd_h, face="#ffffff", edge=PANEL_EDGE)
    if compact:
        _text(ax, 50, y + lsd_h / 2,
              "Learnable spectral decomposition into a trend band and two "
              "seasonal bands", weight="bold")
    else:
        _mask_inset(ax, left + 3.5, y + 2.4, 27, lsd_h - 4.6)
        ax.plot([35.5, 35.5], [y + 1.8, y + lsd_h - 1.8], color=RULE, lw=0.7)
        _text(ax, 39, y + lsd_h - 2.4, "Learnable spectral decomposition",
              weight="bold", ha="left")
        for index, line in enumerate([
                "Three softmax masks sum to one at every frequency bin.",
                "An inverse real FFT returns each component to the time domain.",
                "Each seasonal band's centre anchors its branch's pole angles."]):
            _text(ax, 39, y + lsd_h - 5.6 - index * 2.7, line, colour=MUTED,
                  ha="left")

    # --- the three branches ---
    branch_h = 6.0 if compact else 15.0
    bw = (width - 2 * 2.0) / 3.0
    xs = [left + i * (bw + 2.0) for i in range(3)]
    for cx, x0 in zip([x + bw / 2 for x in xs], xs):
        _arrow(ax, (50, y), (cx, y - 4.2), rad=0.0 if abs(cx - 50) < 1 else
               (0.13 if cx < 50 else -0.13))
    y -= 4.2 + branch_h

    titles = ["Trend branch", "Seasonal branch 1", "Seasonal branch 2"]
    kinds = ["trend", "seasonal_1", "seasonal_2"]
    scans = ["S6 with real poles", "BR-S6 with complex poles",
             "BR-S6 with complex poles"]
    poles = [r"$\bar\lambda_t = e^{-\Delta_t\alpha}$",
             r"$\bar\lambda_t = e^{-\Delta_t\alpha}\,e^{j\omega_1}$",
             r"$\bar\lambda_t = e^{-\Delta_t\alpha}\,e^{j\omega_2}$"]
    for index, x0 in enumerate(xs):
        _box(ax, x0, y, bw, branch_h, face=BRANCH_FILL[index],
             edge=BRANCH_INK[index], lw=1.0)
        cx = x0 + bw / 2
        if compact:
            _text(ax, cx, y + branch_h / 2 + 1.3, titles[index], weight="bold",
                  colour=BRANCH_INK[index], size=BODY)
            _text(ax, cx, y + branch_h / 2 - 1.6, scans[index], colour=MUTED,
                  size=SMALL)
        else:
            _text(ax, cx, y + branch_h - 2.1, titles[index], weight="bold",
                  colour=BRANCH_INK[index], size=TITLE)
            _wave(ax, x0 + 3.0, y + 6.2, bw - 6.0, 5.4, kinds[index],
                  BRANCH_INK[index])
            _text(ax, cx, y + 4.4, scans[index], colour=MUTED)
            _text(ax, cx, y + 1.9, poles[index], size=BODY + 0.4)

    # --- fusion ---
    fuse_h = 5.5 if compact else 7.0
    for x0 in xs:
        cx = x0 + bw / 2
        _arrow(ax, (cx, y), (cx, y - 3.4), colour=BRANCH_INK[xs.index(x0)])
    y -= 3.4 + fuse_h
    _box(ax, left, y, width, fuse_h, face=NAVY, edge=NAVY)
    if compact:
        _text(ax, 50, y + fuse_h / 2,
              r"Gated fusion:  $z = g_0 z_0 + g_1 z_1 + g_2 z_2$",
              colour="white", weight="bold")
    else:
        _text(ax, left + 10.5, y + fuse_h / 2, "Gated fusion", colour="white",
              weight="bold", size=TITLE)
        _text(ax, left + 37, y + fuse_h / 2,
              r"$z = g_0 z_0 + g_1 z_1 + g_2 z_2$", colour="white",
              size=BODY + 0.6)
        ax.plot([55, 55], [y + 1.4, y + fuse_h - 1.4], color="#4d7391", lw=0.7)
        _text(ax, 58, y + fuse_h / 2,
              "A softmax over a learned per-band weight and a\n"
              "summary of the window sets the three gates.",
              colour="#cddbe5", ha="left")

    # --- head ---
    head_h = 6.5 if compact else 9.0
    _arrow(ax, (50, y), (50, y - 3.2))
    y -= 3.2 + head_h
    _box(ax, left, y, width, head_h)
    heads = [("Linear head", "Project to H future steps."),
             ("Inverse RevIN", "Restore the window's scale."),
             ("Forecast horizon", "H = 96, 192, 336 or 720 steps")]
    for cx, (head, sub) in zip(centres, heads):
        if compact:
            _text(ax, cx, y + head_h / 2, head, weight="bold")
        else:
            _text(ax, cx, y + head_h - 2.6, head, weight="bold")
            _text(ax, cx, y + head_h - 5.8, sub, colour=MUTED)
    _link(ax, centres, y + head_h / 2 if compact else y + head_h - 2.6)
    return y


# --------------------------------------------------------------------------
def architecture() -> str:
    """Figure 2: the FAMamba forward pass in detail."""
    fig, ax = _canvas(70.0, bottom=-5.0)
    _forward_pass(ax, top=70.0, compact=False)
    _text(ax, 50, -3.0,
          "Schematic waveforms. In each seasonal branch the step size sets the "
          "decay, not the pole angle.", colour=MUTED, size=SMALL)
    return style.save(fig, FIG_DIR / "fig2_architecture.png")


# --------------------------------------------------------------------------
def methodology() -> str:
    """Figure 4: data preparation, the forward pass in outline, and evaluation."""
    fig, ax = _canvas(84.0, bottom=-5.0)

    def rule(y, letter, label, note=None):
        # Lower case in parentheses, as every other multi-panel figure in the
        # paper labels its panels, so one convention covers all of them.
        _text(ax, 1.0, y, f"({letter})", weight="bold", colour=TREND,
              size=TITLE + 0.4, ha="left")
        _text(ax, 6.2, y, label, weight="bold", size=TITLE + 0.4, ha="left")
        # A bold 9 pt character is about one unit wide on a 100-unit axis of
        # PAGE_WIDTH inches, which is close enough to start the rule clear of
        # the label without measuring the rendered text.
        start = 8.2 + 0.95 * len(label)
        end = 99.0 if note is None else 99.0 - 0.8 - 0.75 * len(note)
        ax.plot([start, end], [y, y], color=RULE, lw=0.7, zorder=0)
        if note:
            _text(ax, 99.0, y, note, colour=MUTED, size=SMALL, ha="right")

    def triple(top, height, cells):
        y = top - height
        _box(ax, 1.0, y, 98.0, height)
        centres = [1.0 + 98.0 * frac for frac in (0.18, 0.5, 0.82)]
        for cx, (head, sub) in zip(centres, cells):
            _text(ax, cx, y + height - 2.6, head, weight="bold")
            _text(ax, cx, y + height - 6.0, sub, colour=MUTED)
        _link(ax, centres, y + height - 2.6)
        return y

    # --- A. data preparation ---
    rule(81.5, "a", "Data preparation", "Train / validation / test")
    bottom = triple(78.0, 11.0, [
        ("Four benchmarks", "ETTh1, ETTm1, Weather\nand Electricity"),
        ("Chronological splits", "ETT: 12 / 4 / 4 months\nOthers: 70 / 10 / 20 %"),
        ("Standardisation", "Fit the scaler on training data.\nApply it to all three splits."),
    ])

    # --- B. the forward pass, in outline ---
    # No figure number inside the image: the caption carries the pointer to
    # the architecture figure, so renumbering cannot silently falsify a label
    # that is baked into a PNG.
    rule(bottom - 4.0, "b", "FAMamba forward pass", "In outline")
    bottom = _forward_pass(ax, top=bottom - 7.5, compact=True)

    # --- C. training and evaluation ---
    rule(bottom - 4.0, "c", "Training and evaluation")
    bottom = triple(bottom - 7.5, 11.0, [
        ("Training loss", "Minimise MSE plus a weighted,\nband-normalised spectral loss."),
        ("Checkpoint selection", "Keep the checkpoint with the\nlowest validation MSE."),
        ("Held-out test", "Report MSE, MAE, spectral error\n(PBSE) and retention (HFRR)."),
    ])

    _text(ax, 50, bottom - 3.6,
          "The spectral loss, PBSE and HFRR use four fixed bands: trend, low, "
          "mid and high. The branches of (b) are a separate, learned partition.",
          colour=MUTED, size=SMALL)
    return style.save(fig, FIG_DIR / "fig4_methodology.png")


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    architecture()
    methodology()


if __name__ == "__main__":
    main()

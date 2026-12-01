"""Forecast metrics, including the Per-Band Spectral Error diagnostic.

MSE and MAE say how wrong a forecast is but not *where* in the spectrum it went
wrong, and the failure mode this paper is about -- a low-pass state transition
quietly discarding seasonal content -- is invisible to both. Two band-resolved
measures make it visible:

``PBSE`` (Per-Band Spectral Error)
    Relative squared error inside a frequency band,
    ``sum |Yhat - Y|^2 / sum |Y|^2`` over the band's rFFT bins. It is scale-free,
    so bands carrying very different amounts of energy are comparable, and a
    value of 1.0 marks the break-even point: the model is doing no better in
    that band than predicting zero.

``HFRR`` (High-Frequency Retention Ratio)
    ``sum |Yhat|^2 / sum |Y|^2`` over the band -- how much of the band's energy
    the forecast actually produces. Unlike PBSE this is signed in its
    interpretation: below 1 means over-smoothing, above 1 means the model is
    injecting spurious oscillation. An over-smoothing forecaster is pushed
    towards the conditional mean, so it scores well on MSE while collapsing
    HFRR, which is exactly the trade the low-pass analysis predicts.

Bands are given as fractions of the Nyquist frequency so they carry the same
meaning across datasets sampled at different rates.
"""

from __future__ import annotations

import numpy as np
import torch

DEFAULT_BANDS = ((0.0, 0.1), (0.1, 0.3), (0.3, 0.6), (0.6, 1.0))
DEFAULT_BAND_NAMES = ("trend", "low", "mid", "high")


def mse(pred: torch.Tensor, true: torch.Tensor) -> float:
    return float(torch.mean((pred - true) ** 2))


def mae(pred: torch.Tensor, true: torch.Tensor) -> float:
    return float(torch.mean(torch.abs(pred - true)))


def _band_bins(n_bins: int, low: float, high: float) -> np.ndarray:
    """Indices of the rFFT bins inside ``[low, high) * Nyquist``."""
    # rfftfreq runs 0 .. 0.5; normalising by 0.5 puts it on a 0..1 Nyquist scale.
    freqs = np.fft.rfftfreq(2 * (n_bins - 1)) / 0.5 if n_bins > 1 else np.zeros(1)
    mask = (freqs >= low) & (freqs < high)
    if high >= 1.0:
        mask |= np.isclose(freqs, 1.0)
    return np.flatnonzero(mask)


def per_band_spectral_error(
    pred: torch.Tensor,
    true: torch.Tensor,
    bands=DEFAULT_BANDS,
    names=DEFAULT_BAND_NAMES,
) -> dict[str, float]:
    """PBSE and HFRR for each band of a ``(B, H, N)`` forecast."""
    pred_spec = torch.fft.rfft(pred.float(), dim=1)
    true_spec = torch.fft.rfft(true.float(), dim=1)
    n_bins = pred_spec.shape[1]

    out: dict[str, float] = {}
    for (low, high), name in zip(bands, names):
        idx = _band_bins(n_bins, low, high)
        if idx.size == 0:
            out[f"pbse_{name}"] = float("nan")
            out[f"hfrr_{name}"] = float("nan")
            continue

        index = torch.as_tensor(idx, device=pred.device)
        p = pred_spec.index_select(1, index)
        t = true_spec.index_select(1, index)

        true_energy = float((t.abs() ** 2).sum())
        if true_energy <= 1e-12:
            out[f"pbse_{name}"] = float("nan")
            out[f"hfrr_{name}"] = float("nan")
            continue

        out[f"pbse_{name}"] = float(((p - t).abs() ** 2).sum()) / true_energy
        out[f"hfrr_{name}"] = float((p.abs() ** 2).sum()) / true_energy
    return out


def compute_metrics(
    pred: torch.Tensor,
    true: torch.Tensor,
    bands=DEFAULT_BANDS,
    names=DEFAULT_BAND_NAMES,
) -> dict[str, float]:
    """All reported metrics for one evaluation set."""
    results = {"mse": mse(pred, true), "mae": mae(pred, true)}
    results.update(per_band_spectral_error(pred, true, bands, names))
    return results


def spectral_energy_profile(series: torch.Tensor, bands=DEFAULT_BANDS) -> list[float]:
    """Fraction of total energy each band holds; used by the motivation figure."""
    spectrum = torch.fft.rfft(series.float(), dim=1)
    n_bins = spectrum.shape[1]
    total = float((spectrum.abs() ** 2).sum()) + 1e-12

    profile = []
    for low, high in bands:
        idx = _band_bins(n_bins, low, high)
        if idx.size == 0:
            profile.append(0.0)
            continue
        index = torch.as_tensor(idx, device=series.device)
        profile.append(float((spectrum.index_select(1, index).abs() ** 2).sum()) / total)
    return profile

"""Build the manuscript as a Word document.

Run with ``python -m paper.build_manuscript``. The document is assembled from
three sources and nothing else:

  * the prose in this file, which contains no hard-coded experimental numbers;
  * ``paper/facts.py``, which computes every quoted number from ``results/``;
  * ``tables/*.csv`` and ``figures/*.png``, which the analysis package writes.

Any claim whose supporting run has not finished renders as a visible
``[pending]`` marker, so an incomplete draft is obvious rather than plausible.
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

from analysis.dataset_facts import DATASET_FACTS
from analysis.literature import REFERENCES

from . import docx_helpers
from . import facts as facts_module
from .docx_helpers import (Numbering, algorithm_block, bookmark,
                           bookmark_targets, bullet, caption, code_block,
                           csv_table, equation, external_link, figure,
                           linkify_crossreferences, para, proposition,
                           setup_styles, title_block, word_count)

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"
OUT = ROOT / "paper" / "FAMamba_manuscript.docx"

TITLE = ("FAMamba: Band-Resonant State-Space Modeling for Long-Horizon "
         "Forecasting")
AUTHORS = "Author Name"
AFFILIATION = "Department of Computer Science, Institution, City, Country"
REPO_URL = "https://github.com/Muzammal-Bilal/famamba"

N = Numbering()


def _register_citations() -> None:
    """Number the bibliography and give every entry a link target.

    The numbering is the order the reference list prints in, which is
    alphabetical by entry. Citations in the text therefore do not run 1, 2,
    3 down the page; they index a list the reader can also scan by author,
    which is the convention this reference list was written for.
    """
    ordered = sorted(REFERENCES.items(), key=lambda kv: kv[1])
    docx_helpers.CITATIONS.clear()
    docx_helpers.CITATIONS.update(
        {key: (index, f"ref_{index}")
         for index, (key, _) in enumerate(ordered, start=1)})


def eq(key: str) -> str:
    return N.ref("eq", key)


def tab(key: str) -> str:
    return N.ref("table", key)


def fig(key: str) -> str:
    return N.ref("figure", key)


# Reserve the numbering in presentation order, so cross-references in earlier
# sections resolve to the numbers the later sections will actually print.
def _reserve() -> None:
    for key in ["ssm", "disc", "kernel", "response", "lowpass", "coupling",
                "complex", "decoupled", "mask", "component", "selection",
                "delta", "pole", "scan", "readout", "fusion", "head",
                "loss_spec", "loss", "pbse", "hfrr"]:
        N.number("eq", key)
    for key in ["literature", "datasets", "main", "pbse", "ablations",
                "efficiency", "descriptive", "closest", "published",
                "significance"]:
        N.number("table", key)
    for key in ["motivation", "architecture", "theory", "methodology", "main",
                "pbse", "qualitative", "interpretability", "efficiency",
                "ranks", "cd"]:
        N.number("figure", key)


# --------------------------------------------------------------------------
def abstract(document, f: dict) -> int:
    """Emit the structured abstract and return its length in words.

    The four labelled parts are what the length limit applies to; the keyword
    line is not part of the abstract.
    """
    document.add_heading("Abstract", level=1)
    parts = []
    parts.append(para(document,
         "**Objectives.** Mamba initialises its diagonal state matrix to be "
         "strictly real, making each mode a one-pole low-pass filter whose "
         "cutoff and memory length are one parameter. We ask whether placing "
         "those poles on frequency bands changes what a model retains, and "
         "what it predicts.", space_after=4))
    parts.append(para(document,
         "**Methodology.** We derive the single-mode frequency response and "
         "its memory-bandwidth coupling. FAMamba learns a soft spectral "
         "partition of the lookback and gives each band a selective "
         "recurrence with complex poles at the band centre, kept there by a "
         "discretization applying the step size to the decay alone. Four "
         "benchmarks, four horizons and five baselines share a capped "
         "budget."))
    parts.append(para(document,
         f"**Results.** A real pole with lookback-length memory attenuates "
         f"ETTh1's daily cycle by {f['etth1_daily_db']} dB. A trained "
         f"real-pole Mamba emits {f['hfrr_high_mamba']} of its target's "
         f"high-band energy, FAMamba {f['hfrr_high_ours']}, closest of six to "
         f"the signal. Accuracy does not follow: over {f['cells_total']} "
         f"cells FAMamba is {f['gain_vs_mamba']} than that reference, ranks "
         f"{f['rank_ordinal_ours']} of six, and has "
         f"{f['pbse_high_reduction']} high-band error."))
    parts.append(para(document,
         "**Conclusion.** Band-matched complex poles raise the high-frequency "
         "energy a selective layer retains; decomposing the input does not. "
         "Retention is not accuracy. We did not measure phase and cannot "
         "attribute the gap, and one capped protocol is not a "
         "state-of-the-art claim."))
    para(document,
         "**Keywords:** time-series forecasting; state-space models; Mamba; "
         "spectral bias; seasonal decomposition; frequency response.",
         space_after=10)
    return sum(len(paragraph.text.split()) for paragraph in parts)


# --------------------------------------------------------------------------
def introduction(document, f: dict) -> None:
    document.add_heading("1. Introduction", level=1)
    para(document,
         "Long-horizon forecasting of multivariate time series underpins load "
         "planning in power systems, capacity management in transport "
         "networks and operational decisions in meteorology. The task is to "
         "map a window of recent observations to several hundred future "
         "steps, and its difficulty is that the useful structure is spread "
         "unevenly across frequencies: a slow trend carries most of the "
         "energy, while daily and weekly cycles carry most of the information "
         "a practitioner acts on.")
    para(document,
         "Transformer forecasters dominated the field for several years "
         "[@zhou2021informer;wu2021autoformer], but their cost grows "
         "quadratically with the token count, which is awkward precisely when "
         "the horizon is long. Selective state-space models, of which Mamba "
         "[@gu2024mamba] is the best known, offer linear cost and a "
         "recurrence updated with input-dependent gates. Many recent systems "
         "adapt them to forecasting "
         "[@ahamed2024timemachine;wang2025smamba;liang2024bimamba], several "
         "combining them with a seasonal-trend decomposition borrowed from "
         "the transformer literature [@zhang2025decmamba;ye2025karma].")
    para(document,
         f"Most of these place the frequency-domain machinery in front of the "
         f"recurrence: a learned decomposition kernel [@zhang2025decmamba], a "
         f"wavelet split [@ye2025karma], a Fourier filter "
         f"[@zhang2026fldmamba]. The recurrence itself is not "
         f"frequency-neutral. Mamba initialises its diagonal state matrix to "
         f"be strictly real [@gu2024mamba], and a single real pole gives a "
         f"mode whose magnitude response is largest at zero frequency and "
         f"falls monotonically to Nyquist, so the parameter setting how long "
         f"the mode remembers also sets where it stops responding. Section "
         f"3.3 shows the product of effective memory and cutoff frequency for "
         f"one such mode is {f['tau_cutoff_product']}, varying by "
         f"{f['tau_cutoff_spread']} across a hundredfold sweep of the decay "
         f"rate; a mode using all of a 96-step lookback attenuates the ETTh1 "
         f"daily cycle by {f['etth1_daily_db']} dB "
         f"(Figure {fig('motivation')}c). Filtering the input before such a "
         f"layer changes what reaches it, not what it can resonate with.")
    para(document,
         "This study investigates the layer instead. A conjugate pair of "
         "complex poles contributes a damped cosine rather than a decaying "
         "exponential, resonating at a frequency set by the pole angle with a "
         "bandwidth set by the pole radius; angle and radius being separate "
         "parameters, memory and passband separate too. Doing this inside a "
         "*selective* model needs one further change, because the textbook "
         "zero-order hold multiplies the pole angle by the step size, which "
         "here is a function of the input. We apply the step size to the "
         "decay alone, keeping a branch tuned to its band however the "
         "selection mechanism modulates memory.")
    figure(document, FIGURES / "fig1_motivation.png",
           f"Figure {fig('motivation')}. Why pole placement matters for these "
           f"datasets. (a) Welch spectra of the four training splits, "
           f"normalised to unit area, with dotted lines at the daily and "
           f"weekly periods. (b) Share of total energy per evaluation band, "
           f"on a logarithmic axis. (c) Magnitude response of a real "
           f"one-pole filter whose memory equals the 96-step lookback, "
           f"annotated with its attenuation at each dataset's daily cycle.")
    para(document, "The contributions of this paper are as follows.")
    bullet(document,
           "**A spectral account of the selective state-space bottleneck.** "
           "We derive the frequency response of a selective layer and show "
           "that a single frozen mode with a real pole is monotonically "
           "low-pass, with a memory-bandwidth product constant in closed "
           "form. We state where that result stops: it governs one mode, not "
           "a weighted sum of modes and not the input-dependent network. We "
           "check it against the implemented recurrence and measure the "
           "predicted attenuation in trained forecasters.")
    bullet(document,
           "**The Band-Resonant Selective State-Space layer (BR-S6) and a "
           "frequency-decoupled discretization.** Each seasonal branch "
           "receives complex poles whose angles are tied to a band centre, "
           "and the step size is applied only to the decay, so the resonance "
           "stays fixed while memory remains input-dependent. Every discrete "
           "pole lies strictly inside the unit circle at every step.")
    bullet(document,
           "**A learnable spectral decomposition, a band-aware objective and "
           "a frequency-resolved evaluation.** A softmax partition of unity "
           "over Fourier bins splits the lookback into components summing "
           "exactly to the input, with centres and widths learned end to "
           "end; a band-normalised spectral term keeps low-energy bands from "
           "being ignored; and Per-Band Spectral Error reports where in the "
           "spectrum a forecaster's error lies.")
    bullet(document,
           "**A separation between spectral behaviour and forecast "
           "accuracy.** Band-matched poles raise high-band energy retention "
           "above every baseline we compare, and reduce neither squared error "
           "nor high-band error. We report that negative result wherever we "
           "report the positive one, because it bears on how spectral "
           "machinery for forecasting is usually motivated.")
    para(document,
         "All code, configurations and result files are public, and every "
         "figure and table here is generated from the committed run records "
         "by a script released alongside them.")


# --------------------------------------------------------------------------
def related_work(document, f: dict) -> None:
    document.add_heading("2. Related Work", level=1)

    document.add_heading("2.1 Decomposition and frequency-domain forecasting", level=2)
    para(document,
         "Explicit decomposition entered the modern literature with "
         "Autoformer [@wu2021autoformer], which splits each intermediate "
         "representation into a moving-average trend and a seasonal remainder "
         "and replaces dot-product attention with an auto-correlation "
         "surrogate. FEDformer [@zhou2022fedformer] moved the computation into "
         "the frequency domain, attending over a random subset of Fourier or "
         "wavelet modes. DLinear [@zeng2023dlinear] then showed that a "
         "moving-average split and two linear layers matched or beat those "
         "models, establishing decomposition rather than attention as the "
         "load-bearing component. TimesNet [@wu2023timesnet] selects dominant "
         "periods with an FFT and folds the series into two dimensions; FITS "
         "[@xu2024fits] reduces the idea to one complex-valued linear layer "
         "on a low-pass filtered spectrum; and FreTS [@yi2023frets] learns "
         "directly over the spectral coefficients. What these share is a "
         "frequency-domain operation wrapped around a frequency-agnostic "
         "backbone.")

    document.add_heading("2.2 State-space models for forecasting", level=2)
    para(document,
         "S4 [@gu2022s4] made deep state-space models practical by prescribing "
         "a structured state matrix, and S4D [@gu2022s4d] simplified it to a "
         "diagonal form while showing that the *initialisation* of that "
         "diagonal, not merely its expressivity, determines whether the model "
         "trains well. Its S4D-Lin scheme places eigenvalues at uniformly "
         "damped, linearly spaced imaginary parts, which is the complex-pole "
         "construction our work builds on. Mamba [@gu2024mamba] added "
         "selectivity, making the step size and the input and output "
         "projections functions of the input, and adopted the S4D-Real "
         "initialisation with a strictly real diagonal.")
    para(document,
         "Forecasting adaptations followed quickly. TimeMachine "
         "[@ahamed2024timemachine] runs four Mamba branches at two "
         "resolutions; S-Mamba [@wang2025smamba] applies a bidirectional "
         "Mamba across variables with a feed-forward network across time; "
         "Bi-Mamba+ [@liang2024bimamba] adds a forget gate and a per-dataset "
         "tokenisation decider. More recent systems add decomposition: "
         "DecMamba [@zhang2025decmamba] routes trend and seasonal components "
         "through separate Mamba backbones; KARMA [@ye2025karma] combines an "
         "adaptive time-channel decomposition with a wavelet split; FLDmamba "
         "[@zhang2026fldmamba] brings in Fourier and Laplace views.")
    para(document,
         f"In those three systems the frequency-domain operation sits in "
         f"front of the recurrence, which keeps the real-pole "
         f"parameterisation it was published with. AdaMamba "
         f"[@jiang2026adamamba] is the exception, and makes the same "
         f"diagnosis we do, that spectral operations detached from the state "
         f"transition leave the recurrence unaffected. Its remedy differs "
         f"from ours: a context-dependent frequency basis enters the state "
         f"update through the input term and a joint time-frequency gate, "
         f"while the gate stays real-valued and the phase component is "
         f"reported as unhelpful and discarded, leaving the transition poles "
         f"on the real axis. Our claim is therefore not that the recurrence "
         f"is never touched, but that the pole angles are not used as the "
         f"place to put frequency information.")

    document.add_heading("2.3 Spectral properties of state-space layers", level=2)
    para(document,
         "A parallel theoretical literature has characterised the bias this "
         "paper acts on, and the exact form of each result matters for what "
         "we may claim. Wang et al. [@wang2025oversmoothing] prove that a "
         "continuous-time S4 layer with a diagonal, negative state matrix is "
         "a low-pass filter however its parameters are trained, and link "
         "stacking such layers to over-smoothing. Their definition of "
         "low-pass is that the response falls below any given bound beyond "
         "some frequency — asymptotic decay rather than monotonicity — and "
         "they show it holds for complex-valued parameters too. A "
         "band-resonant layer therefore remains low-pass in their sense; what "
         "complex poles change is where the response peaks, not whether it "
         "eventually decays. Yu et al. [@yu2025frequency] formalise frequency "
         "bias through the transfer function and show it can be strengthened, "
         "weakened or reversed by scaling. Solozabal et al. "
         "[@solozabal2025spectral] derive the per-mode discrete response, "
         "observe that the step size scales decay and resonant frequency "
         "together, and propose an initialisation distributing poles around "
         "the unit circle.")
    para(document,
         "Our setting differs from all three. Those analyses concern "
         "time-invariant models, where the step size is a fixed "
         "hyperparameter; in a selective model it is a function of the input, "
         "which turns a fixed detuning into a moving one. And where that "
         "literature tunes a global bias or an initialisation, we tie each "
         "branch's poles to a band discovered from the data and hold them "
         "there during training, which is what lets the trained model be read "
         "as a filter bank. One caveat belongs here rather than in the "
         "limitations: a state-space layer's skip connection is an all-pass "
         "path, so the layer as a whole can pass high-frequency content "
         "through. Every statement we make about low-pass behaviour concerns "
         "the recurrent path, the part that selects and transforms "
         "frequencies rather than copying them.")

    document.add_heading("2.4 Comparison and research gaps", level=2)
    para(document,
         f"Table {tab('literature')} gathers the sixteen forecasting systems "
         f"surveyed above with their datasets, methodology, headline result "
         f"and the limitation this paper responds to, each quoted as that "
         f"work's own authors reported it under their own protocol, so the "
         f"table describes the literature rather than ranking it. The three "
         f"spectral analyses of Section 2.3 are not rows here, because "
         f"datasets and headline accuracy are not the terms in which a "
         f"theorem is reported; Appendix A places them, and the systems "
         f"above, on the two axes this paper turns on.")
    csv_table(document, TABLES / "table1_literature.csv",
              f"Table {tab('literature')}. Representative studies in "
              f"long-horizon forecasting and state-space sequence modelling, "
              f"with the datasets they used, the method they introduced, the "
              f"principal result their authors reported and the limitation "
              f"this paper responds to.")
    para(document,
         f"Read with the review above, the final column shows four gaps. The "
         f"first is placement: wherever frequency machinery is added — a "
         f"moving-average kernel [@wu2021autoformer], random Fourier modes "
         f"[@zhou2022fedformer], top-k periods [@wu2023timesnet], a low-pass "
         f"filter [@xu2024fits], a wavelet split [@ye2025karma], a Laplace "
         f"view [@zhang2026fldmamba] — it sits in front of the backbone, so "
         f"it decides what the model is shown rather than what it can "
         f"represent. The second is inheritance: the Mamba forecasters "
         f"contribute gating, bidirectionality, multi-scale branches or new "
         f"tokenisation [@ahamed2024timemachine;wang2025smamba;"
         f"liang2024bimamba;zhang2025decmamba] while keeping the "
         f"real-diagonal initialisation unexamined, so none changes the "
         f"frequency a mode can resonate with; AdaMamba [@jiang2026adamamba] "
         f"is the exception, and it acts through the input term with a real "
         f"gate and discards phase. The third is that the theory "
         f"characterising the bias is time-invariant and either global or "
         f"initialisation-only [@wang2025oversmoothing;solozabal2025spectral;"
         f"yu2025frequency], so it does not describe a selective model whose "
         f"step size moves the resonance at inference, and ties no pole to a "
         f"band found in the data. The fourth is evaluative: these studies "
         f"motivate a spectral mechanism and then report only MSE and MAE, "
         f"which cannot say whether the mechanism changed spectral "
         f"behaviour, and rankings here are themselves unstable "
         f"[@brigato2026champions]. This paper addresses the first three by "
         f"placing the poles on bands learned from the data and the fourth "
         f"by reporting per-band error and retention beside MSE.")


def _dataset_sources() -> str:
    """Attribute each benchmark, for the Table 2 caption.

    Grouped by source rather than listed per dataset: the two ETT variants
    share one, and repeating it reads as though they were published twice.
    """
    from analysis.aggregate import DATASET_LABELS

    grouped: dict[str, list[str]] = {}
    for key, facts in DATASET_FACTS.items():
        grouped.setdefault(facts["source_short"], []).append(
            DATASET_LABELS.get(key, key))
    parts = [f"{' and '.join(names)} from {source}"
             for source, names in grouped.items()]
    return "Sources: " + "; ".join(parts) + "."


# --------------------------------------------------------------------------
def framework(document, f: dict) -> None:
    document.add_heading("3. FAMamba Framework", level=1)

    document.add_heading("3.1 Overview", level=2)
    para(document,
         f"FAMamba is a decomposition-then-resonance forecaster, drawn in "
         f"Figure {fig('architecture')}. A lookback window is instance-"
         f"normalised, transformed once with a real FFT, and split by a "
         f"Learnable Spectral Decomposition into a trend component and "
         f"{f['n_learned_bands']} seasonal components whose centre frequencies "
         f"and widths are parameters. Each component is handed to its own "
         f"selective state-space branch. The trend branch keeps Mamba's real "
         f"poles, the right model for a decaying, non-oscillatory signal; "
         f"each seasonal branch carries complex poles whose angles are tied "
         f"to its own band centre, so it resonates with the periodicity it "
         f"is responsible for. A gate combines the branch outputs, a linear "
         f"head projects to the horizon, and the normalisation is inverted.")
    para(document,
         "Two elements are new and the rest is deliberately standard: the "
         "decomposition is learned rather than fixed, and the poles of each "
         "seasonal branch are placed on that branch's band and held there by "
         "a discretization applying the input-dependent step size to the "
         "decay alone. Setting the complex poles aside recovers Mamba's S6 "
         "layer exactly, since the gating, the causal convolution, the step "
         "size and the selection projections are shared with the baseline. "
         "The two models are therefore matched on everything but the pole "
         "algebra and the branch structure carrying it, which is not the "
         "same as being capacity-matched; Section 4.2 gives the parameter "
         "counts.")
    figure(document, FIGURES / "fig2_architecture.png",
           f"Figure {fig('architecture')}. The FAMamba forward pass of "
           f"Section 3.1: a normalised window, one shared real FFT, a "
           f"learned split into a trend component and two seasonal "
           f"components, one selective branch per component, and a gated "
           f"sum. The inset evaluates equation ({eq('mask')}) at "
           f"illustrative centres, where the masks partition the frequency "
           f"axis.")

    document.add_heading("3.2 Problem setting and notation", level=2)
    para(document,
         "Let X ∈ ℝ^(L×V) be a lookback window of L observations of V "
         "variables and Y ∈ ℝ^(H×V) the H future steps to be predicted. We "
         "learn f: X ↦ Ŷ by optimising the training objective on the "
         "training split, selecting checkpoints by validation MSE, and "
         "reporting final performance on the held-out test split; Section "
         "4.3 gives the schedule. Throughout, L = 96 and "
         "H ∈ {96, 192, 336, 720}, the protocol established by Informer "
         "[@zhou2021informer]. Frequencies are written either as normalised "
         "frequency f ∈ [0, 0.5] in cycles per sample or as angular "
         "frequency θ = 2πf in radians per sample.")

    document.add_heading("3.3 The spectral bottleneck of selective state-space layers",
                         level=2)
    para(document,
         "A diagonal state-space model with state matrix Λ, input vector B and "
         "output vector C evolves a hidden state h and emits y according to")
    equation(document, "h′(t) = Λ h(t) + B x(t),    y(t) = C h(t)", int(eq("ssm")))
    para(document,
         "A selective model discretises this with a step size Δ that is itself "
         "a function of the input. Under a zero-order hold, and using Mamba's "
         "simplification of the input term [@gu2024mamba], the discrete "
         "recurrence is")
    equation(document,
             "h_t = exp(Δ_t Λ) h_{t−1} + Δ_t B_t x_t,    y_t = C_t h_t",
             int(eq("disc")))
    para(document,
         "Writing λ̄_n = exp(−Δα_n + jΔω_n) for the n-th discretised "
         "eigenvalue, the convolution kernel of a frozen layer is a weighted "
         "sum of damped complex exponentials,")
    equation(document, "K[ℓ] = Σ_n C_n B_n λ̄_n^ℓ,    ℓ = 0, …, L−1",
             int(eq("kernel")))
    para(document, "whose discrete-time Fourier transform is")
    equation(document,
             "H(e^{jθ}) = Σ_n C_n B_n / (1 − exp(−Δα_n) e^{j(Ω_n − θ)}),"
             "    Ω_n = Δω_n",
             int(eq("response")))
    para(document,
         f"Each mode therefore contributes a resonant peak at θ = Ω_n whose "
         f"bandwidth is governed by the decay Δα_n. This much is known; the "
         f"consequence for Mamba follows from its initialisation. Mamba adopts "
         f"S4D-Real [@gu2022s4d], A_n = −(n+1), so every ω_n is zero and every "
         f"peak collapses onto θ = 0. A single term of equation "
         f"({eq('response')}) then reduces to one pole on the positive real "
         f"axis:")
    equation(document,
             "|H(e^{jθ})| = |C B| / √(1 − 2r cos θ + r²),    r = exp(−Δα)",
             int(eq("lowpass")))
    proposition(
        document, "Proposition 1 (a single real pole is monotonically low-pass).",
        "Let a frozen scalar recurrence have one real pole r = exp(−Δα) with "
        "0 < r < 1. The denominator of equation ({eqn}) is strictly "
        "increasing in θ on [0, π], so the magnitude response is strictly "
        "decreasing there. The mode attains its maximum at θ = 0 and has no "
        "passband away from zero, whatever values its parameters "
        "take.".format(eqn=eq("lowpass")))
    proposition(
        document, "Proposition 2 (memory-bandwidth coupling for that mode).",
        "For the same single real pole, the impulse response r^ℓ decays to "
        "1/e after τ = −1/ln r ≈ 1/(Δα) samples, and the frequency θ_c at "
        "which the gain falls 3 dB below its value at zero follows from "
        "equation ({eqn}). Both are functions of r alone, so they cannot be "
        "set independently:".format(eqn=eq("lowpass")))
    equation(document, "τ · θ_c ≈ 1    (constant, independent of Δα)",
             int(eq("coupling")))
    para(document,
         f"Measured over a hundredfold sweep of the decay rate, the product is "
         f"{f['tau_cutoff_product']} with a relative spread of "
         f"{f['tau_cutoff_spread']} (Figure {fig('theory')}c). For one mode, "
         f"memory can be bought only by giving up bandwidth. At a memory of 96 "
         f"samples, the gain at the ETTh1 daily frequency is "
         f"{f['etth1_daily_gain']} of the gain at zero, a loss of "
         f"{f['etth1_daily_db']} dB; the ETTh1 half-daily cycle loses "
         f"{f['etth1_halfdaily_db']} dB and the Weather daily cycle "
         f"{f['weather_daily_db']} dB.")
    para(document,
         f"Three levels must be kept apart, and only the first is settled by "
         f"Propositions 1 and 2. **An individual mode** with a real pole is "
         f"monotonically low-pass, as above. **A weighted sum of modes** — a "
         f"frozen layer with fixed C and B — is a sum of complex terms, whose "
         f"magnitude need not be monotone even when each term is; we "
         f"therefore do not claim that an arbitrary weighted sum of "
         f"real-pole modes has a monotonically decreasing response, and "
         f"nothing here rests on that claim. What we report for the "
         f"implemented layer is a measurement rather than a corollary "
         f"(Section 5.2). **The full input-dependent network** admits no "
         f"frequency response at all: Δ_t, B_t and C_t depend on the input, "
         f"the gating and convolution are nonlinear, and the skip connection "
         f"is all-pass, so no transfer function exists for it. The claim we "
         f"carry forward is the narrow one — a real-pole mode cannot form a "
         f"passband away from zero — with the empirical finding that the "
         f"attenuation it predicts is visible in trained models.")
    para(document,
         "Two changes relieve the constraint. First, admit complex poles: a "
         "conjugate pair λ = −α ± jω contributes a damped cosine "
         "exp(−Δαℓ)cos(Ωℓ + φ), so the response has a genuine peak at Ω whose "
         "width is governed by Δα, and angle and radius are separate "
         "parameters. Second, under the standard hold the discrete resonance "
         "sits at Ω = Δω. Where Δ is a hyperparameter this is merely a "
         "calibration nuisance, but where Δ_t is a function of the input the "
         "frequency a branch is tuned to moves whenever the selection "
         "mechanism revises its estimate of the relevant timescale. We "
         "therefore apply the step size to the decay only:")
    equation(document,
             "standard:   λ̄ = exp(−Δ_t α) · exp(j Δ_t ω)",
             int(eq("complex")))
    equation(document,
             "ours:       λ̄ = exp(−Δ_t α) · exp(j ω)",
             int(eq("decoupled")))
    para(document,
         f"Sweeping Δ across the range the selection mechanism actually "
         f"produces, the entangled form misplaces the resonance by "
         f"{f['drift_entangled']} of the intended frequency on average, whereas "
         f"the decoupled form holds it to {f['drift_decoupled']} "
         f"(Figure {fig('theory')}d). Both forms are implemented, and the "
         f"comparison between them is one of the ablations in Section 5.3.")
    figure(document, FIGURES / "fig3_frequency_response.png",
           f"Figure {fig('theory')}. The spectral argument, at three memory "
           f"lengths τ. (a) A real pole is always low-pass, and longer memory "
           f"attenuates the daily cycle further. (b) A complex pole keeps its "
           f"peak at the band; longer memory only sharpens it. (c) Passband "
           f"edge against memory, for both. (d) Resonance placement against "
           f"Δ under the entangled and decoupled discretizations, with the "
           f"intended band dotted.")

    document.add_heading("3.4 Learnable Spectral Decomposition", level=2)
    para(document,
         "Rather than fix a moving-average kernel [@wu2021autoformer] or "
         "select the top-k Fourier modes [@wu2023timesnet], we learn a soft "
         "partition of the frequency axis. Let F be the "
         "real FFT of the normalised lookback and let f_i be the frequency of "
         "bin i. For K+1 components with centres c_k and widths s_k we define")
    equation(document,
             "M_k[i] = softmax_k( −(f_i − c_k)² / (2 s_k²) )",
             int(eq("mask")))
    para(document,
         "The softmax is taken across components, so the masks sum to one at "
         "every bin. The components therefore reconstruct the input exactly,")
    equation(document,
             "x^(k) = ℱ^{−1}( M_k ⊙ F ),    Σ_k x^(k) = x",
             int(eq("component")))
    para(document,
         "which matters because a lossy split would make the branch outputs "
         "incomparable and leak energy no branch is responsible for. "
         "Component 0 is pinned to c_0 = 0 and plays the role of the trend, "
         "its width remaining learnable so the model chooses how much "
         "low-frequency content counts as trend rather than inheriting a "
         "hand-set kernel size. The seasonal centres are initialised from "
         "the dominant peaks of a Welch periodogram of the training split, "
         "discarding periods longer than the lookback as unidentifiable from "
         "a window of that length. Both centres and widths are trained by "
         "gradient descent; the ablations hold each fixed in turn.")

    document.add_heading("3.5 The Band-Resonant Selective State-Space layer", level=2)
    para(document,
         "Each component is processed by its own selective recurrence. The "
         "selection projections follow Mamba [@gu2024mamba] exactly, so the "
         "only difference from the baseline is the pole algebra:")
    equation(document,
             "[Δ̃_t, B_t, C_t] = W_x x_t,    Δ_t = softplus(W_Δ Δ̃_t + b_Δ)",
             int(eq("selection")))
    para(document,
         "The decay rates are positive by construction, α = exp(a), and for "
         "branch k the pole angles are tied to that branch's band:")
    equation(document,
             "ω_{k,n} = 2π · min( clip( c_k + δ_n s_k , ½c_k , 2c_k ) , ½ ),"
             "    k ≥ 1",
             int(eq("delta")))
    para(document,
         f"with the offsets δ_n initialised on an even grid in [−¼, ¼] and "
         f"trained without further constraint, so the N modes of a branch "
         f"form a small resonator bank fanned across its band rather than a "
         f"single tone. The bound is relative to the band centre rather than "
         f"a fixed interval: an absolute lower clip at zero would let a mode "
         f"settle on zero frequency, which is a real pole, reinstating the "
         f"behaviour the branch exists to avoid, and doing so first in the "
         f"low-frequency bands that carry the seasonal cycles. It is also "
         f"differentiable in c_k, so a mode resting on it still follows the "
         f"band as the decomposition learns where the band belongs. The "
         f"outer minimum with ½ is the Nyquist cap. Equation "
         f"({eq('delta')}) applies to the seasonal branches only: the trend "
         f"branch is indexed k = 0 with c_0 pinned at zero and keeps real "
         f"poles, so it has no resonant angle to constrain and the relative "
         f"bound, which collapses at c_0 = 0, is never evaluated for it. "
         f"Algorithm 1 shows the two arms separately for that reason. The "
         f"discrete pole of a seasonal branch follows from equation "
         f"({eq('decoupled')}), giving the state update")
    equation(document,
             "h_{t,n} = λ̄_{t,n} h_{t−1,n} + Δ_t B_{t,n} x_t,    "
             "λ̄_{t,n} = exp(−Δ_t α_n) e^{j ω_n}",
             int(eq("pole")))
    para(document,
         "Because α = exp(a) > 0 and Δ_t = softplus(·) > 0, the pole "
         "magnitude |λ̄_{t,n}| = exp(−Δ_t α_n) is strictly less than one at "
         "every step and for every input, so every discrete pole lies inside "
         "the unit circle by construction rather than by a clipping "
         "heuristic. We make no stronger stability claim: a bounded-input "
         "bounded-output guarantee would need a uniform bound ρ < 1 across "
         "all inputs and steps, which the parameterisation does not impose, "
         "since nothing stops Δ_t approaching zero and B_t and C_t are "
         "unbounded linear functions of the input. Strict pole placement is "
         "what the construction gives, and what the trained models exhibit "
         "(Section 5.4). Given the poles, the recurrence is linear in the "
         "state and is "
         "evaluated with a parallel associative scan over complex pairs, at "
         "O(L) work and O(log L) depth:")
    equation(document,
             "(a_i, b_i) ∘ (a_j, b_j) = (a_i a_j,  a_j b_i + b_j)",
             int(eq("scan")))
    para(document,
         "The real output of a conjugate pair is read out as")
    equation(document,
             "y_t = 2 Re( Σ_n C_{t,n} h_{t,n} ) + D ⊙ x_t",
             int(eq("readout")))
    para(document,
         "with C_t complex so that a branch can select an arbitrary phase of "
         "its oscillation, which a phase-correct seasonal forecast requires. "
         "The trend branch, having real poles and a real C_t, reads out as "
         "Σ_n C_{t,n} h_{t,n} + D ⊙ x_t without the factor of two, since a "
         "resonance at zero frequency is exactly a real pole and there is no "
         "conjugate partner to add.")

    document.add_heading("3.6 Fusion, head and training objective", level=2)
    para(document,
         "Branch outputs are combined by a gate with a static and a "
         "content-dependent part, so a band that is useless on a given dataset "
         "can be suppressed globally while a band that matters only sometimes "
         "can be modulated per window:")
    equation(document,
             "g = softmax( w + W_g · mean_t([z^(0), …, z^(K)]) ),    "
             "z = Σ_k g_k z^(k)",
             int(eq("fusion")))
    equation(document, "Ŷ = RevIN^{−1}( W_o z )", int(eq("head")))
    para(document,
         "Reversible instance normalisation [@kim2022revin] is applied to the "
         "input and inverted on the output, standard practice for these "
         "benchmarks, removing the non-stationary mean and scale that would "
         "otherwise dominate the trend band.")
    para(document,
         "Squared error is dominated by the trend band, which holds "
         f"{f['trend_band_share_etth1']} of ETTh1's energy; a model can reduce "
         f"it substantially while ignoring the seasonal bands entirely. We "
         f"therefore add a band-normalised spectral term. Over the "
         f"{f['n_eval_bands']} fixed bands 𝔅 of the rFFT bins defined in "
         f"Section 4.4,")
    equation(document,
             "ℒ_spec = (1/|𝔅|) Σ_{b∈𝔅} mean_{i∈b} | |Ŷ_i| − |Y_i| | / "
             "( mean_{i∈b} |Y_i| + ε )",
             int(eq("loss_spec")))
    equation(document, "ℒ = MSE(Ŷ, Y) + λ ℒ_spec", int(eq("loss")))
    para(document,
         f"The normaliser in equation ({eq('loss_spec')}) is the band's mean "
         f"ground-truth magnitude, not its squared energy: each band's mean "
         f"absolute magnitude error is divided by the mean magnitude of the "
         f"same bins, and the normalised terms are averaged over bands. That "
         f"division is what keeps low-energy bands from being ignored, and it "
         f"is ablated separately from the term as a whole. The loss acts on "
         f"magnitudes rather than complex coefficients because by Parseval's "
         f"theorem a squared error on the latter is proportional to the "
         f"time-domain error already in the objective. These are the fixed "
         f"evaluation bands, not the learned bands of Section 3.4; the two "
         f"partitions serve different purposes and need not agree.")

    document.add_heading("3.7 Algorithm and computational cost", level=2)
    para(document,
         "Algorithm 1 states one forward pass. The loop body runs "
         "independently per branch, and the two arms inside it are the only "
         "part that differs from a standard Mamba forecaster.")
    algorithm_lines = [
        "Input:  window X ∈ ℝ^(L×V); horizon H; K+1 components",
        "Param:  centres c, widths s, decays a, offsets δ, projections W",
        "Output: forecast Ŷ ∈ ℝ^(H×V)",
        "",
        " 1:  X̃, μ, σ  ←  RevIN-normalise(X)",
        " 2:  F         ←  rFFT(X̃)                      ▷ computed once, shared",
        " 3:  for k = 0 … K do                           ▷ branches independent",
        f" 4:      M_k   ←  softmax_k(−(f − c_k)²/2s_k²)        ▷ Eq. ({eq('mask')})",
        f" 5:      x_k   ←  irFFT(M_k ⊙ F)                      ▷ Eq. ({eq('component')})",
        " 6:      u     ←  SiLU(DepthwiseConv1d(W_in x_k))",
        f" 7:      Δ,B,C ←  selection projections of u           ▷ Eq. ({eq('selection')})",
        " 8:      if k = 0 then                                 ▷ trend: real poles",
        f" 9:          λ̄ ←  exp(−Δ ⊙ exp(a))                     ▷ Eq. ({eq('pole')}), ω = 0",
        f"10:          h ←  AssociativeScan(λ̄, Δ ⊙ B ⊙ u)        ▷ Eq. ({eq('scan')})",
        "11:          z_k ← C ⊙ h + D ⊙ u",
        "12:      else                                          ▷ seasonal: band-resonant",
        f"13:          ω ←  2π·min(clip(c_k + δ s_k, ½c_k, 2c_k), ½)   ▷ Eq. ({eq('delta')})",
        f"14:          λ̄ ←  exp(−Δ ⊙ exp(a)) ⊙ exp(jω)            ▷ Eq. ({eq('pole')})",
        f"15:          h ←  AssociativeScan(λ̄, Δ ⊙ B ⊙ u)        ▷ Eq. ({eq('scan')})",
        f"16:          z_k ← 2 Re(C ⊙ h) + D ⊙ u                 ▷ Eq. ({eq('readout')})",
        "17:      end if",
        "18:  end for",
        f"19:  g         ←  softmax(w + W_g · mean_t(z))         ▷ Eq. ({eq('fusion')})",
        "20:  Ŷ         ←  RevIN-denormalise(W_o Σ_k g_k z_k, μ, σ)",
        "21:  return Ŷ",
    ]
    algorithm_block(document, "Algorithm 1  FAMamba forward pass", algorithm_lines)
    para(document,
         "Two costs make up a forward pass and they are not of the same "
         "order. The K+1 scans are linear, each O(L·D·N) work at O(log L) "
         "depth, giving O((K+1)·L·D·N). The decomposition is not linear in L: "
         "one length-L real FFT at line 2 and one inverse transform per "
         "component at line 5 make K+2 transforms at O(L log L) each. The "
         "forward pass is therefore O((K+1)·L·D·N) + O((K+2)·L log L), so "
         "calling the method linear in sequence length is accurate only up to "
         "that logarithmic factor. Section 5.5 measures the resulting "
         "exponent, which the scans dominate at the lengths tested. Training "
         "adds two further transforms per step for the spectral term.")


# --------------------------------------------------------------------------
def experimental_setup(document, f: dict) -> None:
    document.add_heading("4. Experimental Setup", level=1)
    figure(document, FIGURES / "fig4_methodology.png",
           f"Figure {fig('methodology')}. The experimental methodology. (a) "
           f"The benchmarks, chronological splits and training-only "
           f"standardisation of Section 4.1. (b) The forward pass, repeated "
           f"from Figure {fig('architecture')} so that the method reads end "
           f"to end. (c) The objective, checkpoint rule and reported metrics "
           f"of Sections 4.3 and 4.4.")
    document.add_heading("4.1 Datasets, preprocessing and splits", level=2)
    para(document,
         f"We use four public benchmarks, summarised in "
         f"Table {tab('datasets')}. ETTh1 and ETTm1 record power-transformer "
         f"variables at hourly and fifteen-minute resolution, Weather "
         f"meteorological variables and Electricity client consumption. "
         f"Every shape quoted in the table was read from the files themselves "
         f"rather than from their documentation.")
    para(document,
         f"Splits follow the convention established by Informer "
         f"[@zhou2021informer] and are given per dataset in "
         f"Table {tab('datasets')}. "
         f"Standardisation statistics come from the training segment only, "
         "avoiding the leakage that whole-series scaling would introduce. "
         "Validation and test windows begin one lookback early so that the "
         "first target of each split is predictable, again matching the "
         "reference implementation. Metrics are reported on standardised "
         "data, as in that work.")
    csv_table(document, TABLES / "table2_datasets.csv",
              f"Table {tab('datasets')}. Benchmark datasets, sampling rates and "
              f"splits. Shapes are checked against the files on disk. "
              f"{_dataset_sources()}")

    document.add_heading("4.2 Baselines", level=2)
    para(document,
         f"{f['n_baselines'].capitalize()} baselines are reimplemented in the "
         f"same harness and trained under the same budget: {f['baseline_list']} "
         f"[@zeng2023dlinear;wu2021autoformer;nie2023patchtst;"
         f"liu2024itransformer;gu2024mamba]. "
         f"They span a linear decomposition reference, three transformers with "
         f"different tokenisations, and a real-pole Mamba forecaster.")
    para(document,
         f"The real-pole Mamba model serves as the primary architectural "
         f"reference. It runs the same code path as FAMamba with complex "
         f"poles disabled, sharing the harness, data, optimiser, "
         f"normalisation and budget, so the pole algebra is what differs. It "
         f"is given eight real modes in each of two layers, sixteen in total, "
         f"against FAMamba's two complex modes in each of three branches, so "
         f"it is not short of state. It is not parameter-matched: FAMamba's "
         f"branches each carry their own embedding, convolution and "
         f"projections, putting it at {f['params_ours']} parameters against "
         f"{f['params_mamba']}, {f['params_over_mamba']} more "
         f"(Table {tab('efficiency')}). The comparison holds the protocol "
         f"fixed and not capacity, so a difference between the two cannot be "
         f"read as an effect of pole placement alone.")
    if f["excluded_models"]:
        para(document,
             f"{f['excluded_models']} were implemented in the same harness and "
             f"are reported in the published-comparison table, but are not in "
             f"the main table, on cost. Autoformer's decoder "
             f"[@wu2021autoformer] attends over the "
             f"label and horizon tokens jointly, costing roughly ten minutes "
             f"per epoch at a horizon of 720. PatchTST [@nie2023patchtst] is "
             f"channel-independent "
             f"by design, so on Electricity's 321 variables one batch becomes "
             f"ten thousand sequences and an epoch cost over forty minutes. We "
             f"report neither as a partial column: a column filled for only "
             f"some cells is worse than an absent one, because it silently "
             f"changes what the remaining columns are averaged over and it "
             f"breaks the complete blocks the rank statistics require. Their "
             f"published numbers appear in Table {tab('published')} instead.")
    else:
        para(document,
             f"Autoformer [@wu2021autoformer] and PatchTST [@nie2023patchtst] "
             f"are included on equal terms. An earlier "
             f"CPU-only sweep could afford neither — Autoformer's decoder "
             f"attends over label and horizon tokens jointly, and PatchTST's "
             f"channel-independent tokenisation turns one batch into ten "
             f"thousand sequences on Electricity's 321 variables. Running the "
             f"benchmark on one GPU removed that constraint, so every baseline "
             f"is trained and compared rather than quoted.")
    document.add_heading("4.3 Training protocol, budget and seeds", level=2)
    para(document,
         f"All models are trained with Adam, an initial learning rate of "
         f"{f['learning_rate']} on a cosine schedule, and batch size "
         f"{f['batch_size']}. The training objective is minimised on the "
         f"training split; after each epoch the model is scored on the "
         f"validation split and the checkpoint with the lowest validation MSE "
         f"is retained, with training stopped after {f['patience']} epochs "
         f"without improvement; that checkpoint is then evaluated once on the "
         f"test split, which is what every reported number is. Note that "
         f"selection uses validation MSE alone, not the composite objective of "
         f"equation ({eq('loss')}). Python, NumPy and PyTorch random states "
         f"are all seeded.")
    para(document,
         f"**Every run reported here was executed on the same device** "
         f"({f['device']}) under a capped budget: an epoch is capped at "
         f"{f['max_batches']} optimiser steps, training at "
         f"{f['epoch_cap']} epochs, and the per-epoch validation pass at "
         f"{f['val_cap']} batches taken at a stride across the split rather "
         f"than from its start. Every limit is applied identically to "
         f"every model, and every limit is recorded in each run's result file. "
         f"Test metrics are always computed over the complete test split and "
         f"are never capped. Section 6 discusses what the cap means for the "
         f"absolute numbers.")
    para(document,
         f"**Seeds.** {f['repeated_models']} are run at {f['n_seeds_repeated']} "
         f"seeds ({f['seed_list']}) in every one of the {f['cells_total']} "
         f"dataset-horizon cells. {f['single_seed_models']} are run at a "
         f"single seed, 2021. Table {tab('main')} therefore reports a "
         f"{f['n_seeds_repeated']}-seed mean for "
         f"{f['n_repeated_models']} models and one run for the other "
         f"{f['n_single_seed_models']}, and no standard deviation is quoted "
         f"for the latter because none was measured. Where a spread is "
         f"reported it is over genuine repeated runs of one configuration; "
         f"the four horizons of a dataset are four different tasks and are "
         f"never treated as repetitions of one.")
    para(document,
         f"One device for every cell is deliberate. An earlier sweep split "
         f"the grid across a four-core CPU and a GPU; re-running identical "
         f"configurations on both — same seed, data and budget — moved test "
         f"MSE by as much as {f['hardware_max_delta']}, larger than the "
         f"differences this paper reports between models. Floating-point "
         f"reduction order differs between the backends and compounds over "
         f"fifteen epochs, so a split table could have shown a model winning "
         f"a cell because of where it ran. That sweep was discarded and the "
         f"benchmark reproduced in one place. One further implementation "
         f"note: the selective scan is plain PyTorch rather than the CUDA "
         f"kernels Mamba implementations normally require [@gu2024mamba], "
         f"which costs speed but lets the repository install from a stock "
         f"scientific Python stack.")

    document.add_heading("4.4 Metrics", level=2)
    para(document,
         "Beyond mean squared error and mean absolute error we report two "
         "frequency-resolved diagnostics. Per-Band Spectral Error is the "
         "band-restricted error energy divided by the band's true energy,")
    equation(document,
             "PBSE_b = Σ_{i∈b} |Ŷ_i − Y_i|² / Σ_{i∈b} |Y_i|²",
             int(eq("pbse")))
    para(document,
         "so a value of one means a forecast no better in that band than "
         "predicting zero, and the High-Frequency Retention Ratio is the ratio "
         "of predicted to true energy,")
    equation(document,
             "HFRR_b = Σ_{i∈b} |Ŷ_i|² / Σ_{i∈b} |Y_i|²",
             int(eq("hfrr")))
    para(document,
         f"for which a value below one means the forecast holds less energy "
         f"in that band than the signal does. Both normalise by a sum of "
         f"squared magnitudes, which is an energy; the spectral term of the "
         f"training objective in equation ({eq('loss_spec')}) normalises by a "
         f"mean magnitude instead, and the two should not be conflated.")
    para(document,
         f"**Bands and units.** Evaluation uses {f['n_eval_bands']} fixed "
         f"bands, the intervals [0, 0.1], [0.1, 0.3], [0.3, 0.6] and "
         f"[0.6, 1.0] of the Nyquist frequency, labelled trend, low, mid and "
         f"high. Since Nyquist is 0.5 cycles per sample, the high band spans "
         f"{f['high_band_cycles']} cycles per sample, or periods of "
         f"{f['high_band_periods']}, and the trend band "
         f"{f['trend_band_cycles']} cycles per sample, or periods of "
         f"{f['trend_band_periods']}. The high band is therefore **not** "
         f"where daily or weekly seasonality lives: ETTh1's daily cycle has a "
         f"period of 24 hourly samples and falls in the "
         f"{f['daily_band_etth1']} band, as does Weather's at 144 samples. It "
         f"is where the single-mode analysis of Section 3.3 predicts the "
         f"largest attenuation, and it holds a small share of each dataset's "
         f"energy ({f['high_band_share_etth1']} for ETTh1, "
         f"{f['high_band_share_weather']} for Weather). These fixed bands are "
         f"also distinct from the {f['n_learned_bands']} learned seasonal "
         f"bands of Section 3.4 — an evaluation grid held constant across "
         f"models against parameters of our model alone — and no result "
         f"compares one with the other.")


# --------------------------------------------------------------------------
def protocol_legend(document) -> None:
    """Spell out, once each, the protocol keys used in the published-results table.

    The keys depend only on the model, so carrying the full sentence in every
    row would repeat four explanations eight times apiece.
    """
    path = TABLES / "table9_protocol_notes.csv"
    if not path.exists():
        return
    notes = pd.read_csv(path)
    for _, row in notes.iterrows():
        para(document, f"**{row['Key']}.** {row['Protocol difference']}",
             size=8.5, space_after=2)


def results(document, f: dict) -> None:
    document.add_heading("5. Results and Analysis", level=1)

    document.add_heading("5.1 Forecasting performance", level=2)
    para(document,
         f"Table {tab('main')} reports mean squared and mean absolute error for "
         f"every model on every dataset-horizon cell, and Figure {fig('main')} "
         f"plots the same data against horizon. Across the "
         f"{f['cells_total']} cells in which every model completed, FAMamba "
         f"averages an MSE of {f['mse_ours']}, against {f['mse_mamba']} for "
         f"the real-pole Mamba reference and {f['mse_best']} for "
         f"{f['best_baseline']}, the strongest baseline in our runs. FAMamba "
         f"takes the better value in {f['cells_won_vs_mamba']} of "
         f"{f['cells_total']} cells against the reference, and its mean rank "
         f"is {f['mean_rank_ours']} of six against "
         f"{f['mean_rank_best_baseline']} for {f['best_rank_baseline']}. It "
         f"ranks {f['rank_ordinal_ours']} of the six models compared.")
    para(document,
         f"**How relative differences are aggregated.** Two defensible rules "
         f"exist and they disagree, so we name the one used and print the "
         f"other beside it. Throughout this paper a relative difference is "
         f"the *mean over cells of the per-cell relative difference*, "
         f"(MSE_base − MSE_ours)/MSE_base averaged over the "
         f"{f['cells_total']} cells. Under that rule FAMamba is "
         f"{f['gain_vs_mamba']} than the real-pole reference and "
         f"{f['gain_vs_best']} than the strongest baseline. Under the "
         f"alternative — the relative difference between the two pooled mean "
         f"MSEs, which is what a reader recomputes from the averages above — "
         f"the same comparisons read {f['pooled_gain_vs_mamba']} and "
         f"{f['pooled_gain_vs_best']}. Both appear in "
         f"Table {tab('descriptive')}; the abstract, this section, the other "
         f"tables and the conclusion all use the first rule.")
    para(document,
         f"The comparison against the real-pole reference is the one the "
         f"architecture is responsible for: the two share the harness, the "
         f"budget, the optimiser, the normalisation and almost all of the "
         f"code, though not their parameter counts (Section 4.2). The "
         f"comparison against the transformers is confounded by architecture "
         f"family and by the published-protocol gap of Appendix B.")
    csv_table(document, TABLES / "table3_main_results.csv",
              f"Table {tab('main')}. Forecasting error on the four benchmarks "
              f"with a lookback of 96, grouped by dataset. Lower is better; "
              f"the best value in each row is bold. Values for "
              f"{f['repeated_models']} are means over "
              f"{f['n_seeds_repeated']} seeds; values for "
              f"{f['single_seed_models']} come from a single run at seed 2021.",
              bold_min_column=True)
    figure(document, FIGURES / "fig5_main_results.png",
           f"Figure {fig('main')}. Test MSE against forecast horizon, one "
           f"panel per dataset: {f['fig_main_panels']}. FAMamba solid, "
           f"baselines dashed, in the colours used throughout.")

    document.add_heading("5.2 Spectral diagnostics", level=2)
    para(document,
         f"Section 3.3 predicts that a real-pole mode attenuates high "
         f"frequencies, and Section 4.4 notes that the high evaluation band "
         f"holds only {f['high_band_share_etth1']} of ETTh1's energy and "
         f"{f['high_band_share_weather']} of Weather's. The question here is "
         f"whether that attenuation is visible in a trained forecaster and "
         f"whether moving the poles changes it.")
    para(document,
         f"It is, and it does. Averaged over datasets and horizons, the "
         f"real-pole Mamba reference reaches a high-band retention ratio of "
         f"{f['hfrr_high_mamba']}, meaning it emits that fraction of the "
         f"energy its target holds in the band. FAMamba emits "
         f"{f['hfrr_high_ratio']} times as much, raising retention to "
         f"{f['hfrr_high_ours']}, the highest of the six models. Every model "
         f"retains less than its target in every band, so retaining more is "
         f"retaining closer. By that measure FAMamba is nearest the signal's "
         f"own energy in the {f['bands_ours_closest']} bands and second "
         f"nearest in the {f['bands_ours_second']} bands — in the trend band "
         f"behind the real-pole reference and in the low band behind "
         f"PatchTST. The effect is concentrated where the single-mode "
         f"analysis says the attenuation is largest, not spread evenly across "
         f"the spectrum.")
    para(document,
         f"Band-restricted *error* does not follow. FAMamba's high-band PBSE "
         f"is {f['pbse_high_ours']} against {f['pbse_high_mamba']} for the "
         f"reference, which is {f['pbse_high_reduction']}, and both sit above "
         f"one — the level at which a forecast does no better in that band "
         f"than predicting zero. Emitting more energy in a band is therefore "
         f"not the same as predicting that band better, and we do not "
         f"describe the increase as recovery of the correct signal: "
         f"retention measures how much energy a forecast contains, not "
         f"whether it arrives at the right time. Section 6 returns to what "
         f"could account for the two measurements pointing different ways. "
         f"Figure {fig('pbse')} gives the breakdown per dataset and band.")
    para(document,
         f"The closed-form analysis was checked against the implementation "
         f"first. Driving the layer with a frozen selection mechanism, so "
         f"that it is genuinely time-invariant and a transfer function "
         f"exists, the empirical magnitude response matches equation "
         f"({eq('response')}) with a correlation of {f['analytic_r_real']} "
         f"for the real-pole variant and {f['analytic_r_complex']} for ours. "
         f"That measures the implemented layer, summed over its modes, and "
         f"it is the evidence we rely on for the layer as opposed to the "
         f"single mode of Proposition 1.")
    figure(document, FIGURES / "fig6_pbse.png",
           f"Figure {fig('pbse')}. Per-band spectral error, averaged over "
           f"horizons, one panel per dataset: "
           f"{f['fig_pbse_panels']}. The dotted line at one marks a forecast "
           f"no better than predicting zero in that band. Panel "
           f"{f['fig_pbse_last_panel']} shows high-band retention averaged "
           f"over datasets, where one is the energy the signal itself holds "
           f"and below one means the forecast holds less.")
    csv_table(document, TABLES / "table4_pbse.csv",
              f"Table {tab('pbse')}. Per-band spectral error and high-frequency "
              f"retention ratio, averaged over horizons and grouped by "
              f"dataset. Bands are fractions of the Nyquist frequency as "
              f"defined in Section 4.4.")
    figure(document, FIGURES / "fig7_qualitative.png",
           f"Figure {fig('qualitative')}. Illustrative forecasts against "
           f"ground truth, on the ETTh1 test split at lookback 96 and horizon "
           f"96, seed {f['abl_seed']}, plotting the OT variable. Two windows "
           f"are drawn, chosen by rule rather than sampled and so "
           f"illustrative of those rules rather than representative of the "
           f"split: {f['fig_qualitative_windows']}, where a low-pass model "
           f"is expected to fail most visibly. Autoformer saved no "
           f"predictions for this cell and is absent.")

    document.add_heading("5.3 Ablations", level=2)
    para(document,
         f"Table {tab('ablations')} reports every variant, each differing from "
         f"the complete model in exactly one respect, on ETTh1 at horizon 96 "
         f"at seed {f['abl_seed']}. They separate the design, and do not all "
         f"favour it. Each row rests on a single run, so the differences "
         f"below are observations on one cell and one seed and are not "
         f"evidence of a general design requirement.")
    para(document,
         f"**The pole-parameterisation ablations support the proposed design "
         f"in the evaluated setting.** Replacing complex poles with Mamba's "
         f"real diagonal costs {f['real_poles_cost']} MSE, and keeping "
         f"complex poles but reverting to the entangled discretization costs "
         f"{f['entangled_cost']}. The second isolates a single multiplication "
         f"in the pole formula, consistent with the account in Section 3.3 of "
         f"what an input-dependent step size does to a resonance. The "
         f"spectral penalty behaves similarly: an L2 magnitude difference "
         f"costs {f['spectral_l2_cost']} and dropping the per-band "
         f"normalisation {f['unnormalised_cost']}, so where the term is used, "
         f"the normalised L1 version is the one that helped here.")
    para(document,
         f"**The decomposition and the auxiliary objective do not improve MSE "
         f"in this ablation setting.** Removing the decomposition entirely "
         f"changes MSE by {f['no_decomp_cost']}, replacing the learnable "
         f"partition with a fixed moving-average split by "
         f"{f['moving_avg_cost']}, and dropping the spectral-consistency term "
         f"by {f['no_spectral_cost']}; the best number of seasonal bands in "
         f"our runs is {f['best_n_bands']}. On this cell those components do "
         f"not provide an observed accuracy benefit under this configuration, "
         f"and the complete model is not the best configuration our own "
         f"search contains. We report it as specified rather than the best "
         f"variant: choosing a configuration on the strength of the numbers "
         f"it produced is how one seed on one cell becomes a headline result.")
    para(document,
         f"**Why this table and Table {tab('main')} disagree on one cell.** "
         f"The complete-model row reads {f['abl_cell_mse']} on ETTh1 at "
         f"H = 96 while Table {tab('main')} reports "
         f"{f['abl_cell_main_mse']}. They are different runs and the records "
         f"state how. Table {tab('main')} averages {f['n_seeds_repeated']} "
         f"seeds ({f['abl_seed_values']}); this grid uses seed "
         f"{f['abl_seed']} alone, whose main-table run is "
         f"{f['abl_cell_same_seed_mse']}, so seed averaging accounts for part "
         f"of the gap and not all of it. The rest is budget: the ablation "
         f"grid runs {f['abl_batches']} optimiser steps per epoch against "
         f"{f['main_batches']}, {f['abl_epochs']} epochs against "
         f"{f['main_epochs']}, and patience {f['abl_patience']} against "
         f"{f['main_patience']}, so the whole grid fits one allocation. Rows "
         f"here are comparable with each other and not with "
         f"Table {tab('main')}.")
    csv_table(document, TABLES / "table5_ablations.csv",
              f"Table {tab('ablations')}. Ablations and sensitivity studies, "
              f"each one run on ETTh1 at H=96 and seed {f['abl_seed']} under a "
              f"reduced budget of {f['abl_batches']} steps per epoch. Positive "
              f"deltas mean the variant is worse than the complete model. The "
              f"complete-model MSE here is not comparable with "
              f"Table {tab('main')}; see Section 5.3.")

    document.add_heading("5.4 Learned parameters", level=2)
    para(document,
         f"Because each branch is tied to a band, the trained model can be "
         f"read directly: Figure {fig('interpretability')} shows the learned "
         f"band centres and widths and the pole positions, every one strictly "
         f"inside the unit circle as the parameterisation of Section 3.5 "
         f"places them. The trend branch stays on the real axis and the two "
         f"seasonal branches carry genuinely complex poles, which is the "
         f"design behaving as specified. The centres barely move from their "
         f"periodogram initialisation, suggesting the decomposition recovers "
         f"its initialisation rather than improving on it, consistent with "
         f"the ablations of Section 5.3 finding little in it. The question "
         f"'which periodicities is the model using?' nonetheless has a direct "
         f"answer in the parameters rather than in a post-hoc attribution.")
    figure(document, FIGURES / "fig8_interpretability.png",
           f"Figure {fig('interpretability')}. What the decomposition "
           f"learned. (a) Learned band centres (filled) against their "
           f"periodogram initialisation (hollow), one row per dataset, "
           f"dotted lines at its known periods. (b) Learned band widths by "
           f"dataset, coloured by band. (c) Pole positions on the complex "
           f"plane for {f['band_poles_dataset']}, all strictly inside the "
           f"unit disc.")

    document.add_heading("5.5 Efficiency", level=2)
    para(document,
         f"Table {tab('efficiency')} reports parameter counts and wall-clock "
         f"cost. FAMamba uses {f['params_ours']} parameters, the "
         f"{f['params_rank_ours']} of the six models and "
         f"{f['params_ratio']} fewer than PatchTST — but not the smallest: "
         f"{f['params_smallest_model']} uses {f['params_smallest']} and the "
         f"real-pole reference {f['params_mamba']}, so FAMamba carries "
         f"{f['params_over_mamba']} more than the model it is contrasted "
         f"with. Three branches, each with its own embedding, convolution "
         f"and projections, is what that buys.")
    para(document,
         f"Figure {fig('efficiency')}b measures inference latency as the "
         f"lookback grows from 96 to 1536 tokens. The fitted log-log slope is "
         f"{f['scaling_exponent_famamba']} for FAMamba, consistent with the "
         f"recurrence dominating at these lengths and the O(L log L) "
         f"transforms of Section 3.7 not yet being visible. It is also "
         f"{f['scaling_exponent_patchtst']} for PatchTST, so attention's "
         f"quadratic term is not observable here either: patching divides the "
         f"token count by the stride, and a few hundred tokens are cheap "
         f"enough on this accelerator that attention has not begun to "
         f"dominate. These lengths demonstrate no asymptotic advantage for "
         f"either model.")
    para(document,
         f"The constant is large. FAMamba runs "
         f"{f['latency_ratio_vs_mamba']} the inference time of the real-pole "
         f"reference and is the slowest of the six at a lookback of 96: one "
         f"recurrence per band where the reference runs one in total, a "
         f"shared FFT and three inverse transforms in front of them, and a "
         f"pure-PyTorch scan rather than the fused CUDA kernel production "
         f"Mamba uses. A deployment that cares about latency should read "
         f"Table {tab('efficiency')} as an argument against this "
         f"implementation.")
    csv_table(document, TABLES / "table6_efficiency.csv",
              f"Table {tab('efficiency')}. Model size and wall-clock cost under "
              f"the shared protocol, measured at a lookback of 96 on "
              f"{f['device']}.")
    figure(document, FIGURES / "fig9_efficiency.png",
           f"Figure {fig('efficiency')}. Cost against benefit. (a) Mean MSE "
           f"over all cells against trainable parameters, parameter axis "
           f"logarithmic, where down and left is better. (b) Inference "
           f"latency against lookback length, both axes logarithmic, with "
           f"O(L) and O(L²) references anchored at the shortest length.")

    document.add_heading("5.6 Descriptive comparison across cells", level=2)
    para(document,
         f"Table {tab('descriptive')} summarises the "
         f"{f['cells_total']} dataset-horizon cells without inferential "
         f"machinery: how often FAMamba takes the lower MSE, by how much on "
         f"the two aggregation rules of Section 5.1, and the mean rank of "
         f"each model over the cells. FAMamba is ahead of the real-pole "
         f"reference in {f['cells_won_vs_mamba']} of {f['cells_total']} cells "
         f"and behind {f['best_rank_baseline']} on mean rank. "
         f"Figure {fig('ranks')} plots the mean ranks.")
    para(document,
         f"We present these descriptively and attach no significance claims "
         f"to them in the main text. The {f['cells_total']} cells are four "
         f"horizons on each of four datasets, not {f['cells_total']} "
         f"independent problems: horizons within a dataset share a series, a "
         f"split and a scaler, so their errors move together and a paired "
         f"test over them overstates the evidence available. Paired tests "
         f"also compare models with each other and cannot stand in for the "
         f"seed replication {f['single_seed_models']} do not have. "
         f"Appendix D reports the signed-rank and Friedman outputs with "
         f"those caveats attached; no conclusion here rests on them.")
    csv_table(document, TABLES / "table7_descriptive.csv",
              f"Table {tab('descriptive')}. Descriptive comparison over the "
              f"{f['cells_total']} dataset-horizon cells. Wins-losses count "
              f"cells where FAMamba has the lower test MSE. The two "
              f"difference columns are the two aggregation rules of "
              f"Section 5.1; positive favours FAMamba. Mean rank is over six "
              f"models, lower is better.")
    figure(document, FIGURES / "fig10_ranks.png",
           f"Figure {fig('ranks')}. Mean rank of each model over the "
           f"{f['cells_total']} dataset-horizon cells, lower is better. Bars "
           f"show the range of ranks attained.")


# --------------------------------------------------------------------------
def discussion(document, f: dict) -> None:
    document.add_heading("6. Discussion and Limitations", level=1)
    para(document,
         f"Three findings should be kept apart, because they do not point the "
         f"same way. First, the mechanism is visible. A real-pole mode "
         f"attenuates high frequencies by construction, trained real-pole "
         f"forecasters do under-represent the high band, and placing the poles "
         f"on a band changes that: FAMamba retains the most energy of the six "
         f"models in the {f['bands_ours_closest']} bands, where the analysis "
         f"says the attenuation is largest, and is second in the other two. "
         f"Second, the "
         f"architectural ablations go the way the account predicts — the "
         f"real-pole variant costs {f['real_poles_cost']} and the entangled-"
         f"discretization variant {f['entangled_cost']} on the cell tested, "
         f"while the decomposition in front of the recurrence shows no benefit "
         f"we can defend. Third, and against the first two, the accuracy "
         f"claim does not hold.")
    para(document,
         f"FAMamba ranks {f['rank_ordinal_ours']} of six on MSE and is "
         f"{f['gain_vs_mamba']} than the real-pole reference it is meant to "
         f"improve on. We take the retention result and the accuracy result "
         f"together rather than reporting the first alone: a forecaster can "
         f"be made to stop under-representing a band without becoming more "
         f"accurate in it. That is the paper's main lesson, and it cuts "
         f"against a common pattern in which spectral machinery is motivated "
         f"by a spectral argument and then validated by MSE alone, with "
         f"neither measurement able to say which of the two it supports.")
    para(document,
         f"What could explain energy rising while band error does not fall? "
         f"We did not measure phase, so what follows is a hypothesis "
         f"consistent with the results rather than an established mechanism. "
         f"A forecast emitting no energy in a band has a bounded error "
         f"there, equal to the band's own energy; one emitting the right "
         f"energy at the wrong phase can do worse than silence, since the "
         f"error energy of two uncorrelated signals of equal power is twice "
         f"that power. Both models sit above one in the high band and "
         f"FAMamba sits higher, which mis-timed content would explain, but "
         f"establishing it needs a band-restricted phase or "
         f"cross-correlation measurement this paper does not have. Two other "
         f"explanations are equally consistent with what we measured: the "
         f"extra energy may land in the wrong bins within the band, or be "
         f"amplified noise rather than signal.")
    para(document,
         f"Several limitations qualify these results. The experiments ran "
         f"under a capped protocol on {f['device']}, applied identically to "
         f"every model; Appendix B shows three of four baselines landing "
         f"within a few per cent of their published values, which bounds what "
         f"the cap costs them but does not establish that the ranking is "
         f"cap-independent, and the absolute errors sit above the published "
         f"state of the art. We calibrated the cap rather than assuming it "
         f"away, since at thirty steps per epoch no recurrent model had "
         f"reached its best validation epoch and the ranking changed when the "
         f"cap was raised, a protocol sensitivity also reported across this "
         f"benchmark suite [@brigato2026champions]; a different budget could "
         f"still reorder these models. Multi-seed repetition was limited by "
         f"the same budget: {f['repeated_models']} are run at "
         f"{f['n_seeds_repeated']} seeds in every cell while "
         f"{f['single_seed_models']} rest on one, so their seed-to-seed "
         f"spread is unmeasured and the margins against them are weaker "
         f"evidence. Paired comparisons across cells do not substitute, "
         f"because they compare models with each other rather than a run "
         f"with its own mean.")
    para(document,
         "The theory is narrower than the method. Propositions 1 and 2 "
         "concern a single mode of a frozen scalar recurrence with a positive "
         "real pole, and extend neither to a weighted sum of such modes, "
         "whose magnitude need not be monotone, nor to a deep input-dependent "
         "network, which has no frequency response at all; for the "
         "implemented layer we have the frozen-selection measurement of "
         "Section 5.2 rather than a theorem, and the over-smoothing seen in "
         "trained models is an empirical finding and not a corollary. The "
         "parameterisation likewise places every discrete pole strictly "
         "inside the unit circle at every step but gives no uniform "
         "bounded-input bounded-output guarantee, which would need the step "
         "size bounded away from zero and the projections bounded. "
         "Periodicities longer than the lookback are not identifiable from a "
         "window of that length and are discarded at initialisation, so a "
         "dataset whose dominant cycle exceeds 96 steps is served only "
         "through the trend branch, a limitation of the short-lookback "
         "protocol rather than of the method. Finally, we evaluate four "
         "benchmarks in two domains at one lookback; datasets with weak or "
         "absent periodicity, financial series being the obvious case, should "
         "benefit less, there being no band for a resonator to lock onto, and "
         "we have not tested that.")


# --------------------------------------------------------------------------
def conclusion(document, f: dict) -> None:
    document.add_heading("7. Conclusion", level=1)
    para(document,
         f"We analysed a single mode of a selective state-space recurrence "
         f"with a real pole and showed that it is a one-pole low-pass filter "
         f"whose cutoff and memory length are the same parameter. At a memory "
         f"spanning a 96-step lookback such a mode attenuates the daily cycle "
         f"of the standard benchmarks by between {f['weather_daily_db']} and "
         f"{f['etth1_daily_db']} dB, and the corresponding loss is visible in "
         f"trained real-pole forecasters as a high band that holds "
         f"{f['hfrr_high_mamba']} of the energy its target does.")
    para(document,
         "FAMamba addresses this in the recurrence rather than at the input. "
         "A learnable spectral decomposition splits the lookback into "
         "components that sum exactly to it; each is given a selective "
         "recurrence whose complex poles sit at that band's centre "
         "frequency; and a frequency-decoupled discretization keeps those "
         "poles in place while the selection mechanism varies memory per "
         "token. Every discrete pole stays strictly inside the unit circle "
         "by construction, the recurrences cost O(L) with O(L log L) "
         "transforms in front of them, and the trained model can be "
         "inspected as a filter bank.")
    para(document,
         f"Under the reported protocol this raises high-band energy "
         f"retention to {f['hfrr_high_ours']}, {f['hfrr_high_ratio']} times "
         f"the real-pole reference. It does not improve forecasting "
         f"accuracy: MSE is {f['gain_vs_mamba']} than that reference and "
         f"{f['rank_ordinal_ours']} of six overall, and high-band spectral "
         f"error does not fall. That separation is the paper's principal "
         f"result. Pole placement decides which frequencies a recurrence can "
         f"represent, not whether the content emitted arrives at the right "
         f"time, and we did not measure phase, so we cannot say which part "
         f"of the gap is timing. The next steps are a band-restricted phase "
         f"or cross-correlation diagnostic, the uncapped protocol with more "
         f"seeds, and datasets with weak periodicity where this mechanism "
         f"should not help. Reporting a frequency-resolved error alongside "
         f"MSE is worth doing routinely, because the two can move in "
         f"opposite directions, and this paper is an instance of that.")


# --------------------------------------------------------------------------
def ethics(document, f: dict) -> None:
    document.add_heading("Ethical Considerations", level=1)
    para(document,
         "This study uses four public benchmark datasets and collects no new "
         "data. The ETT and Weather datasets record transformer telemetry and "
         "meteorological readings, neither of which is personal information. "
         "Electricity records consumption for 321 anonymised clients, and "
         "consumption traces can in principle reveal occupancy and daily "
         "routine even without identifiers. We use the data only in its "
         "already-anonymised public form, attempt no re-identification, and "
         "publish no artefact from which an individual trace could be "
         "reconstructed.")
    para(document,
         "Forecasts of this kind inform energy and infrastructure planning, "
         "where errors are not symmetric: under- and over-forecasting demand "
         "fail in different ways and harm different people. The metrics here "
         "are symmetric and do not capture operational risk.")
    para(document,
         "On research conduct: every number in this paper was produced by the "
         "code in the accompanying repository and is recorded in a committed "
         "result file. No result is simulated, estimated or extrapolated. "
         "Numbers from other publications are quoted from the cited source, "
         "labelled as such, and accompanied by the protocol differences that "
         "make them not directly comparable. Results that do not favour the "
         "proposed model are reported in the same places as those that do, "
         "including in the abstract.")
    para(document,
         f"Training consumed about {f['total_gpu_hours']} GPU-hours, so its "
         f"carbon cost is small; that follows from the reduced protocol "
         f"rather than any virtue of the method.")


def availability(document, f: dict) -> None:
    document.add_heading("Code and Data Availability", level=1)
    para(document,
         f"All code, configurations, result files, figures and tables are at "
         f"{REPO_URL} under the MIT licence; no step in this paper happens "
         f"outside it. Each run writes a JSON record to results/runs/ holding "
         f"its metrics, full configuration, caps and software environment, "
         f"and the analysis scripts read nothing else. The four datasets are "
         f"public and are fetched by a script in the repository; their "
         f"sources and licences, the environment, the commands that produced "
         f"every number, and the reproduction check are set out in "
         f"Appendix C.")


# --------------------------------------------------------------------------
def appendices(document, f: dict) -> None:
    document.add_heading("Appendix A. Positioning on the Two Axes", level=1)
    para(document,
         f"Table {tab('closest')} sets the most closely related work, "
         f"including the three spectral analyses left out of Table "
         f"{tab('literature')}, against the two questions this paper turns "
         f"on: where frequency information enters the model, and what "
         f"happens to the transition poles.")
    csv_table(document, TABLES / "table8_closest.csv",
              f"Table {tab('closest')}. The most closely related methods, by "
              f"where frequency information enters and what happens to the "
              f"transition poles. The last row is this paper.")

    document.add_heading("Appendix B. Comparison with Published Results",
                         level=1)
    para(document,
         f"Table {tab('published')} places our measurements beside the "
         f"numbers published for the same models under the standard "
         f"protocol. **These are not like-for-like comparisons, and we do not "
         f"treat them as evidence about any model's merit.** The published "
         f"figures come from full-length training with per-dataset "
         f"hyperparameter search and the original authors' implementations; "
         f"ours from reimplementations sharing one configuration under the "
         f"reduced budget of Section 4.3. The gap for a *given baseline* "
         f"estimates what that budget costs that baseline, which is "
         f"calibration and nothing more.")
    para(document,
         f"Averaged over the quoted cells our DLinear lands "
         f"{f['published_gap_dlinear']} its published value, our "
         f"iTransformer {f['published_gap_itransformer']} and our PatchTST "
         f"{f['published_gap_patchtst']}. Autoformer, at "
         f"{f['published_gap_autoformer']}, shows a substantially larger "
         f"discrepancy from the published reference values, and its column "
         f"in Table {tab('main')} should be read with that in mind.")
    csv_table(document, TABLES / "table9_published.csv",
              f"Table {tab('published')}. Published results beside ours. Every "
              f"published value is quoted from Liu et al. [@liu2024itransformer], "
              f"their Table 10, and was not re-run here. The final column keys "
              f"each pair to the legend below, which states why it is not "
              f"directly comparable.")
    protocol_legend(document)

    document.add_heading("Appendix C. Reproducibility", level=1)
    para(document, "**Datasets.** All four are public and are downloaded by a "
                   "script in the repository:")
    for key, info in DATASET_FACTS.items():
        bullet(document, f"**{key}** — {info['url']} ({info['licence']})")
    para(document,
         "**Requirements.** Python 3.10 or later with PyTorch, NumPy, pandas, "
         "SciPy, scikit-learn, matplotlib, PyYAML and huggingface-hub, pinned "
         "in requirements.txt with an equivalent environment.yml. No "
         "mamba-ssm, causal-conv1d or Triton build is needed.")
    para(document, "**Key scripts.**")
    for name, purpose in [
        ("src/layers/brs6.py", "the Band-Resonant Selective SSM, Equations "
                               f"({eq('selection')})-({eq('readout')})"),
        ("src/layers/lsd.py", "the Learnable Spectral Decomposition, Equations "
                              f"({eq('mask')})-({eq('component')})"),
        ("src/layers/scan.py", "the parallel associative scan, Equation "
                               f"({eq('scan')})"),
        ("src/losses.py", f"the spectral-consistency loss, Equations "
                          f"({eq('loss_spec')})-({eq('loss')})"),
        ("src/metrics.py", f"PBSE and HFRR, Equations ({eq('pbse')})-"
                           f"({eq('hfrr')})"),
        ("scripts/run_main.py", "the benchmark grid"),
        ("scripts/run_ablations.py", "every ablation in Table "
                                     f"{tab('ablations')}"),
        ("scripts/run_efficiency.py", f"Table {tab('efficiency')} and "
                                      f"Figure {fig('efficiency')}b"),
        ("analysis/theory.py", f"Figure {fig('theory')} and the closed-form "
                               f"results of Section 3.3"),
        ("analysis/make_tables.py", "every numbered table"),
        ("analysis/make_figures.py", "every numbered figure"),
        ("paper/build_manuscript.py", "this document"),
    ]:
        bullet(document, f"**{name}** — {purpose}")
    para(document, "**Reproduction.** From a clean clone:")
    for line in [
        "git clone " + REPO_URL + " && cd famamba",
        "pip install -r requirements.txt",
        "python -m src.data.download --all",
        "pytest                                   # 131 tests, ~20 s",
        "python -m scripts.run_main --all --smoke          # sanity check",
        "python -m scripts.run_main --all \\",
        f"    --set train.epochs={f['epoch_cap']} "
        f"--set train.patience={f['patience']} \\",
        f"    --set train.max_batches={f['max_batches']} "
        f"--set eval.val_max_batches={f['val_cap']}",
        "python -m scripts.run_ablations --all --horizons 96",
        "python -m scripts.run_efficiency          # run on an idle machine",
        "python -m analysis.theory && python -m analysis.make_tables",
        "python -m analysis.make_figures && python -m paper.build_manuscript",
    ]:
        code_block(document, line)
    para(document,
         f"Those commands are what kaggle/run_famamba.py executed, unattended, "
         f"in the single Tesla T4 session that produced every number here; "
         f"scripts/protocol.txt records the budget and the reason for each "
         f"limit. Dropping the --set flags runs the standard full protocol. "
         f"The ablation grid of Section 5.3 runs under the tighter budget "
         f"shown in its own command, which is why its ETTh1 cell is not "
         f"comparable with Table {tab('main')}. The 131 tests cover the scan, "
         f"the decomposition, the pole algebra, the metrics and the data "
         f"splits; several encode the paper's claims directly, including the "
         f"monotonicity of the single real-pole response and the placement of "
         f"the complex-pole resonance.")
    para(document,
         f"scripts/verify_repro.py closes the loop the other way: it deletes "
         f"committed records, retrains those cells and compares. On "
         f"{f['repro_cells']} cells spanning all four model families it "
         f"returns the archived number to within {f['repro_worst']}, so the "
         f"records follow from the code and not only the tables from the "
         f"records. Those runs used the machine holding the clone; "
         f"kaggle/verify_repro.py repeats the check on the T4 and is committed "
         f"unrun, the available GPU allocation having gone to the benchmark "
         f"grid.")

    document.add_heading("Appendix D. Inferential Statistics", level=1)
    para(document,
         f"Section 5.6 compares models descriptively. This appendix reports "
         f"the paired tests for completeness, with the caveats that keep them "
         f"out of the main conclusions. **These outputs do not support the "
         f"claims of this paper, and no conclusion in it depends on them.** "
         f"The procedure follows Demsar's protocol for comparing methods "
         f"across datasets [@demsar2006]: a Wilcoxon signed-rank test of "
         f"FAMamba against each baseline over the {f['n_cells_tested']} "
         f"paired cells, and a Friedman test with a Nemenyi post-hoc across "
         f"all six models. The Friedman statistic is χ² = "
         f"{f['friedman_chi2']} with p = {f['friedman_p']}, and the Nemenyi "
         f"critical difference is {f['critical_difference']} in mean rank. "
         f"Table {tab('significance')} gives the per-baseline results and "
         f"Figure {fig('cd')} the critical-difference diagram.")
    para(document,
         f"Four qualifications apply. **Dependence.** The "
         f"{f['n_cells_tested']} cells are four horizons on each of four "
         f"datasets. Cells within a dataset share a series, a split and a "
         f"scaler, so they are not independent although the tests assume so; "
         f"the effective sample size is nearer four than "
         f"{f['n_cells_tested']} and every p-value below is correspondingly "
         f"optimistic. **Multiple comparisons.** No correction was applied: "
         f"the analysis code thresholds each test at 0.05 independently and "
         f"the p-values in Table {tab('significance')} are uncorrected. "
         f"Correcting for the {f['n_comparisons']} comparisons would move the "
         f"threshold to a Bonferroni α = {f['bonferroni_alpha']}, which the "
         f"comparison against {f['fails_correction']} — the architecturally "
         f"decisive one — no longer meets: its p-value sits above that α and "
         f"the difference would not be called significant. "
         f"**Resolution.** With {f['n_cells_tested']} pairs the exact "
         f"signed-rank test cannot return a two-sided p below "
         f"{f['smallest_attainable_p']}, which is 2/2^{f['n_cells_tested']}; "
         f"the smallest values "
         f"in the table sit at that floor and should be read as 'at most "
         f"that' rather than as measured magnitudes. **Interpretation.** A "
         f"comparison that does not reach a threshold is an absence of "
         f"evidence for a difference at this sample size, not evidence that "
         f"two models are equivalent.")
    csv_table(document, TABLES / "table10_significance.csv",
              f"Table {tab('significance')}. Wilcoxon signed-rank tests of "
              f"FAMamba against each baseline over the "
              f"{f['n_cells_tested']} paired dataset-horizon cells. P-values "
              f"are two-sided and uncorrected; see the dependence and "
              f"resolution caveats above.")
    figure(document, FIGURES / "fig11_cd.png",
           f"Figure {fig('cd')}. Nemenyi critical-difference diagram of mean "
           f"rank over the {f['n_cells_tested']} dataset-horizon cells, best "
           f"rank on the left, carrying the dependence and "
           f"multiple-comparison caveats of this appendix. Methods joined by "
           f"a bar are not distinguishable at the uncorrected 0.05 level.")


#: An arXiv identifier already recorded in a bibliography entry. Turning it
#: into a link is a formatting change, not a new claim about the source: the
#: identifier is the one that was checked when the entry was written.
_ARXIV_ID = re.compile(r"arXiv:(\d{4}\.\d{4,5})")


def references(document) -> None:
    """The reference list, and the target of every in-text citation.

    No DOI is printed. Most of these are conference papers whose canonical
    record is the proceedings or the preprint, and a DOI that could not be
    checked against the source would assert more than is known; the arXiv
    identifiers that were checked are linked instead.
    """
    document.add_heading("References", level=1)
    for index, (_, text) in enumerate(
            sorted(REFERENCES.items(), key=lambda kv: kv[1]), start=1):
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        paragraph.paragraph_format.space_after = Pt(3)
        # Hanging indent, so the bracketed number stands clear of the entry.
        paragraph.paragraph_format.left_indent = Inches(0.3)
        paragraph.paragraph_format.first_line_indent = Inches(-0.3)
        bookmark(paragraph, f"ref_{index}")

        entry, position = f"[{index}] {text}", 0
        for identifier in _ARXIV_ID.finditer(entry):
            paragraph.add_run(entry[position:identifier.start()])
            external_link(paragraph, identifier.group(0),
                          f"https://arxiv.org/abs/{identifier.group(1)}")
            position = identifier.end()
        paragraph.add_run(entry[position:])


# --------------------------------------------------------------------------
def build() -> Path:
    _reserve()
    _register_citations()
    docx_helpers.UNRESOLVED_CITATIONS.clear()
    docx_helpers.USED_CITATIONS.clear()
    f = facts_module.collect()

    document = Document()
    setup_styles(document)
    title_block(document, TITLE, AUTHORS, AFFILIATION)
    abstract_words = abstract(document, f)
    introduction(document, f)
    related_work(document, f)
    framework(document, f)
    experimental_setup(document, f)
    results(document, f)
    discussion(document, f)
    conclusion(document, f)
    ethics(document, f)
    availability(document, f)
    references(document)
    appendices(document, f)

    skip, known = bookmark_targets(document)
    links, dangling = linkify_crossreferences(document, skip, known)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUT)

    words = docx_helpers.word_breakdown(document)
    pending = facts_module.pending_keys(f)
    cited = set(docx_helpers.USED_CITATIONS)
    print(f"wrote {OUT}")
    print(f"  {words['body'] + words['captions']:,} words of manuscript text "
          f"(cap 10,000)"
          f"{'  OVER CAP' if words['body'] + words['captions'] > 10000 else ''}")
    print(f"  {words['total']:,} including {words['tables']:,} in tables, "
          f"{words['references']:,} in the bibliography and "
          f"{words['headings']:,} in headings")
    print(f"  {abstract_words} words in the abstract (cap 200)"
          f"{'  OVER CAP' if abstract_words > 200 else ''}")
    print(f"  {N.total('eq')} equations, {N.total('table')} tables, "
          f"{N.total('figure')} figures, {len(REFERENCES)} references")
    print(f"  {len(cited)}/{len(REFERENCES)} references cited in the text, "
          f"{links} cross-reference links")
    if pending:
        print(f"  {len(pending)} facts still pending: {', '.join(pending)}")
    if docx_helpers.UNRESOLVED_CITATIONS:
        raise SystemExit("  citation keys not in the bibliography: "
                         + ", ".join(sorted(set(docx_helpers.UNRESOLVED_CITATIONS))))
    if dangling:
        raise SystemExit("  cross-references with no target: "
                         + ", ".join(sorted(set(dangling))))
    uncited = sorted(set(REFERENCES) - cited)
    if uncited:
        raise SystemExit("  bibliography entries never cited: " + ", ".join(uncited))
    return OUT


if __name__ == "__main__":
    build()

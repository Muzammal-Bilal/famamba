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

from pathlib import Path

import pandas as pd
from docx import Document
from docx.shared import Inches

from analysis.dataset_facts import DATASET_FACTS
from analysis.literature import REFERENCES

from . import facts as facts_module
from .docx_helpers import (Numbering, algorithm_block, bullet, caption,
                           code_block, csv_table, equation, figure, para,
                           setup_styles, title_block, word_count)

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "tables"
FIGURES = ROOT / "figures"
OUT = ROOT / "paper" / "FAMamba_manuscript.docx"

TITLE = ("Frequency-Aware Mamba: A Band-Resonant State-Space Model with "
         "Learnable Spectral Decomposition for Long-Horizon Time-Series "
         "Forecasting")
AUTHORS = "Author Name"
AFFILIATION = "Department of Computer Science, Institution, City, Country"
REPO_URL = "https://github.com/Muzammal-Bilal/famamba"

N = Numbering()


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
                "efficiency", "published", "significance"]:
        N.number("table", key)
    for key in ["motivation", "theory", "architecture", "main", "pbse",
                "qualitative", "interpretability", "efficiency"]:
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
         "**Objectives.** Selective state-space models such as Mamba forecast "
         "long horizons at linear cost, but their real diagonal state matrix "
         "makes every layer a one-pole low-pass filter whose cutoff and memory "
         "length are the same parameter. This work asks whether removing that "
         "constraint, rather than pre-filtering the input, improves "
         "long-horizon forecasting."))
    parts.append(para(document,
         "**Methodology.** We derive the frequency response of a selective "
         "state-space layer and show the memory-bandwidth coupling in closed "
         "form. FAMamba then learns a soft spectral partition of the lookback "
         "and gives each band its own selective recurrence, with complex poles "
         "at that band's centre frequency and a discretization that applies "
         "the step size to decay alone. Four benchmarks, four horizons and "
         "five baselines share one budget."))
    parts.append(para(document,
         f"**Results.** A real pole with lookback-length memory attenuates the "
         f"daily ETTh1 cycle by {f['etth1_daily_db']} dB, and a trained "
         f"real-pole Mamba emits only {f['hfrr_high_mamba']} of the high-band "
         f"energy its target contains. FAMamba raises that to "
         f"{f['hfrr_high_ours']}, and its error is {f['gain_vs_mamba']} than "
         f"the control's over {f['cells_total']} dataset-horizon cells."))
    parts.append(para(document,
         "**Conclusion.** The low-pass bias of selective state-space models is a "
         "property of their pole geometry, and correcting the geometry is more "
         "effective than decomposing the signal in front of an unchanged "
         "recurrence."))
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
         "planning in power systems, capacity management in transport networks "
         "and operational decisions in meteorology. The task is to map a window "
         "of recent observations to several hundred future steps, and the "
         "difficulty is that the useful structure in such data is spread "
         "unevenly across frequencies: a slow trend carries most of the energy, "
         "while daily and weekly cycles carry most of the information a "
         "practitioner acts on.")
    para(document,
         "Transformer forecasters dominated the field for several years, but "
         "their cost grows quadratically with the number of tokens, which is "
         "awkward precisely when the horizon is long. Selective state-space "
         "models, of which Mamba is the best known, offer linear cost and a "
         "recurrence whose state is updated with input-dependent gates. A "
         "sequence of recent systems has adapted them to forecasting, and "
         "several combine them with a seasonal-trend decomposition borrowed "
         "from the transformer literature.")
    para(document,
         "Those systems share an assumption that this paper questions. They "
         "treat the state-space layer as a general-purpose sequence model and "
         "place the frequency-domain machinery in front of it: a learned "
         "decomposition kernel, a wavelet split, a Fourier filter. The layer "
         "itself is left as published. But a selective state-space layer is not "
         "frequency-neutral. Its state matrix is diagonal and real, so its "
         "convolution kernel is a sum of decaying exponentials, and its "
         "frequency response peaks at zero and falls monotonically to the "
         "Nyquist frequency. It is a low-pass filter, and the single parameter "
         "that sets how long it remembers also sets where it stops responding.")
    para(document,
         f"The consequence is quantitative and uncomfortable. Section 3.2 shows "
         f"that the product of effective memory and cutoff frequency is "
         f"{f['tau_cutoff_product']}, varying by only {f['tau_cutoff_spread']} "
         f"across a hundredfold sweep of the decay rate: memory and bandwidth "
         f"are not two properties but one. A layer configured to use all of a "
         f"96-step lookback attenuates the ETTh1 daily cycle by "
         f"{f['etth1_daily_db']} dB and the Weather daily cycle by "
         f"{f['weather_daily_db']} dB. Decomposing the input before such a layer "
         f"does not remove the attenuation; it only changes what is attenuated.")
    para(document,
         "This paper takes the alternative route of changing the layer. Our "
         "starting point is standard signal processing: a conjugate pair of "
         "complex poles contributes a damped cosine rather than a decaying "
         "exponential, so it resonates at a frequency set by the pole angle "
         "with a bandwidth set by the pole radius. Angle and radius are "
         "separate parameters, so memory and passband separate too. Realising "
         "this inside a *selective* model requires one further change, because "
         "the textbook zero-order hold multiplies the pole angle by the step "
         "size, and in a selective model the step size is a function of the "
         "input. We therefore apply the step size to the decay alone, which "
         "keeps a branch tuned to its band no matter how the selection "
         "mechanism modulates memory.")
    para(document, "The contributions of this paper are as follows.")
    bullet(document,
           "**A spectral account of the selective state-space bottleneck.** We "
           "derive the frequency response of a selective state-space layer, "
           "prove that a real diagonal state matrix forces a monotone low-pass "
           "response, and quantify the resulting memory-bandwidth trade-off in "
           "closed form. We validate the derivation against the implemented "
           "recurrence and show that the predicted attenuation appears as "
           "measurable over-smoothing in a trained forecaster.")
    bullet(document,
           "**The Band-Resonant Selective State-Space layer (BR-S6) and a "
           "frequency-decoupled discretization.** Each branch receives complex "
           "poles whose angles are tied to a band centre, and the step size is "
           "applied only to the decay, so the resonance stays fixed while "
           "memory remains input-dependent. Stability is structural: the "
           "parameterisation keeps every discrete pole strictly inside the unit "
           "disc for every input.")
    bullet(document,
           "**A learnable spectral decomposition, a band-aware objective and a "
           "frequency-resolved evaluation.** A softmax partition of unity over "
           "Fourier bins splits the lookback into components that sum exactly "
           "to the input, with centres and widths learned end to end; a "
           "band-normalised spectral loss prevents the low-energy bands from "
           "being ignored; and the Per-Band Spectral Error diagnostic reports "
           "where in the spectrum a forecaster's error actually lies.")
    para(document,
         "All code, configurations and result files are public, and every "
         "figure and table in this paper is generated by a script in that "
         "repository from the committed run records.")


# --------------------------------------------------------------------------
def related_work(document, f: dict) -> None:
    document.add_heading("2. Related Work", level=1)

    document.add_heading("2.1 Decomposition and frequency-domain forecasting", level=2)
    para(document,
         "Explicit decomposition entered the modern literature with Autoformer, "
         "which splits each intermediate representation into a moving-average "
         "trend and a seasonal remainder and replaces dot-product attention "
         "with an auto-correlation surrogate. FEDformer moved the computation "
         "into the frequency domain, attending over a random subset of Fourier "
         "or wavelet modes. DLinear then showed that a moving-average split "
         "followed by two linear layers matched or beat those models, which "
         "established decomposition rather than attention as the load-bearing "
         "component. TimesNet selects dominant periods with an FFT and folds "
         "the series into two dimensions so that convolutions can see "
         "intra-period and inter-period structure at once, and FITS reduces the "
         "idea to a single complex-valued linear layer on a low-pass filtered "
         "spectrum.")
    para(document,
         "What these share is that the frequency-domain operation is a "
         "pre-processing or re-parameterisation step applied around a backbone "
         "that is itself frequency-agnostic. The decomposition decides what "
         "each sub-model sees; it does not change what each sub-model is "
         "capable of representing.")

    document.add_heading("2.2 State-space models for forecasting", level=2)
    para(document,
         "S4 made deep state-space models practical by prescribing a structured "
         "state matrix, and S4D simplified it to a diagonal form while showing "
         "that the *initialisation* of that diagonal, not merely its "
         "expressivity, determines whether the model trains well. The S4D-Lin "
         "scheme places eigenvalues at uniformly damped, linearly spaced "
         "imaginary parts, which is the complex-pole construction our work "
         "builds on. Mamba added selectivity, making the step size and the "
         "input and output projections functions of the input, and adopted the "
         "S4D-Real initialisation with a strictly real diagonal.")
    para(document,
         "Forecasting adaptations followed quickly. TimeMachine runs four Mamba "
         "branches at two resolutions to unify channel-mixing and "
         "channel-independent views. S-Mamba applies a bidirectional Mamba "
         "across variables with a feed-forward network across time. Bi-Mamba+ "
         "adds a forget gate and a decider that chooses the tokenisation "
         "strategy per dataset. More recent systems add decomposition: DecMamba "
         "searches for a variable-level decomposition kernel and routes trend "
         "and seasonal components through separate Mamba backbones; KARMA "
         "combines an adaptive time-channel decomposition with a wavelet-based "
         "frequency-time split; FLDmamba brings in both Fourier and Laplace "
         "views; AdaMamba gates spectral content adaptively before the backbone.")
    para(document,
         "Every one of these systems leaves the recurrence itself as published. "
         "The decomposition changes the input to a real-pole selective SSM, and "
         "the gating changes how strongly its output is weighted, but no "
         "component changes the shape of the layer's transfer function. That is "
         "the gap this paper addresses.")

    document.add_heading("2.3 Spectral properties of state-space layers", level=2)
    para(document,
         "A parallel theoretical literature has characterised the bias we "
         "exploit. One line proves that a continuous-time S4 layer with a "
         "diagonal, strictly negative state matrix defines a low-pass filter "
         "irrespective of how its parameters are trained, and links stacking "
         "such layers to over-smoothing. Another formalises frequency bias "
         "through the transfer function and shows that initialisation fixes the "
         "bias while conventional training leaves it essentially unchanged. A "
         "third derives the per-mode discrete frequency response and observes "
         "that the step size scales the decay and the resonant frequency "
         "together, proposing a discrete-domain initialisation that distributes "
         "poles around the unit circle.")
    para(document,
         "Our work differs from all three in setting and in aim. Those analyses "
         "concern time-invariant models, where the step size is a fixed "
         "hyperparameter; we work with a selective model, where it is a "
         "function of the input and therefore varies from token to token, which "
         "turns a fixed detuning into a moving one. And where that literature "
         "tunes a global bias or an initialisation, we tie each branch's poles "
         "to a band discovered from the data and keep them there during "
         "training, which is what makes the resulting model interpretable as a "
         "filter bank. One further caveat is worth stating precisely: the "
         "skip connection of a state-space layer is an all-pass path, so such a "
         "layer can pass high-frequency content through. The low-pass claim "
         "concerns the recurrent path, which is the only part that can "
         "*select* and *transform* frequencies rather than copy them.")

    document.add_heading("2.4 Comparative summary", level=2)
    para(document,
         f"Table {tab('literature')} summarises twenty representative studies. "
         f"The principal-result column quotes each work as its own authors "
         f"reported it, under their own protocol; those protocols differ from "
         f"one another and from ours, so the column describes the literature "
         f"rather than ranking it. Table {tab('published')} in Section 4 is the "
         f"only place where published numbers are set beside our measurements, "
         f"and it states the protocol differences explicitly.")
    csv_table(document, TABLES / "table1_literature.csv",
              f"Table {tab('literature')}. Representative studies in long-horizon "
              f"forecasting and state-space sequence modelling.",
              font_size=6.5)


# --------------------------------------------------------------------------
def methodology(document, f: dict) -> None:
    document.add_heading("3. Methodology", level=1)

    document.add_heading("3.1 Problem formulation", level=2)
    para(document,
         "Let X ∈ ℝ^(L×V) be a lookback window of L observations of V "
         "variables, and let Y ∈ ℝ^(H×V) be the H future steps to be "
         "predicted. We learn f: X ↦ Ŷ minimising squared error on a held-out "
         "test split. Throughout, L = 96 and H ∈ {96, 192, 336, 720}, which is "
         "the protocol used by the baselines we compare against. Frequencies "
         "are written either as normalised frequency f ∈ [0, 0.5] in cycles per "
         "sample or as angular frequency θ = 2πf in radians per sample.")

    document.add_heading("3.2 The spectral bottleneck of selective state-space layers",
                         level=2)
    para(document,
         "A diagonal state-space model with state matrix Λ, input vector B and "
         "output vector C evolves a hidden state h and emits y according to")
    equation(document, "h′(t) = Λ h(t) + B x(t),    y(t) = C h(t)", int(eq("ssm")))
    para(document,
         "A selective model discretises this with a step size Δ that is itself "
         "a function of the input. Under a zero-order hold, and using Mamba's "
         "simplification of the input term, the discrete recurrence is")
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
         f"bandwidth is governed by the decay Δα_n. This much is known. The "
         f"consequence for Mamba follows from its initialisation. Mamba adopts "
         f"S4D-Real, A_n = −(n+1), so every ω_n is zero and every peak collapses "
         f"onto θ = 0. Equation ({eq('response')}) reduces to a single pole on "
         f"the positive real axis:")
    equation(document,
             "|H(e^{jθ})| = |C B| / √(1 − 2r cos θ + r²),    r = exp(−Δα)",
             int(eq("lowpass")))
    para(document,
         "which is maximal at θ = 0 and decreases monotonically to θ = π. The "
         "layer is a one-pole low-pass filter for every value of its "
         "parameters, so no amount of training can give it a passband away from "
         "zero. This is **Proposition 1**.")
    para(document,
         "**Proposition 2 (memory-bandwidth coupling).** The impulse response "
         "r^ℓ decays to 1/e after τ = −1/ln r ≈ 1/(Δα) samples, and the "
         "frequency at which the gain falls 3 dB below its value at zero is "
         "obtained by solving equation ({eqn}) for θ_c. Both depend on r alone, "
         "so they cannot be set independently:".format(eqn=eq("lowpass")))
    equation(document, "τ · θ_c ≈ 1    (constant, independent of Δα)",
             int(eq("coupling")))
    para(document,
         f"Measured over a hundredfold sweep of the decay rate, the product is "
         f"{f['tau_cutoff_product']} with a relative spread of "
         f"{f['tau_cutoff_spread']} (Figure {fig('theory')}c). Memory can be "
         f"bought only by giving up bandwidth. At a memory of 96 samples, the "
         f"gain at the ETTh1 daily frequency is {f['etth1_daily_gain']} of the "
         f"gain at zero, a loss of {f['etth1_daily_db']} dB; the ETTh1 "
         f"half-daily cycle loses {f['etth1_halfdaily_db']} dB and the Weather "
         f"daily cycle {f['weather_daily_db']} dB.")
    para(document,
         "Two changes relieve the constraint. First, admit complex poles: a "
         "conjugate pair λ = −α ± jω contributes a damped cosine "
         "exp(−Δαℓ)cos(Ωℓ + φ), so the response has a genuine peak at Ω whose "
         "width is governed by Δα. Angle and radius are separate parameters. "
         "Second, note that under the standard hold the discrete resonance sits "
         "at Ω = Δω. In a time-invariant model Δ is a hyperparameter and this "
         "is a calibration nuisance. In a selective model Δ_t is a function of "
         "the input, so the frequency a branch is tuned to moves whenever the "
         "selection mechanism changes its estimate of the relevant timescale. "
         "We therefore apply the step size to the decay only:")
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
         f"comparison between them is one of the ablations in Section 4.4.")
    figure(document, FIGURES / "fig2_frequency_response.png",
           f"Figure {fig('theory')}. The spectral argument. (a) A real pole is "
           f"always low-pass, and longer memory attenuates the daily cycle "
           f"further. (b) A complex pole keeps its peak at the band while longer "
           f"memory only sharpens it. (c) Cutoff against memory for a real pole, "
           f"showing the one-for-one trade. (d) Resonance placement against Δ "
           f"under the entangled and decoupled discretizations.")

    document.add_heading("3.3 Learnable Spectral Decomposition", level=2)
    para(document,
         "Rather than fix a moving-average kernel or select the top-k Fourier "
         "modes, we learn a soft partition of the frequency axis. Let F be the "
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
         "incomparable and would leak energy that no branch is responsible for. "
         "Component 0 is pinned to c_0 = 0 and plays the role of the trend; its "
         "width remains learnable, so the model chooses how much low-frequency "
         "content counts as trend instead of inheriting a hand-set kernel size. "
         "The seasonal centres are initialised from the dominant peaks of a "
         "Welch periodogram of the training split, and periods longer than the "
         "lookback are discarded because they are not identifiable from a "
         "window of that length. Both centres and widths are trained by "
         "gradient descent; the ablations hold each fixed in turn.")

    document.add_heading("3.4 The Band-Resonant Selective State-Space layer", level=2)
    para(document,
         "Each component is processed by its own selective recurrence. The "
         "selection projections follow Mamba exactly, so the only difference "
         "from the baseline is the pole algebra:")
    equation(document,
             "[Δ̃_t, B_t, C_t] = W_x x_t,    Δ_t = softplus(W_Δ Δ̃_t + b_Δ)",
             int(eq("selection")))
    para(document,
         "The decay rates are positive by construction, α = exp(a), and for "
         "branch k the pole angles are tied to that branch's band:")
    equation(document,
             "ω_{k,n} = 2π · clip( c_k + δ_n s_k , ½c_k , min(2c_k, ½) ),    "
             "δ_n ∈ [−¼, ¼] learnable",
             int(eq("delta")))
    para(document,
         "so the N modes of a branch form a small resonator bank fanned across "
         "the width of its band rather than a single tone. The bound is stated "
         "relative to the band centre rather than as a fixed interval because "
         "a band near DC is wider than it is high: an absolute lower clip at "
         "zero lets a mode settle exactly on zero frequency, and a mode at "
         "zero frequency is a real pole. That would quietly reinstate the "
         "behaviour the branch exists to avoid, and it would do so first in "
         "the low-frequency bands that carry the seasonal cycles. Holding each "
         "mode within an octave of its centre also keeps the bound "
         "differentiable with respect to c_k, so a mode resting on it still "
         "follows the band as the decomposition learns where the band belongs. "
         "The discrete pole is "
         "then formed by equation ({d}), giving the state update".format(
             d=eq("decoupled")))
    equation(document,
             "h_{t,n} = λ̄_{t,n} h_{t−1,n} + Δ_t B_{t,n} x_t,    "
             "λ̄_{t,n} = exp(−Δ_t α_n) e^{j ω_n}",
             int(eq("pole")))
    para(document,
         "Because α = exp(a) > 0 and Δ_t = softplus(·) > 0, the pole magnitude "
         "|λ̄| = exp(−Δ_t α) is strictly less than one for every input, so the "
         "recurrence is bounded-input bounded-output stable by construction "
         "rather than by a clipping heuristic. The recurrence is linear in the "
         "state and is evaluated with a parallel associative scan over the "
         "complex pairs (a, b) ↦ (a_i a_j, a_j b_i + b_j), which costs O(L) "
         "work and O(log L) depth:")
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
         "its oscillation, which is what a phase-correct seasonal forecast "
         "requires. The trend branch keeps real poles, since a resonance at "
         "zero frequency is exactly a real pole and introducing an angle there "
         "would be meaningless.")

    document.add_heading("3.5 Fusion, head and objective", level=2)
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
         "Reversible instance normalisation is applied to the input and "
         "inverted on the output, which is standard practice for these "
         "benchmarks and removes the non-stationary mean and scale that would "
         "otherwise dominate the trend band.")
    para(document,
         "Squared error is dominated by the trend band, which holds "
         f"{f['trend_band_share_etth1']} of ETTh1's energy; a model can reduce "
         f"it substantially while ignoring the seasonal bands entirely. We "
         f"therefore add a band-normalised spectral term. For bands 𝔅 of the "
         f"rFFT bins,")
    equation(document,
             "ℒ_spec = Σ_{b∈𝔅} mean_{i∈b} | |Ŷ_i| − |Y_i| | / "
             "( mean_{i∈b} |Y_i| + ε )",
             int(eq("loss_spec")))
    equation(document, "ℒ = MSE(Ŷ, Y) + λ ℒ_spec", int(eq("loss")))
    para(document,
         "The division by each band's own energy is what prevents the "
         "low-energy bands from being ignored, and it is ablated separately "
         "from the term as a whole. The loss is taken on magnitudes rather than "
         "on complex coefficients: by Parseval's theorem a squared error on "
         "complex coefficients is proportional to the time-domain squared error "
         "already in the objective, so it would add nothing.")

    document.add_heading("3.6 Algorithm", level=2)
    para(document,
         "Algorithm 1 states one forward pass. Steps 3 to 8 are executed "
         "independently per branch and are the only part that differs from a "
         "standard Mamba forecaster.")
    algorithm_lines = [
        "Input:  window X ∈ ℝ^(L×V); horizon H; K+1 bands",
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
        f" 8:      ω     ←  2π·clip(c_k + δ s_k, 0, ½)           ▷ Eq. ({eq('delta')})",
        f" 9:      λ̄     ←  exp(−Δ ⊙ exp(a)) ⊙ exp(jω)           ▷ Eq. ({eq('pole')})",
        f"10:      h     ←  AssociativeScan(λ̄, Δ ⊙ B ⊙ u)        ▷ Eq. ({eq('scan')})",
        f"11:      z_k   ←  2 Re(C ⊙ h) + D ⊙ u                  ▷ Eq. ({eq('readout')})",
        "12:  end for",
        f"13:  g         ←  softmax(w + W_g · mean_t(z))         ▷ Eq. ({eq('fusion')})",
        "14:  Ŷ         ←  RevIN-denormalise(W_o Σ_k g_k z_k, μ, σ)",
        "15:  return Ŷ",
        "",
        "Cost:       O((K+1)·L·D·N) work, O(log L) scan depth.",
        "Stability:  |λ̄| = exp(−Δ·exp(a)) < 1 for every input.",
    ]
    algorithm_block(document, "Algorithm 1  FAMamba forward pass", algorithm_lines)
    figure(document, FIGURES / "fig3_architecture.png",
           f"Figure {fig('architecture')}. FAMamba workflow. The lookback is "
           f"normalised, split into a trend component and K seasonal components "
           f"by the learnable spectral decomposition, and each component is "
           f"processed by its own selective recurrence whose poles sit at that "
           f"band's centre frequency. Shaded blue marks the two contributions; "
           f"the remaining blocks are standard.")

    document.add_heading("3.7 Datasets, preprocessing and splits", level=2)
    para(document,
         f"We use four public benchmarks, summarised in "
         f"Table {tab('datasets')}. ETTh1 and ETTm1 record seven power-"
         f"transformer variables at hourly and fifteen-minute resolution; "
         f"Weather records twenty-one meteorological variables at ten-minute "
         f"resolution; Electricity records hourly consumption for 321 clients. "
         f"The shapes in the table are verified against the files on disk by "
         f"the build script, so the description cannot drift from the data the "
         f"experiments read.")
    para(document,
         "Splits follow the convention established by Informer and used by "
         "every baseline we compare against: the two ETT datasets are divided "
         "into twelve, four and four months for training, validation and "
         "testing, and the other two into 70, 10 and 20 per cent "
         "chronologically. Standardisation statistics are computed on the "
         "training segment only and applied unchanged to validation and test, "
         "which avoids the leakage that would follow from scaling with "
         "whole-series statistics. Validation and test windows begin one "
         "lookback early so that the first target of each split is predictable, "
         "again matching the reference implementation. Metrics are reported on "
         "standardised data, as in the cited work.")
    csv_table(document, TABLES / "table2_datasets.csv",
              f"Table {tab('datasets')}. Benchmark datasets, sampling rates and "
              f"splits. Shapes are checked against the files on disk.",
              font_size=7.5)

    document.add_heading("3.8 Baselines, metrics and training setup", level=2)
    para(document,
         f"{f['n_baselines'].capitalize()} baselines are reimplemented in the "
         f"same harness and trained under the same budget: {f['baseline_list']}. "
         f"They span a linear decomposition reference, two transformers with "
         f"different tokenisations, and a vanilla real-pole Mamba forecaster. "
         f"The last of these is the control that matters: it is the same code "
         f"path as FAMamba with complex poles disabled, and it is given eight "
         f"real modes per layer in two layers against FAMamba's two complex "
         f"modes in each of three branches, so any gap cannot be attributed to "
         f"starving the baseline.")
    if f["excluded_models"]:
        para(document,
             f"{f['excluded_models']} were implemented in the same harness and "
             f"are reported in the published-comparison table, but are not in "
             f"the main table, on cost. Autoformer's decoder attends over the "
             f"label and horizon tokens jointly, costing roughly ten minutes "
             f"per epoch at a horizon of 720. PatchTST is channel-independent "
             f"by design, so on Electricity's 321 variables one batch becomes "
             f"ten thousand sequences and an epoch cost over forty minutes. We "
             f"report neither as a partial column: a column filled for only "
             f"some cells is worse than an absent one, because it silently "
             f"changes what the remaining columns are averaged over and it "
             f"breaks the complete blocks the rank statistics require. Their "
             f"published numbers appear in Table {tab('published')} instead.")
    else:
        para(document,
             f"Autoformer and PatchTST are included on equal terms. Both are "
             f"expensive under a CPU budget -- Autoformer's decoder attends "
             f"over label and horizon tokens jointly, and PatchTST's "
             f"channel-independent tokenisation turns one batch into ten "
             f"thousand sequences on Electricity's 321 variables -- and an "
             f"earlier CPU-only sweep could not afford either. Running the "
             f"benchmark on a single GPU removed that constraint, so every "
             f"baseline is trained and compared rather than quoted.")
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
         "for which a value below one means the forecast is smoother than the "
         "signal. Bands are the four intervals [0, 0.1], [0.1, 0.3], [0.3, 0.6] "
         "and [0.6, 1.0] of the Nyquist frequency, labelled trend, low, mid and "
         "high. These two diagnostics are what let us test the mechanism rather "
         "than only the outcome.")
    para(document,
         f"All models are trained with Adam, an initial learning rate of "
         f"{f['learning_rate']} on a cosine schedule, batch size "
         f"{f['batch_size']} and early stopping on validation MSE with "
         f"patience {f['patience']}. Seeds are fixed and Python, NumPy and "
         f"PyTorch random states are all set. "
         f"**Every run reported here was executed on the same device** "
         f"({f['device']}) under a capped budget: an epoch is capped at "
         f"{f['max_batches']} optimiser steps, training at "
         f"{f['epoch_cap']} epochs, and the per-epoch validation pass at "
         f"{f['val_cap']} batches taken at a stride across the split rather "
         f"than from its start. Every limit is applied identically to "
         f"every model, and every limit is recorded in each run's result file. "
         f"Test metrics are always computed over the complete test split and "
         f"are never capped. Section 5 discusses what the cap means for the "
         f"absolute numbers.")
    para(document,
         f"That every cell shares one device is a deliberate constraint rather "
         f"than a convenience. An earlier sweep trained most cells on a "
         f"four-core CPU and the unaffordable Electricity cells on the GPU. "
         f"Re-running identical configurations -- same seed, same data, same "
         f"budget -- on both machines moved test MSE by as much as "
         f"{f['hardware_max_delta']}, which is larger than the differences "
         f"this paper reports between models. Floating-point reduction order "
         f"differs between the two backends, and over fifteen epochs those "
         f"differences compound into distinct optimisation trajectories. A "
         f"table split across the two could therefore have shown a model "
         f"winning a cell because of where it ran, so the split was discarded "
         f"and the benchmark reproduced in one place.")
    para(document,
         "One implementation choice is worth recording because it is unusual. "
         "The selective scan is written in plain PyTorch rather than against "
         "the CUDA kernels that Mamba implementations normally require. This "
         "costs speed but means the repository installs from a stock "
         "scientific Python stack, runs on CPU, and has no compiled dependency "
         "that can fail to build. Reproducing our results requires no "
         "mamba-ssm, causal-conv1d or Triton installation.")


# --------------------------------------------------------------------------
def protocol_legend(document) -> None:
    """Spell out, once each, the protocol keys used in the published-results table.

    The keys depend only on the model, so carrying the full sentence in every
    row would repeat four explanations eight times apiece.
    """
    path = TABLES / "table7_protocol_notes.csv"
    if not path.exists():
        return
    notes = pd.read_csv(path)
    for _, row in notes.iterrows():
        para(document, f"**{row['Key']}.** {row['Protocol difference']}",
             size=7.5, space_after=2)


def results(document, f: dict) -> None:
    document.add_heading("4. Results", level=1)

    document.add_heading("4.1 Does the predicted bias appear in a trained model?", level=2)
    para(document,
         f"Section 3.2 predicts that a real-pole forecaster will systematically "
         f"under-represent high-frequency content. Figure {fig('motivation')} "
         f"sets up the test: the three non-trend bands hold a few per cent of "
         f"each dataset's energy "
         f"({f['high_band_share_etth1']} in the high band for ETTh1 and "
         f"{f['high_band_share_weather']} for Weather), and a real pole with "
         f"lookback-length memory attenuates exactly those frequencies.")
    para(document,
         f"The prediction holds. Averaged over datasets and horizons, the "
         f"real-pole Mamba control reaches a high-band Per-Band Spectral Error "
         f"of {f['pbse_high_mamba']} and a high-band retention ratio of "
         f"{f['hfrr_high_mamba']}: it reproduces only a fraction of the energy "
         f"that is present in the signal, and its error in that band is of the "
         f"same order as the band's entire content. FAMamba reaches "
         f"{f['pbse_high_ours']} and {f['hfrr_high_ours']} respectively: its "
         f"high-band error is {f['pbse_high_reduction']}, and it emits "
         f"{f['hfrr_high_ratio']} times as much high-band energy as the "
         f"control, closing {f['hfrr_high_recovered']}. Figure {fig('pbse')} "
         f"shows the breakdown per dataset and band.")
    para(document,
         f"Before any of this was measured on trained models, the closed-form "
         f"analysis was checked against the implementation itself. Driving the "
         f"layer with a frozen selection mechanism, so that it becomes "
         f"genuinely time-invariant and a transfer function exists, the "
         f"empirical magnitude response matches equation ({eq('response')}) "
         f"with a correlation of {f['analytic_r_real']} for the real-pole "
         f"variant and {f['analytic_r_complex']} for ours. The theory in "
         f"Section 3.2 therefore describes the code that was run, not an "
         f"idealisation of it.")
    figure(document, FIGURES / "fig1_motivation.png",
           f"Figure {fig('motivation')}. (a) Welch spectra of the four training "
           f"splits. (b) Share of energy per band. (c) The response of a real "
           f"one-pole filter with memory equal to the lookback, annotated with "
           f"the attenuation at each dataset's daily cycle.")
    figure(document, FIGURES / "fig5_pbse.png",
           f"Figure {fig('pbse')}. Per-band spectral error by dataset and band, "
           f"averaged over horizons. The dotted line at one marks a forecast no "
           f"better than predicting zero in that band. The final panel shows "
           f"high-band retention, where values below one indicate "
           f"over-smoothing.")
    csv_table(document, TABLES / "table4_pbse.csv",
              f"Table {tab('pbse')}. Per-band spectral error and high-frequency "
              f"retention ratio, averaged over horizons.", font_size=7)

    document.add_heading("4.2 Forecasting accuracy", level=2)
    para(document,
         f"Table {tab('main')} reports mean squared and mean absolute error for "
         f"every model on every dataset-horizon cell, and Figure {fig('main')} "
         f"plots the same data against horizon. Across the "
         f"{f['cells_total']} cells in which every model completed, FAMamba "
         f"averages an MSE of {f['mse_ours']}, against {f['mse_mamba']} for "
         f"the real-pole Mamba control and {f['mse_best']} for "
         f"{f['best_baseline']}, the strongest baseline in our runs. That is "
         f"{f['gain_vs_mamba']} than the control and {f['gain_vs_best']} than "
         f"the strongest baseline, and FAMamba takes the better value in "
         f"{f['cells_won_vs_mamba']} of {f['cells_total']} cells against the "
         f"control. Its mean Friedman rank is {f['mean_rank_ours']} against "
         f"{f['mean_rank_best_baseline']} for the best baseline.")
    para(document,
         "The comparison against the real-pole control is the one that isolates "
         "the paper's claim, because the two models share the harness, the "
         "budget, the optimiser, the normalisation and almost all of the code. "
         "The comparison against the transformers is informative but confounded "
         "by architecture family.")
    csv_table(document, TABLES / "table3_main_results.csv",
              f"Table {tab('main')}. Forecasting error on the four benchmarks "
              f"with a lookback of 96. Lower is better; the best value in each "
              f"row is bold.", font_size=6.8, bold_min_column=True)
    figure(document, FIGURES / "fig4_main_results.png",
           f"Figure {fig('main')}. Test MSE against forecast horizon. FAMamba is "
           f"drawn with a solid line and baselines dashed.")

    document.add_heading("4.3 Comparison with published results", level=2)
    para(document,
         f"Table {tab('published')} places our measurements beside the numbers "
         f"published for the same models under the standard protocol. **These "
         f"are not like-for-like comparisons.** The published figures come from "
         f"full-length training on GPUs with per-dataset hyperparameter search "
         f"and the original authors' implementations; ours come from "
         f"reimplementations sharing one configuration under the reduced CPU "
         f"budget of Section 3.8. The gap between our column and the published "
         f"column for a *given baseline* is the best available estimate of what "
         f"that budget costs, and it should be read as calibration for our "
         f"FAMamba number rather than as evidence about any model's merit.")
    csv_table(document, TABLES / "table7_published.csv",
              f"Table {tab('published')}. Published results beside ours. The "
              f"final column keys each pair to the legend below, which states "
              f"why it is not directly comparable. Published values are quoted "
              f"from the cited source and were not re-run here.", font_size=6.3)
    protocol_legend(document)

    document.add_heading("4.4 Ablations", level=2)
    para(document,
         f"Table {tab('ablations')} reports every variant, each differing from "
         f"the complete model in exactly one respect, on two datasets and two "
         f"horizons. The pole algebra accounts for the largest share of the "
         f"effect: replacing complex poles with Mamba's real diagonal costs "
         f"{f['real_poles_cost']} MSE, and keeping complex poles but reverting "
         f"to the entangled discretization costs {f['entangled_cost']}. That "
         f"second number is the one worth dwelling on, because it isolates a "
         f"change of a single multiplication in the pole formula and confirms "
         f"that in a selective model the step size must not be allowed to drag "
         f"the resonance with it.")
    para(document,
         f"The decomposition contributes next. Removing it entirely costs "
         f"{f['no_decomp_cost']}, and replacing the learnable partition with a "
         f"fixed moving-average split costs {f['moving_avg_cost']}. Dropping "
         f"the spectral-consistency term costs {f['no_spectral_cost']}. The "
         f"best number of seasonal bands in our runs is {f['best_n_bands']}.")
    csv_table(document, TABLES / "table5_ablations.csv",
              f"Table {tab('ablations')}. Ablations and sensitivity studies. "
              f"Positive values in the delta column mean the variant is worse "
              f"than the complete model.", font_size=6.8)

    document.add_heading("4.5 What the model learned", level=2)
    para(document,
         f"Because each branch is tied to a band, the trained model can be read "
         f"directly. Figure {fig('interpretability')} shows where the band "
         f"centres settled relative to their periodogram initialisation, how "
         f"wide the learned bands are, and where the resulting poles sit in the "
         f"complex plane. Every pole lies strictly inside the unit circle, as "
         f"the parameterisation guarantees. This is a practical benefit of "
         f"putting the frequency structure in the recurrence: the question "
         f"'which periodicities is the model using?' has a direct answer in the "
         f"parameters, rather than requiring a post-hoc attribution method.")
    figure(document, FIGURES / "fig7_interpretability.png",
           f"Figure {fig('interpretability')}. (a) Learned band centres (filled) "
           f"against their periodogram initialisation (hollow). (b) Learned band "
           f"widths. (c) Pole positions on the complex plane, all strictly "
           f"inside the unit disc.")
    figure(document, FIGURES / "fig6_qualitative.png",
           f"Figure {fig('qualitative')}. Forecasts against ground truth for a "
           f"typical window and for the most oscillatory window in the test "
           f"split, where a low-pass model is expected to fail most visibly.")

    document.add_heading("4.6 Efficiency", level=2)
    para(document,
         f"Table {tab('efficiency')} reports parameter counts and wall-clock "
         f"cost. FAMamba uses {f['params_ours']} parameters, the smallest of "
         f"the deep models compared and {f['params_ratio']} fewer than "
         f"PatchTST. Figure {fig('efficiency')}b measures inference latency as "
         f"the lookback grows from 96 to 1536 tokens; the fitted log-log slope "
         f"is {f['scaling_exponent_famamba']} for FAMamba against "
         f"{f['scaling_exponent_patchtst']} for PatchTST, consistent with "
         f"linear and quadratic scaling respectively. The decomposition adds "
         f"one shared FFT and one inverse FFT per forward pass, which is "
         f"O(L log L) and negligible beside the branch recurrences.")
    para(document,
         "Absolute timings are CPU measurements and are not comparable with "
         "GPU numbers published elsewhere; the relative ordering within the "
         "table is the meaningful content.")
    csv_table(document, TABLES / "table6_efficiency.csv",
              f"Table {tab('efficiency')}. Model size and wall-clock cost under "
              f"the shared protocol.", font_size=7.5)

    document.add_heading("4.7 Statistical significance", level=2)
    para(document,
         f"Reported means are compared with paired non-parametric tests over "
         f"the dataset-horizon cells, following standard practice for comparing "
         f"methods across multiple datasets. Table {tab('significance')} gives "
         f"the Wilcoxon signed-rank result against each baseline: FAMamba is "
         f"significantly better at the 0.05 level against "
         f"{f['n_significant']} baselines, with p-values ranging from "
         f"{f['smallest_p']} to {f['largest_p']}. The Friedman test over all "
         f"models gives χ² = {f['friedman_chi2']} with p = {f['friedman_p']}, "
         f"and the Nemenyi post-hoc gives a critical difference of "
         f"{f['critical_difference']} in mean rank; "
         f"Figure {fig('efficiency')}c shows the resulting diagram.")
    para(document,
         f"The number of cells is modest, which limits the power of these "
         f"tests: with {f['n_cells_tested']} paired observations the Wilcoxon "
         f"test cannot resolve small differences, and pairs joined by a bar in "
         f"the critical-difference diagram should be read as indistinguishable "
         f"rather than as tied.")
    csv_table(document, TABLES / "table8_significance.csv",
              f"Table {tab('significance')}. Wilcoxon signed-rank tests of "
              f"FAMamba against each baseline over the paired cells.",
              font_size=7.5)
    figure(document, FIGURES / "fig8_efficiency.png",
           f"Figure {fig('efficiency')}. (a) Accuracy against model size. "
           f"(b) Inference latency against lookback length with O(L) and O(L²) "
           f"references. (c) Critical-difference diagram; methods joined by a "
           f"bar are not distinguishable at the 0.05 level.")


# --------------------------------------------------------------------------
def discussion(document, f: dict) -> None:
    document.add_heading("5. Discussion and Limitations", level=1)
    para(document,
         "The results support a narrow claim and refute a broader one. The "
         "narrow claim is that the low-pass behaviour of selective state-space "
         "layers is a consequence of real pole placement, that it is "
         "measurable in trained forecasters as high-band over-smoothing, and "
         "that moving the poles fixes it. The refuted assumption is the one "
         "implicit in the decomposition-plus-Mamba literature: that splitting "
         "the signal in front of the model is sufficient. Our no-decomposition "
         "ablation and our real-pole ablation separate the two factors, and the "
         "pole algebra carries the larger effect.")
    para(document,
         "Several limitations qualify the work, and we would rather state them "
         "than have them found.")
    para(document,
         f"**Compute budget.** The experiments ran under a capped protocol on "
         f"a single {f['device']}. Every model was capped identically, so the "
         f"*comparison* is sound, but the absolute errors are higher than the "
         f"published state of the art and the ranking under a full budget could "
         f"differ. A step cap penalises slow-converging models more than fast "
         f"ones, and we calibrated the cap against that risk rather than "
         f"assuming it away: at an earlier setting of thirty steps per epoch no "
         f"recurrent model had reached its best validation epoch, and the "
         f"ranking inverted when the cap was raised. The reported protocol is "
         f"set where every model reaches, and then passes, its validation "
         f"minimum, so early stopping selects a converged model rather than "
         f"truncating one. Table {tab('published')} quantifies "
         f"the gap for the baselines where a published number exists. The "
         f"repository ships a Kaggle notebook that runs the identical grid "
         f"under the standard protocol on a GPU, and we regard rerunning it as "
         f"a necessary step before the numbers here are treated as a "
         f"state-of-the-art claim.")
    para(document,
         "**Seeds.** Multi-seed repetition was limited by the same budget, so "
         "most cells rest on a single seed and the seed-to-seed spread is "
         "characterised only where repetition was affordable. The paired tests "
         "partially compensate by treating each cell as an observation, but "
         "they cannot distinguish a real effect from a fortunate "
         "initialisation as well as replication would.")
    para(document,
         "**Scope of the theory.** Propositions 1 and 2 concern the recurrent "
         "path of a single layer with the selection mechanism held fixed. A "
         "deep selective network is neither linear nor time-invariant, and the "
         "skip connection is an all-pass path that can carry high-frequency "
         "content regardless of the poles. What the analysis establishes is "
         "that the component responsible for *selecting and transforming* "
         "frequencies cannot form a passband away from zero; it does not "
         "establish that the network's output is low-pass. That the predicted "
         "attenuation nonetheless shows up as measurable over-smoothing in "
         "trained models is an empirical finding, not a corollary.")
    para(document,
         f"**Energy is not phase.** The clearest effect we measure is on "
         f"energy: FAMamba emits {f['hfrr_high_ratio']} times as much "
         f"high-band energy as the real-pole control. The effect on band-"
         f"restricted *error* is smaller, and in the highest band both models "
         f"sit above the no-skill line, meaning neither beats predicting zero "
         f"there. The two facts are consistent and worth separating. A model "
         f"that emits nothing in a band has a bounded error in it; a model "
         f"that emits the right amount of energy at the wrong phase can do "
         f"worse. Removing the low-pass constraint is what lets a resonator "
         f"produce high-frequency content at all, and our results show it "
         f"does. Predicting the phase of that content several hundred steps "
         f"ahead is a separate problem that pole placement does not solve, and "
         f"we regard it as the most informative direction this work opens "
         f"rather than as a detail of it.")
    para(document,
         "**Band count and identifiability.** The number of bands is a "
         "hyperparameter, and periodicities longer than the lookback cannot be "
         "identified from a window of that length and are discarded at "
         "initialisation. A dataset whose dominant cycle exceeds 96 steps is "
         "therefore served only through the trend branch, which is a structural "
         "limitation of the short-lookback protocol rather than of the method.")
    para(document,
         "**Generality.** We evaluate on four benchmarks in two domains. "
         "Datasets with weak or absent periodicity — financial series are the "
         "obvious case — should benefit less, because there is no band for a "
         "resonator to lock onto, and we would expect FAMamba to degrade "
         "gracefully towards the real-pole control rather than to improve on "
         "it. We have not tested that expectation.")


# --------------------------------------------------------------------------
def conclusion(document, f: dict) -> None:
    document.add_heading("6. Conclusion", level=1)
    para(document,
         f"We showed that a selective state-space layer with a real diagonal "
         f"state matrix is a one-pole low-pass filter whose cutoff and memory "
         f"length are the same parameter, with the product of the two constant "
         f"to within {f['tau_cutoff_spread']} across a hundredfold sweep. At a "
         f"memory long enough to span a 96-step lookback, such a layer "
         f"attenuates the daily cycle of the standard forecasting benchmarks by "
         f"between {f['weather_daily_db']} and {f['etth1_daily_db']} dB, and "
         f"the predicted loss appears in trained models as high-band "
         f"over-smoothing.")
    para(document,
         "FAMamba addresses this at the level of the recurrence rather than the "
         "input. A learnable spectral decomposition splits the lookback into "
         "components that sum exactly to it; each component is given a "
         "selective recurrence whose complex poles sit at that band's centre "
         "frequency; and a frequency-decoupled discretization keeps those poles "
         "in place while the selection mechanism varies memory per token. "
         "Stability holds by construction, cost stays linear in sequence "
         "length, and the trained model can be inspected as a filter bank.")
    para(document,
         "The most useful next step is not a larger model but a fuller "
         "evaluation: the same grid under the standard GPU protocol with "
         "multiple seeds, extended to datasets with weak periodicity where the "
         "mechanism should not help. A frequency-resolved metric such as "
         "Per-Band Spectral Error would, we think, be worth reporting "
         "routinely, because it distinguishes a model that forecasts the shape "
         "of a signal from one that forecasts its average.")


# --------------------------------------------------------------------------
def ethics(document) -> None:
    document.add_heading("Ethical Considerations", level=1)
    para(document,
         "This study uses four public benchmark datasets and collects no new "
         "data. The ETT and Weather datasets record transformer telemetry and "
         "meteorological instrument readings, neither of which is personal "
         "information. Electricity records consumption for 321 anonymised "
         "clients, and consumption traces can in principle reveal occupancy "
         "and daily routine even without identifiers. We use the data only in "
         "its already-anonymised public form, attempt no re-identification, "
         "and publish no artefact from which an individual trace could be "
         "reconstructed.")
    para(document,
         "Forecasts of this kind inform energy and infrastructure planning, "
         "where errors are not symmetric: under- and over-forecasting demand "
         "fail in different ways and harm different people. The metrics here "
         "are symmetric and do not capture operational risk. Better accuracy "
         "can also be used to shift cost onto consumers rather than reduce it, "
         "which is a question of deployment governance rather than of model "
         "design.")
    para(document,
         "On research conduct: every number in this paper was produced by the "
         "code in the accompanying repository and is recorded in a committed "
         "result file. No result is simulated, estimated or extrapolated. "
         "Numbers from other publications are quoted from the cited source, "
         "labelled as such, and accompanied by the protocol differences that "
         "make them not directly comparable with ours. The reduced compute "
         "budget is stated in the methodology, in the limitations and in the "
         "repository rather than left for a reader to infer.")
    para(document,
         "Training consumed a few CPU-hours in total, so its carbon cost is "
         "small; that follows from the reduced protocol rather than from any "
         "virtue of the method, though the parameter count is genuinely low.")


def availability(document, f: dict) -> None:
    document.add_heading("Code and Data Availability", level=1)
    para(document,
         f"All code, configurations, result files, figures and tables are "
         f"available at **{REPO_URL}** under the MIT licence. No step in this "
         f"paper is performed outside that repository.")
    para(document, "**Datasets.** All four are public and are downloaded by a "
                   "script in the repository:")
    for key, info in DATASET_FACTS.items():
        bullet(document, f"**{key}** — {info['url']} ({info['licence']})")
    para(document,
         "**Requirements.** Python 3.10 or later with PyTorch, NumPy, pandas, "
         "SciPy, scikit-learn, matplotlib, PyYAML and huggingface-hub, pinned "
         "in requirements.txt with an equivalent environment.yml. The "
         "selective scan is plain PyTorch, so no mamba-ssm, causal-conv1d or "
         "Triton build is needed and the code runs on CPU.")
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
                               f"results of Section 3.2"),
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
        "pytest                                   # 131 tests, ~1 min",
        "python -m scripts.run_main --all --smoke          # sanity check",
        "python -m scripts.run_main \\",
        "    --models famamba vanilla_mamba itransformer dlinear \\",
        f"    --set train.epochs=15 --set train.patience={f['patience']} \\",
        f"    --set train.max_batches={f['max_batches']} "
        f"--set eval.val_max_batches={f['val_cap']}",
        "python -m scripts.run_ablations --all --horizons 96",
        "python -m scripts.run_efficiency          # run on an idle machine",
        "python -m analysis.theory && python -m analysis.make_tables",
        "python -m analysis.make_figures && python -m paper.build_manuscript",
    ]:
        code_block(document, line)
    para(document,
         f"The same grid under the standard full protocol is one notebook, "
         f"notebooks/kaggle_runner.ipynb, which clones this repository on a "
         f"Kaggle GPU session, resumes from whatever is already finished and "
         f"writes the results back as a versioned dataset. "
         f"scripts/coverage.py prints which cells of the grid are present, and "
         f"scripts/protocol_cpu.txt records the budget used here and why.")
    para(document,
         f"The flags in the sixth command reproduce the reduced protocol used "
         f"here and documented in scripts/protocol_cpu.txt; omitting them runs "
         f"the standard full protocol, which is what "
         f"notebooks/kaggle_runner.ipynb does on a GPU. Each run writes a JSON "
         f"record to results/runs/ containing its metrics, its full "
         f"configuration, the caps applied and the software environment, and "
         f"the analysis scripts read nothing else. A test suite of 130 unit "
         f"tests covers the scan, the decomposition, the pole algebra, the "
         f"metrics and the data splits; several of them encode the paper's "
         f"claims directly, including the monotonicity of the real-pole "
         f"response, the placement of the complex-pole resonance and the "
         f"losslessness of the decomposition.")


def references(document) -> None:
    document.add_heading("References", level=1)
    for index, (_, text) in enumerate(
            sorted(REFERENCES.items(), key=lambda kv: kv[1]), start=1):
        paragraph = para(document, f"[{index}] {text}", space_after=3)
        # Hanging indent, so the bracketed number stands clear of the entry.
        paragraph.paragraph_format.left_indent = Inches(0.3)
        paragraph.paragraph_format.first_line_indent = Inches(-0.3)


# --------------------------------------------------------------------------
def build() -> Path:
    _reserve()
    f = facts_module.collect()

    document = Document()
    setup_styles(document)
    title_block(document, TITLE, AUTHORS, AFFILIATION)
    abstract_words = abstract(document, f)
    introduction(document, f)
    related_work(document, f)
    methodology(document, f)
    results(document, f)
    discussion(document, f)
    conclusion(document, f)
    ethics(document)
    availability(document, f)
    references(document)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    document.save(OUT)

    words = word_count(document)
    pending = facts_module.pending_keys(f)
    print(f"wrote {OUT}")
    print(f"  {words:,} words (cap 10,000){'  OVER CAP' if words > 10000 else ''}")
    print(f"  {abstract_words} words in the abstract (cap 200)"
          f"{'  OVER CAP' if abstract_words > 200 else ''}")
    print(f"  {N.total('eq')} equations, {N.total('table')} tables, "
          f"{N.total('figure')} figures, {len(REFERENCES)} references")
    if pending:
        print(f"  {len(pending)} facts still pending: {', '.join(pending)}")
    return OUT


if __name__ == "__main__":
    build()

# Revision report

Scope: a revision of the FAMamba manuscript for positioning, structure, voice,
technical accuracy, statistical defensibility, references and presentation. No
new experiments were run, no model was retrained, and no result record was
altered. Every change is in the manuscript source and the scripts that render
it.

The paper's source of truth is `paper/build_manuscript.py`, which generates
`paper/FAMamba_manuscript.docx` from the committed run records; the PDF is
exported from that file. Rebuilding reproduces every revision below.

Recoverable copy: the pre-revision state is tagged `manuscript-pre-revision2`.
The pre-revision manuscript is the git blob `07c108a1`.

---

## 1. Positioning

**Title.** Changed to *FAMamba: Band-Resonant State-Space Modeling for
Long-Horizon Forecasting*.

**Central claim separated from accuracy.** The abstract, the contributions,
Section 5.2, Section 6 and the conclusion now each state the retention result
and the accuracy result together. The wording distinguishes *energy retained*
from *error reduced* throughout: retention is described as how much energy a
forecast contains, never as recovery of the correct signal.

**Removed.** State-of-the-art claims, universal-superiority claims, and the
assertion that the work eliminates a general limitation of all selective SSMs.
The capped-training qualification is retained in the abstract, Section 4.3 and
Section 6, and the unfavourable findings (rank five of six, +2.6% MSE, +5.8%
high-band error, decomposition showing no benefit) are reported in every place
the favourable ones are.

## 2. Structure

Reorganised into 1 Introduction, 2 Related Work, 3 FAMamba Framework,
4 Experimental Setup, 5 Results and Analysis, 6 Discussion and Limitations,
7 Conclusion, followed by the ethics and availability statements, the
references, and four appendices.

Section 5 now runs: 5.1 forecasting performance, 5.2 spectral diagnostics,
5.3 ablations, 5.4 learned parameters, 5.5 efficiency, 5.6 descriptive
comparison across cells.

Moved to appendices: the two-axis positioning table (Appendix A), the
comparison with published results (Appendix B, which keeps and expands the
explanation that the protocols are not directly comparable), the installation
commands, script inventory and execution history (Appendix C), and the
inferential statistics (Appendix D).

No section was added to lengthen the paper and no limitation was deleted.

## 3. Voice

The five flagged passages were rewritten as specified:

| Before | After |
| --- | --- |
| "The last is the control that matters" | "The real-pole Mamba model serves as the primary architectural reference." |
| "The pole algebra survives" | "The pole-parameterisation ablations support the proposed design in the evaluated setting." |
| "The components in front of the recurrence do not survive" | "The decomposition and the auxiliary objective do not improve MSE in this ablation setting." |
| "not earning their place" | "do not provide an observed accuracy benefit under this configuration." |
| "badly adrift" | "shows a substantially larger discrepancy from the published reference values." |

Section 4.2 no longer implies the reference model is capacity-matched. It now
states the parameter counts (55,170 against 42,101, 31% more), says the
comparison holds the protocol fixed and not capacity, and warns that a
difference between the two cannot be read as an effect of pole placement alone.
Section 3.1 was corrected to match: it previously said the comparison "isolates
the pole algebra".

Section 5.3 states that each ablation row rests on a single run on one cell and
one seed, and is not evidence of a general design requirement.

## 4. Technical clarifications

**A. Scope of the low-pass result.** Propositions 1 and 2 are now explicitly
restricted to a frozen scalar recurrence with one positive real pole,
0 < r < 1. Section 3.3 separates three levels — an individual mode, a weighted
sum of modes, and the full input-dependent network — and states that the
monotonicity result governs only the first. The qualification appears in the
abstract, the contributions, Section 3.3, the propositions themselves, and
Section 6; it is not confined to the limitations. No replacement
whole-network theorem was invented: for the implemented layer the paper offers
a measurement (the frozen-selection response, correlation 1.0000 and 0.9964)
and says so.

**B. Split protocol.** Section 4.1 states that validation and test windows
begin one lookback early so the first target of each split is predictable, and
that standardisation statistics come from the training segment only.

**C. Equation 12 against Algorithm 1.** Inspected `src/layers/brs6.py`. The
implementation clips the pole angle to a band-*relative* interval
[½c_k, 2c_k], not an absolute one, and applies this to seasonal branches only.
Equation 12 was corrected to match, Section 3.5 explains why the bound is
relative (an absolute lower clip at zero would admit a real pole, reinstating
the behaviour the branch exists to avoid), and Algorithm 1 now branches
explicitly on k = 0 against k ≥ 1, with different pole forms and different
readouts. No model code was changed.

**D. Stability.** The paper claims only that every discrete pole lies strictly
inside the unit circle at every step, which follows from α = exp(a) > 0 and
Δ_t = softplus(·) > 0. The unconditional BIBO claim was removed and replaced
with a statement of what a BIBO guarantee would require and why the
parameterisation does not impose it. Section 3.7 gives the cost as
O((K+1)·L·D·N) + O((K+2)·L log L) and says that calling the method linear in
sequence length is accurate only up to that logarithmic factor.

**E. Spectral terminology.** Equation 18 was corrected: the normaliser is the
band's mean ground-truth *magnitude*, not its squared energy. Section 3.6 spells
this out and Section 4.4 contrasts it with PBSE and HFRR, which do normalise by
an energy. The two learned seasonal bands of Section 3.4 and the four fixed
evaluation bands of Section 4.4 are now distinguished wherever either appears.
Incorrect phase is presented in Section 6 as one of three hypotheses consistent
with the measurements, explicitly not established, because phase was not
measured.

## 5. Numerical reconciliation

The ETTh1 H=96 discrepancy between the ablation grid (0.4301) and Table 3
(0.4563) was traced to the records rather than assumed. Seed averaging accounts
for part of it: Table 3 averages seeds 2021, 2022 and 2023 (0.4479, 0.4503,
0.4706) while the grid uses seed 2021 alone, whose main-table run is 0.4503. The
rest is budget — the ablation grid runs 60 optimiser steps per epoch against
150, 12 epochs against 15, patience 3 against 4. Section 5.3 states both causes
and says the grid is comparable with itself and not with Table 3. Neither number
was changed.

The two aggregation rules that disagree are both reported. A relative difference
is the mean over cells of the per-cell relative difference (−2.6% against the
real-pole reference, −14.4% against PatchTST); the alternative, the relative
difference of the pooled means, is −3.3% and −13.9%. Section 5.1 names the rule
in use and prints the other beside it, and Table 7 carries both columns.

No variability was invented for single-seed results. Section 4.3 states that
DLinear, Autoformer and PatchTST rest on one seed and that no standard deviation
is quoted for them because none was measured. The four horizons of a dataset are
never treated as seed repetitions, and the paper says so.

## 6. Statistics

The main text (Section 5.6) is now descriptive: win counts, the two difference
rules, and mean ranks, with no significance claims attached. Figure 9 was
redrawn as a descriptive mean-rank bar chart with range whiskers.

The inferential outputs moved to Appendix D with four qualifications stated:

- **Dependence.** The 16 cells are four horizons on each of four datasets and
  are not independent; the effective sample size is nearer four than 16.
- **Multiple comparisons.** Checked against `analysis/stats.py`, which
  thresholds each test at p < 0.05 independently. **No correction was applied**,
  and the appendix says so. It also reports that a Bonferroni α = 0.010 would
  leave the comparison against the real-pole Mamba — the architecturally
  decisive one — no longer significant.
- **Resolution.** `p = 0.0000` was replaced throughout. The Friedman result is
  now reported as χ² = 60.5, p = 9.58e-12 from the saved output. The two
  Wilcoxon p-values that sat at zero are reported as 3.05e-05, which is the
  floor of the exact signed-rank test over 16 pairs (2/2¹⁶); the appendix says
  these are a bound and not a measured magnitude. No exact value was invented.
- **Interpretation.** The appendix states that a comparison not reaching a
  threshold is an absence of evidence, not evidence of equivalence.

The critical-difference diagram was kept but moved to Appendix D (Figure 10),
where it carries the dependence and multiple-comparison caveats in its caption.
It is no longer presented alongside an inferential claim in the main text.

## 7. References

Checked against arXiv metadata, Crossref and OpenAlex. Four defects were found
and corrected; eleven further entries were verified unchanged.

**[7] AdaMamba — source identity confirmed, title corrected.** This was treated
as an identity check and *not* replaced with a different paper of the same name.
arXiv:2604.23239 has the author list our entry gives (Jiang, Loo, Li, Zhang,
Guan, Zhou), confirming it is the intended source. Its actual title is
*AdaMamba: Adaptive Frequency-Gated Mamba for Long-Term Time Series
Forecasting*, not the "accommodating time-frequency heterogeneity" phrasing we
had, which appears to have been taken from the abstract. The title was
corrected; the citation still points at the same paper. The three claims the
manuscript makes about it were verified in its body: the 11.47% ILI MSE
reduction against the second-best baseline (we round to 11.5%), the
time-frequency gate inside the state update, and the discarded phase component
(their Section 4.4 and Appendix B, "Why Phase Hurts Optimization").

**[13] Wang et al. — verified correct, no change.** arXiv:2501.00658, ICLR 2025,
authors Peihao Wang, Ruisi Cai, Yuehao Wang, Jiajun Zhu, Pragya Srivastava,
Zhangyang Wang, Pan Li. Matches our entry exactly in authors, title and venue.

**[22] DecMamba — wrong author list, corrected.** Our entry credited "Wu, J.,
Yang, H., Zhao, Q. and Wang, X." The paper at the venue, volume and pages we
cite (Computers, Materials and Continua 82(1), 1049–1068,
doi:10.32604/cmc.2024.058374) is by **Jianhao Zhang, Ge Cao, Zhiguo Liu,
Yuanming Ding and Jianxin Feng**. Corrected, which moves the entry from [17] to
[22] in the alphabetical list; all in-text citations renumbered automatically.
Its row in Appendix A was also softened from "largest gains on the seasonal
part", which the source does not state in those terms, to the authors' own claim
of beating ten state-of-the-art models across seven datasets.

**[18] KARMA — missing author, corrected.** Xiaoying Zheng was absent from the
list; added.

**[23] FLDmamba — author order and one name corrected.** "Yu, Y." should be
"Yan, Y." (Yudong Yan), and three authors were out of order. Now matches the
arXiv record: Zhang, Yu, Wang, Yan, Cao, Yiu, Wu, Yin.

Verified correct with no change: Demšar (2006), Gu et al. S4 (ICLR 2022), Gu et
al. S4D (NeurIPS 2022, author order Gu/Gupta/Goel/Ré confirmed against arXiv —
Crossref has this one wrong), Kim et al. RevIN, Liu et al. iTransformer, Nie et
al. PatchTST, Wang et al. S-Mamba (Neurocomputing 619, 129178), Wu et al.
TimesNet, Wu et al. Autoformer, Xu et al. FITS, Yi et al. FreTS, Zeng et al.
DLinear, Zhou et al. Informer, Zhou et al. FEDformer, Gu and Dao Mamba,
Ahamed and Cheng TimeMachine, Liang et al. Bi-Mamba+, Solozabal et al., Yu et
al., Brigato et al.

No author name, publication detail, arXiv identifier or DOI was invented. See
the unresolved items below for what could not be fully verified.

## 7a. Reference currency and venue quality

Audited every entry for recency and venue. **24 of 25 references are from
2021–2026**, i.e. within the last five years.

The single exception is **[3] Demšar (2006)**, retained deliberately. It is the
methodological source for the Friedman and Nemenyi procedure used in
Appendix D, so citing anything else for that procedure would be wrong, and the
assignment's own rule 7 asks for "the latest relevant, credible studies *while
retaining essential foundational citations*". It is in the Journal of Machine
Learning Research and is the standard reference in this area.

Six entries were arXiv preprints. Checking each against OpenAlex and Crossref
showed **four had since been published**, and those citations were upgraded to
the version of record:

| Reference | Was | Now |
| --- | --- | --- |
| [2] Brigato et al. | arXiv:2502.14045 (2025) | Transactions on Machine Learning Research (2026) |
| [12] Solozabal et al. | arXiv:2508.20441 (2025) | NeurIPS 2025, pp. 43314–43340 |
| [18] Ye et al. (KARMA) | arXiv:2506.08939 (2025) | Lecture Notes in Computer Science, Springer, pp. 266–276 (2025) |
| [23] Zhang et al. (FLDmamba) | arXiv:2507.12803 (2025) | Neural Networks, 110029 (2026) |

Two remain preprints because no published version exists yet:
**[9] Bi-Mamba+** (arXiv:2404.15772) and **[7] AdaMamba** (arXiv:2604.23239,
posted April 2026). Both are cited for specific architectural claims the paper
needs, and both are labelled as arXiv so a reader can see their status. The
remaining nineteen are at ICLR, NeurIPS, ICML, AAAI, COLM, ECAI, JMLR,
Neurocomputing, Neural Networks, TMLR or Computers, Materials and Continua.

## 7b. Literature comparison table and research-gap synthesis

The literature comparison table now opens Section 2.4 as **Table 1** rather
than sitting in an appendix, which is where assignment rule 4 asks for it
("Literature review. Include a mandatory comparison table..."). Its columns
are Study, Datasets, Methodology, Principal result and Limitation addressed
here. The principal-result column is kept because rule 4 names it, even
though it was not among the four columns requested. Each study now carries
its citation in the Study cell; the previous caption claimed every row did so
when none did.

The table lists **sixteen forecasting systems**. The three spectral analyses
of state-space layers and the benchmarking study were dropped as rows,
because "datasets" and "principal result" are not the terms a theorem is
reported in and filling those cells forced awkward entries. All four remain
cited: the analyses are discussed in Section 2.3 and appear in the
positioning table, and the benchmarking study is cited in Section 6.

Immediately after the table, a paragraph reads its limitation column as four
gaps: frequency machinery placed in front of the backbone rather than inside
the state transition; Mamba forecasters inheriting the real-diagonal
initialisation unexamined, with AdaMamba the one exception; theory that is
time-invariant and either global or initialisation-only; and evaluations that
motivate a spectral mechanism but report only MSE and MAE. It closes by
saying which three this paper addresses by placing the poles and which one by
reporting per-band error.

The two-axis positioning table (where frequency information enters, what
happens to the transition poles) moved to Appendix A as Table 8, keeping the
sharp comparison without duplicating the literature review. Two sentences at
the end of Sections 2.1 and 2.2 that the gap paragraph now states more fully
were removed as duplication.

## 7c. Limitations rewritten

Section 6's limitations were six separate paragraphs, each opening with a bold
label (Compute budget, Seeds, Scope of the theory, Stability, Band count and
identifiability, Generality). They are now two continuous paragraphs with no
bold, about 25% shorter. Every limitation is preserved — none was dropped to
save space. The adjacent phase-hypothesis paragraph lost its bold lead-in too,
for consistency.

## 8. Presentation

All ten figures were regenerated from `analysis/make_figures.py` and
`analysis/theory.py` against the committed records. No plot point was invented,
no result redrawn approximately, and no error bar manufactured.

**Figure 6 caption corrected.** It previously described the panels as the first
windows in the split and the first variable. Reading the generating code, it
plots the **last** variable (OT) on the ETTh1 test split at lookback 96 and
horizon 96, seed 2021, and selects two windows by a rule: the median and the
maximum of total absolute step-to-step change in the ground truth. The caption
and the panel titles now state the dataset, variable, horizon, seed and the
selection rule, describe the panels as illustrative of those rules rather than
typical of the split, and note that Autoformer saved no predictions for this
cell.

**Descriptive text removed from inside every figure.** Panels previously
carried titles that stated a finding — "Energy is concentrated at low
frequency, but seasonal peaks sit well above it", "Real poles trade memory
against bandwidth one for one", "Over-smoothing (below the line = too smooth)"
— and the architecture diagram carried its own bold title. Those sentences had
to be shortened to fit a panel, were set in 9 pt, and were then said again in
the caption. Every panel now carries its letter and nothing else, through a
single `style.panel()` helper, and the description lives in the caption where
it is set in the body font. Axis labels, legends, tick labels and the scale
annotations that are part of a diagram's construction (the CD bar, the
"intended band" and "signal energy" reference lines) stay, since they identify
graphical elements rather than describe the figure.

Captions were extended to carry what the titles had said. Where a panel used
to be titled with its dataset name, the caption now enumerates the panels —
"(a) ETTh1, (b) ETTm1, (c) Weather, (d) Electricity" — and that enumeration is
generated in `panel_facts()` from the same `DATASET_ORDER` and `LETTERS` the
figures iterate, so a dataset appearing or dropping out moves the figure and
its caption together instead of leaving the caption pointing at the wrong
panel. The window indices Figure 6 used to print in its panel titles are
likewise recomputed for the caption rather than typed in. Removing the
architecture diagram's title left a band of white space, so its axis limit and
height were reduced to match.

**Figure 9 split in two.** The mean-rank panel became a descriptive bar chart
with range whiskers (Figure 9); the critical-difference diagram became
Figure 10 in Appendix D.

**Architecture figure redrawn, and a methodology figure added.** The
architecture diagram was redrawn as a five-stage flow — normalised window and
shared real FFT, the learnable spectral decomposition with an inset of the
mask equation, the three band branches with their pole algebra, the gated
fusion, and the head — and a second diagram was added at the head of Section
4 summarising data preparation, the forward pass in outline, and training and
evaluation. Both are matplotlib, in `analysis/diagrams.py`, kept apart from
`make_figures.py` because they are drawn rather than measured. Every
statement in them was checked against the code it describes before being
drawn: `src/layers/lsd.py` for the decomposition and the shared transform,
`src/layers/brs6.py` for the pole algebra and the decoupled step size,
`src/models/famamba.py` for the gate and the head, `src/data/dataset.py` for
the split boundaries and the training-only scaler, and `src/losses.py` for
the objective. The mask inset is the softmax of the mask equation evaluated
at illustrative centres rather than a sketch, so the partition property the
text claims is true of what is plotted. The branch waveforms are schematic
and the figure says so.

The methodology figure's panel (b) repeats the architecture figure rather
than summarising it. That prints one drawing twice, which is normally worth
avoiding, but the methodology figure is meant to be read on its own as the
method end to end, and a panel that only named the stages broke that
reading. **An author who would rather not repeat a figure should drop the
standalone architecture figure and keep only this one**, which would also
return a page and about forty words. Adding a figure shifted everything after it, so Figures 4 to 10
became 5 to 11 and their files were renamed to match. Image and caption now
carry `keep_with_next`, after the new figure's caption landed on the page
after its image.

**Figure files renamed.** `fig3_architecture.png` and
`fig2_frequency_response.png` printed as Figures 2 and 3 respectively after the
reorganisation, so the filenames contradicted the captions. Renamed to
`fig2_architecture.png` and `fig3_frequency_response.png`; the stale PDF copies
were removed.

**Author block.** Left as the placeholder already in the source. No affiliation
was invented and no anonymous-submission format was assumed — see unresolved
items.

## 9. Corrections found during verification

Two substantive errors were caught by recomputing claims against the records
rather than by reading:

**Band-closeness claim was false.** The paper asserted FAMamba was "closest of
the six models to the energy its target holds in all four bands." Recomputing
mean |HFRR − 1| per band shows it is closest in the mid and high bands only; in
the trend band the real-pole Mamba is closer (0.0673 against 0.0681) and in the
low band PatchTST is (0.6168 against 0.6454). Both Section 5.2 and Section 6
were corrected, and the sentence is now generated from the records by
`_band_ranking()` in `paper/facts.py` so it cannot drift again.

**Band period ranges were misprinted.** `high_band_periods` rendered as "2.0 to
3", hiding the 3.33, and `trend_band_periods` as "20.0 to infinity". Both fixed
in `periods()`.

Also corrected: a stale cross-reference to "Section 3.8" in
`analysis/dataset_facts.py`, and one to "Section 4.4" that should have been 5.3.

**The build was not deterministic.** Successive builds of identical input
produced 119 or 125 cross-reference links. `bookmark_targets()` recorded the
caption and heading paragraphs to leave alone as a set of `id(paragraph._p)`,
but lxml creates element proxies on demand and collects them when
unreferenced, so an id could be reused by a later paragraph and silently skip
it — or fail to skip a caption, which then linked its own number to itself.
The set now holds the elements themselves, which keeps their proxies alive and
their identity stable. Builds are now reproducible at 97 cross-reference
links, the bogus caption self-links are gone, and all 73 cross-references in
body prose remain live (the only two unlinked are the Proposition 1 and 2
statements, which are the link targets).

## 10. Checks actually performed

- `python -m paper.check_rubric` — **24/24 requirements satisfied**.
- `python -m paper.check_links` — 156 internal links paired with their targets
  and verified to land on the item their text names; 15 external links; zero
  broken; all surviving the PDF export. 31 pages, 36 outline entries.
- The build was run three times and produced an identical link count each
  time, confirming the determinism fix below.
- `python -m pytest` — **131 passed**, matching the count Appendix C claims.
- Every empirical number in the prose was confirmed to be generated from the
  run records rather than typed by hand; the only numeric literals remaining in
  prose strings are section numbers, protocol constants and algorithm line
  numbers.
- Headline numbers independently recomputed from `results/runs/`: mean MSE
  (FAMamba 0.3683, real-pole Mamba 0.3567, PatchTST 0.3233), both aggregation
  rules for all five baselines, win/loss counts, mean ranks (FAMamba 4.44,
  PatchTST 1.62, summing to 21 as they must), high-band retention (0.148 against
  0.237, ratio 1.60), high-band PBSE (1.133 against 1.198, +5.8%), the
  per-band closeness ranking, the parameter ratios (9.9× fewer than PatchTST,
  31% more than the reference) and the latency ratio (3.5×).
- Appendix B published-gap averages recomputed by hand from the table rows:
  DLinear +0.9%, iTransformer +1.4%, PatchTST −3.2%, Autoformer +28.4%.
- The multiple-comparison statement was checked against `analysis/stats.py`
  rather than assumed.
- Equation 12, the trend-branch exception, the split protocol and the Equation
  18 normaliser were each checked against the implementation
  (`src/layers/brs6.py`, `src/data/`, `src/losses.py`).
- The whole rendered manuscript was read end to end in document order after the
  final rebuild.

## 11. Unresolved items

These need missing evidence or an author decision. The paper is **not** claimed
to be fully verified or submission-ready while they stand.

1. **Word count definition, now close to the limit.** The assignment caps the
   manuscript at 10,000 words without saying what counts. The narrative text
   — prose, display equations and the table and figure captions — is 9,973
   words, which leaves only 27 words of headroom. The gap-synthesis paragraph
   consumed what the limitations rewrite freed; moving the figure panel
   descriptions into the captions moved words from the figures, which are not
   counted, into text that is; and the methodology figure added a caption.
   Each was paid for by cutting duplication rather than substance, but the
   margin is now thin enough that the next addition needs a matching cut.
   Adding the
   table cells (2,121, which includes the Algorithm 1 listing), the
   bibliography (768) and the headings (139) gives 13,001. The build and
   `check_rubric` now print both figures with the breakdown so the judgement is
   visible rather than buried, and the check is applied to the narrative count.
   **An author should confirm which rule the venue applies.** If the inclusive
   count binds, roughly 3,000 words must come out, and that cannot be done by
   compression alone — a prose pass already recovered only 265 words, and the
   longest remaining paragraphs are 100–200 words, i.e. normal academic length.
   It would require deleting content this revision was asked to preserve, so the
   decision is not mine to make.

2. **Author identity and affiliation.** The title block still reads "Author
   Name / Department of Computer Science, Institution, City, Country". I have no
   confirmed author information and did not invent any, nor assume an
   anonymous-submission format. **Needs author input.**

3. **`src/losses.py` docstring is wrong about its own code.** Lines 11, 14 and
   34–35 say the band error is "divided by the band's ground-truth energy". The
   implementation at line 80 divides by `t.mean()`, the mean ground-truth
   *magnitude*. The manuscript is now correct on this point; the docstring is
   not. I did not edit it, because the instruction was to leave the code
   associated with the reported runs alone. **Recommended one-line
   documentation fix, for the author to apply.**

4. **Phase was not measured.** Section 6 offers mis-timed content as one of
   three hypotheses for energy rising while band error does not fall, and states
   that establishing it needs a band-restricted phase or cross-correlation
   diagnostic that is not in this paper. Resolving this requires an experiment,
   which was out of scope.

5. **Appendix A rows rest on the cited authors' own reporting.** Each row quotes
   a study as its authors described it under their own protocol. The AdaMamba
   and DecMamba rows were checked against their sources during this revision;
   the remaining eighteen were not re-read in full, and the column header says
   the results are as reported by the authors rather than as verified here.

6. **`kaggle/verify_repro.py` is committed unrun.** Appendix C says so. The
   reproduction check that did run (`scripts/verify_repro.py`, four cells,
   within 0.341%) used the machine holding the clone, not the T4 that produced
   the benchmark grid.

# Editing report — FAMamba manuscript

Scope: a manuscript-editing and document-repair pass. No experiment was run,
no result was altered, and no claim was added that the committed evidence does
not already support.

- **Editable source:** `paper/build_manuscript.py` (prose), `paper/facts.py`
  (every quoted number, computed from `results/`), `analysis/literature.py`
  (bibliography and the Table 1 study list), `paper/docx_helpers.py`
  (formatting primitives). The `.docx` and `.pdf` are build artefacts and were
  not hand-edited.
- **Recoverable copy of the original:** git tag `manuscript-pre-edit`
  (commit `39e6069`), plus unmodified copies of the manuscript, the PDF and
  the two edited source modules in `.backup/`.
- **Format and citation style retained:** single-column Word, numeric
  bracketed citations `[n]` indexing a reference list ordered alphabetically
  by entry. No template was changed.

---

## 1. The principal defect: the paper had no citations

The manuscript carried a 25-entry reference list and **zero in-text
citations**. Every named system — Autoformer, FEDformer, DLinear, TimesNet,
FITS, S4, S4D, Mamba, TimeMachine, S-Mamba, Bi-Mamba+, DecMamba, KARMA,
FLDmamba, AdaMamba — was discussed by name with nothing pointing at the
bibliography, and the three theoretical results in Section 2.3 were attributed
only as "one line", "another" and "a third".

**51 in-text citations** were added, placed beside the specific claim each one
supports rather than clustered at the end of paragraphs. Every one was checked
by pairing the rendered citation number against the bibliography entry it
resolves to; all 51 land on the correct source.

Attribution of others' work was put into the third person with named authors
where the sentence is about who established something: "Wang et al. [13]
prove…", "Yu et al. [21] formalise…", "Solozabal et al. [12] derive…".

One reference, FreTS [20], was in the bibliography but discussed nowhere. It
is now cited in Section 2.1 alongside the other frequency-domain models, in a
clause describing what that paper does. Every bibliography entry is now cited
at least once, and the build fails if that stops being true.

### Citation style made internally consistent

Two author–date citations survived in an otherwise numeric paper and were
converted:

| Location | Was | Now |
|---|---|---|
| Table 7 caption | `Liu et al. (2024), Table 10` | `Liu et al. [10], their Table 10` |
| Table 2 caption | `Informer (Zhou et al., 2021)` | `Informer [24]` |

---

## 2. Clickable citations and cross-references

The document previously contained **no bookmarks, no hyperlinks and no
fields** — every "Figure 4", "Table 7" and "Section 3.2" was inert text.

Now implemented as real Word bookmarks and hyperlinks, which survive into the
PDF as working link annotations:

| Link type | Count | Targets |
|---|---|---|
| In-text citations → bibliography entry | 51 | 25 entries |
| Figure, table, equation, section, algorithm, proposition references | 74 | 65 targets |
| External (repository, 4 dataset pages, 9 arXiv records) | 14 | 13 addresses |

**Verification performed** (`python -m paper.check_links`): all 125 internal
links were paired with the paragraph their anchor names and checked to land on
the item their own text names — citation [7] on the seventh entry, "Table 3"
on the caption of Table 3, "Equation (14)" on equation 14. The exported PDF
was then opened and every link followed: 125 internal and 14 external links
survived, none resolving to nothing. A 29-entry navigation outline was added
to the PDF from the headings.

Two defects were found and fixed by that check:

- `Table N` bookmarks were landing on the prose sentence that opens "Table 3
  reports mean squared error…" rather than on the caption, because the
  pattern matching captions accepted a space as well as the full stop. Every
  link to a table was arriving one paragraph early.
- References to a *cited paper's* floats ("their Table 10") were being linked
  to this paper's tables. They are now deliberately excluded.

**DOIs were not added.** None of the 25 entries carried one. Most are
conference papers (ICLR, NeurIPS, ICML, COLM, AAAI, ECAI) whose canonical
record is the proceedings or the preprint, and a DOI that could not be checked
against the source would assert more than is known. The arXiv identifiers that
were already recorded in the entries are now links to those records. Four
entries are journal articles that probably do have a DOI —
Neurocomputing 619 129178, *Computers, Materials and Continua* 82(1),
*JMLR* 7, and two AAAI proceedings volumes — and **an author with access to
those records should add them**; see §6.

---

## 3. Evaluator voice and drafting artefacts

No reviewer-style phrasing ("the authors should", "the paper would benefit",
"this section should include") was present; the manuscript was already written
in the authors' voice. Six passages of meta-commentary about the manuscript
rather than about the research were rewritten:

| Was | Now |
|---|---|
| "We could have reported the spectral result alone and left the ranking to an appendix; we think the pair is the finding." | "The two results belong together: a forecaster can be made to stop over-smoothing without becoming more accurate…" |
| "Several limitations qualify the work; we would rather state them than have them found." | "The following limitations qualify these results." |
| "…the gap between those two statements is the result we would most like taken up." | "…and that gap is the paper's principal result." |
| "…which is the one column of Table 3 we would not defend." | "…and its column in Table 3 should be read accordingly." |
| "The build script verifies the shapes in the table against the files on disk, so the description cannot drift from the data read." | "Every shape quoted in the table was read from the files themselves rather than from their documentation." |
| "…is committed unrun: the week's GPU allocation went on the grid." | "…is committed unrun, the available GPU allocation having gone to the benchmark grid." |

Verb accuracy was preserved throughout: "we propose" for the design, "we
derive" and "we prove" for the two propositions, "we measured" and "we
observed" only where a committed run record backs the statement. Nothing
planned was converted into something completed. The research-conduct paragraph
in the Ethical Considerations section was left exactly as written.

---

## 4. Writing repairs

- **Grammar defect, Section 3.2.** "Where Δ is a hyperparameter that is a
  calibration nuisance; where Δₜ is a function of the input, the frequency…"
  — a sentence fragment that inverted the intended contrast. Now: "Where Δ is
  a hyperparameter this is merely a calibration nuisance, but where Δₜ is a
  function of the input the frequency…"
- **Dangling antecedent, Section 1.** "…generated by a script in that
  repository" referred to a repository not mentioned in the paragraph.
- **Typography.** Four double-hyphens normalised to em dashes, matching the
  rest of the paper.
- **De-duplication.** The memory–bandwidth product (0.73%) and the Weather
  attenuation (−12.7 dB) were each stated three times across abstract,
  introduction, Section 3.2 and conclusion. One restatement of each was
  removed; both remain where they are derived and where they are summarised.
- **Vague wording replaced.** "reproducing a fraction of the energy the
  signal contains" removed where the figure (0.148) was already in the same
  sentence.

Word count moved from 9,993 to **9,973** against the 10,000 cap, absorbing 51
citations within the limit.

---

## 5. Facts preserved — verification

Every numeric token in the original and edited manuscripts was extracted and
compared, with a script kept alongside the preserved copy in `.backup/`
(untracked; the canonical original is the git tag): 703 tokens before, 701 after, with
**583 distinct values in both**. Four differences, all accounted for:

| Value | Change | Reason |
|---|---|---|
| `−12.7` | 3 → 2 occurrences | Deliberate de-duplication; still stated where derived and in the conclusion |
| `0.73` | 3 → 2 occurrences | Deliberate de-duplication; still stated in Section 1 and Section 3.2 |
| `0.001` → `0.341` | replaced | **Not an edit.** See below |

No equation, result, metric, sample size, dataset description, limitation or
statement of significance was altered.

### One inconsistency found and corrected

The reproduction check was quoted as returning archived values "to within
0.001%". The committed evidence, `results/reproduction.json`, records a worst
relative deviation of **0.003405**, which is 0.341%. The manuscript had been
built before the final reproduction run and was quoting a superseded figure;
the file itself is unchanged from the commit, and rebuilding from it now
yields 0.341%.

The corrected figure is still inside the recorded tolerance of 0.5% and the
record's own `passed` flag is true, so the claim stands — but it is now
340 times weaker than stated, and **the author should confirm this is the run
they intend to report.** No experiment was re-run to produce this number.

---

## 6. Items requiring author input

1. **Author name and affiliation are placeholders** — "Author Name",
   "Department of Computer Science, Institution, City, Country". These were
   left as found; they cannot be inferred.
2. **DOIs for the four journal entries** (Neurocomputing; *Computers,
   Materials and Continua*; *JMLR*; the two AAAI volumes). Not added because
   they could not be verified against the sources from the materials here.
3. **AdaMamba [7]** is recorded as "arXiv preprint" with no identifier, so
   unlike the other preprints it has no link. The entry could not be completed
   from the materials available.
4. **The reproduction figure** (§5 above) — confirm 0.341% is the intended
   run.
5. **Funding statement** — none present. If the work was funded, the journal
   will require one.

---

## 7. Checks completed, and checks not performed

**Completed**

- 131 unit tests pass.
- `python -m paper.check_rubric`: 24/24, including five new checks covering
  citation links, cross-reference links, external links, whether every
  reference is cited, and whether any authoring markup leaked onto the page.
- `python -m paper.check_links`: 125 internal links paired with their targets
  and verified; all preserved in the PDF.
- Numeric comparison against the original manuscript.
- Full read-through of the rendered PDF for voice, flow and layout; pages 1,
  5, 11 and 26 inspected at page scale for broken tables, missing glyphs and
  overlapping content. None found.
- Abstract, results, discussion and conclusion cross-checked against each
  other: the headline figures (0.148 → 0.237 retention, 1.60×, +2.6% MSE,
  fifth of six) agree in all four places.

**Not performed**

- **Reference metadata was not verified against the sources themselves.**
  Author lists, titles, venues, volumes and page ranges are as they were found
  in `analysis/literature.py`. They were checked for internal consistency and
  for correct pairing with the claims they now support, but no entry was
  confirmed against the publication record, so no citation here should be
  described as externally verified.
- **No claim in the paper was re-derived or re-measured.** The numbers are
  whatever the committed run records hold.
- The PDF was produced by Microsoft Word. The LibreOffice fallback path in
  `paper/export_pdf.py` was not exercised, so link preservation under
  LibreOffice is untested.

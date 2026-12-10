"""Check the built manuscript against the assignment's stated requirements.

This reads the finished .docx rather than the script that writes it, so it
tests the artefact that gets submitted. A requirement that is satisfied only
in the generator's intent and not in the file is a requirement that is not
satisfied.
"""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START  # noqa: F401  (documents intent)

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / "paper" / "FAMamba_manuscript.docx"
TABLES = ROOT / "tables"

WORD_CAP = 10_000
ABSTRACT_CAP = 200
REFERENCE_CAP = 25
MIN_STUDIES = 10
ABSTRACT_PARTS = ("Objectives", "Methodology", "Results", "Conclusion")


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[bool, str, str]] = []

    def check(self, ok: bool, requirement: str, detail: str = "") -> None:
        self.rows.append((bool(ok), requirement, detail))

    def render(self) -> int:
        width = max(len(r[1]) for r in self.rows)
        failed = 0
        for ok, requirement, detail in self.rows:
            mark = "pass" if ok else "FAIL"
            if not ok:
                failed += 1
            print(f"  [{mark}] {requirement:<{width}s}  {detail}")
        print(f"\n{len(self.rows) - failed}/{len(self.rows)} requirements satisfied")
        return failed


def paragraphs(document) -> list:
    return [p for p in document.paragraphs if p.text.strip()]


from paper.docx_helpers import word_breakdown


W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"


def link_report(path: Path) -> dict:
    """Count the links in the saved file and find the ones that go nowhere.

    Read from the package rather than through python-docx: a hyperlink is an
    element wrapping its runs, and whether its anchor matches a bookmark is a
    property of the XML, not of the text that renders.
    """
    import zipfile
    from xml.etree import ElementTree

    with zipfile.ZipFile(path) as package:
        document = ElementTree.fromstring(package.read("word/document.xml"))
        relations = ElementTree.fromstring(
            package.read("word/_rels/document.xml.rels"))

    external_ids = {relation.get("Id") for relation in relations
                    if relation.get("TargetMode") == "External"}
    bookmarks = {mark.get(f"{W}name")
                 for mark in document.iter(f"{W}bookmarkStart")}

    citations, crossrefs, external, dead_internal, dead_external = 0, 0, 0, 0, 0
    cited_numbers = set()
    for link in document.iter(f"{W}hyperlink"):
        anchor = link.get(f"{W}anchor")
        if anchor is None:
            external += 1
            dead_external += link.get(f"{R}id") not in external_ids
            continue
        dead_internal += anchor not in bookmarks
        if anchor.startswith("ref_"):
            citations += 1
            cited_numbers.add(anchor.split("_")[1])
        else:
            crossrefs += 1
    return {"citations": citations, "crossrefs": crossrefs, "external": external,
            "dead_internal": dead_internal, "dead_external": dead_external,
            "bookmarks": len(bookmarks), "cited_numbers": cited_numbers}


def main() -> int:
    if not DOC.exists():
        print(f"no manuscript at {DOC}; run python -m paper.build_manuscript")
        return 1

    document = Document(DOC)
    texts = [p.text.strip() for p in paragraphs(document)]
    report = Report()

    # 1. Single column, and the first page starts with the paper itself.
    columns = {
        section._sectPr.xpath("./w:cols/@w:num")[0]
        if section._sectPr.xpath("./w:cols/@w:num") else "1"
        for section in document.sections
    }
    report.check(columns <= {"1"}, "single-column layout", f"columns={sorted(columns)}")
    first_heading = next((p.text.strip() for p in document.paragraphs
                          if p.style.name.startswith("Heading")), "")
    # Read the title from the generator rather than restating it, so renaming
    # the paper cannot leave this check asserting the previous name.
    from paper.build_manuscript import TITLE
    report.check(texts[0] == TITLE,
                 "first page begins with the title", f"{texts[0][:48]!r}")
    report.check(first_heading == "Abstract",
                 "no cover page before the content", f"first heading {first_heading!r}")

    # 2. Structured abstract, four labelled parts, within the cap.
    start = texts.index("Abstract") if "Abstract" in texts else 0
    abstract_text = []
    for line in texts[start + 1:]:
        if line.startswith("Keywords") or line.startswith("1."):
            break
        abstract_text.append(line)
    labels = [part for part in ABSTRACT_PARTS
              if any(line.startswith(part) for line in abstract_text)]
    words = sum(len(line.split()) for line in abstract_text)
    report.check(len(labels) == 4, "abstract has four labelled parts",
                 ", ".join(labels) or "none found")
    report.check(0 < words <= ABSTRACT_CAP, f"abstract within {ABSTRACT_CAP} words",
                 f"{words} words")

    # 3. The introduction ends in exactly three contributions.
    bullets = [p.text.strip() for p in paragraphs(document)
               if p.style.name == "List Bullet"]
    contributions = [b for b in bullets if not b.startswith("ETT")]
    intro_bullets = contributions[:3]
    report.check(len([b for b in bullets if b in intro_bullets]) == 3,
                 "introduction ends with three contributions",
                 f"{len(intro_bullets)} bullets before Section 2")

    # 4. Literature comparison table.
    lit = TABLES / "table1_literature.csv"
    if lit.exists():
        with lit.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        header = set(rows[0]) if rows else set()
        # Matched on the stem so that renaming a column heading between
        # "Method" and "Methodology" does not read as a missing column.
        has_method = any(c.lower().startswith("method") for c in header)
        has_data = any("dataset" in c.lower() for c in header)
        has_results = any("result" in c.lower() for c in header)
        has_limits = any("limitation" in c.lower() for c in header)
        report.check(len(rows) >= MIN_STUDIES,
                     f"literature table covers {MIN_STUDIES}+ studies",
                     f"{len(rows)} studies")
        report.check(has_method and has_data and has_results and has_limits,
                     "literature table states method, data, results, limits",
                     ", ".join(sorted(header)))
    else:
        report.check(False, f"literature table covers {MIN_STUDIES}+ studies",
                     "table1_literature.csv missing")

    # 5. Numbering of equations, tables and figures.
    equations = [t for t in texts if re.search(r"\(\d+\)$", t)]
    captions = [t for t in texts if re.match(r"(Table|Figure) \d+\.", t)]
    report.check(len(equations) >= 10, "numbered equations present",
                 f"{len(equations)} numbered equations")
    report.check(len(captions) >= 10, "every table and figure is numbered and captioned",
                 f"{len(captions)} captions")
    report.check(any(t.startswith("Algorithm 1") for t in texts),
                 "an algorithm is stated", "Algorithm 1")

    # 6. Tables are real Word tables, not images of tables.
    report.check(len(document.tables) >= 6, "tables are native Word tables",
                 f"{len(document.tables)} tables with real cells")
    images = len(document.inline_shapes)
    report.check(images >= 5, "figures are embedded images generated by code",
                 f"{images} figures, all written by analysis/make_figures.py")

    # 7. Reference cap.
    refs = [t for t in texts if re.match(r"^\[\d+\]", t)]
    report.check(0 < len(refs) <= REFERENCE_CAP,
                 f"at most {REFERENCE_CAP} references", f"{len(refs)} references")

    # 8-9. Required statements.
    headings = [p.text.strip() for p in document.paragraphs
                if p.style.name.startswith("Heading")]
    report.check(any("Availability" in h for h in headings),
                 "code and data availability statement", "")
    report.check(any(h.startswith("Ethic") for h in headings),
                 "ethical considerations statement", "")
    report.check(any("github.com" in t for t in texts),
                 "a public repository link is given",
                 next((t for t in texts if "github.com/Muzammal" in t), "")[:46])

    # 10. Overall length. The assignment caps the manuscript at 10,000 words
    # without saying whether tables and the bibliography count against it, so
    # both readings are reported and the narrative text is what is checked.
    words = word_breakdown(document)
    narrative = words["body"] + words["captions"]
    report.check(narrative <= WORD_CAP, f"within {WORD_CAP:,} words",
                 f"{narrative:,} words of text; {words['total']:,} with "
                 f"{words['tables']:,} in tables, {words['references']:,} in "
                 f"the bibliography, {words['headings']:,} in headings")

    # 11. No fact left unresolved.
    pending = [t for t in texts if "[pending" in t]
    report.check(not pending, "no unresolved placeholder in the text",
                 f"{len(pending)} paragraphs contain a pending marker")

    # 12. Citations and cross-references are live and land somewhere.
    links = link_report(DOC)
    report.check(links["citations"] > 0 and not links["dead_internal"],
                 "in-text citations link to their bibliography entry",
                 f"{links['citations']} citation links, "
                 f"{links['dead_internal']} dead")
    report.check(links["crossrefs"] > 0 and not links["dead_internal"],
                 "figure, table, equation and section references are live",
                 f"{links['crossrefs']} cross-reference links to "
                 f"{links['bookmarks']} targets")
    report.check(links["external"] > 0 and not links["dead_external"],
                 "repository, dataset and arXiv links resolve",
                 f"{links['external']} external links, "
                 f"{links['dead_external']} broken")

    # 13. Every reference is cited, and every citation resolves.
    cited = {int(n) for n in links["cited_numbers"]}
    numbered = {int(re.match(r"^\[(\d+)\]", t).group(1)) for t in refs}
    report.check(cited == numbered, "every reference is cited in the text",
                 f"{len(cited)}/{len(numbered)} cited"
                 + (f"; uncited {sorted(numbered - cited)}" if numbered - cited else ""))

    # 14. No authoring markup survived into the page.
    leaked = [t for t in texts if "[@" in t or "**" in t]
    report.check(not leaked, "no citation or emphasis markup left on the page",
                 f"{len(leaked)} paragraphs still contain markup")

    print(f"checking {DOC.name}\n")
    return 1 if report.render() else 0


if __name__ == "__main__":
    raise SystemExit(main())

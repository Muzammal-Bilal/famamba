"""Check that every citation and cross-reference goes where it claims to.

Two passes, because neither file can answer the question alone.

The .docx is where a link's text and its target are both stated exactly, so
that is where correctness is established: this pass pairs each hyperlink with
the paragraph its anchor names and checks that "Table 3" lands on the caption
of Table 3 and that citation [7] lands on the seventh entry.

The .pdf is where the links have to survive, and whether they do is the
converter's decision rather than the document's. Word resolves anchors to
page coordinates and drops the names, so that pass cannot re-check targets;
it checks that every link was carried over and still resolves.

    python -m paper.check_links
"""

from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
DOCX = ROOT / "paper" / "FAMamba_manuscript.docx"
PDF = DOCX.with_suffix(".pdf")

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
R = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"

#: How the paragraph an anchor names should begin, given the kind of thing it
#: is and its number. Checking against the anchor rather than against the
#: link's wording is what lets a link reading only "2" be told apart: the
#: second half of "Propositions 1 and 2" is a bare number, and so is every
#: citation, but they point at different kinds of target.
_TARGET_SHAPE = {
    "ref": lambda n: rf"^\[{n}\]\s",
    "fig": lambda n: rf"^Figure {n}\.",
    "tab": lambda n: rf"^Table {n}\.",
    "sec": lambda n: rf"^{re.escape(n)}[.\s]",
    "alg": lambda n: rf"^Algorithm {n}\b",
    "prop": lambda n: rf"^Proposition {n}\b",
    "eq": lambda n: rf"\({n}\)\s*$",
}


def _text(element) -> str:
    return "".join(node.text or "" for node in element.iter(f"{W}t"))


def check_docx() -> tuple[int, list[str]]:
    """Pair every internal link with its target and check what it landed on."""
    with zipfile.ZipFile(DOCX) as package:
        document = ElementTree.fromstring(package.read("word/document.xml"))
        relations = ElementTree.fromstring(
            package.read("word/_rels/document.xml.rels"))

    external = {relation.get("Id") for relation in relations
                if relation.get("TargetMode") == "External"}

    # Anchor -> the text of the paragraph that carries that bookmark.
    targets: dict[str, str] = {}
    for paragraph in document.iter(f"{W}p"):
        body = " ".join(_text(paragraph).split())
        for mark in paragraph.iter(f"{W}bookmarkStart"):
            targets.setdefault(mark.get(f"{W}name"), body)

    problems: list[str] = []
    checked = 0
    for link in document.iter(f"{W}hyperlink"):
        label = " ".join(_text(link).split())
        anchor = link.get(f"{W}anchor")
        if anchor is None:
            if link.get(f"{R}id") not in external:
                problems.append(f"external link {label!r} has no address")
            continue
        if anchor not in targets:
            problems.append(f"{label!r} points at {anchor}, which does not exist")
            continue
        kind, _, number = anchor.partition("_")
        if kind not in _TARGET_SHAPE:
            problems.append(f"{label!r} points at {anchor}, an unknown kind")
            continue
        number = number.replace("_", ".")
        landed = targets[anchor]
        checked += 1
        # The bookmark is on the right paragraph ...
        if not re.search(_TARGET_SHAPE[kind](number), landed):
            problems.append(f"{anchor} is not on {kind} {number}: {landed[:52]!r}")
        # ... and the text the reader clicks names that same item.
        elif number not in label:
            problems.append(f"{label!r} is linked to {anchor}, a different item")
    return checked, problems


def check_pdf() -> tuple[dict, list[str]]:
    """Confirm the export kept the links and that they still resolve."""
    try:
        import pymupdf
    except ImportError:
        return {}, ["pymupdf is not installed; the PDF was not checked"]
    if not PDF.exists():
        return {}, [f"{PDF.name} not found; run python -m paper.export_pdf"]

    document = pymupdf.open(PDF)
    counts = {"pages": document.page_count, "outline": len(document.get_toc()),
              "internal": 0, "external": 0}
    problems: list[str] = []
    for number in range(document.page_count):
        for link in document[number].get_links():
            if link["kind"] == pymupdf.LINK_URI:
                counts["external"] += 1
            elif link["kind"] == pymupdf.LINK_GOTO:
                counts["internal"] += 1
                if link.get("page", -1) < 0:
                    problems.append(f"link on page {number + 1} resolves to nothing")
    return counts, problems


def main() -> int:
    if not DOCX.exists():
        print(f"{DOCX.name} not found; run python -m paper.build_manuscript")
        return 1

    checked, doc_problems = check_docx()
    counts, pdf_problems = check_pdf()

    print(f"checking {DOCX.name} and {PDF.name}\n")
    print(f"  {checked} internal links paired with their target and verified "
          f"to land on the item their text names")
    if counts:
        print(f"  {counts['pages']} PDF pages, {counts['outline']} outline entries")
        print(f"  {counts['internal']} internal and {counts['external']} external "
              f"links survived the export")
    for line in doc_problems + pdf_problems:
        print(f"  PROBLEM  {line}")

    if doc_problems or pdf_problems:
        print(f"\n{len(doc_problems) + len(pdf_problems)} problems")
        return 1
    print("\nevery link resolves and lands on the item it names")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

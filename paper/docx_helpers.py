"""Word-document primitives: headings, numbered equations, tables and figures.

Kept separate from the prose so that the manuscript module reads as text rather
than as formatting calls. Everything produced here is native Word content:
tables are real tables with real cells, not pictures of tables, which the
assignment requires explicitly.
"""

from __future__ import annotations

import csv
from pathlib import Path

from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

BODY_FONT = "Times New Roman"
MONO_FONT = "Consolas"


class Numbering:
    """Sequential counters for equations, tables and figures.

    The manuscript refers to items by name (``eq.pole``) and this class turns
    those into numbers, so inserting an equation renumbers every later
    reference automatically instead of silently desynchronising the text.
    """

    def __init__(self) -> None:
        self._counters: dict[str, int] = {}
        self._assigned: dict[str, int] = {}

    def number(self, kind: str, key: str) -> int:
        token = f"{kind}:{key}"
        if token not in self._assigned:
            self._counters[kind] = self._counters.get(kind, 0) + 1
            self._assigned[token] = self._counters[kind]
        return self._assigned[token]

    def ref(self, kind: str, key: str) -> str:
        return str(self.number(kind, key))

    def total(self, kind: str) -> int:
        return self._counters.get(kind, 0)


def setup_styles(document) -> None:
    """Single-column body text, consistent fonts, modest spacing."""
    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.5)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    # East-Asian font binding, or Word silently substitutes for some glyphs.
    rpr = normal.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), BODY_FONT)

    for name, size, bold in [("Heading 1", 13, True), ("Heading 2", 11.5, True),
                             ("Heading 3", 10.5, True)]:
        style = document.styles[name]
        style.font.name = BODY_FONT
        style.font.size = Pt(size)
        style.font.bold = bold
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(4)

    for section in document.sections:
        section.left_margin = section.right_margin = Inches(1.0)
        section.top_margin = section.bottom_margin = Inches(1.0)


def title_block(document, title: str, authors: str, affiliation: str) -> None:
    """The first thing on page one, as required: no cover page."""
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(title)
    run.bold = True
    run.font.size = Pt(15)
    paragraph.paragraph_format.space_after = Pt(8)

    for text, size, italic in [(authors, 10.5, False), (affiliation, 9.5, True)]:
        paragraph = document.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(text)
        run.font.size = Pt(size)
        run.italic = italic
        paragraph.paragraph_format.space_after = Pt(2)


def para(document, text: str, justify: bool = True, size: float | None = None,
         italic: bool = False, space_after: float | None = None):
    """A body paragraph. ``**bold**`` spans are honoured."""
    paragraph = document.add_paragraph()
    if justify:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for index, chunk in enumerate(text.split("**")):
        if not chunk:
            continue
        run = paragraph.add_run(chunk)
        run.bold = index % 2 == 1
        run.italic = italic
        if size:
            run.font.size = Pt(size)
    if space_after is not None:
        paragraph.paragraph_format.space_after = Pt(space_after)
    return paragraph


def bullet(document, text: str):
    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for index, chunk in enumerate(text.split("**")):
        if not chunk:
            continue
        run = paragraph.add_run(chunk)
        run.bold = index % 2 == 1
    return paragraph


def equation(document, body: str, number: int):
    """A centred equation with a right-aligned number, via tab stops."""
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(6)
    stops = paragraph.paragraph_format.tab_stops
    stops.add_tab_stop(Inches(3.1), WD_TAB_ALIGNMENT.CENTER)
    stops.add_tab_stop(Inches(6.4), WD_TAB_ALIGNMENT.RIGHT)
    run = paragraph.add_run(f"\t{body}\t({number})")
    run.italic = True
    return paragraph


def caption(document, text: str, above: bool = False):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run(text)
    run.font.size = Pt(9)
    run.italic = True
    paragraph.paragraph_format.space_before = Pt(2 if not above else 8)
    paragraph.paragraph_format.space_after = Pt(8 if not above else 2)
    return paragraph


def _shade(cell, hex_colour: str) -> None:
    element = OxmlElement("w:shd")
    element.set(qn("w:fill"), hex_colour)
    cell._tc.get_or_add_tcPr().append(element)


def csv_table(document, path: Path, caption_text: str, font_size: float = 7.5,
              max_rows: int | None = None, bold_min_column: bool = False):
    """Insert a CSV as a real, editable Word table.

    A table whose runs have not finished renders as a visible marker rather
    than silently vanishing, so an incomplete draft cannot be mistaken for a
    complete one.
    """
    if not Path(path).exists():
        caption(document, caption_text, above=True)
        para(document, f"[table pending: {Path(path).name} not yet generated]",
             italic=True)
        return None
    with Path(path).open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.reader(handle))
    if not rows:
        return None
    if max_rows and len(rows) > max_rows + 1:
        rows = rows[: max_rows + 1] + [["..."] * len(rows[0])]

    caption(document, caption_text, above=True)
    table = document.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Numeric columns, used to bold the best value in each row.
    numeric: list[int] = []
    if bold_min_column and len(rows) > 1:
        for index in range(len(rows[0])):
            values = [r[index] for r in rows[1:] if index < len(r)]
            if values and all(_is_number(v) for v in values):
                numeric.append(index)

    for row_index, row in enumerate(rows):
        best = None
        if bold_min_column and row_index > 0 and numeric:
            candidates = [(float(row[i]), i) for i in numeric
                          if i < len(row) and _is_number(row[i])]
            best = min(candidates)[1] if candidates else None
        for col_index, value in enumerate(row):
            cell = table.cell(row_index, col_index)
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(1)
            paragraph.paragraph_format.space_before = Pt(1)
            run = paragraph.add_run(value)
            run.font.size = Pt(font_size)
            run.font.name = BODY_FONT
            if row_index == 0:
                run.bold = True
                _shade(cell, "E8EEF4")
            elif col_index == best:
                run.bold = True
    return table


def _is_number(value: str) -> bool:
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def figure(document, path: Path, caption_text: str, width_inches: float = 6.4):
    if not Path(path).exists():
        para(document, f"[figure missing: {Path(path).name}]", italic=True)
        return None
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(path), width=Inches(width_inches))
    paragraph.paragraph_format.space_before = Pt(8)
    paragraph.paragraph_format.space_after = Pt(2)
    caption(document, caption_text)
    return paragraph


def code_block(document, text: str):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.left_indent = Inches(0.25)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.space_before = Pt(2)
    run = paragraph.add_run(text)
    run.font.name = MONO_FONT
    run.font.size = Pt(8.5)
    return paragraph


def algorithm_block(document, title: str, lines: list[str]):
    """A boxed, monospaced algorithm listing."""
    table = document.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.cell(0, 0)
    cell.text = ""

    heading = cell.paragraphs[0]
    heading.paragraph_format.space_after = Pt(3)
    run = heading.add_run(title)
    run.bold = True
    run.font.size = Pt(9)

    for line in lines:
        paragraph = cell.add_paragraph()
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.space_before = Pt(0)
        # Leading spaces are the algorithm's indentation and Word collapses
        # them, so they are re-expanded as non-breaking spaces.
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        run = paragraph.add_run("\u00a0" * indent + stripped)
        run.font.name = MONO_FONT
        run.font.size = Pt(8.5)
    return table


def word_count(document) -> int:
    """Body words, counting table cells once each."""
    total = sum(len(p.text.split()) for p in document.paragraphs)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                total += sum(len(p.text.split()) for p in cell.paragraphs)
    return total

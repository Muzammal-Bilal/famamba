"""Word-document primitives: headings, numbered equations, tables and figures.

Kept separate from the prose so that the manuscript module reads as text rather
than as formatting calls. Everything produced here is native Word content:
tables are real tables with real cells, not pictures of tables, which the
assignment requires explicitly.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path

from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table
from docx.text.paragraph import Paragraph

BODY_FONT = "Times New Roman"
MONO_FONT = "Consolas"

#: Link colour. Dark enough to read as body text in print, distinct enough on
#: screen to show that the reference is live. Underlining is left off: at a
#: citation density of one every other sentence it stripes the page.
LINK_COLOUR = RGBColor(0x1F, 0x4E, 0x79)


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


class _BookmarkIds:
    """Word identifies bookmarks by integer as well as by name."""

    def __init__(self) -> None:
        self._next = 0

    def take(self) -> int:
        self._next += 1
        return self._next


_BOOKMARK_IDS = _BookmarkIds()

#: Every anchor the document defines. Collected as the bookmarks are written,
#: because equations and the algorithm are marked where they are built while
#: headings and captions are marked in a later pass, and the link pass has to
#: know about both before it can tell a live reference from a dead one.
CREATED_BOOKMARKS: set[str] = set()


def bookmark(paragraph, name: str):
    """Make a paragraph the target of internal links.

    The start marker goes before the paragraph's content and the end marker
    after it, so Word scrolls the whole line into view rather than landing on
    a zero-width point in the middle of it.
    """
    identifier = _BOOKMARK_IDS.take()
    start = OxmlElement("w:bookmarkStart")
    start.set(qn("w:id"), str(identifier))
    start.set(qn("w:name"), name)
    end = OxmlElement("w:bookmarkEnd")
    end.set(qn("w:id"), str(identifier))
    # After the properties element if there is one: w:pPr has to stay first.
    position = 1 if paragraph._p.find(qn("w:pPr")) is not None else 0
    paragraph._p.insert(position, start)
    paragraph._p.append(end)
    CREATED_BOOKMARKS.add(name)
    return paragraph


def _style_link_run(run) -> None:
    run.font.color.rgb = LINK_COLOUR


def internal_link(paragraph, text: str, anchor: str, size: float | None = None,
                  italic: bool = False, bold: bool = False, mono: bool = False):
    """Append text that jumps to a bookmark in the same document."""
    link = OxmlElement("w:hyperlink")
    link.set(qn("w:anchor"), anchor)
    run = paragraph.add_run(text)
    run.italic = italic
    run.bold = bold
    if size:
        run.font.size = Pt(size)
    if mono:
        run.font.name = MONO_FONT
    _style_link_run(run)
    run._r.getparent().remove(run._r)
    link.append(run._r)
    paragraph._p.append(link)
    return link


def external_link(paragraph, text: str, url: str, size: float | None = None,
                  bold: bool = False):
    """Append text that opens a URL outside the document."""
    part = paragraph.part
    relationship = part.relate_to(url, RT.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), relationship)
    run = paragraph.add_run(text)
    run.bold = bold
    if size:
        run.font.size = Pt(size)
    _style_link_run(run)
    run._r.getparent().remove(run._r)
    link.append(run._r)
    paragraph._p.append(link)
    return link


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


#: ``**bold**``, ``*italic*``, and a symbol with a one-character subscript.
#:
#: The subscript arm is deliberately narrow. Prose here carries both maths
#: (``c_k``, ``Delta_t``, ``jDeltaomega_n``) and identifiers
#: (``val_max_batches``, ``run_main``, ``make_figures``), and lowering part
#: of a script name would be worse than leaving a symbol flat. Requiring the
#: subscript to be a single character with no word character after it
#: excludes every identifier in the paper, and refusing a neighbouring ``.``
#: or ``/`` keeps paths such as ``analysis/make_tables.py`` intact.
#: The first arm is an in-text citation: ``[@key]``, or ``[@key1;key2]`` for
#: several at once, rendered as the bracketed numbers of those bibliography
#: entries with each number linked to the entry it names.
_INLINE = re.compile(
    r"\[@(?P<cite>[A-Za-z0-9;_]+)\]"
    r"|(?P<url>https?://[^\s\]*]+)"
    r"|\*\*(?P<bold>.+?)\*\*"
    r"|\*(?P<italic>.+?)\*"
    # The stem admits combining marks so that λ̄_n, where the macron is its
    # own non-word codepoint, is still seen as a symbol carrying a subscript.
    r"|(?<![\w./])(?P<stem>[\w\u0300-\u036f]{1,4})"
    r"(?:_(?P<sub>\w)|\^(?:\((?P<supgroup>[^()]{1,12})\)|(?P<sup>\w)))"
    r"(?!\w|\.\w|/)",
    re.DOTALL,
)

#: Set by the manuscript module: bibliography key -> (number, bookmark name).
#: Kept as a hook rather than an import so that this module stays a formatting
#: layer with no knowledge of the reference list.
#: What an in-text citation opens with. Used to decide whether a table cell
#: needs the inline parser or can take the plain path.
CITE_MARKER = "[@"

CITATIONS: dict[str, tuple[int, str]] = {}

#: Keys a ``[@...]`` marker asked for that the bibliography does not hold.
UNRESOLVED_CITATIONS: list[str] = []

#: Keys actually rendered into the document, which is what decides whether a
#: bibliography entry is cited. Recorded here rather than read back off the
#: prose so that a citation inside a branch that did not run does not count.
USED_CITATIONS: set[str] = set()


def _inline_runs(text: str):
    """Split body text into ``(chunk, bold, italic, script, cite)`` spans.

    Splitting on ``**`` alone, as this used to, left single asterisks
    untouched, so the paper printed *initialisation* with its asterisks
    showing in seven places.
    """
    position = 0
    for match in _INLINE.finditer(text):
        if match.start() > position:
            yield text[position:match.start()], False, False, None, None
        group = match.groupdict()
        if group["cite"] is not None:
            yield None, False, False, None, group["cite"].split(";")
        elif group["url"] is not None:
            # A sentence-ending stop belongs to the sentence, not the address.
            address = group["url"].rstrip(".,;")
            yield address, False, False, "url", None
            if len(address) < len(group["url"]):
                yield group["url"][len(address):], False, False, None, None
        elif group["bold"] is not None:
            yield group["bold"], True, False, None, None
        elif group["italic"] is not None:
            yield group["italic"], False, True, None, None
        else:
            yield group["stem"], False, False, None, None
            if group["sub"] is not None:
                yield group["sub"], False, False, "sub", None
            else:
                yield group["supgroup"] or group["sup"], False, False, "sup", None
        position = match.end()
    if position < len(text):
        yield text[position:], False, False, None, None


def _add_citation(paragraph, keys: list[str], size: float | None = None) -> None:
    """Write ``[7, 12]`` with each number linked to its bibliography entry.

    Numbers are sorted so that a multiple citation reads in list order, and
    each is its own hyperlink: a single link spanning the brackets would
    resolve to whichever entry came first.
    """
    resolved = []
    for key in keys:
        if key not in CITATIONS:
            UNRESOLVED_CITATIONS.append(key)
            continue
        USED_CITATIONS.add(key)
        resolved.append(CITATIONS[key])
    if not resolved:
        return
    plain = paragraph.add_run("[")
    if size:
        plain.font.size = Pt(size)
    for position, (number, anchor) in enumerate(sorted(resolved)):
        if position:
            separator = paragraph.add_run(", ")
            if size:
                separator.font.size = Pt(size)
        internal_link(paragraph, str(number), anchor, size=size)
    closing = paragraph.add_run("]")
    if size:
        closing.font.size = Pt(size)


def _emit_inline(paragraph, text: str, size: float | None = None,
                 italic: bool = False, mono: bool = False) -> None:
    for chunk, is_bold, is_italic, script, cite in _inline_runs(text):
        if cite is not None:
            _add_citation(paragraph, cite, size=size)
            continue
        if not chunk:
            continue
        if script == "url":
            external_link(paragraph, chunk, chunk, size=size)
            continue
        run = paragraph.add_run(chunk)
        run.bold = is_bold
        run.italic = italic or is_italic
        run.font.subscript = script == "sub"
        run.font.superscript = script == "sup"
        if mono:
            run.font.name = MONO_FONT
        if size:
            run.font.size = Pt(size)


def para(document, text: str, justify: bool = True, size: float | None = None,
         italic: bool = False, space_after: float | None = None):
    """A body paragraph. ``**bold**``, ``*italic*`` and ``[@key]`` are honoured."""
    paragraph = document.add_paragraph()
    if justify:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _emit_inline(paragraph, text, size=size, italic=italic)
    if space_after is not None:
        paragraph.paragraph_format.space_after = Pt(space_after)
    return paragraph


def bullet(document, text: str):
    paragraph = document.add_paragraph(style="List Bullet")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    _emit_inline(paragraph, text)
    return paragraph


def proposition(document, label: str, body: str):
    """A formal statement, set off from the prose it sits in.

    The two propositions carry the paper's claims about pole geometry and are
    cited by number in the Discussion, so a reader has to be able to find
    them. Left as ordinary paragraphs they were indistinguishable from the
    argument around them, and Proposition 1 in particular read as the tail of
    a sentence rather than a statement.
    """
    paragraph = para(document, f"**{label}** {body}")
    layout = paragraph.paragraph_format
    layout.space_before = Pt(10)
    layout.space_after = Pt(10)
    layout.left_indent = Inches(0.25)
    layout.right_indent = Inches(0.25)
    return paragraph


#: Characters with a dedicated Unicode sub- or superscript form, used for a
#: script inside another script, which Word cannot nest.
_SUBSCRIPTABLE = str.maketrans("0123456789+-=()aehijklmnoprstuvx",
                               "₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")
_SUPERSCRIPTABLE = str.maketrans("0123456789+-=()abcdefghijklmnoprstuvwxyz",
                                 "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾ᵃᵇᶜᵈᵉᶠᵍʰⁱʲᵏˡᵐⁿᵒᵖʳˢᵗᵘᵛʷˣʸᶻ")

#: ``_x``, ``_{xyz}``, ``^x`` and ``^{xyz}`` in an equation body.
_SCRIPT = re.compile(r"([_^])(?:\{([^{}]*)\}|(.))")


def _fold_nested_scripts(text: str) -> str:
    """Resolve a script inside a script, which Word has no run flag for.

    The outer script becomes a real run; anything marked inside it is folded
    to its Unicode form, so ``e^{j(Omega_n - theta)}`` keeps its subscript n
    instead of printing the underscore.
    """
    def swap(match: re.Match) -> str:
        inner = match.group(2) if match.group(2) is not None else match.group(3)
        table = _SUBSCRIPTABLE if match.group(1) == "_" else _SUPERSCRIPTABLE
        return inner.translate(table)
    return _SCRIPT.sub(swap, text)


def _equation_runs(body: str):
    """Split an equation into ``(chunk, script)`` spans."""
    position = 0
    for match in _SCRIPT.finditer(body):
        if match.start() > position:
            yield body[position:match.start()], None
        content = match.group(2) if match.group(2) is not None else match.group(3)
        kind = "sub" if match.group(1) == "_" else "sup"
        yield _fold_nested_scripts(content), kind
        position = match.end()
    if position < len(body):
        yield body[position:], None


def equation(document, body: str, number: int):
    """A centred equation with a right-aligned number, via tab stops.

    Subscripts and superscripts are set as such rather than left as the
    ``h_{t-1}`` and ``e^{j\u03b8}`` source markup, which the page used to show
    verbatim.
    """
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(6)
    stops = paragraph.paragraph_format.tab_stops
    stops.add_tab_stop(Inches(3.1), WD_TAB_ALIGNMENT.CENTER)
    stops.add_tab_stop(Inches(6.4), WD_TAB_ALIGNMENT.RIGHT)

    paragraph.add_run("\t").italic = True
    for chunk, script in _equation_runs(body):
        if not chunk:
            continue
        run = paragraph.add_run(chunk)
        run.italic = True
        if script == "sub":
            run.font.subscript = True
        elif script == "sup":
            run.font.superscript = True
    paragraph.add_run(f"\t({number})").italic = True
    bookmark(paragraph, f"eq_{number}")
    return paragraph


def caption(document, text: str, above: bool = False):
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    _emit_inline(paragraph, text, size=9, italic=True)
    paragraph.paragraph_format.space_before = Pt(2 if not above else 8)
    paragraph.paragraph_format.space_after = Pt(8 if not above else 2)
    return paragraph


def _shade(cell, hex_colour: str) -> None:
    element = OxmlElement("w:shd")
    element.set(qn("w:fill"), hex_colour)
    cell._tc.get_or_add_tcPr().append(element)


#: Printable width between the one-inch margins set in :func:`setup_styles`.
TEXT_WIDTH = 6.5


def _repeat_header(row) -> None:
    """Mark a row as a header so Word reprints it after a page break."""
    marker = OxmlElement("w:tblHeader")
    marker.set(qn("w:val"), "true")
    row._tr.get_or_add_trPr().append(marker)


def _fixed_layout(table) -> None:
    """Hold the measured column widths.

    Word's default is to re-fit columns to its own estimate of the content,
    which on a nine-column table collapses the numeric columns to fit the
    long model names in the header. The widths here are already measured, so
    the layout is pinned and Word is told not to help.
    """
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    table._tbl.tblPr.append(layout)
    table.autofit = False


#: Mean advance width of Times New Roman as a fraction of the point size, and
#: the cell padding Word adds either side. Both are estimates; they only have
#: to be close enough to stop a column being given less room than its longest
#: unbreakable word.
_CHAR_WIDTH = 0.52
_CELL_PADDING = 0.14


def _column_widths(rows: list[list[str]], size: float) -> list[float]:
    """Divide the page between columns, measured in inches.

    Each column first claims a floor: the width of its longest single word,
    header included. Below that a column cannot wrap, it can only break words,
    which is what turned the heading "Variables" into "Vari able s". Whatever
    is left over is then offered to the columns whose cells are longer than
    one word, since those are the ones that wrap gracefully.
    """
    char = _CHAR_WIDTH * size / 72.0
    ncols = max(len(r) for r in rows)
    # One pathological token -- a dataset name like
    # ElectricityLoadDiagrams20112014 -- would otherwise claim a third of the
    # page as its floor and leave every other column at its minimum. Past
    # this cap the token is left to Word to break.
    ceiling = max(0.55, 1.5 * TEXT_WIDTH / ncols)
    floors, wants = [], []
    for index in range(ncols):
        cells = [r[index] for r in rows if index < len(r)]
        word = max((len(w) for cell in cells for w in cell.split()), default=3)
        whole = max((len(cell) for cell in cells), default=3)
        floors.append(min(word * char + _CELL_PADDING, ceiling))
        wants.append(whole * char + _CELL_PADDING)

    if sum(floors) >= TEXT_WIDTH:
        scale = TEXT_WIDTH / sum(floors)
        return [value * scale for value in floors]

    appetite = [max(w - f, 0.0) for w, f in zip(wants, floors)]
    slack = TEXT_WIDTH - sum(floors)
    share = min(1.0, slack / sum(appetite)) if sum(appetite) else 0.0
    widths = [f + a * share for f, a in zip(floors, appetite)]
    spare = (TEXT_WIDTH - sum(widths)) / ncols
    return [w + spare for w in widths]


def _auto_font(rows: list[list[str]]) -> float:
    """The largest size the widest column can still hold a few words of."""
    ncols = max(len(r) for r in rows)
    for limit, size in [(4, 9.0), (6, 8.5), (8, 8.0)]:
        if ncols <= limit:
            return size
    return 7.5


def csv_table(document, path: Path, caption_text: str,
              font_size: float | None = None,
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

    size = font_size if font_size is not None else _auto_font(rows)
    widths = _column_widths(rows, size)

    caption(document, caption_text, above=True)
    table = document.add_table(rows=len(rows), cols=len(rows[0]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    _fixed_layout(table)
    _repeat_header(table.rows[0])

    # Numeric columns are right-aligned so the decimal points line up, and are
    # also where the per-row best value is looked for.
    numeric: list[int] = []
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
            # Width lives on the cell, not the column: Word reads the first
            # cell of each column and ignores a column-level width.
            cell.width = Inches(widths[col_index])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            cell.text = ""
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(1.5)
            paragraph.paragraph_format.space_before = Pt(1.5)
            if col_index in numeric:
                paragraph.alignment = (WD_ALIGN_PARAGRAPH.CENTER if row_index == 0
                                       else WD_ALIGN_PARAGRAPH.RIGHT)
            # A cell naming a study carries its citation, which has to resolve
            # to the bibliography like any other. Cells without one take the
            # plain path so the numeric tables are untouched.
            if CITE_MARKER in value:
                _emit_inline(paragraph, value, size=size)
                for run in paragraph.runs:
                    run.font.name = BODY_FONT
                continue
            run = paragraph.add_run(value)
            run.font.size = Pt(size)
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
    # A page break between an image and the caption that names it leaves the
    # reader with an unlabelled figure, so the two travel together even when
    # that pushes both onto the next page.
    paragraph.paragraph_format.keep_with_next = True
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
    number = re.match(r"Algorithm\s+(\d+)", title)
    if number:
        bookmark(heading, f"alg_{number.group(1)}")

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


#: Paragraphs that other parts of the paper point at: numbered headings,
#: figure and table captions, and the two propositions.
#:
#: The full stop after a figure or table number is what separates a caption
#: from a sentence that happens to open with the same words. Without it,
#: "Table 3 reports mean squared error..." claims the anchor before the real
#: caption reaches it, and every link to Table 3 lands on the prose.
_TARGETS = [
    ("sec", re.compile(r"^(\d+(?:\.\d+)?)[.\s]"), True),
    ("fig", re.compile(r"^Figure\s+(\d+)\."), False),
    ("tab", re.compile(r"^Table\s+(\d+)\."), False),
    ("prop", re.compile(r"^Proposition\s+(\d+)[\s(]"), False),
]


def bookmark_targets(document) -> tuple[set, set]:
    """Bookmark everything the text refers to by number.

    Run over the finished document rather than at each call site: captions and
    headings are written as plain strings in a dozen places, and the number in
    them is already the one the cross-references use.

    Returns the paragraphs to leave alone when linking, so that a caption does
    not link to itself, and every anchor the document now defines.
    """
    skip = set()
    for paragraph in _paragraphs_of(document):
        text = paragraph.text.strip()
        if not text:
            continue
        heading = paragraph.style.name.startswith("Heading")
        for prefix, pattern, needs_heading in _TARGETS:
            if needs_heading != heading:
                continue
            match = pattern.match(text)
            if not match:
                continue
            anchor = f"{prefix}_{match.group(1).replace('.', '_')}"
            if anchor in CREATED_BOOKMARKS:
                break
            bookmark(paragraph, anchor)
            # Hold the element itself, not its id(): lxml proxies are created
            # on demand and collected when unreferenced, so an id can be
            # reused by a later paragraph and silently skip it. Keeping the
            # element in the set keeps its proxy alive and identity stable.
            skip.add(paragraph._p)
            break
    return skip, set(CREATED_BOOKMARKS)


#: Cross-references that should become links. Arms that name two targets come
#: first, so "Equations (11)-(15)" links both numbers instead of matching the
#: single-equation arm and leaving the second bracket dead.
#:
#: "their Table 10" is the convention this manuscript uses for a float in a
#: cited paper. Those are deliberately not linked: the target is not in this
#: document, and numbering them against ours would point the reader at the
#: wrong table.
_XREF = re.compile(
    r"(?P<eqrange>[Ee]quations\s+\((?P<eqr1>\d+)\)[-\u2013]\((?P<eqr2>\d+)\))"
    r"|(?P<proppair>Propositions\s+(?P<pp1>\d+)\s+and\s+(?P<pp2>\d+))"
    r"|(?<!their )(?P<figure>Figures?\s+(?P<fig>\d+))"
    r"|(?<!their )(?P<table>Tables?\s+(?P<tab>\d+))"
    r"|(?P<section>Sections?\s+(?P<sec>\d+(?:\.\d+)?))"
    r"|(?P<equation>(?:[Ee]quations?|Eq\.)\s+\((?P<eq>\d+)\))"
    r"|(?P<algorithm>Algorithm\s+(?P<alg>\d+))"
    r"|(?P<proposition>Propositions?\s+(?P<prop>\d+))"
)


def _xref_pieces(match: re.Match) -> list[tuple[str, str | None]]:
    """Split one cross-reference into ``(text, anchor)`` pieces.

    Most references are a single link. A range such as "Equations (11)-(15)"
    is three pieces, because the separator between the two numbers is not
    part of either target.
    """
    group = match.groupdict()
    whole = match.group(0)
    if group["eqrange"]:
        first, second = group["eqr1"], group["eqr2"]
        head, _, tail = whole.partition(f"({first})")
        return [(head + f"({first})", f"eq_{first}"),
                (tail[: tail.index(f"({second})")], None),
                (f"({second})", f"eq_{second}")]
    if group["proppair"]:
        first, second = group["pp1"], group["pp2"]
        head, _, tail = whole.partition(first)
        return [(head + first, f"prop_{first}"),
                (tail[: tail.index(second)], None),
                (second, f"prop_{second}")]
    if group["section"]:
        return [(whole, "sec_" + group["sec"].replace(".", "_"))]
    for arm, prefix in [("figure", "fig"), ("table", "tab"),
                        ("equation", "eq"), ("algorithm", "alg"),
                        ("proposition", "prop")]:
        if group[arm]:
            return [(whole, f"{prefix}_{group[prefix]}")]
    return [(whole, None)]


def _split_run_into_links(run, pieces: list[tuple[str, str | None, bool]]) -> None:
    """Replace one run with a sequence of plain runs and hyperlinks.

    The run's own formatting is copied onto every piece, so a linked table
    number inside a nine-point italic caption stays nine-point italic.
    """
    import copy

    source = run._r
    parent = source.getparent()
    index = list(parent).index(source)
    properties = source.find(qn("w:rPr"))

    for text, anchor, _ in pieces:
        if not text:
            continue
        element = OxmlElement("w:r")
        element.append(copy.deepcopy(properties) if properties is not None
                       else OxmlElement("w:rPr"))
        text_element = OxmlElement("w:t")
        text_element.set(qn("xml:space"), "preserve")
        text_element.text = text
        element.append(text_element)
        if anchor is None:
            parent.insert(index, element)
        else:
            colour = OxmlElement("w:color")
            colour.set(qn("w:val"), "1F4E79")
            element.find(qn("w:rPr")).append(colour)
            link = OxmlElement("w:hyperlink")
            link.set(qn("w:anchor"), anchor)
            link.append(element)
            parent.insert(index, link)
        index += 1
    parent.remove(source)


def _paragraphs_of(document):
    """Every paragraph in the body, including those inside table cells."""
    yield from document.paragraphs
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs


def linkify_crossreferences(document, skip: set, known: set) -> tuple[int, list[str]]:
    """Turn every "Figure 4" or "Section 3.2" in the text into a live link.

    Done as a pass over the finished document rather than at the point each
    sentence is written: the references are produced by f-strings scattered
    through the prose, and threading a link object through all of them would
    put formatting back into the text.

    Returns the number of links made and the references whose target does not
    exist, which is the check that the numbering is sound.
    """
    made, dangling = 0, []
    for paragraph in _paragraphs_of(document):
        if paragraph._p in skip:
            continue
        for run in list(paragraph.runs):
            text = run.text
            if not text or not _XREF.search(text):
                continue
            pieces: list[tuple[str, str | None, bool]] = []
            position = 0
            for match in _XREF.finditer(text):
                if match.start() > position:
                    pieces.append((text[position:match.start()], None, False))
                for piece_text, anchor in _xref_pieces(match):
                    if anchor is not None and anchor not in known:
                        dangling.append(f"{anchor} ({piece_text!r})")
                        anchor = None
                    pieces.append((piece_text, anchor, anchor is not None))
                    made += anchor is not None
                position = match.end()
            if position < len(text):
                pieces.append((text[position:], None, False))
            _split_run_into_links(run, pieces)
    return made, dangling


def word_count(document) -> int:
    """Every word in the file, counting table cells once each."""
    total = sum(len(p.text.split()) for p in document.paragraphs)
    for table in document.tables:
        for row in table.rows:
            for cell in row.cells:
                total += sum(len(p.text.split()) for p in cell.paragraphs)
    return total


def _body_items(document):
    """Paragraphs and tables in the order they appear in the body."""
    for child in document.element.body.iterchildren():
        if child.tag.endswith("}p"):
            yield Paragraph(child, document)
        elif child.tag.endswith("}tbl"):
            yield Table(child, document)


#: A numbered bibliography entry, which opens with its bracketed index.
_BIB_ENTRY = re.compile(r"^\[\d+\]")
#: A caption, which opens with the word Table or Figure and its number.
_CAPTION = re.compile(r"^(Table|Figure) \d+\.")


def word_breakdown(document) -> dict[str, int]:
    """Words split into the categories a length limit may or may not count.

    Venues differ on whether tables, captions and the bibliography count
    against a manuscript's word limit, and the difference here is several
    thousand words. Reporting the parts separately lets the limit be applied
    under either reading instead of asserting one of them silently.
    """
    counts = dict(body=0, captions=0, tables=0, references=0, headings=0)
    in_references = False
    for item in _body_items(document):
        if isinstance(item, Table):
            counts["tables"] += sum(len(c.text.split())
                                    for r in item.rows for c in r.cells)
            continue
        text = item.text.strip()
        words = len(text.split())
        if item.style.name.startswith("Heading"):
            counts["headings"] += words
            in_references = text == "References"
        elif in_references and _BIB_ENTRY.match(text):
            counts["references"] += words
        elif _CAPTION.match(text):
            counts["captions"] += words
        else:
            counts["body"] += words
    counts["total"] = sum(counts.values())
    return counts

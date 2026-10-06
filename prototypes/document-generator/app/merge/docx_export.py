"""Builds a real, editable .docx letter from the same merge context the
HTML template uses (see render.build_letter_context).

This is not a pixel clone of the HTML/PDF — Word's layout model can't
reproduce a CSS grid exactly — but it carries the same content, roster,
colors, and images, and opens natively in Word on both Mac and Windows
with no extra software. That editability is the point: a church office
that already works in Publisher/Word can take this and keep going by hand.
"""
from __future__ import annotations

import io
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx.shared import Pt, RGBColor, Inches

from .render import build_letter_context

IMG_DIR = Path(__file__).resolve().parent.parent / "static" / "img"

NAVY = RGBColor(0x33, 0x00, 0x4D)
RED = RGBColor(0xFF, 0x00, 0x00)
GREEN = RGBColor(0x00, 0xB0, 0x50)
BLUE = RGBColor(0x00, 0x70, 0xC0)
PURPLE = RGBColor(0x4D, 0x00, 0x73)
BLACK = RGBColor(0x00, 0x00, 0x00)


def _set_cell_width(cell, inches: float) -> None:
    cell.width = Inches(inches)
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(int(inches * 1440)))
    tcW.set(qn("w:type"), "dxa")
    tcPr.append(tcW)


def _bottom_border(paragraph, color_hex: str, size: int = 12) -> None:
    pPr = paragraph._p.get_or_add_pPr()
    pBdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), str(size))
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), color_hex)
    pBdr.append(bottom)
    pPr.append(pBdr)


def _no_borders(table) -> None:
    tbl = table._tbl
    tblPr = tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "nil")
        borders.append(el)
    tblPr.append(borders)


def _run(paragraph, text: str, *, size=None, bold=False, italic=False, color=None, font=None):
    r = paragraph.add_run(text)
    if size is not None:
        r.font.size = Pt(size)
    r.font.bold = bold
    r.font.italic = italic
    if color is not None:
        r.font.color.rgb = color
    if font is not None:
        r.font.name = font
    return r


def build_letter_docx(state: dict, recipient: dict) -> Document:
    ctx = build_letter_context(state, recipient)
    church = ctx["church"]

    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(32 / 72)
    section.bottom_margin = Inches(44 / 72)
    section.left_margin = Inches(0.5)
    section.right_margin = Inches(0.5)

    normal = doc.styles["Normal"]
    normal.font.name = "Arial Narrow"
    normal.font.size = Pt(12)

    # --- Letterhead: crest | name/address/rule/verse ---
    head = doc.add_table(rows=1, cols=2)
    head.alignment = WD_TABLE_ALIGNMENT.LEFT
    _no_borders(head)
    _set_cell_width(head.cell(0, 0), 1.05)
    _set_cell_width(head.cell(0, 1), 6.0)

    crest_cell = head.cell(0, 0)
    crest_cell.paragraphs[0].add_run().add_picture(str(IMG_DIR / "crest.png"), width=Inches(1.0))

    lh_cell = head.cell(0, 1)
    p = lh_cell.paragraphs[0]
    _run(p, church["name"], size=20, bold=True, color=NAVY, font="Times New Roman")

    p = lh_cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(p, church["address"], size=12, bold=True, italic=True, color=RED, font="Times New Roman")
    _bottom_border(p, "00B0F0")

    p = lh_cell.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(6)
    _run(p, church["verse"], size=10, bold=True, italic=True, color=GREEN, font="Times New Roman")

    doc.add_paragraph()

    # --- Body: roster | dateline/meta/paragraphs/signatures ---
    body = doc.add_table(rows=1, cols=2)
    _no_borders(body)
    _set_cell_width(body.cell(0, 0), 1.55)
    _set_cell_width(body.cell(0, 1), 5.5)

    side = body.cell(0, 0)
    p = side.paragraphs[0]
    _run(p, f"{church['pobox']}\nPhone: {church['phone']}\n{church['email']}",
         size=8, bold=True, italic=True, color=BLACK, font="Times New Roman")

    p = side.add_paragraph()
    p.paragraph_format.space_before = Pt(6)
    p.add_run().add_picture(str(IMG_DIR / "admin-mark.png"), width=Inches(0.9))

    group_colors = {
        "PASTORS": RED,
        "EXECUTIVE BOARD": BLUE,
        "COUNSELORS": BLUE,
        "DEACONS:": PURPLE,
    }
    for grp in ctx["roster_groups"]:
        p = side.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        _run(p, grp["title"], size=8, bold=True, italic=True,
             color=group_colors.get(grp["title"], BLACK), font="Times New Roman")
        name_color = BLACK if grp["css"] == "pastors" else PURPLE
        for name in grp["names"]:
            p = side.add_paragraph()
            p.paragraph_format.space_before = Pt(0)
            _run(p, name, size=7, bold=True, italic=True, color=name_color, font="Times New Roman")

    main = body.cell(0, 1)
    p = main.paragraphs[0]
    _run(p, ctx["event"]["dateline"], size=12, bold=True)

    p = main.add_paragraph()
    _run(p, "From: ", size=12)
    _run(p, church["name"], size=12, bold=True)
    p = main.add_paragraph()
    _run(p, f"To:  {recipient['name']}", size=12)
    p = main.add_paragraph()
    _run(p, f"{ctx['subject_label']}: Invitation", size=12, bold=True)

    p = main.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    _run(p, recipient["salutation"], size=12)

    for para_runs in ctx["paragraphs"]:
        p = main.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        for run in para_runs:
            _run(p, run["text"], size=12, bold=run["bold"])

    p = main.add_paragraph()
    p.paragraph_format.space_before = Pt(10)
    _run(p, ctx["closing_label"], size=12)

    for sig_key, sig_img in (("sig1", "sig-1.png"), ("sig2", "sig-2.png")):
        p = main.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.add_run().add_picture(str(IMG_DIR / sig_img), height=Inches(0.3))
        p = main.add_paragraph()
        _run(p, ctx["event"][sig_key], size=12)

    return doc


def letter_docx_bytes(state: dict, recipient: dict) -> bytes:
    doc = build_letter_docx(state, recipient)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()

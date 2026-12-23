"""
Build the formal project report (DOCX) and export it to PDF.

    python docs/report/build_report.py          # DOCX + PDF (needs Microsoft Word)
    python docs/report/build_report.py --docx   # DOCX only

Formatting: A4, Times New Roman, 12 pt body, 16 pt chapter headings,
14 pt section headings, 1.5 line spacing, justified text, page numbers,
automatic table of contents, numbered figures and tables.

Team, guide and university details are set in the constants below.
The title page carries a QR code for the GitHub repository
(docs/report/assets/github_qr.png, generated with the `segno` package).
"""

import argparse
import struct
import sys
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = ROOT / "docs" / "report"
SHOTS = ROOT / "docs" / "screenshots"
DIAGRAMS = ROOT / "docs" / "diagrams"
DOCX_PATH = REPORT_DIR / "Campus_Lab_Equipment_Management_System_Report.docx"
PDF_PATH = REPORT_DIR / "Campus_Lab_Equipment_Management_System_Report.pdf"

ASSETS = REPORT_DIR / "assets"
REPO_URL = "https://github.com/sandeepbollavaram/Campus-Lab-Equipment-Management-System"

PROJECT_TITLE = "DESIGN AND IMPLEMENTATION OF A CAMPUS LABORATORY EQUIPMENT MANAGEMENT SYSTEM USING DBMS"
# The register numbers are left empty because this file is public.
# Fill them in only for the copy you hand in.
TEAM = [
    ("BOLLAVRAM SANDEEP KUMAR", ""),
    ("B. MANOBHIRAM", ""),
    ("K. NARESH", ""),
]
GUIDE = ("Ms. Hema Poorani J", "Assistant Professor")
DEGREE = "BACHELOR OF ENGINEERING"
BRANCH = "COMPUTER SCIENCE AND ENGINEERING (ARTIFICIAL INTELLIGENCE AND DATA SCIENCE)"
DEPARTMENT = "Department of Computer Science and Engineering"
UNIVERSITY = "SRI CHANDRASEKHARENDRA SARASWATHI VISWA MAHAVIDYALAYA"
UNIVERSITY_SUB = "(Deemed to be University)"
CITY = "Enathur, Kanchipuram - 631 561, Tamil Nadu"
MONTH_YEAR = "November 2026"

FONT = "Times New Roman"
BLACK = RGBColor(0, 0, 0)


# =========================================================================
# Low-level helpers
# =========================================================================
def set_font(style_or_run, size=None, bold=None, italic=None, name=FONT):
    font = style_or_run.font
    font.name = name
    if size is not None:
        font.size = Pt(size)
    if bold is not None:
        font.bold = bold
    if italic is not None:
        font.italic = italic
    font.color.rgb = BLACK
    element = style_or_run.element
    rpr = element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        rfonts.attrib.pop(qn(attr), None)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), name)


def add_field(paragraph, instruction, placeholder=""):
    """Insert a Word field (TOC, PAGE, SEQ ...) that Word can update."""
    def fld(kind):
        el = OxmlElement("w:fldChar")
        el.set(qn("w:fldCharType"), kind)
        return el

    run = paragraph.add_run()
    run._r.append(fld("begin"))
    run = paragraph.add_run()
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    run._r.append(instr)
    run = paragraph.add_run()
    run._r.append(fld("separate"))
    paragraph.add_run(placeholder)
    run = paragraph.add_run()
    run._r.append(fld("end"))


def shade(element_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def png_size(path: Path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    width, height = struct.unpack(">II", head[16:24])
    return width, height


# =========================================================================
# Report builder
# =========================================================================
class Report:
    def __init__(self):
        self.doc = Document()
        self.figure_no = 0
        self.table_no = 0
        self._setup_page(self.doc.sections[0])
        self._setup_styles()

    # ----------------------------------------------------------- set-up
    @staticmethod
    def _setup_page(section):
        section.page_height = Cm(29.7)
        section.page_width = Cm(21.0)
        section.top_margin = Cm(2.5)
        section.bottom_margin = Cm(2.5)
        section.left_margin = Cm(3.0)
        section.right_margin = Cm(2.5)
        section.header_distance = Cm(1.25)
        section.footer_distance = Cm(1.25)

    def _setup_styles(self):
        styles = self.doc.styles
        normal = styles["Normal"]
        set_font(normal, 12)
        pf = normal.paragraph_format
        pf.line_spacing = 1.5
        pf.space_after = Pt(6)
        pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        h1 = styles["Heading 1"]
        set_font(h1, 16, bold=True)
        h1.paragraph_format.space_before = Pt(0)
        h1.paragraph_format.space_after = Pt(12)
        h1.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h1.paragraph_format.keep_with_next = True

        h2 = styles["Heading 2"]
        set_font(h2, 14, bold=True)
        h2.paragraph_format.space_before = Pt(12)
        h2.paragraph_format.space_after = Pt(6)
        h2.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h2.paragraph_format.keep_with_next = True

        h3 = styles["Heading 3"]
        set_font(h3, 12, bold=True)
        h3.paragraph_format.space_before = Pt(8)
        h3.paragraph_format.space_after = Pt(4)
        h3.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        h3.paragraph_format.keep_with_next = True

        caption = styles["Caption"]
        set_font(caption, 11, bold=True, italic=False)
        caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption.paragraph_format.space_before = Pt(4)
        caption.paragraph_format.space_after = Pt(10)
        caption.paragraph_format.line_spacing = 1.0

        bullet = styles["List Bullet"]
        set_font(bullet, 12)
        bullet.paragraph_format.line_spacing = 1.5
        bullet.paragraph_format.space_after = Pt(2)
        bullet.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

        code = styles.add_style("Code Block", 1)
        set_font(code, 8, name="Courier New")
        code.paragraph_format.line_spacing = 1.0
        code.paragraph_format.space_after = Pt(0)
        code.paragraph_format.space_before = Pt(0)
        code.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        code.paragraph_format.left_indent = Cm(0)

        cell = styles.add_style("Table Text", 1)
        set_font(cell, 10)
        cell.paragraph_format.line_spacing = 1.0
        cell.paragraph_format.space_after = Pt(0)
        cell.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

        for name in ("TOC 1", "TOC 2", "Table of Figures"):
            try:
                st = styles[name]
            except KeyError:
                st = styles.add_style(name, 1)
            set_font(st, 12, bold=(name == "TOC 1"))
            st.paragraph_format.line_spacing = 1.0
            st.paragraph_format.space_after = Pt(2)
            st.paragraph_format.space_before = Pt(4 if name == "TOC 1" else 0)
            st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
            if name == "TOC 2":
                st.paragraph_format.left_indent = Cm(0.8)

    # ----------------------------------------------------------- sections
    def new_section(self, page_format=None, start=None, footer=True):
        section = self.doc.add_section(WD_SECTION.NEW_PAGE)
        self._setup_page(section)
        section.footer.is_linked_to_previous = False
        para = section.footer.paragraphs[0]
        para.text = ""
        if footer:
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_field(para, "PAGE", "1")
            for run in para.runs:
                set_font(run, 11)
        sect_pr = section._sectPr
        pg = sect_pr.find(qn("w:pgNumType"))
        if pg is None:
            pg = OxmlElement("w:pgNumType")
            sect_pr.append(pg)
        if page_format:
            pg.set(qn("w:fmt"), page_format)
        if start is not None:
            pg.set(qn("w:start"), str(start))
        return section

    # ----------------------------------------------------------- content
    def chapter(self, title, new_page=True):
        p = self.doc.add_paragraph(style="Heading 1")
        if new_page:
            p.paragraph_format.page_break_before = True
        else:
            p.paragraph_format.space_before = Pt(18)
        p.add_run(title)
        return p

    def section(self, title):
        return self.doc.add_paragraph(title, style="Heading 2")

    def subsection(self, title):
        return self.doc.add_paragraph(title, style="Heading 3")

    def para(self, text, align=None, bold=False, italic=False, size=None, space_after=None):
        p = self.doc.add_paragraph()
        self._rich(p, text, bold, italic, size)
        if align is not None:
            p.alignment = align
        if space_after is not None:
            p.paragraph_format.space_after = Pt(space_after)
        return p

    @staticmethod
    def _rich(p, text, bold=False, italic=False, size=None):
        """Very small markup: **bold** and `code`."""
        import re
        for part in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", text):
            if not part:
                continue
            if part.startswith("**"):
                run = p.add_run(part[2:-2])
                run.bold = True
            elif part.startswith("`"):
                run = p.add_run(part[1:-1])
                run.font.name = "Courier New"
                run.font.size = Pt(10.5)
                run._element.get_or_add_rPr().find(qn("w:rFonts")).set(qn("w:hAnsi"), "Courier New")
                continue
            else:
                run = p.add_run(part)
            if bold:
                run.bold = True
            if italic:
                run.italic = True
            if size:
                run.font.size = Pt(size)

    def bullets(self, items):
        for item in items:
            p = self.doc.add_paragraph(style="List Bullet")
            self._rich(p, item)

    def code(self, text):
        lines = text.strip("\n").splitlines()
        for i, line in enumerate(lines):
            p = self.doc.add_paragraph(style="Code Block")
            run = p.add_run(line if line else " ")
            run._r.find(qn("w:t")).set(qn("xml:space"), "preserve")
            shade(p._p.get_or_add_pPr(), "F2F2F2")
            if i < len(lines) - 1:
                p.paragraph_format.keep_with_next = True
        self.doc.add_paragraph().paragraph_format.space_after = Pt(0)

    def _caption(self, kind, text):
        if kind == "Figure":
            self.figure_no += 1
            number = self.figure_no
        else:
            self.table_no += 1
            number = self.table_no
        p = self.doc.add_paragraph(style="Caption")
        p.add_run(f"{kind} ")
        add_field(p, f"SEQ {kind} \\* ARABIC", str(number))
        p.add_run(f": {text}")
        return p

    def figure(self, path: Path, caption, width_cm=15.0, max_height_cm=19.0):
        w, h = png_size(path)
        width = width_cm
        if width * h / w > max_height_cm:
            width = max_height_cm * w / h
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(str(path), width=Cm(width))
        self._caption("Figure", caption)

    def table(self, headers, rows, caption, widths=None, font_size=10):
        cap = self._caption("Table", caption)
        cap.paragraph_format.keep_with_next = True
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        for i, header in enumerate(headers):
            cell = table.rows[0].cells[i]
            cell.text = ""
            p = cell.paragraphs[0]
            p.style = self.doc.styles["Table Text"]
            run = p.add_run(header)
            run.bold = True
            run.font.size = Pt(font_size)
            shade(cell._tc.get_or_add_tcPr(), "D9E2F3")
        # repeat header row on every page
        tr_pr = table.rows[0]._tr.get_or_add_trPr()
        hdr = OxmlElement("w:tblHeader")
        hdr.set(qn("w:val"), "true")
        tr_pr.append(hdr)
        for row in rows:
            cells = table.add_row().cells
            for i, value in enumerate(row):
                cells[i].text = ""
                p = cells[i].paragraphs[0]
                p.style = self.doc.styles["Table Text"]
                self._rich(p, str(value), size=font_size)
        if widths:
            # Fixed layout so Word honours the column widths (full text width).
            table.autofit = False
            tbl_pr = table._tbl.tblPr
            layout = OxmlElement("w:tblLayout")
            layout.set(qn("w:type"), "fixed")
            tbl_pr.append(layout)
            tbl_w = tbl_pr.find(qn("w:tblW"))
            if tbl_w is None:
                tbl_w = OxmlElement("w:tblW")
                tbl_pr.append(tbl_w)
            tbl_w.set(qn("w:type"), "dxa")
            tbl_w.set(qn("w:w"), str(int(sum(widths) * 567)))
            for i, width in enumerate(widths):
                table.columns[i].width = Cm(width)
            for row in table.rows:
                for i, width in enumerate(widths):
                    row.cells[i].width = Cm(width)
        spacer = self.doc.add_paragraph()
        spacer.paragraph_format.space_after = Pt(4)
        spacer.paragraph_format.line_spacing = 1.0
        return table

    def schema_line(self, name, columns):
        """Relation in textbook notation: primary key underlined, foreign keys italic (FK)."""
        p = self.doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.left_indent = Cm(0.5)
        run = p.add_run(name.upper() + " (")
        run.bold = True
        for i, (col, kind) in enumerate(columns):
            run = p.add_run(col)
            if "PK" in kind:
                run.underline = True
                run.bold = True
            if "FK" in kind:
                run.italic = True
                run = p.add_run("†")  # dagger marks a foreign key
            if i < len(columns) - 1:
                p.add_run(", ")
        p.add_run(")").bold = True

    def page_break(self):
        self.doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def save(self, path: Path):
        self.doc.save(str(path))


# =========================================================================
# Content
# =========================================================================
def title_page(r: Report):
    doc = r.doc
    c = WD_ALIGN_PARAGRAPH.CENTER

    def line(text, size=12, bold=False, after=6, italic=False):
        p = doc.add_paragraph()
        p.alignment = c
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic
        return p

    def image(path, width_cm, after=6):
        p = doc.add_paragraph()
        p.alignment = c
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(str(path), width=Cm(width_cm))

    line("A DBMS MINI PROJECT REPORT", 14, True, 2)
    line("on", 12, False, 6, True)
    line(PROJECT_TITLE, 17, True, 14)
    line("Submitted by", 12, False, 4, True)
    for name, reg in TEAM:
        line(f"{name}  ({reg})" if reg else name, 12.5, True, 1)
    line("", 6, False, 8)
    line("Under the guidance of", 12, False, 4, True)
    line(GUIDE[0], 12.5, True, 1)
    line(f"{GUIDE[1]}, {DEPARTMENT}", 12, False, 14)
    line("in partial fulfilment of the requirements for the award of the degree of", 12, False, 2, True)
    line(DEGREE, 13, True, 1)
    line("in", 12, False, 1, True)
    line(BRANCH, 13, True, 10)
    image(ASSETS / "scsvmv_logo.png", 3.0, 6)
    line(DEPARTMENT.upper(), 13, True, 2)
    line(UNIVERSITY, 13, True, 1)
    line(UNIVERSITY_SUB, 11.5, False, 1)
    line(CITY, 11.5, False, 1)
    line(MONTH_YEAR.upper(), 12, True, 10)

    # QR code with the public GitHub repository of the project
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    qr_cell, text_cell = table.rows[0].cells
    qr_cell.width, text_cell.width = Cm(2.6), Cm(9.0)
    qp = qr_cell.paragraphs[0]
    qp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    qp.paragraph_format.space_after = Pt(0)
    qp.add_run().add_picture(str(ASSETS / "github_qr.png"), width=Cm(2.4))
    tp = text_cell.paragraphs[0]
    tp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    tp.paragraph_format.line_spacing = 1.15
    tp.paragraph_format.space_after = Pt(0)
    run = tp.add_run("Source code, SQL scripts and documentation\n")
    run.bold = True
    run.font.size = Pt(10.5)
    run = tp.add_run("Scan the QR code or visit:\n")
    run.font.size = Pt(10)
    run = tp.add_run(REPO_URL.replace("https://", ""))
    run.font.size = Pt(10)
    run.font.name = "Courier New"
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
    text_cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def certificate_page(r: Report):
    """Bonafide certificate: blank signature line for the guide only (no external examiner)."""
    doc = r.doc
    c = WD_ALIGN_PARAGRAPH.CENTER

    def line(text, size=12, bold=False, after=4, align=c):
        p = doc.add_paragraph()
        p.alignment = align
        p.paragraph_format.space_after = Pt(after)
        p.paragraph_format.line_spacing = 1.15
        run = p.add_run(text)
        run.font.size = Pt(size)
        run.bold = bold
        return p

    p = doc.add_paragraph()
    p.alignment = c
    p.paragraph_format.space_after = Pt(6)
    p.add_run().add_picture(str(ASSETS / "scsvmv_logo.png"), width=Cm(2.6))
    line(UNIVERSITY, 13, True, 1)
    line(UNIVERSITY_SUB, 11.5, False, 1)
    line(CITY, 11.5, False, 6)
    line(DEPARTMENT.upper(), 13, True, 24)

    title = doc.add_paragraph(style="Heading 1")
    title.alignment = c
    title.add_run("BONAFIDE CERTIFICATE")

    people = [f"**{n} ({reg})**" if reg else f"**{n}**" for n, reg in TEAM]
    names = ", ".join(people[:-1]) + f" and {people[-1]}"
    r.para(
        "This is to certify that the DBMS mini project report titled **\"Design and Implementation of a "
        "Campus Laboratory Equipment Management System Using DBMS\"** "
        f"is the bonafide work of {names}, students of Bachelor of Engineering in "
        "Computer Science and Engineering (Artificial Intelligence and Data Science), who carried out "
        "the project work under my supervision."
    )
    for _ in range(4):
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    sig = doc.add_table(rows=1, cols=2)
    sig.alignment = WD_TABLE_ALIGNMENT.CENTER
    left, right = sig.rows[0].cells
    left.width, right.width = Cm(7.5), Cm(8.0)
    lp = left.paragraphs[0]
    lp.alignment = WD_ALIGN_PARAGRAPH.LEFT
    lp.add_run("Place: Kanchipuram\nDate:").font.size = Pt(12)
    rp = right.paragraphs[0]
    rp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rp.paragraph_format.line_spacing = 1.2
    rp.add_run("______________________________\n")
    run = rp.add_run("SIGNATURE OF THE GUIDE\n")
    run.bold = True
    run = rp.add_run(f"{GUIDE[0]}\n")
    run.bold = True
    rp.add_run(f"{GUIDE[1]}\n{DEPARTMENT}\n{UNIVERSITY.title()}")
    for run in rp.runs:
        run.font.size = Pt(11.5)


def front_matter(r: Report):
    r.new_section(page_format="lowerRoman", start=1)
    certificate_page(r)
    r.chapter("ABSTRACT")
    r.para(
        "Engineering laboratories hold a large amount of shared equipment such as oscilloscopes, multimeters, "
        "network switches, microcontroller boards and power supplies. In many colleges this equipment is still "
        "issued to students through handwritten registers, which makes it difficult to know how many units are "
        "available, who is holding an item, which items are overdue and which items are under repair. This "
        "project designs and implements a **Campus Laboratory Equipment Management System** in which all of this "
        "information is stored in a properly designed relational database."
    )
    r.para(
        "The database, named `campus_lab_db`, is implemented in **MySQL 8.0** and consists of six tables: "
        "students, laboratories, staff, equipment, borrow_records and maintenance. The design was derived from "
        "an Entity-Relationship model and normalised to Third Normal Form (the relations also satisfy BCNF). "
        "Data integrity is enforced inside the database by primary keys, foreign keys, UNIQUE and CHECK "
        "constraints. Seven triggers keep the available quantity of every equipment item consistent with the "
        "borrow records: they reduce the stock when equipment is issued, restore it exactly once when it is "
        "returned, and reject any operation that would borrow more units than are available or make a quantity "
        "negative. Four views provide ready-made reports, and transactions with COMMIT, ROLLBACK and SAVEPOINT "
        "guarantee that a borrowing is either recorded completely or not at all."
    )
    r.para(
        "A small web application built with **Python Flask** and **Bootstrap** lets laboratory staff manage "
        "students, laboratories, equipment, borrowing, returns and maintenance through eight pages, using "
        "server-side validation and parameterised SQL. The system was verified with 27 SQL-level test cases "
        "and 50 automated Python tests, all of which passed on a database built from scratch. The project "
        "demonstrates the core DBMS concepts of a B.Tech curriculum - ER modelling, the relational model, "
        "normalisation, SQL queries, joins, aggregation, views, triggers and transactions - on a realistic "
        "campus problem."
    )
    r.para("**Keywords:** DBMS, MySQL, ER diagram, normalisation, triggers, views, transactions, Flask.")

    # Not a Heading 1, so the table of contents does not list itself.
    p = r.doc.add_paragraph()
    p.paragraph_format.page_break_before = True
    p.paragraph_format.space_after = Pt(18)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run("TABLE OF CONTENTS")
    run.bold = True
    run.font.size = Pt(16)
    p = r.doc.add_paragraph()
    add_field(p, 'TOC \\o "1-2" \\h \\z \\u', "Right-click and choose Update Field to build the table of contents.")

    r.chapter("LIST OF FIGURES")
    p = r.doc.add_paragraph()
    add_field(p, 'TOC \\h \\z \\c "Figure"', "Right-click and choose Update Field.")

    r.chapter("LIST OF TABLES", new_page=False)
    p = r.doc.add_paragraph()
    add_field(p, 'TOC \\h \\z \\c "Table"', "Right-click and choose Update Field.")


def chapter_1_to_5(r: Report):
    r.new_section(page_format="decimal", start=1)
    r.chapter("1. INTRODUCTION", new_page=False)
    r.section("1.1 Background")
    r.para(
        "Every engineering college runs several laboratories - computer networks, electronics, electrical "
        "machines, embedded systems and so on. Each laboratory owns equipment that is shared by hundreds of "
        "students during practical sessions and mini projects. Students frequently borrow items such as "
        "Arduino boards, multimeters or crimping tools for a few days, and laboratory staff must make sure "
        "that every unit is returned, that enough units are available for the next batch, and that faulty "
        "items are sent for maintenance."
    )
    r.para(
        "When these activities are tracked in paper registers or loosely structured spreadsheets, the same "
        "student details are written again and again, stock figures are recalculated by hand and errors "
        "accumulate. A Database Management System (DBMS) solves these problems by storing each fact exactly "
        "once, enforcing rules automatically and answering questions with a single query."
    )
    r.section("1.2 About the Project")
    r.para(
        "This project implements a Campus Laboratory Equipment Management System as a DBMS mini project. "
        "The heart of the system is a normalised MySQL database that records students, laboratories, staff, "
        "equipment, borrowing transactions and maintenance work. Business rules such as \"a student cannot "
        "borrow more units than are available\" are implemented as database constraints and triggers, so "
        "they hold no matter which program or user modifies the data. A lightweight Flask web application "
        "provides a clean interface for laboratory staff and makes every database operation visible during "
        "a demonstration."
    )
    r.section("1.3 Organisation of the Report")
    r.para(
        "Chapters 2 to 5 state the problem, objectives, scope and requirements. Chapters 6 and 7 analyse the "
        "existing manual system and describe the proposed system. Chapters 8 to 10 present the ER diagram, the "
        "relational schema and the normalisation of the design. Chapters 11 to 13 describe the implementation: "
        "tables and constraints, SQL queries, views, triggers and transactions. Chapter 14 presents the "
        "application screenshots, Chapter 15 the testing and results, and Chapters 16 to 19 the advantages, "
        "limitations, conclusion and future scope."
    )

    r.chapter("2. PROBLEM STATEMENT", new_page=False)
    r.para(
        "Laboratory equipment in the college is issued and returned using handwritten registers maintained "
        "separately by each laboratory. This manual process causes the following problems:"
    )
    r.bullets([
        "**No reliable stock figure.** Staff cannot tell immediately how many units of an item are on the shelf; "
        "the number must be worked out by reading through the register.",
        "**Over-issuing.** Because availability is not checked automatically, more units can be promised to "
        "students than the laboratory actually has.",
        "**Overdue items go unnoticed.** Finding students who have not returned equipment after the due date "
        "requires a manual search through many pages.",
        "**Redundant and inconsistent data.** A student's name, department and phone number are rewritten for "
        "every borrowing, so a change of phone number leaves old, conflicting entries.",
        "**No maintenance history.** Repairs and calibrations are not linked to the equipment record, so it is "
        "hard to know which items are unreliable or currently unavailable.",
        "**No consolidated reports.** Heads of department cannot easily see laboratory-wise inventory, the most "
        "frequently used equipment or department-wise usage.",
    ])
    r.para(
        "The problem addressed by this project is therefore to **design a relational database, and a simple "
        "application on top of it, that stores laboratory equipment data without redundancy, keeps stock "
        "levels correct automatically, prevents invalid borrowing, and produces the reports needed by "
        "laboratory staff.**"
    )

    r.chapter("3. OBJECTIVES", new_page=False)
    r.bullets([
        "To model the laboratory equipment domain with an Entity-Relationship (ER) diagram showing entities, "
        "attributes, keys, relationships and cardinalities.",
        "To convert the ER model into a relational schema and normalise it to Third Normal Form, avoiding "
        "insertion, update and deletion anomalies.",
        "To implement the schema in MySQL 8.0 with primary keys, foreign keys, UNIQUE and CHECK constraints.",
        "To use triggers so that the available quantity of equipment is updated automatically and can never "
        "become negative or exceed the stock.",
        "To demonstrate SQL queries, joins, aggregate functions, views and transactions on realistic data.",
        "To build a simple Flask web application for managing students, laboratories, equipment, borrowing, "
        "returns and maintenance.",
        "To test the database and the application thoroughly and document the work in a formal report.",
    ])

    r.chapter("4. SCOPE OF THE PROJECT", new_page=False)
    r.para("The project covers the following functions:")
    r.bullets([
        "Maintenance of student, laboratory, staff and equipment master data.",
        "Issuing equipment to students with a loan period, and recording returns.",
        "Automatic stock control and prevention of over-issuing through database triggers.",
        "Identification of overdue equipment and borrowing history for every student.",
        "Recording of maintenance work carried out on equipment by laboratory staff.",
        "Reports such as laboratory inventory summary, available equipment, most borrowed equipment and "
        "department-wise usage.",
    ])
    r.para(
        "The following are intentionally **outside the scope** of this mini project so that it remains small "
        "and easy to explain: user login and role management, fines for late returns, purchase and budgeting "
        "of equipment, tracking of individual serial-numbered units, e-mail or SMS notifications, and "
        "deployment on a public server. Chapter 17 discusses these limitations and Chapter 19 suggests how "
        "they could be added."
    )

    r.chapter("5. HARDWARE AND SOFTWARE REQUIREMENTS", new_page=False)
    r.section("5.1 Hardware Requirements")
    r.table(
        ["Component", "Minimum", "Used for development"],
        [
            ["Processor", "Dual-core 64-bit, 2 GHz", "Laptop with a multi-core 64-bit processor"],
            ["Memory (RAM)", "4 GB (8 GB if MySQL runs in Docker)", "8 GB or more"],
            ["Storage", "2 GB free disk space", "Local SSD"],
            ["Display", "1366 x 768", "Full HD"],
        ],
        "Hardware requirements",
        widths=[3.5, 5.5, 6.5],
    )
    r.section("5.2 Software Requirements")
    r.table(
        ["Software", "Version", "Purpose"],
        [
            ["Operating system", "Windows 11", "Development and demonstration platform"],
            ["MySQL Server", "8.0.46", "Relational database (run in a Docker container; a normal MySQL 8.0 "
                                       "installation also works)"],
            ["Docker Desktop", "Engine 29.9.3", "Runs the official mysql:8.0 image on port 3307"],
            ["Python", "3.12.10", "Application language"],
            ["Flask", "3.1.3", "Web application framework"],
            ["mysql-connector-python", "26.10.0", "Python-MySQL connectivity"],
            ["python-dotenv", "1.2.4", "Reads database settings from the .env file"],
            ["Bootstrap", "5.3.3", "Responsive page layout and styling"],
            ["pytest", "9.2.0", "Automated testing"],
            ["Mermaid", "11.4.1", "ER and flow diagrams (editable text format)"],
            ["Web browser", "Google Chrome / Microsoft Edge", "Using the application"],
        ],
        "Software requirements",
        widths=[4.2, 3.6, 7.7],
    )


def chapter_6_7(r: Report):
    r.chapter("6. SYSTEM ANALYSIS")
    r.section("6.1 Existing System")
    r.para(
        "In the existing system each laboratory keeps an issue register with columns such as date, student "
        "name, roll number, department, item, quantity, signature and return date. Stock is counted manually "
        "at the end of the semester. Maintenance is recorded, if at all, in a separate notebook."
    )
    r.section("6.2 Drawbacks of the Existing System")
    r.bullets([
        "Student details are repeated in every entry (data redundancy) and become inconsistent over time.",
        "Availability must be calculated by hand, so over-issuing and stock mismatches are common.",
        "Searching for overdue items or a particular student's history is slow and error-prone.",
        "Registers can be damaged or lost, and there is no protection against invalid entries.",
        "Laboratory-wise or department-wise summaries require hours of manual work.",
    ])
    r.section("6.3 Requirement Analysis")
    r.para("Discussions of the typical workflow of a laboratory assistant led to the following requirements.")
    r.table(
        ["No.", "Functional requirement"],
        [
            ["FR1", "Add and view students, laboratories, staff and equipment."],
            ["FR2", "Issue equipment to a student for a chosen loan period."],
            ["FR3", "Reject a borrowing if the quantity is not positive, the item is not active, or the "
                    "requested quantity exceeds the available stock."],
            ["FR4", "Record the return of equipment and restore the stock exactly once."],
            ["FR5", "Show available equipment, unavailable equipment and overdue loans."],
            ["FR6", "Record maintenance work and its status."],
            ["FR7", "Produce inventory, history and usage reports."],
        ],
        "Functional requirements",
        widths=[1.5, 14.0],
    )
    r.para(
        "Non-functional requirements are data integrity (enforced by the DBMS, not only by the application), "
        "correctness under concurrent use (row locking inside transactions), security against SQL injection "
        "(parameterised queries), simplicity of use, and the ability to rebuild the database from scripts."
    )
    r.section("6.4 Feasibility")
    r.para(
        "The system is **technically feasible** because it uses mature open-source tools (MySQL, Python, "
        "Flask) that run on an ordinary laptop. It is **economically feasible** because no licence costs are "
        "involved. It is **operationally feasible** because the user interface mirrors the existing register "
        "workflow - issue, return, check stock - and needs no special training."
    )

    r.chapter("7. PROPOSED SYSTEM", new_page=False)
    r.section("7.1 Overview")
    r.para(
        "The proposed system replaces the paper registers with a central relational database. Each real-world "
        "fact is stored once: a student's details live only in the students table, and a borrowing record "
        "refers to the student by `student_id`. The database itself guarantees that stock figures are "
        "correct, so the application stays simple."
    )
    r.section("7.2 System Architecture")
    r.para(
        f"The system follows a three-tier architecture (Figure {r.figure_no + 1}). The **presentation tier** is a web browser "
        "showing HTML pages styled with Bootstrap. The **application tier** is a Flask program that validates "
        "input and sends parameterised SQL to the database. The **data tier** is MySQL 8.0, which stores the "
        "tables and executes the constraints, triggers and views."
    )
    r.figure(DIAGRAMS / "system_architecture.png", "Three-tier architecture of the system", width_cm=15.5)
    r.section("7.3 Modules")
    r.table(
        ["Module (page)", "Description", "Main tables / views"],
        [
            ["Dashboard", "Key figures, recent activity, overdue loans, lab summary", "all four views"],
            ["Student Management", "Add, search, view and delete students", "students"],
            ["Laboratory Management", "Add laboratories and staff; inventory per lab", "laboratories, staff"],
            ["Equipment Inventory", "Add equipment, filter available / unavailable, change status", "equipment"],
            ["Borrow Equipment", "Issue equipment inside a transaction", "borrow_records (+ triggers)"],
            ["Return Equipment", "Mark loans returned; borrowing history", "borrow_records (+ triggers)"],
            ["Maintenance Records", "Record service work and update its status", "maintenance"],
            ["Reports", "SQL text and live result of each report", "views, joins, aggregates"],
        ],
        "Modules of the application",
        widths=[3.8, 7.0, 4.7],
    )
    r.section("7.4 Borrow and Return Process")
    r.para(
        f"Figure {r.figure_no + 1} shows how a borrowing request travels through the system. The application validates the "
        "form, starts a transaction and inserts the borrow record. The BEFORE INSERT trigger checks the rules; "
        "if any rule fails it raises an error and the transaction is rolled back, otherwise the AFTER INSERT "
        "trigger reduces the stock and the transaction is committed. A return follows the same pattern with "
        "UPDATE triggers."
    )
    r.figure(DIAGRAMS / "borrow_return_flow.png", "Borrow and return processing with triggers",
             width_cm=8.5, max_height_cm=13.0)


def chapter_8_9(r: Report):
    r.chapter("8. ER DIAGRAM")
    r.para(
        "The Entity-Relationship model identifies five strong entities - LABORATORIES, STUDENTS, STAFF, "
        "EQUIPMENT and MAINTENANCE - and the associative entity BORROW_RECORDS, which resolves the "
        f"many-to-many relationship between students and equipment. Figure {r.figure_no + 1} uses "
        "crow's-foot notation; the "
        "markers PK, FK and UK denote primary, foreign and unique (candidate) keys. The diagram is generated "
        "from the editable Mermaid source `docs/diagrams/er_diagram.mmd` and matches the SQL schema column "
        "for column."
    )
    r.figure(DIAGRAMS / "er_diagram.png", "ER diagram of the Campus Laboratory Equipment Management System",
             width_cm=16.0)
    r.section("8.1 Relationships and Cardinalities")
    r.table(
        ["Relationship", "Cardinality", "Participation and meaning"],
        [
            ["LABORATORIES employs STAFF", "1 : N", "Every staff member belongs to exactly one laboratory; a "
                                                    "laboratory may have zero or more staff."],
            ["LABORATORIES holds EQUIPMENT", "1 : N", "Every equipment item is kept in exactly one laboratory."],
            ["STUDENTS makes BORROW_RECORDS", "1 : N", "A student may borrow many times; each record belongs "
                                                       "to one student."],
            ["EQUIPMENT is borrowed in BORROW_RECORDS", "1 : N", "Each record refers to one equipment item."],
            ["STUDENTS borrow EQUIPMENT (via BORROW_RECORDS)", "M : N", "Resolved by the associative entity "
                                                                         "BORROW_RECORDS with its own attributes "
                                                                         "(dates, quantity, status)."],
            ["EQUIPMENT undergoes MAINTENANCE", "1 : N", "An item may be serviced many times."],
            ["STAFF performs MAINTENANCE", "1 : N", "Each maintenance job is performed by one staff member."],
        ],
        "Relationships and cardinalities",
        widths=[5.4, 2.1, 8.0],
    )
    r.para(
        "Total participation exists on the \"many\" side of every relationship because each foreign key is "
        "declared NOT NULL: a staff member, equipment item, borrow record or maintenance record cannot exist "
        "without its parent. Partial participation exists on the \"one\" side, for example a newly added "
        "student who has never borrowed anything."
    )

    r.chapter("9. RELATIONAL SCHEMA", new_page=False)
    r.para(
        "The ER model is mapped to six relations. In the notation below the **primary key is underlined** and "
        "foreign keys are shown in *italics* followed by a dagger (†). Table names are written in lower "
        "case in MySQL because table names are case-sensitive on the Linux-based MySQL server."
    )
    r.schema_line("laboratories", [("lab_id", "PK"), ("lab_name", ""), ("department", ""), ("room_number", "")])
    r.schema_line("students", [("student_id", "PK"), ("roll_number", ""), ("student_name", ""),
                               ("department", ""), ("year_of_study", ""), ("email", ""), ("phone", "")])
    r.schema_line("staff", [("staff_id", "PK"), ("staff_name", ""), ("email", ""), ("lab_id", "FK")])
    r.schema_line("equipment", [("equipment_id", "PK"), ("equipment_name", ""), ("category", ""),
                                ("lab_id", "FK"), ("total_quantity", ""), ("available_quantity", ""),
                                ("equipment_status", "")])
    r.schema_line("borrow_records", [("borrow_id", "PK"), ("student_id", "FK"), ("equipment_id", "FK"),
                                     ("issue_date", ""), ("due_date", ""), ("return_date", ""),
                                     ("quantity", ""), ("borrow_status", "")])
    r.schema_line("maintenance", [("maintenance_id", "PK"), ("equipment_id", "FK"), ("staff_id", "FK"),
                                  ("maintenance_date", ""), ("description", ""), ("maintenance_status", "")])

    r.section("9.1 Keys")
    r.table(
        ["Relation", "Primary key", "Candidate (alternate) keys", "Foreign keys"],
        [
            ["laboratories", "lab_id", "lab_name; room_number", "-"],
            ["students", "student_id", "roll_number; email; phone", "-"],
            ["staff", "staff_id", "email", "lab_id → laboratories"],
            ["equipment", "equipment_id", "(equipment_name, lab_id)", "lab_id → laboratories"],
            ["borrow_records", "borrow_id", "-", "student_id → students; equipment_id → equipment"],
            ["maintenance", "maintenance_id", "-", "equipment_id → equipment; staff_id → staff"],
        ],
        "Primary, candidate and foreign keys",
        widths=[3.0, 3.0, 4.5, 5.0],
    )
    r.para(
        "A **candidate key** is a minimal set of attributes that uniquely identifies a tuple. In the students "
        "relation, `student_id`, `roll_number`, `email` and `phone` are all candidate keys; `student_id` "
        "was chosen as the primary key because it is short, numeric and never changes, while the other three "
        "are enforced as alternate keys with UNIQUE constraints. In the equipment relation the composite "
        "`(equipment_name, lab_id)` is a candidate key: two laboratories may both own a \"Soldering "
        "Station\", but one laboratory cannot list it twice. Surrogate keys were used for borrow_records and "
        "maintenance because a student may legitimately borrow the same item twice on the same day."
    )
    r.section("9.2 Referential Integrity")
    r.para(
        "Referential integrity means that every foreign-key value must match an existing primary-key value in "
        "the referenced table. All foreign keys are declared with `ON DELETE RESTRICT` and `ON UPDATE "
        "CASCADE`. RESTRICT prevents deleting a parent that still has children - for example, the student "
        "Aarav Sharma (student_id 1) cannot be deleted because borrow records refer to him, which preserves "
        "the borrowing history. CASCADE on update means that if a primary-key value were ever changed, the "
        "change would propagate to the referencing rows. Test cases TC14 and TC20 in Chapter 15 show MySQL "
        "rejecting a borrow record for a non-existent student and the deletion of a laboratory that still "
        "owns equipment."
    )
    r.para(
        "The data type and constraints of every column are shown in the ER diagram (Figure 3) and in the "
        "CREATE TABLE statements of Chapter 11."
    )


def chapter_10(r: Report):
    r.chapter("10. DATABASE NORMALIZATION")
    r.para(
        "Normalisation is the process of organising attributes into relations so that each fact is stored "
        "once and is determined only by a key. This chapter starts from the information that a laboratory "
        "assistant writes in the paper register and shows step by step how the six project tables are "
        "obtained."
    )
    r.section("10.1 Starting Point: the Unnormalised Register")
    r.para("A single page of the existing issue register can be written as one unnormalised relation:")
    r.code(
        "REGISTER(slip_no, roll_number, student_name, department, year, email, phone,\n"
        "         { equipment_name, category, quantity },          <- repeating group\n"
        "         lab_name, room_number, lab_department, staff_in_charge, staff_email,\n"
        "         total_quantity, available_quantity,\n"
        "         issue_date, due_date, return_date, status)"
    )
    r.para(
        "One slip may list several items (for example \"Arduino Uno R3 x 2, Ultrasonic Sensor x 3\"), so "
        "the item columns form a **repeating group**. Storing data like this causes three kinds of anomaly:"
    )
    r.bullets([
        "**Update anomaly:** if Fatima Khan changes her phone number, every slip she ever signed must be "
        "edited; missing one leaves the database inconsistent.",
        "**Insertion anomaly:** a newly purchased Logic Analyzer cannot be recorded until somebody borrows it, "
        "because every row needs a slip and a student.",
        "**Deletion anomaly:** deleting the only slip for the ESP32 Development Board would also delete the "
        "fact that the IoT laboratory owns fifteen ESP32 boards.",
    ])
    r.section("10.2 First Normal Form (1NF)")
    r.para(
        "A relation is in 1NF when every attribute holds a single atomic value and there are no repeating "
        "groups. The repeating item group is removed by writing one row per student per item. A slip for two "
        "items becomes two rows, each with its own quantity. The relation is now:"
    )
    r.code(
        "BORROW_1NF(borrow_id, roll_number, student_name, department, year, email, phone,\n"
        "           equipment_name, category, lab_name, room_number, lab_department,\n"
        "           staff_in_charge, staff_email, total_quantity, available_quantity,\n"
        "           issue_date, due_date, return_date, quantity, status)"
    )
    r.para(
        "All project tables satisfy 1NF: for example `phone` is one 10-digit value, and a borrow record "
        "refers to exactly one equipment item. However the anomalies remain, because student, equipment and "
        "laboratory facts are still mixed in one relation."
    )
    r.section("10.3 Functional Dependencies")
    r.para(
        "A functional dependency X → Y means that each value of X is associated with exactly one value "
        "of Y. The dependencies that hold in the project domain are:"
    )
    r.table(
        ["No.", "Functional dependency"],
        [
            ["FD1", "student_id → roll_number, student_name, department, year_of_study, email, phone"],
            ["FD2", "roll_number → student_id;   email → student_id;   phone → student_id"],
            ["FD3", "lab_id → lab_name, department, room_number"],
            ["FD4", "lab_name → lab_id;   room_number → lab_id"],
            ["FD5", "staff_id → staff_name, email, lab_id;   email → staff_id"],
            ["FD6", "equipment_id → equipment_name, category, lab_id, total_quantity, "
                    "available_quantity, equipment_status"],
            ["FD7", "(equipment_name, lab_id) → equipment_id"],
            ["FD8", "borrow_id → student_id, equipment_id, issue_date, due_date, return_date, "
                    "quantity, borrow_status"],
            ["FD9", "maintenance_id → equipment_id, staff_id, maintenance_date, description, "
                    "maintenance_status"],
        ],
        "Functional dependencies of the domain",
        widths=[1.4, 14.1],
    )
    r.section("10.4 Second Normal Form (2NF)")
    r.para(
        "A relation is in 2NF when it is in 1NF and no non-key attribute depends on only **part** of a "
        "composite candidate key. Without a surrogate key, a row of BORROW_1NF is identified by the "
        "composite key (roll_number, equipment_name, lab_name, issue_date). Several attributes depend on only "
        "part of this key:"
    )
    r.bullets([
        "roll_number → student_name, department, year, email, phone (depends only on the student part);",
        "(equipment_name, lab_name) → category, total_quantity, available_quantity (depends only on the "
        "equipment part).",
    ])
    r.para(
        "These **partial dependencies** are removed by decomposing BORROW_1NF into three relations: "
        "**students** (FD1), **equipment** (FD6, together with its laboratory details) and "
        "**borrow_records**, which keeps only the attributes that depend on the whole borrowing - dates, "
        "quantity and status - plus the foreign keys student_id and equipment_id. After this step a student's "
        "phone number is stored once, which removes the update anomaly described in Section 10.1."
    )
    r.section("10.5 Third Normal Form (3NF)")
    r.para(
        "A relation is in 3NF when it is in 2NF and no non-key attribute depends **transitively** on the key "
        "through another non-key attribute. After the 2NF step the equipment relation still contained "
        "laboratory and staff details:"
    )
    r.code(
        "EQUIPMENT_2NF(equipment_id, equipment_name, category, lab_name, room_number,\n"
        "              lab_department, staff_in_charge, staff_email, total_quantity, ...)\n"
        "\n"
        "equipment_id -> lab_name  and  lab_name -> room_number, lab_department\n"
        "      => room_number depends on equipment_id only TRANSITIVELY (via lab_name)"
    )
    r.para(
        "The transitive dependency is removed by moving the laboratory attributes to a new relation "
        "**laboratories** (FD3) and keeping only `lab_id` in equipment as a foreign key. Staff details "
        "move to **staff** (FD5), which also refers to `lab_id`. Maintenance facts depend on a maintenance "
        "job, not on the equipment item, so they form the separate relation **maintenance** (FD9). Now the "
        "\"Computer Networks Lab is in room CSE-204\" fact is stored in exactly one row of laboratories, "
        "even though the laboratory owns four equipment items and two staff members."
    )
    r.section("10.6 Verification of the Final Design")
    r.table(
        ["Relation", "1NF", "2NF", "3NF / BCNF reasoning"],
        [
            ["laboratories", "Yes", "Yes (single-column keys)", "Only determinants are lab_id, lab_name, "
                                                                  "room_number - all candidate keys (BCNF)."],
            ["students", "Yes", "Yes", "Determinants student_id, roll_number, email, phone are all candidate "
                                       "keys (BCNF)."],
            ["staff", "Yes", "Yes", "staff_id and email are keys; lab_name is not stored here, so no transitive "
                                    "dependency."],
            ["equipment", "Yes", "Yes - category, quantities depend on the whole key",
             "Determinants equipment_id and (equipment_name, lab_id) are both candidate keys (BCNF)."],
            ["borrow_records", "Yes", "Yes", "Student and equipment details are not repeated; only borrow_id "
                                             "determines the other attributes (BCNF)."],
            ["maintenance", "Yes", "Yes", "Only maintenance_id determines the other attributes (BCNF)."],
        ],
        "Normal-form verification of the project tables",
        widths=[2.8, 1.2, 4.3, 7.2],
    )
    r.section("10.7 How the Anomalies are Avoided")
    r.table(
        ["Anomaly", "In the paper register", "In the normalised database"],
        [
            ["Update", "Phone number rewritten on every slip", "Changed once in students; all borrow records "
                                                               "refer to it by student_id"],
            ["Insertion", "New equipment cannot be entered until borrowed", "Insert into equipment with no "
                                                                            "borrow record needed"],
            ["Deletion", "Deleting a slip can lose equipment facts", "Deleting a borrow record never removes "
                                                                    "equipment, student or laboratory rows; "
                                                                    "RESTRICT protects history"],
        ],
        "Anomalies before and after normalisation",
        widths=[2.4, 5.6, 7.5],
    )
    r.section("10.8 Derived Data and Controlled Redundancy")
    r.para(
        "Two design decisions deserve explanation. First, the state **\"Overdue\" is not stored**. It can be "
        "derived from `borrow_status = 'Borrowed' AND due_date < CURDATE()`; storing it would create a value "
        "that silently becomes wrong at midnight. The views compute it whenever they are queried."
    )
    r.para(
        "Second, `available_quantity` is, strictly speaking, derivable as total_quantity minus the sum of "
        "quantities of open borrow records. It is kept as a **controlled redundancy** because it is read on "
        "almost every page and makes the stock check in a trigger a single-row lookup. The redundancy is made "
        "safe by the triggers in Chapter 13, which are the only mechanism that changes the value during "
        "borrowing and returning, and by a consistency query (in 03_insert_sample_data.sql and "
        "09_test_cases.sql) that must return zero rows - and does."
    )


def chapter_11(r: Report):
    r.chapter("11. DATABASE IMPLEMENTATION", new_page=False)
    r.section("11.1 SQL Scripts and Execution Order")
    r.para(
        "The database is created entirely from nine SQL scripts in the `database/` folder. They are executed "
        "in numerical order with the MySQL command-line client or with the helper script "
        "`scripts/setup_database.py`, which understands the DELIMITER command used by triggers and procedures."
    )
    r.table(
        ["File", "Contents"],
        [
            ["01_create_database.sql", "Drops and recreates the database campus_lab_db (utf8mb4)"],
            ["02_create_tables.sql", "Six tables with PRIMARY KEY, FOREIGN KEY, UNIQUE, CHECK, ENUM and an index"],
            ["03_insert_sample_data.sql", "Sample data and a stock-consistency check"],
            ["04_basic_queries.sql", "Sixteen basic queries (Q1-Q16)"],
            ["05_joins_and_aggregates.sql", "INNER/LEFT JOIN, GROUP BY, HAVING, ORDER BY, COUNT, SUM, AVG, MAX, sub-query"],
            ["06_views.sql", "Four views and example queries on them"],
            ["07_triggers.sql", "Seven triggers for stock control and validation"],
            ["08_transactions.sql", "COMMIT, ROLLBACK, SAVEPOINT and three stored procedures"],
            ["09_test_cases.sql", "25 test cases (27 checks) with expected outcomes; rolled back afterwards"],
        ],
        "SQL scripts in execution order",
        widths=[5.2, 10.3],
    )
    r.section("11.2 Table Creation")
    r.para(
        "The equipment and borrow_records tables illustrate how the integrity rules are declared. CHECK "
        "constraints are enforced by MySQL from version 8.0.16 onwards. The CHECK on borrow_status ties the "
        "status to the return date, so a record can never be \"Returned\" without a return date."
    )
    r.code(
        "CREATE TABLE equipment (\n"
        "    equipment_id        INT          NOT NULL AUTO_INCREMENT,\n"
        "    equipment_name      VARCHAR(100) NOT NULL,\n"
        "    category            VARCHAR(50)  NOT NULL,\n"
        "    lab_id              INT          NOT NULL,\n"
        "    total_quantity      INT          NOT NULL,\n"
        "    available_quantity  INT          NOT NULL,\n"
        "    equipment_status    ENUM('Active','Under Maintenance','Retired')\n"
        "                                     NOT NULL DEFAULT 'Active',\n"
        "    CONSTRAINT pk_equipment          PRIMARY KEY (equipment_id),\n"
        "    CONSTRAINT uq_equipment_name_lab UNIQUE (equipment_name, lab_id),\n"
        "    CONSTRAINT fk_equipment_lab      FOREIGN KEY (lab_id)\n"
        "        REFERENCES laboratories (lab_id)\n"
        "        ON UPDATE CASCADE ON DELETE RESTRICT,\n"
        "    CONSTRAINT chk_equipment_total     CHECK (total_quantity >= 0),\n"
        "    CONSTRAINT chk_equipment_available CHECK (available_quantity >= 0),\n"
        "    CONSTRAINT chk_equipment_stock     CHECK (available_quantity <= total_quantity)\n"
        ") ENGINE = InnoDB;\n"
        "\n"
        "-- borrow_records (constraints only; columns as in the ER diagram)\n"
        "    CONSTRAINT fk_borrow_student   FOREIGN KEY (student_id)\n"
        "        REFERENCES students (student_id),\n"
        "    CONSTRAINT fk_borrow_equipment FOREIGN KEY (equipment_id)\n"
        "        REFERENCES equipment (equipment_id),\n"
        "    CONSTRAINT chk_borrow_quantity CHECK (quantity > 0),\n"
        "    CONSTRAINT chk_borrow_dates    CHECK (due_date >= issue_date),\n"
        "    CONSTRAINT chk_borrow_status   CHECK (\n"
        "        (borrow_status = 'Borrowed' AND return_date IS NULL) OR\n"
        "        (borrow_status = 'Returned' AND return_date IS NOT NULL))"
    )
    r.para(
        "The InnoDB storage engine was chosen for every table because it supports foreign keys, row-level "
        "locking and transactions. A composite index on (borrow_status, due_date) speeds up the overdue "
        "query, which filters on exactly these two columns."
    )
    r.section("11.3 Sample Data")
    r.table(
        ["Table", "Rows", "Highlights"],
        [
            ["laboratories", "4", "Computer Networks, Electronics and Microprocessor, Basic Electrical, IoT and Embedded"],
            ["students", "16", "Five departments (CSE, ECE, EEE, IT, MECH), years 1-4"],
            ["staff", "6", "At least one staff member per laboratory"],
            ["equipment", "19", "184 units in total; Clamp Meter fully on loan; Variac under maintenance"],
            ["borrow_records", "16", "8 open loans (3 overdue) and 8 returned (1 returned late)"],
            ["maintenance", "7", "Scheduled, in-progress and completed jobs"],
        ],
        "Sample data loaded by 03_insert_sample_data.sql",
        widths=[3.2, 1.5, 10.8],
    )
    r.para(
        "Dates in the sample data are written relative to the current date, for example "
        "`CURDATE() - INTERVAL 12 DAY`. As a result the demonstration always contains a realistic mix of "
        "loans that are on time, overdue and returned, whatever the date of the evaluation. Because the "
        "sample data is loaded before the triggers exist, the available quantities are entered already "
        "reduced by the open loans, and the script ends with a consistency query that returns zero rows."
    )


def chapter_12(r: Report):
    r.chapter("12. SQL QUERIES")
    r.para(
        "The file `04_basic_queries.sql` contains sixteen queries and `05_joins_and_aggregates.sql` eleven "
        f"more. Table {r.table_no + 1} lists the basic queries; the most instructive ones are explained below with their "
        "actual output."
    )
    r.table(
        ["No.", "Query purpose", "SQL features"],
        [
            ["Q1-Q3", "Display all students, laboratories and equipment", "SELECT, ORDER BY"],
            ["Q4", "Available equipment", "WHERE with AND"],
            ["Q5", "Unavailable equipment with the reason", "OR, CASE"],
            ["Q6", "Students who have borrowed equipment", "JOIN, DISTINCT"],
            ["Q7", "Equipment borrowed by student 23CSE001", "3-table JOIN"],
            ["Q8", "Overdue equipment", "CURDATE(), DATEDIFF"],
            ["Q9-Q10", "Equipment by category, students by department", "GROUP BY, COUNT, SUM"],
            ["Q11-Q12", "Borrowing history; maintenance history", "JOIN, ORDER BY DESC"],
            ["Q13", "Most frequently borrowed equipment", "GROUP BY, ORDER BY, LIMIT"],
            ["Q14", "Equipment available in each laboratory", "JOIN, WHERE"],
            ["Q15", "Total number of active borrow records", "COUNT, SUM"],
            ["Q16", "Staff with their laboratory", "JOIN"],
        ],
        "Basic queries in 04_basic_queries.sql",
        widths=[2.0, 8.5, 5.0],
    )
    r.section("12.1 Overdue Equipment (Q8)")
    r.code(
        "SELECT b.borrow_id, s.roll_number, s.student_name, e.equipment_name,\n"
        "       b.quantity, b.due_date, DATEDIFF(CURDATE(), b.due_date) AS days_overdue\n"
        "FROM borrow_records b\n"
        "JOIN students  s ON s.student_id   = b.student_id\n"
        "JOIN equipment e ON e.equipment_id = b.equipment_id\n"
        "WHERE b.borrow_status = 'Borrowed' AND b.due_date < CURDATE()\n"
        "ORDER BY days_overdue DESC;"
    )
    r.para(
        "The query returns three loans - a Digital Storage Oscilloscope (5 days overdue), two Raspberry Pi "
        "boards (3 days) and two ESP32 boards (1 day). Overdue status is computed at query time, as discussed "
        "in Section 10.8."
    )
    r.section("12.2 INNER JOIN")
    r.para(
        "An INNER JOIN returns only rows that have matching values in both tables. Query J1 joins four tables "
        "to show each borrow record with the student, the equipment and the laboratory that owns it "
        f"(Figure {r.figure_no + 1}). The foreign keys are exactly the join conditions."
    )
    r.figure(SHOTS / "10_sql_join_output.png", "Output of the four-table INNER JOIN in the MySQL client",
             width_cm=15.5)
    r.section("12.3 LEFT JOIN")
    r.para(
        "A LEFT JOIN keeps every row of the left table even when there is no match. Query J2 lists all "
        "sixteen students with their number of borrowings; Siddharth Rao and Tanvi Desai have never borrowed "
        "anything and appear with a count of 0. With an INNER JOIN they would disappear. Query J3 uses "
        "`LEFT JOIN ... WHERE b.borrow_id IS NULL` to list equipment that has never been borrowed."
    )
    r.section("12.4 Aggregates with GROUP BY, HAVING and ORDER BY")
    r.para(
        f"Aggregate functions summarise groups of rows. Figure {r.figure_no + 1} shows two queries: the first groups equipment "
        "by laboratory and uses SUM to calculate total, available and on-loan units; the second uses HAVING "
        "to keep only students who borrowed more than once. HAVING filters groups after aggregation, whereas "
        "WHERE filters individual rows before grouping. The most frequently borrowed item (Q13) is the "
        "Arduino Uno R3, borrowed four times."
    )
    r.figure(SHOTS / "11_sql_aggregate_output.png", "GROUP BY, SUM, COUNT and HAVING output", width_cm=13.5)


def chapter_13(r: Report):
    r.chapter("13. VIEWS AND TRIGGERS", new_page=False)
    r.section("13.1 Views")
    r.para(
        "A view is a named, stored SELECT statement that behaves like a virtual table. The views hide join "
        "logic from the application: the dashboard and reports simply select from them. Because a view stores "
        "no data, it always reflects the current contents of the base tables."
    )
    r.table(
        ["View", "Purpose"],
        [
            ["available_equipment_view", "Equipment that is Active and has at least one unit on the shelf"],
            ["student_borrowing_history", "Every borrow record with student, equipment and laboratory, plus "
                                          "the derived state (On Loan, Overdue, Returned, Returned Late)"],
            ["laboratory_inventory_summary", "Per laboratory: equipment types, total, available and on-loan "
                                             "units, and number of staff"],
            ["overdue_borrowings_view", "Open loans past their due date with the student's contact details"],
        ],
        "Views created in 06_views.sql",
        widths=[5.2, 10.3],
    )
    r.code(
        "CREATE OR REPLACE VIEW laboratory_inventory_summary AS\n"
        "SELECT l.lab_id, l.lab_name, l.department, l.room_number,\n"
        "       COUNT(e.equipment_id)                                    AS equipment_types,\n"
        "       COALESCE(SUM(e.total_quantity), 0)                       AS total_units,\n"
        "       COALESCE(SUM(e.available_quantity), 0)                   AS available_units,\n"
        "       COALESCE(SUM(e.total_quantity - e.available_quantity), 0) AS units_on_loan,\n"
        "       (SELECT COUNT(*) FROM staff st WHERE st.lab_id = l.lab_id) AS staff_count\n"
        "FROM laboratories l\n"
        "LEFT JOIN equipment e ON e.lab_id = l.lab_id\n"
        "GROUP BY l.lab_id, l.lab_name, l.department, l.room_number;"
    )
    r.para(
        "The staff count is calculated with a correlated sub-query rather than a second join. Joining staff "
        "directly would multiply each equipment row by the number of staff in the laboratory and double the "
        f"unit totals - a common mistake that the design avoids. Figure {r.figure_no + 1} shows the views "
        f"queried in MySQL and Figure {r.figure_no + 2} the same view displayed by the application."
    )
    r.figure(SHOTS / "12_sql_view_output.png", "Querying laboratory_inventory_summary and "
             "student_borrowing_history in MySQL", width_cm=15.5)
    r.figure(SHOTS / "12b_view_output_in_app.png", "View output on the Reports page of the application",
             width_cm=15.0)

    r.section("13.2 Triggers")
    r.para(
        "A trigger is a stored program that MySQL runs automatically BEFORE or AFTER an INSERT, UPDATE or "
        "DELETE on a table. Seven triggers implement the stock rules inside the database, so they cannot be "
        "bypassed by the application or by a user typing SQL."
    )
    r.table(
        ["Trigger", "Timing / event", "Action"],
        [
            ["trg_equipment_before_insert", "BEFORE INSERT on equipment", "Rejects negative quantities and "
                                                                          "available > total"],
            ["trg_equipment_before_update", "BEFORE UPDATE on equipment", "Prevents quantities from becoming "
                                                                          "negative or exceeding the total"],
            ["trg_borrow_before_insert", "BEFORE INSERT on borrow_records", "Quantity > 0, equipment Active, "
                                                                            "quantity <= available (row locked)"],
            ["trg_borrow_after_insert", "AFTER INSERT on borrow_records", "available_quantity -= quantity"],
            ["trg_borrow_before_update", "BEFORE UPDATE on borrow_records", "Blocks re-opening a returned record "
                                                                            "and illegal edits; sets return_date"],
            ["trg_borrow_after_update", "AFTER UPDATE on borrow_records", "On Borrowed → Returned only: "
                                                                         "available_quantity += quantity"],
            ["trg_borrow_after_delete", "AFTER DELETE on borrow_records", "Restores stock if an open loan is "
                                                                          "deleted"],
        ],
        "Triggers created in 07_triggers.sql",
        widths=[4.8, 4.6, 6.1],
    )
    r.para("The trigger that prevents borrowing more than the available stock is shown below.")
    r.code(
        "CREATE TRIGGER trg_borrow_before_insert BEFORE INSERT ON borrow_records\n"
        "FOR EACH ROW\n"
        "BEGIN\n"
        "    DECLARE v_available INT;  DECLARE v_status VARCHAR(20);\n"
        "    DECLARE v_message VARCHAR(255);\n"
        "    IF NEW.quantity IS NULL OR NEW.quantity <= 0 THEN\n"
        "        SIGNAL SQLSTATE '45000'\n"
        "            SET MESSAGE_TEXT = 'Borrow quantity must be greater than zero.';\n"
        "    END IF;\n"
        "    IF NEW.borrow_status = 'Borrowed' THEN\n"
        "        SELECT available_quantity, equipment_status INTO v_available, v_status\n"
        "          FROM equipment WHERE equipment_id = NEW.equipment_id FOR UPDATE;\n"
        "        IF v_status <> 'Active' THEN ... SIGNAL ... END IF;\n"
        "        IF NEW.quantity > v_available THEN\n"
        "            SET v_message = CONCAT('Insufficient stock: requested ', NEW.quantity,\n"
        "                                   ', available ', v_available, '.');\n"
        "            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = v_message;\n"
        "        END IF;\n"
        "    END IF;\n"
        "END"
    )
    r.para(
        "`SIGNAL SQLSTATE '45000'` raises a user-defined error. MySQL then cancels the INSERT and undoes "
        "everything it changed. `FOR UPDATE` locks the equipment row until the transaction ends, so two "
        "assistants issuing the last unit at the same moment cannot both succeed."
    )
    r.subsection("Avoiding duplicate stock updates")
    r.para(
        "The return trigger adds units back **only on the transition from 'Borrowed' to 'Returned'**. Any "
        "later update of a returned record (for example correcting the return date) leaves the stock alone, "
        "and re-opening a returned record is rejected by the BEFORE UPDATE trigger. The stock can therefore "
        "never be incremented twice for the same loan."
    )
    r.code(
        "CREATE TRIGGER trg_borrow_after_update AFTER UPDATE ON borrow_records\n"
        "FOR EACH ROW\n"
        "BEGIN\n"
        "    IF OLD.borrow_status = 'Borrowed' AND NEW.borrow_status = 'Returned' THEN\n"
        "        UPDATE equipment SET available_quantity = available_quantity + OLD.quantity\n"
        "         WHERE equipment_id = NEW.equipment_id;\n"
        "    ELSEIF OLD.borrow_status = 'Borrowed' AND NEW.borrow_status = 'Borrowed'\n"
        "           AND NEW.quantity <> OLD.quantity THEN\n"
        "        UPDATE equipment\n"
        "           SET available_quantity = available_quantity - (NEW.quantity - OLD.quantity)\n"
        "         WHERE equipment_id = NEW.equipment_id;\n"
        "    END IF;\n"
        "END"
    )
    r.para(
        f"Figure {r.figure_no + 1} is the console output of the triggers in action. The RJ45 Crimping Tool starts with 10 "
        "available units; borrowing 4 units reduces it to 6; a request for 50 units and a direct attempt to "
        "set the quantity to -1 are both rejected with error 1644; returning the loan restores 10, and "
        "updating the returned record a second time (\"Changed: 0\") does not change the stock again."
    )
    r.figure(SHOTS / "13_trigger_execution_output.png", "Trigger execution in the MySQL client",
             width_cm=13.0, max_height_cm=14.5)

    r.section("13.3 Transactions")
    r.para(
        "A transaction is a sequence of operations executed as one unit with the ACID properties - "
        "Atomicity, Consistency, Isolation and Durability. `08_transactions.sql` demonstrates START "
        "TRANSACTION with COMMIT, a manual ROLLBACK, SAVEPOINT with ROLLBACK TO SAVEPOINT, and three stored "
        "procedures (`sp_borrow_equipment`, `sp_return_equipment`, `sp_issue_lab_kit`) that roll back "
        "automatically through an EXIT HANDLER when any statement fails."
    )
    r.para(
        f"Figure {r.figure_no + 1} shows atomicity: inside the transaction five Arduino boards are issued and the stock falls "
        "from 17 to 12; after ROLLBACK both the borrow record and the trigger's stock change disappear and "
        "the stock is 17 again. The procedure `sp_issue_lab_kit` issues two items in one transaction; when "
        "the second item (a Clamp Meter with 0 units) is not available, the first item is rolled back as well "
        "and the result is \"ROLLED BACK (no item issued)\". The web application wraps every borrow and "
        "return in START TRANSACTION ... COMMIT and rolls back on any error; Chapter 14 shows a rejected "
        "borrowing that left the stock unchanged."
    )
    r.figure(SHOTS / "15_transaction_rollback_output.png", "START TRANSACTION and ROLLBACK in the MySQL client",
             width_cm=11.0, max_height_cm=9.0)


def chapter_14(r: Report):
    r.chapter("14. APPLICATION SCREENSHOTS")
    r.para(
        "All screenshots in this chapter were captured from the running Flask application connected to the "
        "MySQL 8.0 database, using Google Chrome driven by the script `scripts/capture_app_screenshots.py`. "
        "The borrow and return forms were actually submitted, so the quantities shown were produced by the "
        "database triggers. Console figures in Chapters 12, 13 and 15 are the exact text printed by the MySQL "
        "command-line client, captured to `docs/screenshots/sql_output/*.txt` and rendered as images."
    )
    shots = [
        ("01_dashboard.png", "Dashboard with live figures, recent activity and overdue equipment", 15.5),
        ("02_student_records.png", "Student Management page - add form and student records", 15.5),
        ("03_laboratory_records.png", "Laboratory Management page - laboratories and staff", 15.5),
        ("04_equipment_inventory.png", "Equipment Inventory page - all equipment with stock and status", 14.0),
        ("05_available_equipment.png", "Equipment Inventory filtered to available equipment", 14.0),
        ("06b_borrow_success.png", "Borrow operation: 3 RJ45 Crimping Tools issued; available quantity 10 → 7", 15.5),
        ("06c_borrow_rejected_by_trigger.png", "Borrowing 20 units is rejected by the trigger and rolled back", 15.5),
        ("08_quantity_after_borrow.png", "Equipment Inventory after borrowing - RJ45 Crimping Tool shows 7 / 10", 15.0),
        ("07b_return_success.png", "Return operation: loan #17 returned; available quantity 7 → 10", 15.5),
        ("09_quantity_after_return.png", "Equipment Inventory after returning - RJ45 Crimping Tool back to 10 / 10", 15.0),
        ("14_maintenance_records.png", "Maintenance Records page", 15.5),
    ]
    for name, caption, width in shots:
        r.figure(SHOTS / name, caption, width_cm=width, max_height_cm=9.0)


def chapter_15(r: Report):
    r.chapter("15. TESTING AND RESULTS")
    r.section("15.1 Testing Approach")
    r.para(
        "Testing was carried out at two levels. **Database tests** in `09_test_cases.sql` run inside MySQL: "
        "helper procedures execute each statement, catch the error (if any) and compare the outcome with the "
        "expected outcome. All fixtures are created inside a transaction that is rolled back at the end, so "
        "the sample data is untouched. **Automated Python tests** in the `tests/` folder use pytest; before "
        "every test a separate database `campus_lab_test` is rebuilt from the same SQL scripts, so every test "
        "starts from a clean, known state and the demonstration database is never modified."
    )
    r.section("15.2 SQL Test Cases")
    r.para(
        f"Figure {r.figure_no + 1} shows the actual result of running 09_test_cases.sql. All 27 checks of the 25 test cases "
        "produced the expected outcome. The checks cover normal borrowing and returning, insufficient stock, "
        "invalid quantities (0 and -2), equipment under maintenance, the return date being filled "
        "automatically, prevention of duplicate stock increases, primary-key, unique, foreign-key and CHECK "
        "violations, the boundary case of borrowing exactly the remaining stock, and quantity protection."
    )
    r.figure(SHOTS / "16_sql_test_cases_output.png", "Result of 09_test_cases.sql (27 of 27 checks passed)",
             width_cm=16.0)
    r.section("15.3 Requirement-wise Test Results")
    r.table(
        ["Item tested", "How it was tested", "Result"],
        [
            ["Database creation", "01_create_database.sql; pytest builds campus_lab_test from scratch", "Pass"],
            ["Table creation", "6 base tables found in information_schema", "Pass"],
            ["Sample data insertion", "Row counts meet minimums; stock consistency query returns 0 rows", "Pass"],
            ["Primary key constraint", "Duplicate lab_id = 1 rejected (error 1062)", "Pass"],
            ["Foreign key constraint", "Missing parent rejected (1452); deleting referenced parent rejected (1451)", "Pass"],
            ["Duplicate record prevention", "Duplicate e-mail and roll number rejected by UNIQUE", "Pass"],
            ["Borrowing operation", "SQL and web form: stock reduced by the borrowed quantity", "Pass"],
            ["Returning operation", "SQL and web form: stock restored exactly once", "Pass"],
            ["Insufficient stock handling", "Trigger error 1644; stock unchanged; transaction rolled back", "Pass"],
            ["Invalid quantities", "0, -2, -3 and non-numeric input rejected", "Pass"],
            ["Trigger execution", "7 triggers present; behaviour verified in TC01-TC25", "Pass"],
            ["View execution", "Expected row counts from all four views", "Pass"],
            ["JOIN queries", "INNER JOIN (most borrowed = Arduino Uno R3, 4 times); LEFT JOIN (2 students)", "Pass"],
            ["Transaction rollback", "Stock and row count restored after ROLLBACK; 08 script net-neutral", "Pass"],
            ["Application connectivity", "All 12 pages return HTTP 200 with database content", "Pass"],
            ["Server-side validation", "Invalid phone, e-mail, year and empty roll number rejected", "Pass"],
        ],
        "Requirement-wise test results",
        widths=[4.0, 10.0, 1.5],
    )
    r.section("15.4 Automated Test Run")
    r.para(
        "The complete pytest suite (25 database tests and 25 application tests) was executed on the "
        "finished project with the command `python -m pytest`. The result was **50 passed, 0 failed**. "
        "During development the suite revealed one genuine defect - a roll number typed in lower case was "
        "rejected by the validation pattern before being converted to upper case - which was fixed and "
        "re-tested. After every operation the consistency query confirmed that available_quantity equals "
        "total_quantity minus the units on loan for all equipment."
    )


def chapter_16_to_refs(r: Report):
    r.chapter("16. ADVANTAGES", new_page=False)
    r.bullets([
        "**Accurate stock at all times:** triggers update available_quantity automatically and reject "
        "over-issuing, negative stock and double returns.",
        "**No redundancy:** the 3NF/BCNF design stores each student, laboratory and equipment fact once, "
        "removing update, insertion and deletion anomalies.",
        "**Integrity enforced by the DBMS:** keys, CHECK constraints and triggers protect the data even if it "
        "is modified outside the application.",
        "**Reliable under failure and concurrency:** transactions and row locking ensure that a borrowing is "
        "recorded completely or not at all.",
        "**Instant information:** overdue items, borrowing history and laboratory inventory are available "
        "through views in a single query.",
        "**Secure and simple:** parameterised queries prevent SQL injection, and the interface needs no "
        "special training.",
        "**Reproducible:** the whole database can be rebuilt from the SQL scripts in a few seconds.",
    ])
    r.chapter("17. LIMITATIONS", new_page=False)
    r.bullets([
        "There is no login or role-based access; anyone who can open the application can modify data.",
        "Equipment is tracked by type and quantity, not by individual serial-numbered units.",
        "Fines for late returns and automatic reminders are not implemented.",
        "Maintenance records do not automatically change the equipment status or remove units from stock.",
        "The application uses the MySQL root account for simplicity; a production system should use a "
        "dedicated account with only the required privileges.",
        "The system is designed for a single campus and is run locally rather than on a server.",
    ])
    r.chapter("18. CONCLUSION", new_page=False)
    r.para(
        "The Campus Laboratory Equipment Management System meets its objectives. Starting from the paper "
        "register used in laboratories, an ER model was developed and converted into six relations that are "
        "in Third Normal Form (and BCNF). The design was implemented in MySQL 8.0 with primary keys, foreign "
        "keys, UNIQUE and CHECK constraints, seven triggers, four views and transaction-safe stored "
        "procedures. The triggers keep the available quantity of every item correct, prevent borrowing beyond "
        "the available stock and avoid duplicate updates when records change status."
    )
    r.para(
        "A small Flask application makes these database operations easy to use and to demonstrate. Testing "
        "with 27 SQL checks and 50 automated tests on a freshly built database confirmed that the constraints, "
        "triggers, views, joins and transactions behave as designed. The project shows how core DBMS concepts "
        "solve a real and familiar campus problem, and it can be extended easily."
    )
    r.chapter("19. FUTURE SCOPE", new_page=False)
    r.bullets([
        "Login for administrators, laboratory staff and students with role-based permissions.",
        "Tracking of individual units by serial number or QR code, scanned while issuing and returning.",
        "Automatic e-mail or SMS reminders before the due date and for overdue items, and fine calculation.",
        "Linking maintenance to stock so that units under repair are withdrawn automatically.",
        "Reservation of equipment for scheduled practical sessions.",
        "Purchase and condemnation records, and dashboards with usage charts for the department.",
        "Deployment on the college intranet with scheduled database backups.",
    ])

    r.chapter("REFERENCES", new_page=False)
    refs = [
        "A. Silberschatz, H. F. Korth and S. Sudarshan, Database System Concepts, 7th ed. New York: "
        "McGraw-Hill Education, 2019.",
        "R. Elmasri and S. B. Navathe, Fundamentals of Database Systems, 7th ed. Boston: Pearson, 2016.",
        "R. Ramakrishnan and J. Gehrke, Database Management Systems, 3rd ed. New York: McGraw-Hill, 2003.",
        "E. F. Codd, \"A relational model of data for large shared data banks,\" Communications of the ACM, "
        "vol. 13, no. 6, pp. 377-387, 1970.",
        "P. P. Chen, \"The entity-relationship model - toward a unified view of data,\" ACM Transactions on "
        "Database Systems, vol. 1, no. 1, pp. 9-36, 1976.",
        "Oracle Corporation, MySQL 8.0 Reference Manual. [Online]. Available: "
        "https://dev.mysql.com/doc/refman/8.0/en/",
        "Oracle Corporation, MySQL Connector/Python Developer Guide. [Online]. Available: "
        "https://dev.mysql.com/doc/connector-python/en/",
        "Pallets Projects, Flask Documentation. [Online]. Available: https://flask.palletsprojects.com/",
        "Bootstrap Team, Bootstrap 5.3 Documentation. [Online]. Available: https://getbootstrap.com/docs/5.3/",
        "Mermaid Contributors, Mermaid Entity Relationship Diagrams. [Online]. Available: "
        "https://mermaid.js.org/syntax/entityRelationshipDiagram.html",
    ]
    for i, ref in enumerate(refs, 1):
        p = r.doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.add_run(f"[{i}]\t{ref}")


# =========================================================================
# Word automation: update TOC / captions and export PDF
# =========================================================================
def update_and_export(docx: Path, pdf: Path):
    import win32com.client  # pywin32

    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    try:
        document = word.Documents.Open(str(docx))
        document.Fields.Update()
        for toc in document.TablesOfContents:
            toc.Update()
        for tof in document.TablesOfFigures:
            tof.Update()
        document.Repaginate()
        for toc in document.TablesOfContents:   # page numbers after repagination
            toc.UpdatePageNumbers()
        for tof in document.TablesOfFigures:
            tof.UpdatePageNumbers()
        pages = document.ComputeStatistics(2)   # wdStatisticPages
        document.Save()
        document.ExportAsFixedFormat(str(pdf), 17)  # wdExportFormatPDF
        document.Close(False)
        return pages
    finally:
        word.Quit()


def build():
    r = Report()
    title_page(r)
    front_matter(r)
    chapter_1_to_5(r)
    chapter_6_7(r)
    chapter_8_9(r)
    chapter_10(r)
    chapter_11(r)
    chapter_12(r)
    chapter_13(r)
    chapter_14(r)
    chapter_15(r)
    chapter_16_to_refs(r)
    # Title page section: no page number
    first = r.doc.sections[0]
    first.footer.is_linked_to_previous = False
    r.save(DOCX_PATH)
    print(f"Saved {DOCX_PATH} ({r.figure_no} figures, {r.table_no} tables)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--docx", action="store_true", help="build the DOCX only (no Word automation)")
    args = parser.parse_args()
    build()
    if not args.docx:
        pages = update_and_export(DOCX_PATH, PDF_PATH)
        print(f"Updated fields, exported {PDF_PATH} ({pages} pages)")


if __name__ == "__main__":
    sys.exit(main())

import base64
import html
import json
import mimetypes
import os
import re
import shutil
import sys
from io import BytesIO
from pathlib import Path

import django
from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor
from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from documentation_content import build_chapters  # noqa: E402

DOCS = ROOT / "docs"
REVISED = DOCS / "revised"
REPORT_DATE = "11 December 2026"
NAVY = "0F172A"
BLUE = "2563EB"
TEAL = "0F766E"
SLATE = "475569"
LIGHT = "F1F5F9"
BORDER = "CBD5E1"


def set_cell_shading(cell, color):
    properties = cell._tc.get_or_add_tcPr()
    shading = properties.find(qn("w:shd"))
    if shading is None:
        shading = OxmlElement("w:shd")
        properties.append(shading)
    shading.set(qn("w:fill"), color)


def set_cell_margins(cell, top=90, start=100, bottom=90, end=100):
    properties = cell._tc.get_or_add_tcPr()
    margins = properties.first_child_found_in("w:tcMar")
    if margins is None:
        margins = OxmlElement("w:tcMar")
        properties.append(margins)
    for name, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        element = margins.find(qn(f"w:{name}"))
        if element is None:
            element = OxmlElement(f"w:{name}")
            margins.append(element)
        element.set(qn("w:w"), str(value))
        element.set(qn("w:type"), "dxa")


def prevent_row_split(row, repeat_header=False):
    properties = row._tr.get_or_add_trPr()
    properties.append(OxmlElement("w:cantSplit"))
    if repeat_header:
        properties.append(OxmlElement("w:tblHeader"))


def paragraph_border(paragraph, color=BLUE, size="18"):
    properties = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "6")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)
    properties.append(borders)


def add_page_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, end])


def add_toc_field(paragraph):
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = ' TOC \\o "1-2" \\h \\z \\u '
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    placeholder = OxmlElement("w:t")
    placeholder.text = "Update this field in Word to refresh the page-numbered table of contents."
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, separate, placeholder, end])


def add_rich_text(paragraph, text, size=None, color=None):
    parts = re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", str(text))
    for part in parts:
        if not part:
            continue
        bold = part.startswith("**") and part.endswith("**")
        inline_code = part.startswith("`") and part.endswith("`")
        value = part[2:-2] if bold else part[1:-1] if inline_code else part
        run = paragraph.add_run(value)
        run.bold = bold
        if inline_code:
            run.font.name = "Consolas"
            run.font.size = Pt((size or 10.5) - 0.5)
            run.font.color.rgb = RGBColor.from_string(TEAL)
        else:
            run.font.name = "Aptos"
            if size:
                run.font.size = Pt(size)
            if color:
                run.font.color.rgb = RGBColor.from_string(color)


def set_page_geometry(section, landscape=False):
    section.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    section.page_width = Mm(297 if landscape else 210)
    section.page_height = Mm(210 if landscape else 297)
    section.top_margin = Mm(16 if landscape else 18)
    section.bottom_margin = Mm(16 if landscape else 18)
    section.left_margin = Mm(18)
    section.right_margin = Mm(18)
    section.header_distance = Mm(8)
    section.footer_distance = Mm(8)


def configure_document(title):
    document = Document()
    section = document.sections[0]
    set_page_geometry(section)

    styles = document.styles
    normal = styles["Normal"]
    normal.font.name = "Aptos"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor.from_string(NAVY)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.12
    for style_name, size, color in (
        ("Heading 1", 22, NAVY),
        ("Heading 2", 15, BLUE),
        ("Heading 3", 12, TEAL),
    ):
        style = styles[style_name]
        style.font.name = "Aptos Display"
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = RGBColor.from_string(color)
        style.paragraph_format.space_before = Pt(14 if style_name != "Heading 1" else 4)
        style.paragraph_format.space_after = Pt(7)
        style.paragraph_format.keep_with_next = True
    styles["List Bullet"].font.name = "Aptos"
    styles["List Number"].font.name = "Aptos"
    styles["Caption"].font.name = "Aptos"
    styles["Caption"].font.size = Pt(9)
    styles["Caption"].font.italic = True
    styles["Caption"].font.color.rgb = RGBColor.from_string(SLATE)

    header = section.header.paragraphs[0]
    header.text = "FRAUDGUARD  /  IMPLEMENTATION-ALIGNED PROJECT DOCUMENTATION"
    header.style = styles["Caption"]
    paragraph_border(header, BORDER, "4")
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    add_rich_text(footer, f"Documentation v2.0 · {REPORT_DATE}   |   Page ", 8.5, SLATE)
    add_page_field(footer)

    properties = document.core_properties
    properties.title = title
    properties.subject = "Fraud Detection in Banking Data by Machine Learning Techniques"
    properties.author = "FraudGuard project documentation"
    properties.keywords = "Django, fraud detection, Logistic Regression, Naive Bayes, AdaBoost"
    properties.comments = "Generated from verified implementation metadata and measured results."
    return document


def add_docx_table(document, headers, rows):
    column_count = len(headers)
    table = document.add_table(rows=1, cols=column_count)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    table.autofit = True
    font_size = 8.2 if column_count >= 5 else 8.8 if column_count == 4 else 9.2
    header_row = table.rows[0]
    prevent_row_split(header_row, repeat_header=True)
    for index, value in enumerate(headers):
        cell = header_row.cells[index]
        set_cell_shading(cell, NAVY)
        set_cell_margins(cell)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        paragraph = cell.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(0)
        add_rich_text(paragraph, value, font_size, "FFFFFF")
        for run in paragraph.runs:
            run.bold = True
    for row_index, values in enumerate(rows):
        row = table.add_row()
        prevent_row_split(row)
        for column_index in range(column_count):
            value = values[column_index] if column_index < len(values) else ""
            cell = row.cells[column_index]
            set_cell_margins(cell)
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            if row_index % 2:
                set_cell_shading(cell, "F8FAFC")
            paragraph = cell.paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            add_rich_text(paragraph, value, font_size, NAVY)
    document.add_paragraph().paragraph_format.space_after = Pt(1)


def add_docx_box(document, title, text, fill="EFF6FF", accent=BLUE):
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.cell(0, 0)
    set_cell_shading(cell, fill)
    set_cell_margins(cell, 140, 160, 140, 160)
    properties = cell._tc.get_or_add_tcPr()
    borders = OxmlElement("w:tcBorders")
    left = OxmlElement("w:left")
    left.set(qn("w:val"), "single")
    left.set(qn("w:sz"), "22")
    left.set(qn("w:color"), accent)
    borders.append(left)
    properties.append(borders)
    paragraph = cell.paragraphs[0]
    paragraph.paragraph_format.space_after = Pt(3)
    add_rich_text(paragraph, title, 10.5, NAVY)
    paragraph.runs[0].bold = True
    body = cell.add_paragraph()
    body.paragraph_format.space_after = Pt(0)
    add_rich_text(body, text, 9.6, SLATE)
    document.add_paragraph().paragraph_format.space_after = Pt(1)


def image_dimensions(path, max_width=6.35, max_height=7.55):
    with Image.open(path) as image:
        width, height = image.size
    ratio = width / height
    output_width = max_width
    output_height = output_width / ratio
    if output_height > max_height:
        output_height = max_height
        output_width = output_height * ratio
    return output_width, output_height


def add_docx_figure(document, block, max_width=6.35, max_height=7.55):
    path = ROOT / block[1]
    width, height = image_dimensions(path, max_width, max_height)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(path), width=Inches(width), height=Inches(height))
    caption = document.add_paragraph(style="Caption")
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.add_run(block[2])


def render_docx_blocks(document, blocks, page_break_h1=False):
    first_h1 = True
    index = 0
    while index < len(blocks):
        block = blocks[index]
        kind = block[0]
        next_block = blocks[index + 1] if index + 1 < len(blocks) else None
        if (
            kind == "h2"
            and next_block
            and next_block[0] == "figure"
            and "SequenceDiagram(" in next_block[1]
        ):
            set_page_geometry(document.add_section(WD_SECTION.NEW_PAGE), landscape=True)
            heading = document.add_heading(block[1], level=2)
            heading.paragraph_format.space_before = Pt(0)
            add_docx_figure(document, next_block, max_width=9.75, max_height=5.45)
            set_page_geometry(document.add_section(WD_SECTION.NEW_PAGE))
            index += 2
            continue
        if kind == "h1":
            paragraph = document.add_heading(block[1], level=1)
            if page_break_h1 or not first_h1:
                paragraph.paragraph_format.page_break_before = page_break_h1
            paragraph_border(paragraph, BLUE, "12")
            first_h1 = False
        elif kind == "h2":
            document.add_heading(block[1], level=2)
        elif kind == "h3":
            document.add_heading(block[1], level=3)
        elif kind == "p":
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.widow_control = True
            add_rich_text(paragraph, block[1])
        elif kind in {"bullets", "numbers"}:
            style = "List Bullet" if kind == "bullets" else "List Number"
            for item in block[1]:
                paragraph = document.add_paragraph(style=style)
                paragraph.paragraph_format.space_after = Pt(3)
                add_rich_text(paragraph, item, 10.2)
        elif kind == "table":
            add_docx_table(document, block[1], block[2])
        elif kind == "figure":
            add_docx_figure(document, block)
        elif kind == "code":
            add_docx_box(document, "TERMINAL", block[1], "F8FAFC", TEAL)
            cell = document.tables[-1].cell(0, 0)
            body = cell.paragraphs[-1]
            body.clear()
            for line_index, line in enumerate(block[1].splitlines()):
                if line_index:
                    body.add_run().add_break()
                run = body.add_run(line or " ")
                run.font.name = "Consolas"
                run.font.size = Pt(8.3)
                run.font.color.rgb = RGBColor.from_string(NAVY)
        elif kind == "note":
            add_docx_box(document, block[1], block[2])
        else:
            raise ValueError(f"Unsupported block: {kind}")
        index += 1


def add_cover(document, report):
    eyebrow = document.add_paragraph()
    eyebrow.paragraph_format.space_before = Pt(55)
    add_rich_text(eyebrow, "IMPLEMENTATION-ALIGNED PROJECT REPORT  ·  VERSION 2.0", 10, BLUE)
    title = document.add_paragraph()
    title.paragraph_format.space_before = Pt(12)
    add_rich_text(title, "FRAUD DETECTION IN\nBANKING DATA", 30, NAVY)
    for run in title.runs:
        run.bold = True
    subtitle = document.add_paragraph()
    add_rich_text(subtitle, "by Machine Learning Techniques", 19, BLUE)
    paragraph_border(subtitle, BLUE, "24")
    product = document.add_paragraph()
    product.paragraph_format.space_before = Pt(15)
    add_rich_text(
        product,
        "FraudGuard — Django 5.2 · Logistic Regression · Multinomial Naive Bayes · AdaBoost",
        12,
        SLATE,
    )
    document.add_paragraph()
    add_docx_table(
        document,
        ["Verified dimension", "Result"],
        [
            ["Reference dataset", "28,745 raw rows → 28,680 unique rows"],
            ["Selected holdout model", "AdaBoost · 99.75% fraud F1 · 99.57% recall"],
            ["Evaluation protocol", "80/20 stratified split · 5,736 untouched test rows · seed 42"],
            [
                "Quality verification",
                "23 tests · 90.83% all-module statement coverage · clean deployment check",
            ],
            ["Documentation date", REPORT_DATE],
        ],
    )
    add_docx_box(
        document,
        "ACADEMIC AND OPERATIONAL NOTICE",
        "Holdout metrics apply only to the supplied synthetic-style dataset. FraudGuard provides probabilistic decision support, not automated proof of fraud or a certified production-banking control. Human review and institutional governance are required.",
        "FFFBEB",
        "B45309",
    )
    document.add_page_break()


def add_contents(document, chapters):
    heading = document.add_heading("Contents", level=1)
    paragraph_border(heading, BLUE, "12")
    rows = []
    for chapter in chapters:
        first_heading = next(block[1] for block in chapter.blocks if block[0] == "h1")
        rows.append([first_heading, chapter.title])
    add_docx_table(document, ["Section", "Document area"], rows)
    paragraph = document.add_paragraph()
    add_toc_field(paragraph)


def build_schema():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "proj_fd.settings")
    django.setup()
    from django.apps import apps
    from django.db import connection
    from django.db.models.fields.files import ImageField

    labels = [
        ("auth.User", "13.1 auth_user"),
        ("userapp.UserProfile", "13.2 userapp_userprofile"),
        ("adminapp.DatasetUpload", "13.3 adminapp_datasetupload"),
        ("adminapp.ModelEvaluation", "13.4 adminapp_modelevaluation"),
        ("adminapp.Prediction", "13.5 adminapp_prediction"),
    ]
    schema = []
    for label, heading in labels:
        model = apps.get_model(label)
        rows = []
        for field in model._meta.fields:
            orm = "ImageField" if isinstance(field, ImageField) else field.get_internal_type()
            sql_type = field.db_type(connection) or "—"
            constraints = []
            if field.primary_key:
                constraints.append("PRIMARY KEY")
            if field.remote_field:
                target = f"{field.remote_field.model._meta.db_table}.id"
                relation = "ONE-TO-ONE" if field.one_to_one else "FK"
                constraints.append(f"{relation} → {target}")
                constraints.append(f"ON DELETE {field.remote_field.on_delete.__name__}")
            if field.unique and not field.primary_key and not field.one_to_one:
                constraints.append("UNIQUE")
            constraints.append("NULL" if field.null else "NOT NULL")
            if field.db_index and not field.unique:
                constraints.append("INDEX")
            details = []
            if getattr(field, "auto_now_add", False):
                details.append("auto on create")
            elif getattr(field, "auto_now", False):
                details.append("auto on update")
            elif field.has_default():
                default = field.default
                details.append(f"default={default}" if not callable(default) else default.__name__)
            if field.choices:
                details.append("choices: " + "/".join(str(choice[0]) for choice in field.choices))
            if isinstance(field, ImageField):
                details.append("≤ 2 MB; Pillow-validated")
            if getattr(field, "max_digits", None):
                details.append(f"decimal({field.max_digits},{field.decimal_places})")
            if field.blank:
                details.append("blank allowed")
            if field.validators and field.name == "phone":
                details.append("7–20 phone characters")
            rows.append(
                [
                    field.attname,
                    f"{orm} / {sql_type}",
                    "; ".join(constraints),
                    "; ".join(details) or "—",
                ]
            )
        schema.append({"label": label, "heading": heading, "rows": rows})
    return schema


def markdown_inline(text):
    return str(text).replace("|", "\\|")


def slug(text):
    value = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return value


def render_markdown(chapters, report):
    lines = [
        "# Fraud Detection in Banking Data by Machine Learning Techniques",
        "",
        "**FraudGuard implementation-aligned project report · Version 2.0 · 11 December 2026**",
        "",
        "> Holdout metrics apply only to the supplied synthetic-style dataset. Outputs are probabilistic decision support and require human review.",
        "",
        "## Contents",
        "",
    ]
    for chapter in chapters:
        heading = next(block[1] for block in chapter.blocks if block[0] == "h1")
        lines.append(f"- [{heading}](#{slug(heading)})")
    lines.append("")
    for chapter in chapters:
        for block in chapter.blocks:
            kind = block[0]
            if kind == "h1":
                lines.extend([f"# {block[1]}", ""])
            elif kind == "h2":
                lines.extend([f"## {block[1]}", ""])
            elif kind == "h3":
                lines.extend([f"### {block[1]}", ""])
            elif kind == "p":
                lines.extend([block[1], ""])
            elif kind in {"bullets", "numbers"}:
                for index, item in enumerate(block[1], 1):
                    prefix = "-" if kind == "bullets" else f"{index}."
                    lines.append(f"{prefix} {item}")
                lines.append("")
            elif kind == "table":
                headers = [markdown_inline(value) for value in block[1]]
                lines.append("| " + " | ".join(headers) + " |")
                lines.append("| " + " | ".join("---" for _ in headers) + " |")
                for row in block[2]:
                    lines.append("| " + " | ".join(markdown_inline(value) for value in row) + " |")
                lines.append("")
            elif kind == "figure":
                relative = block[1].removeprefix("docs/")
                lines.extend([f"![{block[2]}]({relative})", "", f"*{block[2]}*", ""])
            elif kind == "code":
                lines.extend(["```bash", block[1], "```", ""])
            elif kind == "note":
                lines.extend([f"> **{block[1]}:** {block[2]}", ""])
    return "\n".join(lines)


def html_inline(text):
    rendered = html.escape(str(text))
    rendered = re.sub(r"`([^`]+)`", r"<code>\1</code>", rendered)
    rendered = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", rendered)
    url_pattern = r"(https?://[A-Za-z0-9./_?=&%:+~#-]+)"
    return re.sub(url_pattern, r'<a href="\1">\1</a>', rendered)


def image_data_uri(path):
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{encoded}"


def render_html_figure(block):
    path = ROOT / block[1]
    vector_path = path.with_suffix(".svg")
    if path.parent.name in {"uml", "figures"} and vector_path.is_file():
        path = vector_path
    uri = image_data_uri(path)
    return (
        f'<figure><img src="{uri}" alt="{html.escape(block[2])}">'
        f"<figcaption>{html.escape(block[2])}</figcaption></figure>"
    )


def render_html(chapters, report):
    contents = []
    body = []
    for chapter in chapters:
        heading = next(block[1] for block in chapter.blocks if block[0] == "h1")
        anchor = slug(heading)
        contents.append(
            f'<li><a href="#{anchor}">{html.escape(heading)}</a><span>{html.escape(chapter.title)}</span></li>'
        )
        section = [f'<section class="chapter" id="{anchor}">']
        in_landscape_sheet = False
        for block_index, block in enumerate(chapter.blocks):
            kind = block[0]
            next_block = (
                chapter.blocks[block_index + 1] if block_index + 1 < len(chapter.blocks) else None
            )
            if (
                kind == "h2"
                and next_block
                and next_block[0] == "figure"
                and "SequenceDiagram(" in next_block[1]
            ):
                section.append('<div class="landscape-sheet">')
                in_landscape_sheet = True
            if kind in {"h1", "h2", "h3"}:
                level = int(kind[1])
                section.append(f"<h{level}>{html_inline(block[1])}</h{level}>")
            elif kind == "p":
                section.append(f"<p>{html_inline(block[1])}</p>")
            elif kind in {"bullets", "numbers"}:
                tag = "ul" if kind == "bullets" else "ol"
                items = "".join(f"<li>{html_inline(item)}</li>" for item in block[1])
                section.append(f"<{tag}>{items}</{tag}>")
            elif kind == "table":
                head = "".join(f"<th>{html_inline(value)}</th>" for value in block[1])
                rows = "".join(
                    "<tr>" + "".join(f"<td>{html_inline(value)}</td>" for value in row) + "</tr>"
                    for row in block[2]
                )
                section.append(
                    f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{rows}</tbody></table></div>'
                )
            elif kind == "figure":
                section.append(render_html_figure(block))
                if in_landscape_sheet:
                    section.append("</div>")
                    in_landscape_sheet = False
            elif kind == "code":
                section.append(f"<pre>{html.escape(block[1])}</pre>")
            elif kind == "note":
                section.append(
                    f'<aside class="note"><strong>{html.escape(block[1])}</strong><p>{html_inline(block[2])}</p></aside>'
                )
        section.append("</section>")
        body.append("".join(section))

    styles = """
@page { size: A4; margin: 18mm 16mm 20mm; }
@page sequence { size: A4 landscape; margin: 16mm 18mm; }
* { box-sizing: border-box; }
:root { --navy:#0f172a; --blue:#2563eb; --teal:#0f766e; --slate:#475569; --line:#cbd5e1; }
body { margin:0; color:var(--navy); font:10.3pt/1.48 -apple-system,BlinkMacSystemFont,"Segoe UI",Arial,sans-serif; }
a { color:var(--blue); text-decoration:none; overflow-wrap:anywhere; }
.cover { min-height:245mm; display:flex; flex-direction:column; justify-content:center; break-after:page; padding:12mm; background:linear-gradient(150deg,#f8fbff,#eef4ff); border-top:8px solid var(--blue); }
.eyebrow { color:var(--blue); font-weight:800; letter-spacing:.12em; font-size:9pt; }
.cover h1 { font-size:34pt; line-height:1.05; margin:8mm 0 3mm; border:0; break-before:auto; }
.cover h2 { color:var(--blue); font-size:20pt; margin:0 0 8mm; border:0; }
.cover .product { font-size:12pt; color:var(--slate); margin-bottom:12mm; }
.cover-grid { display:grid; grid-template-columns:1fr 1fr; gap:4mm; margin-bottom:10mm; }
.cover-stat { background:white; border:1px solid var(--line); border-radius:4mm; padding:5mm; }
.cover-stat strong { display:block; font-size:19pt; color:var(--blue); }
.cover-stat span { color:var(--slate); font-size:9pt; }
.contents h1 { break-before:auto; }
.contents ol { list-style:none; padding:0; }
.contents li { display:flex; justify-content:space-between; gap:8mm; padding:2.3mm 0; border-bottom:1px solid #e2e8f0; }
.contents li span { color:var(--slate); font-size:9pt; text-align:right; }
.chapter h1 { break-before:page; font-size:23pt; line-height:1.15; margin:0 0 6mm; padding-bottom:3mm; border-bottom:3px solid var(--blue); }
h2 { color:var(--blue); font-size:15pt; margin:7mm 0 3mm; break-after:avoid; }
h3 { color:var(--teal); font-size:12pt; margin:5mm 0 2mm; break-after:avoid; }
p { margin:0 0 3.2mm; orphans:3; widows:3; }
li { margin-bottom:1.6mm; }
code { font:9pt "SFMono-Regular",Consolas,monospace; color:var(--teal); background:#f1f5f9; padding:0 1mm; border-radius:1mm; }
pre { white-space:pre-wrap; overflow-wrap:anywhere; background:#f8fafc; border:1px solid var(--line); border-left:4px solid var(--teal); border-radius:3mm; padding:4mm; font:8.5pt/1.45 Consolas,monospace; break-inside:avoid; }
.table-wrap { margin:3mm 0 5mm; }
table { width:100%; border-collapse:collapse; font-size:8.4pt; line-height:1.35; }
thead { display:table-header-group; }
tr { break-inside:avoid; }
th { background:var(--navy); color:white; font-weight:700; text-align:left; }
th,td { border:1px solid var(--line); padding:2.2mm 2.4mm; vertical-align:top; overflow-wrap:anywhere; }
tbody tr:nth-child(even) { background:#f8fafc; }
figure { margin:5mm auto 6mm; text-align:center; break-inside:avoid; }
figure img { display:block; max-width:100%; max-height:205mm; width:auto; height:auto; margin:0 auto; object-fit:contain; border:1px solid #e2e8f0; border-radius:2mm; }
figcaption { color:var(--slate); font-size:8.8pt; font-style:italic; margin-top:2mm; }
.landscape-sheet { page:sequence; break-before:page; break-after:page; }
.landscape-sheet h2 { margin-top:0; }
.landscape-sheet figure { margin:2mm auto 0; }
.landscape-sheet figure img { max-height:145mm; max-width:100%; }
.note { background:#eff6ff; border-left:4px solid var(--blue); border-radius:2mm; padding:3.5mm 4mm; margin:4mm 0 5mm; break-inside:avoid; }
.note strong { display:block; margin-bottom:1mm; }
.note p { margin:0; color:var(--slate); }
.meta { color:var(--slate); font-size:9pt; margin-top:8mm; }
"""
    cover = f"""
<section class="cover">
  <div class="eyebrow">IMPLEMENTATION-ALIGNED PROJECT REPORT · VERSION 2.0</div>
  <h1>FRAUD DETECTION IN<br>BANKING DATA</h1>
  <h2>by Machine Learning Techniques</h2>
  <p class="product">FraudGuard — Django 5.2 · Logistic Regression · Multinomial Naive Bayes · AdaBoost</p>
  <div class="cover-grid">
    <div class="cover-stat"><strong>28,680</strong><span>unique transactions after deduplication</span></div>
    <div class="cover-stat"><strong>99.75%</strong><span>AdaBoost fraud F1 on the supplied holdout</span></div>
    <div class="cover-stat"><strong>5,736</strong><span>untouched stratified test rows · seed 42</span></div>
    <div class="cover-stat"><strong>23 / 90.83%</strong><span>passing tests / all-module statement coverage</span></div>
  </div>
  <aside class="note"><strong>Academic and operational notice</strong><p>Holdout metrics apply only to the supplied synthetic-style dataset. FraudGuard provides probabilistic decision support, not automated proof of fraud or a certified production-banking control. Human review and institutional governance are required.</p></aside>
  <p class="meta">Documentation date: {REPORT_DATE}<br>Dataset SHA-256: {report["sha256"]}</p>
</section>
<section class="contents"><h1>Contents</h1><ol>{"".join(contents)}</ol></section>
"""
    return f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FraudGuard Project Report</title><style>{styles}</style></head><body>{cover}{"".join(body)}</body></html>'


def write_pdf(html_content, destination):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page()
        page.set_content(html_content, wait_until="load")
        page.pdf(
            path=str(destination),
            format="A4",
            print_background=True,
            prefer_css_page_size=True,
            display_header_footer=True,
            header_template='<div style="width:100%;padding:0 16mm;font:8px Arial;color:#64748b;">FRAUDGUARD · PROJECT DOCUMENTATION</div>',
            footer_template='<div style="width:100%;padding:0 16mm;text-align:right;font:8px Arial;color:#64748b;">v2.0 · December 2026 · Page <span class="pageNumber"></span> of <span class="totalPages"></span></div>',
            margin={"top": "18mm", "right": "16mm", "bottom": "20mm", "left": "16mm"},
        )
        browser.close()


def write_supporting_docs(chapters, report):
    corrections = next(chapter for chapter in chapters if chapter.key == "corrections")
    correction_table = next(block for block in corrections.blocks if block[0] == "table")
    lines = [
        "# Documentation update log",
        "",
        f"Updated: **{REPORT_DATE}** against the clean Django/scikit-learn rebuild.",
        "",
        "## Substantive corrections",
        "",
        "| Former statement / artifact | Verified replacement |",
        "| --- | --- |",
    ]
    lines.extend(f"| {row[0]} | {row[1]} |" for row in correction_table[2])
    lines.extend(
        [
            "",
            "## Verification baseline",
            "",
            "- 23 Django test methods passing; 991 of 1,091 application statements covered (90.83%).",
            "- Ruff lint/format, migration drift, Django system, and production deployment checks passing.",
            "- Full lockfile installed in a clean virtual environment and passed `manage.py check`.",
            "- Real CSV evaluated with SHA-256 `" + report["sha256"] + "`.",
            "- 16 Chromium screenshots captured at desktop/mobile viewports with zero console errors.",
            "- Nine UML diagrams regenerated as editable SVG, PNG, and JPG; 38 embedded legacy DOCX media objects were extracted and reviewed.",
            "",
            "## Preservation and exclusions",
            "",
            "- `ORGANIZATION PROFILE.docx` is retained unchanged for provenance; organizational claims were not independently verified.",
            "- Original files in Google Drive are not modified by the local build.",
            "- `fdenv`, SQL dumps, raw uploads, user media, sessions, credentials, and legacy pickles are excluded from the repository and revised documentation.",
        ]
    )
    (DOCS / "DOCUMENTATION_CHANGELOG.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    index = [
        "# Revised modular documentation",
        "",
        "These files mirror the supplied DOCUMENTATION folder and add a dedicated machine-learning evaluation chapter. The consolidated report is available one level above in DOCX, PDF, HTML, and Markdown formats.",
        "",
        "| File | Status |",
        "| --- | --- |",
    ]
    for chapter in chapters:
        if chapter.filename:
            status = (
                "New implementation evidence chapter"
                if chapter.key == "ml"
                else "Rewritten and aligned to verified code/results"
            )
            index.append(f"| `{chapter.filename}` | {status} |")
    index.append(
        "| `ORGANIZATION PROFILE.docx` | Retained unchanged from supplied material; not independently verified |"
    )
    index.extend(
        [
            "",
            "## Rebuild",
            "",
            "```bash",
            "pip install -r requirements-dev.txt",
            "playwright install chromium",
            "python scripts/build_diagrams.py",
            "python scripts/build_documentation.py",
            "```",
            "",
            "The diagram/documentation commands require Playwright's Chromium for PNG/PDF rendering. `ORGANIZATION PROFILE.docx` is preserved when already present; set `ORIGINAL_ORGANIZATION_PROFILE` to copy it from another local source path.",
        ]
    )
    (REVISED / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")


def validate_docx(path):
    document = Document(path)
    paragraphs = list(document.paragraphs)
    paragraphs.extend(
        cell.paragraphs[0] for table in document.tables for row in table.rows for cell in row.cells
    )
    text = "\n".join(paragraph.text for paragraph in paragraphs)
    if len(text) < 150:
        raise ValueError(f"Unexpectedly sparse document: {path}")
    image_count = 0
    for relationship in document.part.rels.values():
        if "image" in relationship.reltype:
            with Image.open(BytesIO(relationship.target_part.blob)) as image:
                image.verify()
            image_count += 1
    return len(document.paragraphs), len(document.tables), image_count


def main():
    REVISED.mkdir(parents=True, exist_ok=True)
    report = json.loads((DOCS / "model_metrics.json").read_text(encoding="utf-8"))
    schema = build_schema()
    chapters = build_chapters(report, schema)
    report_chapters = [chapter for chapter in chapters if chapter.key != "references"]

    consolidated = configure_document("FraudGuard — Implementation-Aligned Project Report")
    add_cover(consolidated, report)
    add_contents(consolidated, report_chapters)
    for chapter in report_chapters:
        render_docx_blocks(consolidated, chapter.blocks, page_break_h1=True)
    consolidated_path = DOCS / "FraudGuard_Project_Report.docx"
    consolidated.save(consolidated_path)

    for chapter in chapters:
        if not chapter.filename:
            continue
        document = configure_document(f"FraudGuard — {chapter.title}")
        eyebrow = document.add_paragraph()
        add_rich_text(
            eyebrow, f"FRAUDGUARD  ·  DOCUMENTATION v2.0  ·  {REPORT_DATE.upper()}", 8.5, BLUE
        )
        render_docx_blocks(document, chapter.blocks)
        document.save(REVISED / chapter.filename)

    original_profile = Path(
        os.getenv(
            "ORIGINAL_ORGANIZATION_PROFILE",
            "/home/user/google_drive/ORGANIZATION PROFILE.docx",
        )
    )
    profile_destination = REVISED / "ORGANIZATION PROFILE.docx"
    if original_profile.is_file() and original_profile.resolve() != profile_destination.resolve():
        shutil.copy2(original_profile, profile_destination)

    markdown = render_markdown(report_chapters, report)
    (DOCS / "FraudGuard_Project_Report.md").write_text(markdown, encoding="utf-8")
    html_report = render_html(report_chapters, report)
    html_path = DOCS / "FraudGuard_Project_Report.html"
    html_path.write_text(html_report, encoding="utf-8")
    write_pdf(html_report, DOCS / "FraudGuard_Project_Report.pdf")
    write_supporting_docs(chapters, report)

    paths = [consolidated_path, *sorted(REVISED.glob("*.docx"))]
    for path in paths:
        paragraphs_count, tables_count, images_count = validate_docx(path)
        print(
            f"Validated {path.relative_to(ROOT)}: {paragraphs_count} paragraphs, "
            f"{tables_count} tables, {images_count} images"
        )
    print(f"Generated {len(paths)} DOCX files plus PDF, HTML, and Markdown reports.")


if __name__ == "__main__":
    main()

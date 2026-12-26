"""Local UTF-8, Word and print exports. All document content is literal."""

import re
from html import escape
from io import BytesIO
from pathlib import Path


def chart(rows):
    from PIL import Image, ImageDraw, ImageFont

    im = Image.new("RGB", (800, 80 + 46 * len(rows)), "white")
    d = ImageDraw.Draw(im)
    font = ImageFont.load_default(size=20)
    d.text((20, 14), "Recall accuracy by card (%)", fill="#123550", font=font)
    for i, (key, n, h, _) in enumerate(rows):
        y = 62 + 46 * i
        d.text((20, y), key[:10], fill="#123550", font=font)
        d.rectangle((190, y, 690, y + 20), fill="#e3edf1")
        if h:
            d.rectangle((190, y, 190 + round(500 * h / n), y + 20), fill="#008578")
        d.text((706, y), f"{h / n:.0%}", fill="#123550", font=font)
    buf = BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def render(lines, fmt, stats=(), *, role="", edited=False, sheet=None):
    title, *body = lines
    table = (
        [("ID", "Hits", "Attempts", "Streak")]
        + [(k, str(h), str(n), str(s)) for k, n, h, s in stats]
        if stats
        else []
    )
    graph = chart(stats[:10]) if stats else None
    if fmt == "md":

        def literal(s):
            return re.sub(
                r"([\\\x60*_{}\[\]()#+.!|~-])", r"\\\1", escape(s, quote=False)
            )

        md = "# " + "\n\n".join(map(literal, lines)) + "\n"
        if stats:
            md += "\n| ID | Hits | Attempts | Streak | % |\n|---|---:|---:|---:|---:|\n"
            for k, n, h, s in stats:
                md += f"|{k}|{h}|{n}|{s}|{h / n:.0%} |\n"
        return md.encode()
    from .typesetting import ERROR, Sheet

    sheet = sheet or Sheet(body, fmt)
    groups = [[]]
    for row in body:
        if re.match(r"^\d+\. ", row):
            groups.append([])
        groups[-1].append(row)
    if fmt == "docx":
        from docx import Document
        from docx.oxml import parse_xml
        from docx.oxml.ns import qn
        from docx.shared import Inches, Mm, Pt

        doc = Document()
        section = doc.sections[0]
        section.page_width, section.page_height = Mm(210), Mm(297)
        section.left_margin = section.right_margin = Mm(20)
        section.top_margin = section.bottom_margin = Mm(21)
        normal = doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Noto Serif CJK KR")
        from docx.oxml import OxmlElement
        from docx.shared import RGBColor

        heading = doc.add_heading(title, 0)
        if not heading.runs:
            heading.add_run("")
        heading.runs[0].font.color.rgb = RGBColor(0, 0, 0)
        heading.runs[0].font.size = Pt(22)
        head_style = doc.styles["Title"].element.get_or_add_pPr()
        for line in head_style.findall(qn("w:pBdr")):
            head_style.remove(line)
        normal.font.size = Pt(12)
        for group in groups:
            for i, s in enumerate(group):
                para = doc.add_paragraph()
                for raw, tex in sheet.rows[s]:
                    if tex is None:
                        para.add_run(raw)
                    elif tex in sheet.word:
                        para._p.append(parse_xml(sheet.word[tex]))
                    else:
                        para.add_run(f"{raw} ({ERROR})")
                if role == "student" and i == len(group) - 1:
                    para.paragraph_format.space_after = Pt(26)
                    border = OxmlElement("w:pBdr")
                    bottom = OxmlElement("w:bottom")
                    for key, value in (
                        ("val", "single"),
                        ("space", "18"),
                        ("sz", "4"),
                        ("color", "B6C7C9"),
                    ):
                        bottom.set(qn("w:" + key), value)
                    border.append(bottom)
                    para._p.get_or_add_pPr().append(border)
                para.paragraph_format.keep_with_next = i < len(group) - 1 and (
                    len(group) <= 8 or i == 0
                )
                if role == "teacher":
                    para.paragraph_format.space_after = Pt(5)
                    para.paragraph_format.line_spacing = 1.05
        if graph:
            doc.add_picture(BytesIO(graph), width=Inches(6))
            grid = doc.add_table(rows=0, cols=4)
            grid.style = "Table Grid"
            for row in table:
                for cell, value in zip(grid.add_row().cells, row):
                    cell.text = value
        buf = BytesIO()
        doc.save(buf)
        return buf.getvalue()
    if fmt != "pdf":
        raise ValueError("format")
    from base64 import b64encode

    from weasyprint import HTML

    css = Path(__file__).with_name("print.css").read_text(encoding="utf8")
    sections = []
    for index, group in enumerate(groups):
        if not group:
            continue
        rows = []
        for line in group:
            pieces = []
            for part in sheet.preview(line):
                if "src" in part:
                    width = min(455, part["width"] * 5.9)
                    pieces.append(
                        f'<img class="formula" style="width:{width:.2f}pt" src="{part["src"]}">'
                    )
                else:
                    pieces.append(escape(part["raw"]))
                    if "error" in part:
                        pieces.append(f" ({ERROR})")
            rows.append("".join(pieces))
        classes = ""
        if index:
            classes = "item student" if role == "student" else "item"
            rows[0] = re.sub(r"^(\d+\.) ", r"<strong>\1</strong> ", rows[0])
        paragraphs = "".join(f"<p>{row}</p>" for row in rows)
        sections.append(f'<section class="{classes}">{paragraphs}</section>')
    html = f"<style>{css}</style><h1>{escape(title)}</h1>" + "".join(sections)
    if graph:
        html += (
            '<img src="data:image/png;base64,' + b64encode(graph).decode() + '"><table>'
        )
        for row in table:
            html += (
                "<tr>" + "".join("<td>" + escape(c) + "</td>" for c in row) + "</tr>"
            )
        html += "</table>"
    return HTML(string=html).write_pdf()

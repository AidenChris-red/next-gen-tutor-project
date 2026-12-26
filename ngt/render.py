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


def line_style(line):
    if re.match(r"^\d+\. ", line):
        return "prompt"
    if line.startswith(("단계 ", "Step ")):
        return "stage"
    if line.startswith(("처음 달라진", "First inequivalent")):
        return "mistake"
    if line.startswith(
        ("답 · ", "Result · ", "참고 점수 ", "Provisional score ", "변화 ", "Change ")
    ):
        return "mark"
    if line.startswith(
        (
            "해집합 일치",
            "Equivalent roots",
            "검산 통과",
            "정규화한 식 검산",
            "Checked normalized",
        )
    ):
        return "evidence"
    return "body"


def render(lines, fmt, stats=(), *, role="", edited=False, sheet=None):
    title, *body = lines
    guide = role in ("teacher", "solutions")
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
        normal.font.name = "Cambria" if guide else "Calibri"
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
        normal.font.size = Pt(11 if guide else 12)
        if guide:
            heading.runs[0].font.name = "Cambria"
            heading.runs[0].font.bold = True
            heading.runs[0].font.color.rgb = RGBColor.from_string("173D34")
            heading.runs[0]._r.rPr.rFonts.set(qn("w:eastAsia"), "Noto Serif CJK KR")
            heading.paragraph_format.space_after = Pt(12)
        palette = {
            "prompt": "173D34",
            "stage": "244A40",
            "mark": "145142",
            "mistake": "9C3922",
            "evidence": "465E58",
            "body": "242F2D",
        }
        for group in groups:
            for i, s in enumerate(group):
                para = doc.add_paragraph()
                style = line_style(s)
                for raw, tex in sheet.rows[s]:
                    if tex is None:
                        para.add_run(raw)
                    elif tex in sheet.word:
                        obj = parse_xml(sheet.word[tex])
                        if guide:
                            for run in obj.iter(qn("m:r")):
                                props = run.find(qn("w:rPr"))
                                if props is None:
                                    props = OxmlElement("w:rPr")
                                    run.insert(
                                        int(run.find(qn("m:rPr")) is not None), props
                                    )
                                fonts = props.get_or_add_rFonts()
                                for face in ("ascii", "hAnsi"):
                                    fonts.set(qn("w:" + face), "Cambria Math")
                                props.get_or_add_sz().val = Pt(13)
                        if guide and all(
                            not part.strip() or math in sheet.word
                            for part, math in sheet.rows[s]
                        ):
                            display = OxmlElement("m:oMathPara")
                            settings = OxmlElement("m:oMathParaPr")
                            align = OxmlElement("m:jc")
                            align.set(qn("m:val"), "left")
                            settings.append(align)
                            display.extend([settings, obj])
                            para._p.append(display)
                        else:
                            para._p.append(obj)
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
                if guide:
                    for text in para.runs:
                        text.font.size = Pt(
                            {"prompt": 12, "stage": 10, "evidence": 10}.get(style, 11)
                        )
                        text.font.color.rgb = RGBColor.from_string(palette[style])
                        text.bold = style in ("prompt", "mark")
                    layout = para.paragraph_format
                    layout.space_after = Pt(4)
                    layout.line_spacing = 1.1
                    if style == "prompt":
                        layout.space_before = Pt(9)
                    if style in ("evidence", "mistake"):
                        layout.left_indent = Mm(5)
                    if style == "stage":
                        layout.keep_with_next = True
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
                    width = min(455, part["width"] * (6.7 if guide else 5.9))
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
        paragraphs = "".join(
            f'<p class="{line_style(source)}">{row}</p>'
            for source, row in zip(group, rows, strict=True)
        )
        sections.append(f'<section class="{classes}">{paragraphs}</section>')
    if guide:
        css += "\n@page { @top-right {content:'SOLUTIONS   /   REVIEW'} }"
        css += "\nbody {font-family:'Noto Serif CJK KR',serif;line-height:1.58} p {margin-bottom:4pt} img.formula {margin:3pt 3pt}"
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

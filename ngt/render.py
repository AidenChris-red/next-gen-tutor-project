"""Local UTF-8, Word and print exports. All document content is literal."""

import re
from html import escape
from io import BytesIO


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


def render(lines, fmt, stats=()):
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
    groups = [[]]
    for row in body:
        if re.match(r"^\d+\. ", row):
            groups.append([])
        groups[-1].append(row)
    if fmt == "docx":
        from docx import Document
        from docx.oxml.ns import qn
        from docx.shared import Inches, Pt

        doc = Document()
        normal = doc.styles["Normal"]
        normal.font.size = Pt(11)
        normal.font.name = "Calibri"
        normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Noto Sans CJK KR")
        doc.add_heading(title, 0)
        for group in groups:
            for i, s in enumerate(group):
                para = doc.add_paragraph(s)
                para.paragraph_format.keep_with_next = i < len(group) - 1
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

    html = """<style>@page{size:A4;margin:20mm;@bottom-right{content:counter(page);color:#00796b}}
 body{font:11pt/1.65 'Noto Sans CJK KR',sans-serif;color:#173553;overflow-wrap:anywhere}
 h1{font-size:21pt;border-bottom:3px solid #008578;padding-bottom:12px}
 section{break-inside:avoid;margin-bottom:14pt}p{break-inside:avoid;margin:0 0 6pt}p:first-of-type{color:#00796b;font-weight:bold}
 table,img{width:100%}td{border-bottom:1px solid #accecd;padding:5px}</style>"""
    html += (
        "<h1>"
        + escape(title)
        + "</h1>"
        + "".join(
            "<section>"
            + "".join("<p>" + escape(s) + "</p>" for s in group)
            + "</section>"
            for group in groups
        )
    )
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

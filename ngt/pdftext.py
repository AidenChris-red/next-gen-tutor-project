"""Optional Poppler reader. Runs only as an isolated, resource-bounded worker."""

from __future__ import annotations

import itertools
import json
import os
import re
import shutil
import subprocess
import sys
from statistics import median
from xml.etree import ElementTree as ET

# A partial mapping for the embedded Korean equation font. Unmapped symbols
# remain visible as a warning instead of being silently dropped.
GLYPHS = {0xE033 + i: str(i) for i in range(1, 10)}
GLYPHS.update({0xE000 + i: chr(65 + i) for i in range(26)})
GLYPHS.update({0xE0E5 + i: chr(97 + i) for i in range(26)})
GLYPHS[0xE101] = "|"
GLYPHS.update(
    {
        0xE049: "[",
        0xE04A: "]",
        0xE04D: "|",
        0xE04F: ":",
        0xE056: ">",
        0xE05B: "∫",
        0xE067: "Σ",
        0xE09D: "α",
        0xE09E: "β",
        0xE0A4: "θ",
        0xE0AC: "π",
        0xE0AE: "σ",
    }
)
GLYPHS.update(
    {
        0xE03D: "0",
        0xE044: "(",
        0xE045: ")",
        0xE046: "-",
        0xE047: "=",
        0xE048: "+",
        0xE052: ",",
        0xE055: "<",
        0xE05C: "√",
        0xE04B: "{",
        0xE04C: "}",
    }
)


def attach_symbols(lines, used, replacements):
    """Read only complete local configurations. Keep ambiguous marks visible."""
    words = [w for line in lines for w in line if w.get("xMax")]
    if len(words) > 2500:
        return

    def token(w):
        return (w.text or "").translate(GLYPHS)

    boxes = {
        w: tuple(float(w.get(k)) for k in ("xMin", "yMin", "xMax", "yMax"))
        for w in words
    }
    for symbol, (left, top, right, bottom) in boxes.items():
        kind = token(symbol)
        if kind not in ("lim", "√", "∫", "\ue06e"):
            continue
        if kind == "lim":
            limits = [
                w
                for w, (l, t, r, b) in boxes.items()
                if w not in used
                and abs(l + r - left - right) < 4
                and 0 < t - bottom < 4
                and b - t < 0.8 * (bottom - top)
                and re.fullmatch(r"x→-?[0-9]{1,4}[+-]?", token(w))
            ]
            if len(limits) == 1:
                replacements[symbol] = "lim_{" + token(limits[0]) + "}"
                used.add(limits[0])
        elif kind == "∫":
            nearby = [
                w
                for w, (l, t, r, b) in boxes.items()
                if -3 < l - right < 2
                and top - 5 < t < bottom
                and b - t < 0.45 * (bottom - top)
            ]
            if len(nearby) != 2:
                continue
            hi, lo = sorted(nearby, key=lambda w: boxes[w][1])
            if (
                boxes[hi][1] >= top
                or boxes[lo][3] <= bottom
                or not all(
                    re.fullmatch("-?[0-9]{1,3}", token(w)) and w not in used
                    for w in nearby
                )
            ):
                continue
            replacements[symbol] = f"∫_{{{token(lo)}}}^{{{token(hi)}}}"
            used.update(nearby)
        elif kind == "√":
            bars = [
                w
                for w, (l, t, r, b) in boxes.items()
                if token(w) == "\ue06d" and abs(l - right) < 2 and abs(t - top) < 3
            ]
            if len(bars) != 1:
                continue
            bar = bars[0]
            end = boxes[bar][2]
            inside = [
                w
                for w, (l, t, r, b) in boxes.items()
                if w not in (symbol, bar) and left <= l < end and top - 3 <= t < bottom
            ]
            if 1 < len(inside) <= 14 and bar not in used:
                inside.sort(key=lambda w: boxes[w][0])
                # The radical overbar must cover the entire run and no root index.
                if (
                    abs(boxes[inside[0]][0] - right) > 2
                    or abs(boxes[inside[-1]][2] - end) > 2
                ):
                    continue
                if any(w in used or w in replacements for w in inside):
                    continue
                pieces = []
                for i, w in enumerate(inside):
                    l, t, r, b = boxes[w]
                    if i and not -1.3 < l - boxes[inside[i - 1]][2] < 5:
                        break
                    raw = token(w)
                    if b - t < 9:
                        if (
                            not pieces
                            or not pieces[-1].endswith(("x", ")"))
                            or not raw.isdigit()
                            or boxes[inside[i - 1]][3] - b < 3
                        ):
                            break
                        raw = "^" + raw
                    elif not 0 < t - top < 7 or not re.fullmatch(r"[0-9x()+-]+", raw):
                        break
                    if pieces and pieces[-1][-1].isdigit() and raw[0].isdigit():
                        break
                    pieces.append(raw)
                if len(pieces) == len(inside):
                    replacements[symbol] = "√(" + "".join(pieces) + ")"
                    used.update([bar, *inside])
                continue
            if len(inside) != 1 or bar in used or inside[0] in used:
                continue
            arg = inside[0]
            l, _t, r, b = boxes[arg]
            if (
                abs(l - right) < 2
                and abs(r - end) < 2
                and b > top + 7
                and re.fullmatch("[0-9]{1,4}|[a-z]", token(arg))
            ):
                replacements[symbol] = f"√({token(arg)})"
                used.update([bar, arg])
        else:
            bases = [
                w
                for w, (l, t, r, b) in boxes.items()
                if abs(r - right) < 4
                and 2 < t - top < 7
                and re.fullmatch("[a-z]|[A-Z]{2}", token(w))
            ]
            bars = [
                w
                for w, (l, t, r, b) in boxes.items()
                if re.fullmatch(r"[0-9]{0,3}\ue06d", token(w))
                and abs(t - top) < 1
                and abs(r - right) < 4
            ]
            if (
                len(bases) == len(bars) == 1
                and (
                    abs(boxes[bases[0]][0] - boxes[bars[0]][0]) < 2
                    or (
                        token(bars[0])[:-1].isdigit()
                        and boxes[bars[0]][0] < boxes[bases[0]][0] < boxes[bars[0]][2]
                    )
                )
                and not used.intersection(bases + bars)
            ):
                replacements[bases[0]] = (
                    token(bars[0])[:-1] + "vec(" + token(bases[0]) + ")"
                )
                used.update([bars[0], symbol])


def compound_fractions(lines, used, replacements):
    """Require two centered runs with no overlapping or missing operators."""
    words = [w for line in lines for w in line if w.get("xMax")]
    if len(words) > 2300:
        return

    def text(w):
        return (w.text or "").translate(GLYPHS)

    boxes = {
        w: tuple(float(w.get(k)) for k in ("xMin", "yMin", "xMax", "yMax"))
        for w in words
    }
    for bar, (left, top, right, bottom) in boxes.items():
        if (
            text(bar) != "\ue06d"
            or bar in used
            or bar in replacements
            or not 14 < right - left < 125
            or bottom - top < 9
        ):
            continue
        rows = [[], []]
        for w, (l, t, r, b) in boxes.items():
            if w == bar or not left < (l + r) / 2 < right or not -14 < t - top < 7:
                continue
            rows[int(t > top)].append(w)
        parts = []
        for index, row in enumerate(rows):
            if not row or len(row) > 14:
                break
            row.sort(key=lambda w: boxes[w][0])
            l = boxes[row[0]][0]
            r = boxes[row[-1]][2]
            if abs(l + r - left - right) > 4 or l < left - 1 or r > right + 1:
                break
            if any(
                w in used
                or w in replacements
                or not (
                    1 < boxes[w][1] - top < 7 if index else -14 < boxes[w][1] - top < -7
                )
                or not 9 < boxes[w][3] - boxes[w][1] < 14
                for w in row
            ):
                break
            if any(
                not -1 < boxes[v][0] - boxes[u][2] < 6
                or (text(u)[-1:].isdigit() and text(v)[:1].isdigit())
                for u, v in itertools.pairwise(row)
            ):
                break
            expr = "".join(map(text, row))
            if not re.fullmatch(r"-?[a-z0-9]{1,6}(?:[+-][a-z0-9]{1,6}){0,4}", expr):
                break
            parts.append(expr)
        if len(parts) == 2 and parts[1] != "0":
            replacements[bar] = f"({parts[0]})/({parts[1]})"
            used.update(rows[0] + rows[1])


def restore_layout(page):
    """Join detached superscripts and simple fractions only with unique geometry."""
    lines = page.findall(".//{*}line")
    isolated = []
    for line in lines:
        words = line.findall("{*}word")
        if len(words) > 1 and not all(
            (w.text or "").translate(GLYPHS) in ("(", ")", "π")
            or (w.text or "").translate(GLYPHS).isdigit()
            for w in words
        ):
            continue
        for word in words:
            if not word.get("xMax"):
                continue
            val = (word.text or "").translate(GLYPHS)
            if re.fullmatch(r"\d{1,5}|[pqxynπ]", val):
                isolated.append((word, val))
    if len(isolated) > 350:
        return {}
    used = set()
    replacements = {}
    attach_symbols(lines, used, replacements)
    for line in lines:
        for w in line.findall("{*}word"):
            if not w.get("xMax"):
                continue
            if w in used or w in replacements:
                continue
            token = (w.text or "").translate(GLYPHS)
            right, top, bottom = (float(w.get(k)) for k in ("xMax", "yMin", "yMax"))
            if token.endswith(
                (
                    "x",
                    "y",
                    "a",
                    "t",
                    "n",
                    "k",
                    ")",
                    "sin",
                    "cos",
                    "sec",
                    "csc",
                    "tan",
                    "cot",
                )
            ):
                candidates = [
                    (u, v)
                    for u, v in isolated
                    if v.isdigit()
                    and -0.8 <= float(u.get("xMin")) - right < 2
                    and 3 < bottom - float(u.get("yMax")) < 8
                    and float(u.get("yMax")) - float(u.get("yMin"))
                    < 0.85 * (bottom - top)
                ]
                if len(candidates) == 1 and candidates[0][0] not in used:
                    u, v = candidates[0]
                    replacements[w] = token + "^" + v
                    used.add(u)
            elif token == "\ue06d":
                left = float(w.get("xMin"))
                parts = [
                    (u, v, float(u.get("yMin")) - top)
                    for u, v in isolated
                    if left <= float(u.get("xMin"))
                    and float(u.get("xMax")) <= right
                    and abs(
                        (float(u.get("xMin")) + float(u.get("xMax")) - left - right) / 2
                    )
                    < 2
                    and -14 < float(u.get("yMin")) - top < 7
                ]
                if len(parts) == 2 and not any(u in used for u, _, _ in parts):
                    (n, num, dy), (d, den, dy2) = sorted(
                        parts, key=lambda part: part[2]
                    )
                    # Small bars can belong to a raised exponent. Require a unique base.
                    if (
                        bottom - top < 9
                        and dy < -5
                        and dy2 > 1
                        and num.isdigit()
                        and den.isdigit()
                        and den != "0"
                    ):
                        bases = [
                            u
                            for row in lines
                            for u in row
                            if u.get("xMax")
                            and re.fullmatch(
                                r"[a-z]|[0-9]{1,3}|\)", (u.text or "").translate(GLYPHS)
                            )
                            and -0.8 < left - float(u.get("xMax")) < 2
                            and 3 < float(u.get("yMin")) - top < 7
                            and float(u.get("yMax")) - float(u.get("yMin")) > 9
                        ]
                        if (
                            len(bases) == 1
                            and bases[0] not in used
                            and bases[0] not in replacements
                        ):
                            base = bases[0]
                            replacements[base] = (
                                base.text.translate(GLYPHS)
                                + "^("
                                + num
                                + "/"
                                + den
                                + ")"
                            )
                            used.update([n, d, w])
                    elif bottom - top >= 9 and dy < -7 and dy2 > 1 and den != "0":
                        replacements[w] = num + "/" + den
                        used.update([n, d])
    for line in lines:
        for base, sign, digit in zip(line, line[1:], line[2:]):
            if not all(
                w.get("xMax") and w not in used and w not in replacements
                for w in (base, sign, digit)
            ):
                continue
            if (
                (base.text or "").translate(GLYPHS) not in ("f", "g", "x", "y")
                or (sign.text or "").translate(GLYPHS) != "-"
                or not (digit.text or "").translate(GLYPHS).isdigit()
            ):
                continue
            if all(
                3 < float(base.get("yMax")) - float(w.get("yMax")) < 8
                and float(w.get("yMax")) - float(w.get("yMin")) < 9
                for w in (sign, digit)
            ) and all(
                -1 < float(v.get("xMin")) - float(u.get("xMax")) < 3
                for u, v in ((base, sign), (sign, digit))
            ):
                replacements[base] = (
                    base.text.translate(GLYPHS)
                    + "^(-"
                    + digit.text.translate(GLYPHS)
                    + ")"
                )
                used.update((sign, digit))
    compound_fractions(lines, used, replacements)
    # Tall brackets can be extracted as a separate line above the baseline.
    brackets = [
        w
        for line in lines
        for w in line.findall("{*}word")
        if (w.text or "").translate(GLYPHS) in ("(", ")")
        and w.get("xMax")
        and float(w.get("yMax")) - float(w.get("yMin")) > 18
    ]
    if len(brackets) <= 100:
        for line in lines:
            words = line.findall("{*}word")
            if not any("/" in replacements.get(w, "") for w in words):
                continue
            for bracket in brackets:
                if bracket in used or bracket in words:
                    continue
                bx = float(bracket.get("xMin"))
                by = (float(bracket.get("yMin")) + float(bracket.get("yMax"))) / 2
                for left, right in itertools.pairwise(words):
                    if float(left.get("xMin")) < bx < float(
                        right.get("xMin")
                    ) and float(left.get("yMin")) < by < float(left.get("yMax")):
                        replacements[left] = replacements.get(
                            left, (left.text or "").translate(GLYPHS)
                        ) + bracket.text.translate(GLYPHS)
                        used.add(bracket)
                        break
    return {**replacements, **dict.fromkeys(used, "")}


def visual_rows(page):
    """Merge disjoint fragments on one baseline before attaching delimiters."""
    mid = float(page.attrib["width"]) / 2
    rows = [[], []]

    def baseline(line):
        if len(line) == 1 and (line[0].text or "").translate(GLYPHS) == "∫":
            return (float(line[0].get("yMax")) + float(line[0].get("yMin"))) / 2 + 5.5
        return (
            median(float(w.get("yMax")) for w in line)
            if len(line)
            else float(line.get("yMin"))
        )

    for line in sorted(page.findall(".//{*}line"), key=baseline):
        if not len(line):
            continue
        col = rows[int(float(line.get("xMin")) >= mid)]
        if col and abs(baseline(line) - baseline(col[-1])) < 3.5:
            previous = col[-1]
            words = list(previous) + list(line)
            if all(w.get("xMax") for w in words):
                words.sort(key=lambda w: float(w.get("xMin")))
                existing = set(previous)
                if all(
                    float(u.get("xMax")) <= float(v.get("xMin"))
                    or (u in existing) == (v in existing)
                    for u, v in itertools.pairwise(words)
                ):
                    previous[:] = words
                    previous.set("xMin", words[0].get("xMin"))
                    previous.set(
                        "yMin",
                        str(min(float(previous.get("yMin")), float(line.get("yMin")))),
                    )
                    continue
        col.append(ET.Element("line", line.attrib))
        col[-1].extend(line)
    result = ET.Element("page", page.attrib)
    for col in rows:
        result.extend(sorted(col, key=lambda line: float(line.get("yMin"))))
    return result


def korean_page(page: ET.Element, *, evidence=None) -> str:
    """Restore two-column reading order and raised integer powers of x."""
    page = visual_rows(page)
    restored = restore_layout(page)
    columns = [[], []]
    mid = float(page.attrib["width"]) / 2
    for line in page.findall(".//{*}line"):
        tokens = []
        baseline = 0.0
        last = None
        for word in line.findall("{*}word"):
            value = restored.get(word, (word.text or "").translate(GLYPHS))
            if not value:
                continue
            if (
                last is not None
                and tokens[-1].endswith(
                    (
                        "x",
                        "y",
                        "a",
                        "t",
                        "n",
                        "k",
                        ")",
                        "sin",
                        "cos",
                        "sec",
                        "csc",
                        "tan",
                        "cot",
                    )
                )
                and value.isdigit()
            ):
                height = float(word.get("yMax")) - float(word.get("yMin"))
                old_height = float(last.get("yMax")) - float(last.get("yMin"))
                if (
                    height < old_height * 0.85
                    and float(word.get("yMax")) < float(last.get("yMax")) - 2
                ):
                    value = "^" + value
            if (
                last is not None
                and tokens[-1] == "log"
                and value.isdigit()
                and float(word.get("yMin")) - float(last.get("yMin")) > 3
                and float(word.get("yMax")) - float(word.get("yMin"))
                < 0.85 * (float(last.get("yMax")) - float(last.get("yMin")))
                and last.get("xMax")
                and 0 <= float(word.get("xMin")) - float(last.get("xMax")) < 3
            ):
                tokens[-1] += "_{" + value + "}"
                last = word
                continue
            if value in ("a", "S"):
                baseline = float(word.get("yMin"))
            elif (
                tokens
                and (tokens[-1] in ("a", "S") or tokens[-1].startswith(("a_", "S_")))
                and re.fullmatch(r"[0-9nk+]+", value)
                and float(word.get("yMin")) > baseline + 3
            ):
                if tokens[-1] in ("a", "S"):
                    tokens[-1] += "_"
                tokens[-1] += value
                last = word
                continue
            tokens.append(value)
            last = word
        col = int(float(line.attrib["xMin"]) >= mid)
        tokens = [
            re.sub(r"^([aS])_([nk]\+[0-9]+)$", r"\1_{\2}", token) for token in tokens
        ]
        if evidence is not None:
            evidence.append(
                {
                    "column": col,
                    "text": re.sub(r"[\ue000-\uf8ff]", "�", " ".join(tokens)),
                    "words": [
                        {
                            "text": (w.text or "").translate(GLYPHS),
                            "box": [
                                float(w.get(k))
                                for k in ("xMin", "yMin", "xMax", "yMax")
                            ],
                        }
                        for w in line
                        if w.get("xMax")
                    ],
                }
            )
        if not tokens:
            continue
        columns[col].append((float(line.attrib["yMin"]), " ".join(tokens)))
    text = "\n".join(value for col in columns for _, value in sorted(col))
    return re.sub(r"[\ue000-\uf8ff]", "�", text)


def page_evidence(page):
    """Return review-only item/line/word links in PDF points, including detached marks."""
    rows = []
    korean_page(page, evidence=rows)
    items = []
    current = None
    for i, row in enumerate(rows):
        text = "".join(row["text"].split())
        start = re.match(r"^([0-9]{1,3})\.(?!\d{2}\.)", text)
        if start:
            current = {
                "label": start[1],
                "column": row["column"],
                "lines": [],
                "parts": [],
                "status": "review",
            }
            items.append(current)
        if not current or row["column"] != current["column"]:
            continue
        current["lines"].append(i)
        for marker in re.finditer(r"\([가나다라마]\)|[<〈]보기[>〉]|[①-⑤]", text):
            current["parts"].append(
                {"line": i, "marker": marker[0], "offset": marker.start()}
            )
    return {
        "rows": rows,
        "items": items,
        "width": float(page.get("width")),
        "status": "unverified",
    }


def inspect_page(data, number):
    if not (
        1 <= number <= 300
        and data.startswith(b"%PDF-")
        and len(data) <= 32 * 1024 * 1024
    ):
        raise ValueError("check PDF and page")
    check_permissions(data)
    raw = subprocess.run(
        ["pdftotext", "-bbox-layout", "-f", str(number), "-l", str(number), "-", "-"],
        input=data,
        capture_output=True,
        timeout=6,
        check=True,
    ).stdout
    root = ET.fromstring(raw)
    page = root.find(".//{*}page")
    if page is None or len(page.findall(".//{*}word")) > 4000:
        raise ValueError("check page density")
    return {"page": number, **page_evidence(page)}


def check_permissions(data: bytes) -> None:
    # pdfinfo only supplies permission flags. Do not request any passwords.
    info = subprocess.run(
        ["pdfinfo", "-"],
        input=data,
        capture_output=True,
        check=True,
        timeout=3,
        env={**os.environ, "LC_ALL": "C"},
    )
    if b"copy:no" in info.stdout:
        raise ValueError("copy restricted")
    if not re.search(rb"(?m)^Encrypted:\s+(?:no\b|yes\s+\(.*copy:yes\b)", info.stdout):
        raise ValueError("unknown permissions")


def preview(data: bytes, page: int) -> bytes:
    """Render one page as inert raster data. Never open active PDF content."""
    if not (1 <= page <= 300 and data.startswith(b"%PDF-")):
        raise ValueError("invalid page")
    check_permissions(data)
    raster = subprocess.run(
        [
            "pdftoppm",
            "-f",
            str(page),
            "-l",
            str(page),
            "-singlefile",
            "-scale-to",
            "1800",
            "-png",
            "-",
        ],
        input=data,
        capture_output=True,
        check=True,
        timeout=6,
    ).stdout
    if not raster.startswith(b"\x89PNG\r\n\x1a\n") or len(raster) > 12 * 1024 * 1024:
        raise ValueError("invalid preview")
    return raster


def poppler(data: bytes) -> list[str]:
    check_permissions(data)
    raw = subprocess.run(
        ["pdftotext", "-enc", "UTF-8", "-", "-"],
        input=data,
        capture_output=True,
        check=True,
        timeout=6,
    ).stdout.decode()
    pages = raw.removesuffix("\f").split("\f")
    if len(pages) > 300 or len(raw) > 510000:
        raise ValueError("oversize")
    if "한국교육과정평가원" in raw and "\ue0fc" in raw and "\ue047" in raw:
        output = subprocess.run(
            ["pdftotext", "-bbox-layout", "-", "-"],
            input=data,
            capture_output=True,
            check=True,
            timeout=6,
        )
        root = ET.fromstring(output.stdout)
        pages = [korean_page(p) for p in root.findall(".//{*}page")]
    return [re.sub(r"[\x00-\x08\x0e-\x1f]", "�", p) for p in pages]


def read_pdf(data: bytes) -> list[str]:
    if not data.startswith(b"%PDF-"):
        raise ValueError("PDF header")
    if shutil.which("pdftotext") and shutil.which("pdfinfo"):
        return poppler(data)
    from io import BytesIO

    from pypdf import PdfReader

    doc = PdfReader(BytesIO(data), strict=True)
    if doc.is_encrypted or len(doc.pages) > 300:
        raise ValueError("unsupported PDF")
    return [p.extract_text() for p in doc.pages]


if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (768 << 20, 768 << 20))
        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    if len(sys.argv) == 3 and sys.argv[1] == "--evidence":
        print(
            json.dumps(
                inspect_page(sys.stdin.buffer.read((32 << 20) + 1), int(sys.argv[2]))
            )
        )
    elif len(sys.argv) == 3 and sys.argv[1] == "--page":
        sys.stdout.buffer.write(preview(sys.stdin.buffer.read(), int(sys.argv[2])))
    else:
        print(json.dumps(read_pdf(sys.stdin.buffer.read())))

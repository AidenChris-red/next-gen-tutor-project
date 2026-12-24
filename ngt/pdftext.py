"""Optional Poppler reader. Runs only as an isolated, resource-bounded worker."""

from __future__ import annotations

import itertools
import json
import os
import re
import shutil
import subprocess
import sys
from xml.etree import ElementTree as ET

# A partial mapping for the embedded Korean equation font. Unmapped symbols
# remain visible as a warning instead of being silently dropped.
GLYPHS = {0xE033 + i: str(i) for i in range(1, 10)}
GLYPHS.update(
    {
        0xE03D: "0",
        0xE044: "(",
        0xE045: ")",
        0xE046: "-",
        0xE047: "=",
        0xE048: "+",
        0xE052: ",",
        0xE0E6: "b",
        0xE0F8: "t",
        0xE0FA: "v",
        0xE0F4: "p",
        0xE0F5: "q",
        0xE055: "<",
        0xE05C: "√",
        0xE005: "F",
        0xE0EA: "f",
        0xE0FC: "x",
        0xE0FD: "y",
        0xE0EF: "k",
        0xE0E5: "a",
        0xE0F2: "n",
        0xE04B: "{",
        0xE04C: "}",
    }
)


def restore_layout(page):
    """Join detached superscripts and simple fractions only with unique geometry."""
    lines = page.findall(".//{*}line")
    isolated = []
    for line in lines:
        words = line.findall("{*}word")
        if len(words) == 1 and words[0].get("xMax"):
            word = words[0]
            val = (word.text or "").translate(GLYPHS)
            if re.fullmatch(r"\d{1,5}|[pq]", val):
                isolated.append((word, val))
    if len(isolated) > 350:
        return {}
    used = set()
    replacements = {}
    for line in lines:
        for w in line.findall("{*}word"):
            if not w.get("xMax"):
                continue
            token = (w.text or "").translate(GLYPHS)
            right, top, bottom = (float(w.get(k)) for k in ("xMax", "yMin", "yMax"))
            if token.endswith(("x", "a", "t", ")")):
                candidates = [
                    (u, v)
                    for u, v in isolated
                    if v.isdigit()
                    and 0 <= float(u.get("xMin")) - right < 2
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
                    if dy < -7 and dy2 > 1 and den != "0":
                        replacements[w] = num + "/" + den
                        used.update([n, d])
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


def korean_page(page: ET.Element) -> str:
    """Restore two-column reading order and raised integer powers of x."""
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
                and tokens[-1].endswith(("x", "a", "t", ")"))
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
            if value == "a":
                baseline = float(word.get("yMin"))
            elif (
                tokens
                and (tokens[-1] == "a" or tokens[-1].startswith("a_"))
                and re.fullmatch(r"[0-9nk+]+", value)
                and float(word.get("yMin")) > baseline + 3
            ):
                if tokens[-1] == "a":
                    tokens[-1] += "_"
                tokens[-1] += value
                last = word
                continue
            tokens.append(value)
            last = word
        if not tokens:
            continue
        col = int(float(line.attrib["xMin"]) >= mid)
        columns[col].append((float(line.attrib["yMin"]), " ".join(tokens)))
    text = "\n".join(value for col in columns for _, value in sorted(col))
    return re.sub(r"[\ue000-\uf8ff]", "�", text)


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
    if len(sys.argv) == 3 and sys.argv[1] == "--page":
        sys.stdout.buffer.write(preview(sys.stdin.buffer.read(), int(sys.argv[2])))
    else:
        print(json.dumps(read_pdf(sys.stdin.buffer.read())))

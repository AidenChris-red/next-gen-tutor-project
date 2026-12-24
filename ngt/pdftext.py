"""Optional Poppler reader. Runs only as an isolated, resource-bounded worker."""

from __future__ import annotations

import json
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


def korean_page(page: ET.Element) -> str:
    """Restore two-column reading order and raised integer powers of x."""
    columns = [[], []]
    mid = float(page.attrib["width"]) / 2
    for line in page.findall(".//{*}line"):
        tokens = []
        baseline = 0.0
        last = None
        for word in line.findall("{*}word"):
            value = (word.text or "").translate(GLYPHS)
            if last is not None and tokens[-1].endswith("x") and value.isdigit():
                height = float(word.get("yMax")) - float(word.get("yMin"))
                old_height = float(last.get("yMax")) - float(last.get("yMin"))
                if (
                    height < old_height * 0.85
                    and float(word.get("yMax")) < float(last.get("yMax")) - 2
                ):
                    value = "^" + value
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
        env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"},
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

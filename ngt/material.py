"""Read untrusted material in a bounded worker. Never follow relationships."""

import json
import re
import subprocess
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

LIMIT = 16 * 1024 * 1024


def read(path):
    p = Path(path)
    if p.is_symlink() or not p.is_file():
        raise ValueError("일반 파일 필요 / regular file required")
    with p.open("rb") as f:
        return parse(p.name, f.read(LIMIT + 1))


def coordinates(path, page):
    p = Path(path)
    if (
        not 1 <= page <= 300
        or p.is_symlink()
        or not p.is_file()
        or p.suffix.lower() != ".pdf"
    ):
        raise ValueError("check PDF or page")
    with p.open("rb") as stream:
        data = stream.read(LIMIT + 1)
    if not data.startswith(b"%PDF-") or len(data) > LIMIT:
        raise ValueError("check PDF header or size")
    try:
        output = subprocess.run(
            [
                sys.executable,
                "-I",
                Path(__file__).with_name("pdftext.py"),
                "--evidence",
                str(page),
            ],
            input=data,
            capture_output=True,
            timeout=15,
            check=True,
        )
        return json.loads(output.stdout)
    except subprocess.SubprocessError:
        raise ValueError(
            "check PDF permissions, page and Poppler installation"
        ) from None


def parse(name, data):
    if (
        not re.fullmatch(
            r"[^/\\:\x00-\x1f]{1,180}\.(pdf|pptx|txt|md|markdown)", name, re.IGNORECASE
        )
        or ".." in name
    ):
        raise ValueError("파일명 또는 형식 오류 / invalid filename or format")
    if not 0 < len(data) <= LIMIT:
        raise ValueError("빈 파일 또는 16 MiB 초과 / invalid size")
    try:
        worker = (
            Path(__file__).with_name("pdftext.py")
            if name.lower().endswith(".pdf")
            else __file__
        )
        r = subprocess.run(
            [sys.executable, "-I", worker, Path(name).suffix.lower()],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=15,
            check=True,
        )
        return validate(json.loads(r.stdout))
    except subprocess.SubprocessError:
        raise ValueError(
            "추출 실패 / unreadable, encrypted, oversized or scanned file. UTF-8 또는 OCR 필요"
        ) from None


def extract(ext, data):
    if ext == ".pptx":
        from pptx import Presentation

        with ZipFile(BytesIO(data)) as z:
            if (
                len(z.infolist()) > 2000
                or sum(i.file_size for i in z.infolist()) > 60000000
            ):
                raise ValueError
            for n in z.namelist():
                if (
                    ".." in n
                    or n.startswith("/")
                    or "\\" in n
                    or (
                        n.lower().endswith(".bin")
                        and not re.fullmatch(
                            r"ppt/printerSettings/printerSettings[0-9]+\.bin", n
                        )
                    )
                ):
                    raise ValueError
                if n.endswith((".xml", ".rels")) and b"<!DOCTYPE" in z.read(n).upper():
                    raise ValueError

        def lines(shapes):
            for s in shapes:
                if hasattr(s, "shapes"):
                    yield from lines(s.shapes)
                if s.has_text_frame:
                    yield s.text
                if s.has_table:
                    for row in s.table.rows:
                        yield " | ".join(c.text for c in row.cells)

        pages = ["\n".join(lines(s.shapes)) for s in Presentation(BytesIO(data)).slides]
    else:
        if data.decode("utf-8-sig").lstrip().startswith(
            "# OCR · page "
        ) and "UNVERIFIED" in data[:200].decode("utf-8-sig", errors="ignore"):
            raise ValueError("Review OCR before use")
        pages = re.split(r"\f|(?m:^[ \t]*---[ \t]*\r?$)", data.decode("utf-8-sig"))
    return validate(pages)


def validate(pages):
    if (
        not 1 <= len(pages) <= 300
        or sum(map(len, pages)) > 500000
        or not any(p.strip() for p in pages)
    ):
        raise ValueError
    if any(re.search(r"[\x00-\x08\x0e-\x1f]", p) for p in pages):
        raise ValueError
    return [p.strip() for p in pages]


def scope(pages, spec="all"):
    ids = set()
    if len(spec) > 1500:
        raise ValueError("range too long")
    if spec == "all":
        ids.update(range(1, len(pages) + 1))
    else:
        for part in spec.split(","):
            if not re.fullmatch(r"[1-9]\d{0,2}(-[1-9]\d{0,2})?", part):
                raise ValueError("범위 / range: 1,3-5")
            a, *b = map(int, part.split("-"))
            end = b[0] if b else a
            if not a <= end <= len(pages):
                raise ValueError("범위 초과 / invalid range")
            ids.update(range(a, end + 1))
    result = {i: pages[i - 1] for i in sorted(ids)}
    if not any(result.values()):
        raise ValueError("빈 범위 / no text, try OCR")
    return result


if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (768 << 20, 768 << 20))
        resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    print(json.dumps(extract(sys.argv[1], sys.stdin.buffer.read())))

"""Offline single-page OCR with a visual contact sheet for manual checking."""

import csv
import io
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

from .material import LIMIT


def guides(image):
    """Pick long dark runs as possible axes, table rules or shape edges."""
    from itertools import groupby

    gray = image.convert("L")
    gray.thumbnail((800, 800))
    lines = []
    for vertical, im in [
        (False, gray),
        (True, gray.transpose(Image.Transpose.TRANSPOSE)),
    ]:
        pixels = im.load()
        for y in range(im.height):
            for dark, run in groupby(
                range(im.width), lambda x, pixels=pixels, y=y: pixels[x, y] < 120
            ):
                if not dark:
                    continue
                span = list(run)
                if len(span) < max(32, im.width // 10):
                    continue
                pair = [(y, z) if vertical else (z, y) for z in (span[0], span[-1])]
                lines.append(
                    [
                        (
                            round(i * image.width / gray.width),
                            round(j * image.height / gray.height),
                        )
                        for i, j in pair
                    ]
                )
                if len(lines) >= 400:
                    return lines
    return lines


def inspect_pdf(path, page, language, out):
    path = Path(path)
    if (
        path.suffix.lower() != ".pdf"
        or not path.is_file()
        or path.is_symlink()
        or not 1 <= page <= 300
        or language not in ("eng", "kor", "kor+eng")
    ):
        raise ValueError("PDF, page 1–300, eng/kor/kor+eng")
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if not data.startswith(b"%PDF-") or len(data) > LIMIT:
        raise ValueError("PDF ≤ 16 MiB")
    try:
        png = subprocess.run(
            [
                sys.executable,
                "-I",
                Path(__file__).with_name("pdftext.py"),
                "--page",
                str(page),
            ],
            input=data,
            capture_output=True,
            check=True,
            timeout=12,
        ).stdout
        tsv = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", language, "--psm", "6", "tsv"],
            input=png,
            capture_output=True,
            check=True,
            timeout=25,
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
        if b"Failed loading language" in tsv.stderr:
            raise ValueError("Tesseract language pack missing")
    except (subprocess.SubprocessError, OSError) as exc:
        raise ValueError(
            "Check PDF permissions, page, Poppler and Tesseract language packs"
        ) from exc
    image = Image.open(io.BytesIO(png)).convert("RGB")
    lines = guides(image)
    draw = ImageDraw.Draw(image)
    for pair in lines:
        draw.line(pair, fill="#007770", width=2)
    rows = {}
    uncertain = 0
    for word in csv.DictReader(
        io.StringIO(tsv.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if word["level"] != "5" or not word["text"]:
            continue
        key = tuple(word[k] for k in ("block_num", "par_num", "line_num"))
        left, top, w, h = (int(word[k]) for k in ("left", "top", "width", "height"))
        if float(word["conf"]) < 80:
            uncertain += 1
            draw.rectangle((left, top, left + w, top + h), outline="#c34a27", width=2)
        rows.setdefault(key, []).append(word["text"])
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    (out / "original.png").write_bytes(png)
    image.save(out / "review.png")
    text = "\n".join(" ".join(row) for row in rows.values())
    (out / "draft.txt").write_text(
        f"# OCR · page {page} · UNVERIFIED · review before use\n" + text,
        encoding="utf-8",
    )
    print(
        f"Page {page} · unverified OCR · {len(rows)} lines · {uncertain} low-confidence words · {len(lines)} detected rule segments"
    )

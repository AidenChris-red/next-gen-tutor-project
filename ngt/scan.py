"""Offline single-page OCR with a visual contact sheet for manual checking."""

import io
import itertools
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from . import choice_reading, layout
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


def grid(lines):
    """Pixel geometry only. Intersections are not mathematical coordinates."""

    def merge(items):
        kept = []
        for pos, lo, hi in sorted(items):
            if (
                not kept
                or pos - kept[-1][0] > 4
                or abs(lo - kept[-1][1]) > 8
                or abs(hi - kept[-1][2]) > 8
            ):
                kept.append((pos, lo, hi))
        return kept[:60]

    rows = merge((y, x, u) for (x, y), (u, v) in lines if y == v)
    cols = merge((x, y, v) for (x, y), (u, v) in lines if x == u)
    crossings = {
        (x, y) for y, l, r in rows for x, t, b in cols if l <= x <= r and t <= y <= b
    }
    cells = []
    for i, ((top, _, _), (bottom, _, _)) in enumerate(itertools.pairwise(rows)):
        for j, ((left, _, _), (right, _, _)) in enumerate(itertools.pairwise(cols)):
            if all((a, b) in crossings for a in (left, right) for b in (top, bottom)):
                cells.append(
                    {
                        "row": i,
                        "column": j,
                        "box": [left, top, right - left, bottom - top],
                    }
                )
    return {
        "horizontal": rows,
        "vertical": cols,
        "intersection_candidates": sorted(crossings),
        "cell_candidates": cells,
    }


def inspect_pdf(path, page, language, out, *, columns=False):
    started = time.monotonic()
    path = Path(path)
    ext = path.suffix.lower()
    if (
        ext not in (".pdf", ".png", ".jpg", ".jpeg")
        or not path.is_file()
        or path.is_symlink()
        or not 1 <= page <= 300
        or language not in ("eng", "kor", "kor+eng")
    ):
        raise ValueError("PDF or PNG/JPEG, page 1–300, eng/kor/kor+eng")
    # A private audit uses a single rendered page, never a retained document.
    limit = 64 * 1024 * 1024 if out is None and ext == ".pdf" else LIMIT
    with path.open("rb") as f:
        data = f.read(limit + 1)
    if (ext == ".pdf" and not data.startswith(b"%PDF-")) or len(data) > limit:
        raise ValueError(f"Check PDF header or size ≤ {limit // 1024 // 1024} MiB")
    try:
        if ext != ".pdf":
            if page != 1:
                raise ValueError("images use page 1")
            with Image.open(
                io.BytesIO(data), formats=["PNG" if ext == ".png" else "JPEG"]
            ) as source:
                if (
                    source.width * source.height > 12000000
                    or getattr(source, "n_frames", 1) != 1
                ):
                    raise ValueError("single image ≤12 MP")
                source.thumbnail((2400, 2400))
                buffer = io.BytesIO()
                source.convert("RGB").save(buffer, format="PNG")
                png = buffer.getvalue()
        else:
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

        def recognize(mode):
            tsv = subprocess.run(
                [
                    "tesseract",
                    "stdin",
                    "stdout",
                    "-l",
                    language,
                    "--psm",
                    mode,
                    "tsv",
                ],
                input=png,
                capture_output=True,
                check=True,
                timeout=25,
                env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            )
            if (
                not tsv.stdout.startswith(b"level\t")
                or b"Failed loading language" in tsv.stderr
            ):
                raise ValueError("Tesseract language pack missing")
            return layout.words(tsv.stdout)

        tokens = recognize("3" if columns else "6")
        if columns:
            baseline = recognize("6")
            tokens = [t for t in tokens if t["text"].strip()]
            with Image.open(io.BytesIO(png)) as raster:
                reading = layout.analyze(tokens, *raster.size)
                reading["mode"] = 3
                if not reading["regions"]:
                    sparse = [t for t in recognize("11") if t["text"].strip()]
                    alternate = layout.analyze(sparse, *raster.size)
                    if alternate["regions"]:
                        tokens, reading = sparse, alternate
                        reading["mode"] = 11
                choice_reading.annotate(raster, reading)
    except (subprocess.SubprocessError, OSError, Image.DecompressionBombError) as exc:
        raise ValueError(
            "Check PDF permissions, page, Poppler and Tesseract language packs"
        ) from exc
    if not columns:
        reading = None
    uncertain = sum(t["confidence"] < 80 for t in tokens)
    if out is None and not columns:
        return len(tokens), uncertain
    if columns:
        layout.compare_readings(reading, tokens, baseline)
    if out is None:
        return (
            len(tokens),
            uncertain,
            reading["gutter"] is not None,
            len(reading["regions"]),
            sum(r["low_confidence"] > 0 for r in reading["regions"]),
            sum(r["comparison"] != "agree" for r in reading["regions"]),
        )
    image = Image.open(io.BytesIO(png)).convert("RGB")
    lines = guides(image)
    draw = ImageDraw.Draw(image)
    for pair in lines:
        draw.line(pair, fill="#007770", width=2)
    rows = {}
    for word in tokens:
        left, top, w, h = word["box"]
        if word["confidence"] < 80:
            draw.rectangle((left, top, left + w, top + h), outline="#c34a27", width=2)
        rows.setdefault(word["line"], []).append(word["text"])
    if reading:
        rows = {
            i: [row["choice_candidate"]]
            if "choice_candidate" in row
            else [tokens[n]["text"] for n in row["words"]]
            for i, row in enumerate(reading["lines"])
        }
        if reading["gutter"]:
            x = reading["gutter"]
            draw.line((x, 0, x, image.height - 1), fill="#25659a", width=2)
        for candidate in reading["regions"]:
            left, top, w, h = candidate["anchor"]
            draw.rectangle(
                (left - 3, top - 3, left + w + 3, top + h + 3),
                outline="#7442a2",
                width=3,
            )
            # The bracket spans a proposed region, never a certified crop.
            start, y, _, region_height = candidate["box"]
            margin = max(start + 3, left - 10)
            draw.line(
                [
                    (margin + 5, y),
                    (margin, y),
                    (margin, y + region_height),
                    (margin + 5, y + region_height),
                ],
                fill="#7442a2",
                width=2,
            )
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    (out / "original.png").write_bytes(png)
    image.save(out / "review.png")
    metadata = {
        "page": page,
        "size": image.size,
        "status": "unverified",
        "words": tokens,
        "low_confidence": uncertain,
        "geometry": grid(lines),
        "elapsed_ms": round((time.monotonic() - started) * 1000),
    }
    if reading:
        metadata["reading"] = reading
    (out / "layout.json").write_text(
        json.dumps(metadata, ensure_ascii=False), encoding="utf-8"
    )
    if reading:
        starts = {r["lines"][0] for r in reading["regions"]}
        text = "\n".join(
            (
                "\n"
                if i in starts
                or (
                    i
                    and reading["lines"][i]["column"]
                    != reading["lines"][i - 1]["column"]
                )
                else ""
            )
            + " ".join(row)
            for i, row in rows.items()
        )
        print(f"{len(starts)} possible exercise starts · verify labels and boundaries")
    else:
        text = "\n".join(" ".join(row) for row in rows.values())
    (out / "draft.txt").write_text(
        f"# OCR · page {page} · UNVERIFIED · review before use\n" + text,
        encoding="utf-8",
    )
    print(
        f"Page {page} · unverified OCR · {len(rows)} lines · {uncertain} low-confidence words · {len(lines)} detected rule segments"
    )


def audit(path, pages, language, *, columns=False):
    """Emit aggregates only. Ctrl+C cancels between or during pages."""
    from .material import scope

    started = time.monotonic()
    selected = scope(["page"] * 300, pages)
    if pages == "all" or len(selected) > 50:
        raise ValueError("Select 1–50 pages")
    tokens = low = empty = flagged = split = candidates = uncertain = conflicts = 0
    for i, page in enumerate(selected, 1):
        if columns:
            n, k, two, found, weak, *paired = inspect_pdf(
                path, page, language, None, columns=True
            )
            split += two
            candidates += found
            uncertain += weak
            conflicts += sum(paired)
        else:
            n, k = inspect_pdf(path, page, language, None)
        tokens += n
        low += k
        empty += int(n == 0)
        flagged += int(k > 0)
        print(f"{i}/{len(selected)}", file=sys.stderr)
    return {
        **(
            {
                "two_column_pages": split,
                "review_candidates": candidates,
                "disputed_candidates": conflicts,
                "low_confidence_candidates": uncertain,
            }
            if columns
            else {}
        ),
        "pages": len(selected),
        "tokens": tokens,
        "low_confidence": low,
        "flagged_pages": flagged,
        "empty_pages": empty,
        "elapsed_ms": round((time.monotonic() - started) * 1000),
    }

"""Transient photo transcription for student review. This module never grades."""

import base64
import io
import os
import subprocess

from PIL import Image, ImageOps

from .layout import words


def transcribe(req):
    data = base64.b64decode(req["data"], validate=True)
    if len(data) > 5 * 1024 * 1024:
        raise ValueError("photo size")
    try:
        with Image.open(io.BytesIO(data), formats=["PNG", "JPEG"]) as source:
            if (
                source.width * source.height > 12000000
                or getattr(source, "n_frames", 1) != 1
            ):
                raise ValueError("photo dimensions")
            raster = ImageOps.exif_transpose(source).convert("RGB")
            raster.thumbnail((1800, 1800))
            stream = io.BytesIO()
            raster.save(stream, "PNG")
        output = subprocess.run(
            ["tesseract", "stdin", "stdout", "-l", "eng", "--psm", "6", "tsv"],
            input=stream.getvalue(),
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
            timeout=16,
            capture_output=True,
            check=True,
        )
    except (OSError, subprocess.SubprocessError, Image.DecompressionBombError) as exc:
        raise ValueError("photo extraction unavailable") from exc
    lines = {}
    for token in words(output.stdout):
        lines.setdefault(token["line"], []).append(token)
    draft = []
    for group in lines.values():
        text = " ".join(w["text"] for w in group)
        x, y, w, h = zip(*(word["box"] for word in group))
        draft.append(
            {
                "text": text,
                "weak": any(t["confidence"] < 85 for t in group),
                "box": [
                    min(x),
                    min(y),
                    max(i + j for i, j in zip(x, w)),
                    max(i + j for i, j in zip(y, h)),
                ],
            }
        )
    if len(draft) > 12 or any(len(row["text"]) > 120 for row in draft):
        raise ValueError("crop to twelve lines")
    return {"status": "review", "lines": draft, "size": raster.size}

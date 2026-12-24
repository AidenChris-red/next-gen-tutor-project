"""An original, fixed micro-benchmark for clean printed lines only."""

import contextlib
import io
import json
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ngt.scan import inspect_pdf

LINES = (
    "Velocity 18",
    "Mass 3 kg",
    "Current 12 A",
    "Work 40 J",
    "Slope -3",
    "x + 2 = 9",
    "3x - 4 = 11",
    "1/2 + 1/4",
    "a_2 = 5",
    "x^2 = 49",
    "(x + 5) / 3",
    "|x| = 7",
)


def run():
    hits = 0
    empty = 0
    flagged = 0
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        for i, text in enumerate(LINES):
            image = Image.new("RGB", (900, 150), "white")
            ImageDraw.Draw(image).text(
                (25, 25), text, font=ImageFont.load_default(size=60), fill="black"
            )
            path = root / "page.png"
            image.save(path)
            out = root / str(i)
            with contextlib.redirect_stdout(io.StringIO()):
                inspect_pdf(path, 1, "eng", out)
            meta = json.loads((out / "layout.json").read_text(encoding="utf-8"))
            words = meta["words"]
            hits += "".join(w["text"] for w in words) == text.replace(" ", "")
            empty += not words
            flagged += meta["low_confidence"] > 0
    print(
        len(LINES),
        "printed lines",
        hits,
        "exact ignoring whitespace",
        empty,
        "empty",
        flagged,
        "flagged",
    )


if __name__ == "__main__":
    run()

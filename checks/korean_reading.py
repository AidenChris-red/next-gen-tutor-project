"""Original Korean raster controls. Count every expected anchor, including misses."""

import json
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from ngt.scan import inspect_pdf

FORMULAS = (
    "2x + 7 = 19",
    "x² − 4 = 0",
    "3x + 1 = 10",
    "|x| = 4",
    "√25 + x = 7",
    "x / 3 = 2",
    "4x = 32",
    "x² = 49",
    "2x − 1 = 1",
)


def fixture(path, columns):
    im = Image.new("RGB", (800 * columns, 1650), "white")
    draw = ImageDraw.Draw(im)
    font = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"
    normal = ImageFont.truetype(font, 36, index=1)
    heading = ImageFont.truetype(font, 54, index=1)
    expected = {}
    for i in range(columns * 3):
        n = (columns - 1) * 3 + i + 1
        x, y = 60 + 800 * (i // 3), 120 + 480 * (i % 3)
        label = f"{n:02d}"
        draw.text((x, y), label, font=heading, fill="black", anchor="lt")
        lines = (
            "양수인 해를 구하시오.",
            FORMULAS[n - 1],
            "① 1   ② 2   ③ 3   ④ 4   ⑤ 5" if n < 7 else "① 5   ② 6   ③ 7   ④ 8   ⑤ 9",
        )
        if n in (1, 6, 9):
            lines = (*lines[:2], "① 1   ② 3   ③ 5   ④ 6   ⑤ 9")
        for k, line in enumerate(lines):
            draw.text(
                (x, y + 80 + k * 84), line, font=normal, fill="black", anchor="lt"
            )
        expected[label] = (x, y, lines)
    im.save(path)
    return expected


def score(data, expected):
    reading = data["reading"]
    regions = reading["regions"]
    result = Counter(total=len(expected), detected=len(regions))
    for label, (x, y, lines) in expected.items():
        found = [r for r in regions if r["label"] == label]
        if len(found) != 1 or any(
            abs(a - b) > 25 for a, b in zip(found[0]["anchor"][:2], (x, y))
        ):
            continue
        result["matched"] += 1
        r = found[0]
        result["disputed"] += r.get("comparison", "agree") != "agree"
        rows = [
            reading["lines"][j].get("choice_candidate")
            or "".join(
                "".join(data["words"][i]["text"].split())
                for i in reading["lines"][j]["words"]
            )
            for j in r["lines"]
        ]
        for key, line in zip(("condition", "formula", "choices"), lines):
            result[key] += rows.count("".join(line.split())) == 1
        result["complete"] += rows == [
            label,
            *["".join(line.split()) for line in lines],
        ]
    return result


if __name__ == "__main__":
    counts = Counter()
    with TemporaryDirectory() as folder:
        for cols in (1, 2):
            image = Path(folder) / "page.png"
            out = Path(folder) / str(cols)
            truth = fixture(image, cols)
            inspect_pdf(image, 1, "kor+eng", out, columns=True)
            counts.update(
                score(
                    json.loads((out / "layout.json").read_text(encoding="utf8")), truth
                )
            )
    print(dict(counts))

"""Independent, authored layout controls. No workbook data required."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from ngt.scan import inspect_pdf


def fixture(path, columns=2):
    image = Image.new("RGB", (1400, 1700), "white")
    draw = ImageDraw.Draw(image)
    normal = ImageFont.load_default(size=27)
    heading = ImageFont.load_default(size=46)
    anchors = []
    for col in range(columns):
        for row in range(3):
            number = col * 3 + row + 1
            x, y = 80 + col * 700, 150 + row * 480
            label = f"{number:02d}"
            anchors.append((label, x, y))
            draw.text((x, y), label, font=heading, fill="black")
            questions = [
                (
                    "A box contains six distinct cards.",
                    "Draw two cards without replacement.",
                    "How many unordered pairs are there?",
                ),
                (
                    "A fair coin is flipped four times.",
                    "List the outcomes with three heads.",
                    "Find their total probability.",
                ),
                (
                    "A class has twelve students.",
                    "Select a chair and a secretary.",
                    "How many choices are possible?",
                ),
                (
                    "Two fair dice are rolled independently.",
                    "Find the probability of a sum of nine.",
                    "List the favorable ordered pairs.",
                ),
                (
                    "A bag holds five red and four blue balls.",
                    "Draw one ball and put it back.",
                    "Find the chance of two reds in two draws.",
                ),
                (
                    "Consider the data set 3, 4, 5, 8, 10.",
                    "Calculate the mean and median.",
                    "Which changes if 10 becomes 20?",
                ),
            ]
            for j, line in enumerate((*questions[number - 1], "Show your reasoning.")):
                draw.text((x, y + 80 + j * 50), line, font=normal, fill="black")
    image.save(path)
    return anchors


def run():
    with TemporaryDirectory() as d:
        folder = Path(d)
        for columns in (1, 2):
            path = folder / "sheet.png"
            expected = fixture(path, columns)
            out = folder / str(columns)
            inspect_pdf(path, 1, "eng", out, columns=True)
            reading = json.loads((out / "layout.json").read_text(encoding="utf8"))[
                "reading"
            ]
            actual = reading["regions"]
            matches = sum(
                any(
                    r["label"] == label
                    and abs(r["anchor"][0] - x) < 25
                    and abs(r["anchor"][1] - y) < 25
                    for r in actual
                )
                for label, x, y in expected
            )
            print(
                columns,
                "columns",
                len(expected),
                "anchors",
                len(actual),
                "candidates",
                matches,
                "matched",
            )
            if (
                matches != len(expected)
                or len(actual) != matches
                or [r["label"] for r in actual] != [q[0] for q in expected]
            ):
                raise ValueError("anchor or ordering mismatch")


if __name__ == "__main__":
    run()

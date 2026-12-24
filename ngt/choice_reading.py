"""Optional local glyph comparison for isolated integer choices. Review only."""

import re
from functools import lru_cache

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat


def normalize(mask):
    box = mask.getbbox()
    if not box:
        return None
    return mask.crop(box).resize((28, 36), Image.Resampling.BILINEAR)


@lru_cache(maxsize=1)
def templates():
    samples = []
    for face in ("NotoSerifCJK", "NotoSansCJK"):
        for size in (32, 40, 48):
            try:
                font = ImageFont.truetype(f"{face}-Regular.ttc", size, index=1)
            except OSError:
                continue
            for char in "①②③④⑤⑥⑦⑧⑨⑩0123456789":
                glyph = Image.new("L", (80, 80))
                ImageDraw.Draw(glyph).text(
                    (4, 4), char, fill=255, font=font, anchor="lt"
                )
                template = normalize(glyph.point(lambda p: 255 if p > 85 else 0))
                if template:
                    samples.append((char, template))
    return samples


def recognize(mask):
    target = normalize(mask)
    if not target:
        return None
    scores = {}
    for char, sample in templates():
        error = ImageStat.Stat(ImageChops.difference(target, sample)).mean[0] / 255
        scores[char] = min(error, scores.get(char, 1))
    ranked = sorted((v, k) for k, v in scores.items())
    if len(ranked) < 2 or ranked[0][0] > 0.16 or ranked[1][0] - ranked[0][0] < 0.025:
        return None
    return ranked[0][1]


def inspect_row(image, box):
    x, y, w, h = box
    if not (16 <= h <= 100 and 7 * h < w < 32 * h):
        return None
    mask = (
        image.crop((x, y, x + w, y + h))
        .convert("L")
        .point(lambda p: 255 if p < 170 else 0)
    )
    runs = list(re.finditer("1+", "".join(map(str, mask.getprojection()[0]))))
    if not 10 <= len(runs) <= 25:
        return None
    text = ""
    for run in runs:
        part = mask.crop((run.start(), 0, run.end(), h))
        symbol = recognize(part)
        if not symbol:
            return None
        text += symbol
    if re.fullmatch("".join(c + r"[0-9]{1,4}" for c in "①②③④⑤"), text):
        return text
    return None


def annotate(image, reading):
    for row in reading["lines"][:120]:
        candidate = inspect_row(image, row["box"])
        if candidate:
            row["choice_candidate"] = candidate

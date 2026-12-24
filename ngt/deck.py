"""Anki text import with explicit plain-text fields and page references."""

import csv
from io import StringIO

from .study import Card


def export(cards: list[Card]) -> bytes:
    if not cards:
        raise ValueError("no cards")
    buf = StringIO(newline="")
    buf.write("#separator:tab\n#html:false\n#columns:Front\tBack\n")
    writer = csv.writer(buf, delimiter="\t", lineterminator="\n")
    seen = set()
    for card in cards:
        front = f"[{card.page}] {card.prompt}"
        # Anki uses the first field to identify existing notes. Avoid losing
        # answers when different words yield the same cloze prompt.
        if front in seen:
            raise ValueError("중복 문제 · narrow the range or change level")
        seen.add(front)
        writer.writerow((front, f"[{card.page}] {card.answer} — {card.quote}"))
    return buf.getvalue().encode("utf-8")

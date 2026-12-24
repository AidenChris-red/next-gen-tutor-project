"""Geometry-only reading order and tentative exercise anchors for OCR review."""

import csv
import io
import re
from collections import defaultdict
from statistics import median


def words(tsv):
    tokens = []
    for row in csv.DictReader(
        io.StringIO(tsv.decode()), delimiter="\t", quoting=csv.QUOTE_NONE
    ):
        if row["level"] != "5" or not row["text"]:
            continue
        tokens.append(
            {
                "line": tuple(row[k] for k in ("block_num", "par_num", "line_num")),
                "box": [int(row[k]) for k in ("left", "top", "width", "height")],
                "confidence": float(row["conf"]),
                "text": row["text"],
            }
        )
    return tokens


def gutter(tokens, width, height):
    """Choose a persistent central gap with enough body lines on each side."""
    body = [t for t in tokens if height * 0.08 < t["box"][1] < height * 0.92]
    if len(body) < 12:
        return None
    # Count word rectangles touching a narrow vertical strip. Penalize
    # splitting continuous text and prefer central whitespace on ties.
    margin = max(2, width // 80)

    def score(mid):
        hits = sum(
            x - margin < mid < x + w + margin for x, _, w, _ in (t["box"] for t in body)
        )
        return hits, abs(width / 2 - mid), mid

    hits, _, mid = min(score(i * width // 100) for i in range(39, 62))
    if hits > len(body) * 0.035:
        return None
    # A repeated line of options can leave a central gap on a single-column page.
    if (
        max(t["box"][0] + t["box"][2] for t in body) < mid + 0.2 * width
        or min(t["box"][0] for t in body) > mid - 0.2 * width
    ):
        return None
    sides = [set(), set()]
    for t in body:
        x, y, w, _ = t["box"]
        if x < mid < x + w:
            continue
        sides[int(x >= mid)].add(y // max(1, height // 60))
    if len(sides[0] & sides[1]) < 3:
        return None
    return mid


def analyze(tokens, width, height):
    """Return original token indices. Never infer unread digits or fill gaps."""
    mid = gutter(tokens, width, height)
    grouped = defaultdict(list)
    for i, t in enumerate(tokens):
        grouped[tuple(t["line"])].append(i)
    rows = []
    spanning = 0
    segments = []
    for ids in grouped.values():
        if mid:
            lhs = [i for i in ids if tokens[i]["box"][0] < mid]
            rhs = [i for i in ids if tokens[i]["box"][0] >= mid]
            if lhs and rhs:
                gap = min(tokens[i]["box"][0] for i in rhs) - max(
                    tokens[i]["box"][0] + tokens[i]["box"][2] for i in lhs
                )
                y = min(tokens[i]["box"][1] for i in ids)
                if gap >= width * 0.04 and 0.08 * height < y < 0.95 * height:
                    segments.extend((lhs, rhs))
                    continue
        segments.append(ids)
    for ids in segments:
        ids.sort(key=lambda i: tokens[i]["box"][0])
        boxes = [tokens[i]["box"] for i in ids]
        left = min(b[0] for b in boxes)
        right = max(b[0] + b[2] for b in boxes)
        top = min(b[1] for b in boxes)
        bottom = max(b[1] + b[3] for b in boxes)
        if mid and left < mid < right:
            # Keep shared headers and ambiguous lines intact and outside questions.
            column = -1 if top < height * 0.1 else 2
            spanning += 1
        else:
            column = int(bool(mid and left >= mid))
        rows.append(
            {
                "column": column,
                "box": [left, top, right - left, bottom - top],
                "words": ids,
            }
        )
    rows.sort(key=lambda r: (r["column"], r["box"][1], r["box"][0]))
    regions = []
    for c in range(2 if mid else 1):
        indices = [
            i
            for i, r in enumerate(rows)
            if r["column"] == c and 0.04 * height <= r["box"][1] < 0.95 * height
        ]
        if not indices:
            continue
        typical = median(rows[i]["box"][3] for i in indices)
        start = mid if c else 0
        end = width if c or not mid else mid
        # Estimate the left margin from repeated line starts, not sheet edges.
        starts = sorted(rows[i]["box"][0] for i in indices)
        anchor = starts[len(starts) // 5]
        # A run of increasing isolated labels is stronger evidence than size alone.
        isolated = {}
        for idx in indices:
            row = rows[idx]
            token = tokens[row["words"][0]]
            if (
                len(row["words"]) == 1
                and abs(row["box"][0] - anchor) < 0.04 * (end - start)
                and token["text"].isascii()
                and token["text"].isdigit()
                and 1 <= len(token["text"]) <= 4
                and row["box"][3] >= typical
            ):
                isolated[idx] = int(token["text"])
        ordered = list(isolated)
        runs = set()
        for a, b, d in zip(ordered, ordered[1:], ordered[2:]):
            if isolated[a] + 2 == isolated[b] + 1 == isolated[d]:
                runs.update((a, b, d))
        candidates = []
        for pos, i in enumerate(indices):
            line = rows[i]
            x, y, w, h = line["box"]
            first = tokens[line["words"][0]]
            label = re.fullmatch(r"(?:Q\.?|문제)?([0-9]{1,4})([.)．:]?)", first["text"])
            if not label or not int(label[1]) or abs(x - anchor) > 0.09 * (end - start):
                continue
            large = first["box"][3] >= typical * 1.25
            explicit = bool(label[2] or first["text"].startswith(("Q", "문제")))
            if not (explicit or large or i in runs):
                continue
            if not large and first["box"][3] < typical * 0.7:
                continue
            following = indices[pos + 1 : pos + 5]
            body = any(
                0 < rows[j]["box"][1] - y < max(6 * typical, 2 * h)
                and rows[j]["box"][2] > 0.12 * (end - start)
                for j in following
            )
            if not body and w < 0.18 * (end - start):
                continue
            if not explicit and not body:
                continue
            candidates.append((i, label[1], first))
        for j, (i, label, first) in enumerate(candidates):
            stop = candidates[j + 1][0] if j + 1 < len(candidates) else indices[-1] + 1
            lines = [k for k in range(i, stop) if rows[k]["box"][1] < height * 0.95]
            y = rows[i]["box"][1]
            bottom = max(rows[k]["box"][1] + rows[k]["box"][3] for k in lines)
            regions.append(
                {
                    "column": c,
                    "label": label,
                    "anchor": first["box"],
                    "box": [start, y, end - start, bottom - y],
                    "lines": lines,
                    "status": "review",
                    "low_confidence": sum(
                        tokens[n]["confidence"] < 80
                        for k in lines
                        for n in rows[k]["words"]
                    ),
                }
            )
    return {
        "gutter": mid,
        "lines": rows,
        "regions": regions,
        "shared_or_ambiguous_lines": spanning,
        "status": "unverified",
    }


def compare_readings(reading, tokens, baseline):
    """Project the single-block pass onto column regions. Agreement is not proof."""
    for region in reading["regions"]:
        x, y, width, height = region["box"]
        rows = [reading["lines"][i] for i in region["lines"]]
        other = []
        crosses = False
        for word in baseline:
            a, b, w, h = word["box"]
            if y <= b + h / 2 < y + height and a < x + width and a + w > x:
                crosses |= a < x or a + w > x + width
                other.append(word)

        def compact(words):
            return "".join("".join(t["text"].split()) for t in words)

        reference = compact(other)
        target = "".join(
            row.get("choice_candidate") or compact(tokens[i] for i in row["words"])
            for row in rows
        )
        region["comparison"] = (
            "boundary"
            if crosses
            else "missing"
            if not reference
            else "different"
            if reference != target
            else "agree"
        )
        region["status"] = "review"
        region["baseline_low"] = sum(t["confidence"] < 80 for t in other)
        region["choices"] = re.findall("[①-⑤]", target)
        region["conditions"] = re.findall(r"\([가나다라마]\)|<보기>", target)

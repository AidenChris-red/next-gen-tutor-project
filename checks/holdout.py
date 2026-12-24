"""Read only frozen predictions and separately obtained official key PDFs."""

import argparse
import csv
import hashlib
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def answers(key):
    if key.is_symlink() or not key.is_file() or key.stat().st_size > 1024**2:
        raise ValueError("key PDF required")
    data = key.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    text = subprocess.run(
        ["pdftotext", "-layout", "-", "-"],
        input=data,
        capture_output=True,
        check=True,
        timeout=5,
    ).stdout.decode()
    table = {}
    for row in text.splitlines():
        cells = row.split()
        if len(cells) not in (9, 12) or not cells[0].isdigit():
            continue
        for col in range(6, len(cells), 3):
            label, value, points = cells[col : col + 3]
            if label.isdigit() and 22 <= int(label) <= 30:
                if label in table or not value.isdigit() or points not in ("3", "4"):
                    raise ValueError("ambiguous key")
                table[label] = int(value)
    if len(table) != 9:
        raise ValueError("incomplete key")
    return digest, table


def load(path):
    with path.open(encoding="utf8") as stream:
        return list(csv.DictReader(stream))


def evaluate(rows, keys):
    predicted = defaultdict(list)
    if {r["sha256"] for r in rows} != keys.keys():
        raise ValueError("paper mismatch")
    for row in rows:
        if row["item"] in keys[row["sha256"]]:
            predicted[row["sha256"], row["item"]].append(row)
    counts = Counter()
    for digest, key in keys.items():
        for label, ref in key.items():
            options = predicted[digest, label]
            counts["total"] += 1
            if len(options) != 1 or not re.fullmatch(
                r"[+-]?[0-9]{1,12}", options[0]["prediction"]
            ):
                counts["unsolved"] += 1
                continue
            row = options[0]
            checked = row["status"] == "Checked normalized expression"
            wrong = int(row["prediction"]) != ref
            counts["attempted"] += 1
            counts["correct"] += int(not wrong)
            counts["wrong"] += int(wrong)
            counts["checked"] += int(checked)
            counts["wrong_checked"] += int(checked and wrong)
    return dict(counts)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("key_directory", type=Path)
    args = parser.parse_args()
    for group in ("september", "second"):
        keys = {}
        for row in load(DOCS / "key-manifest.csv"):
            if row["group"] != group:
                continue
            digest, table = answers(args.key_directory / row["file"])
            if digest != row["key_sha256"]:
                raise ValueError("key mismatch")
            keys[row["paper_sha256"]] = table
        if len(keys) != (2 if group == "september" else 4):
            raise ValueError("missing manifest rows")
        for stage in ("before", "after", "retest"):
            path = DOCS / f"{group}-{stage}.csv"
            if path.exists():
                print(path.name, evaluate(load(path), keys))

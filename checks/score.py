"""Score frozen CSVs separately from the tutor. Unknown mappings require review."""

import argparse
import csv
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def read(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def score(group, path):
    refs = [row for row in read(DOCS / "evaluation.csv") if row["group"] == group]
    entries = defaultdict(list)
    papers = set()
    for row in read(path):
        papers.add(row["sha256"])
        if row["item"]:
            entries[row["sha256"], row["item"]].append(row)
    if {r["sha256"] for r in refs} != papers:
        raise ValueError("Missing or different paper")
    result = Counter()
    for ref in refs:
        answers = entries.pop((ref["sha256"], ref["label"]), [])
        if len({r["prediction"] for r in answers}) != 1:
            result["unsolved"] += 1
            continue
        if ref["criterion"] == "partial":
            result["partial"] += 1
            continue
        actual = answers[0]["prediction"]
        expected = ref["reference"]
        if not expected:
            raise ValueError("Reference needed for " + ref["paper"] + " " + ref["item"])
        match = actual == expected
        if ref["criterion"] == "approx":
            match = abs(Decimal(actual) - Decimal(expected)) <= Decimal("0.0005")
        result["correct" if match else "wrong"] += 1
        if not match and any(
            r["status"]
            in {
                "Checked normalized expression",
                "Factored form checked",
                "Inverse conversion",
                "Total checked",
            }
            or "discriminant checked" in r["status"]
            for r in answers
        ):
            result["wrong_checked"] += 1
    if entries:
        raise ValueError("Review new labels before scoring")
    n = len(refs)
    print(
        group,
        n,
        dict(result),
        f"accuracy {result['correct'] / n:.2%}",
        f"incomplete {(result['unsolved'] + result['partial']) / n:.2%}",
        "checked among errors",
        result["wrong_checked"] / result["wrong"] if result["wrong"] else "N/A",
    )
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for group in ("dev", "blind"):
        p.add_argument(
            "--" + group, type=Path, default=DOCS / (group + "-predictions.csv")
        )
    for group, path in vars(p.parse_args()).items():
        score(group, path)

"""Separate question-only triage and offline scoring for the frozen reading protocol."""

import argparse
import hashlib
from collections import Counter
from pathlib import Path

from .holdout import DOCS, answers, evaluate, load

GROUPS = {"development": ("jun21", "sep20"), "reserved": ("jun20", "sep19", "jun19")}


def papers(directory, group):
    for name in GROUPS[group]:
        for suffix in ("ga", "na"):
            yield directory / (name + suffix + ".pdf")


def triage(paths):
    from ngt import exam, material, problem

    counts = Counter()
    for path in paths:
        try:
            pages = material.read(path)
        except (OSError, ValueError):
            counts["detection"] += 9
            continue
        solutions = Counter(
            label for _, label, _ in exam.analyze(dict(enumerate(pages, 1)))
        )
        matches = [m for page in pages for m in exam.NUMBERED.finditer(page)]
        for label in map(str, range(22, 31)):
            stems = [m[2] for m in matches if m[1] == label]
            if len(stems) != 1:
                counts["detection"] += 1
            elif solutions[label] == 1:
                counts["candidate"] += 1
            elif "�" in stems[0]:
                counts["unmapped_glyph"] += 1
            else:
                task = problem.structure(stems[0])
                if task.hold:
                    counts[
                        "unmapped_relation"
                        if task.hold == "unmapped clauses"
                        else "ambiguous_input"
                    ] += 1
                else:
                    try:
                        problem.compute(task)
                    except ValueError:
                        counts["solver_or_check"] += 1
                    else:
                        counts["boundary_or_duplicate"] += 1
    return dict(counts)


def score(paths, csv):
    expected = {
        row["paper_sha256"]: row["key_sha256"]
        for row in load(DOCS / "key-manifest.csv")
        if row["group"] == "second"
    }
    for line in (DOCS / "reading-pairs.txt").read_text(encoding="ascii").splitlines():
        _, paper, key = line.split()
        expected[paper] = key
    keys = {}
    for path in paths:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest in keys:
            raise ValueError("duplicate paper")
        key_hash, table = answers(path.with_name(path.stem + "key.pdf"))
        if expected.get(digest) != key_hash:
            raise ValueError("unknown paper/key pair")
        keys[digest] = table
        print(path.stem, digest, key_hash)
    return evaluate(load(csv), keys)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument(
        "--score", type=Path, help="Frozen predictions. Only this mode opens keys."
    )
    args = parser.parse_args()
    paths = papers(args.directory, args.group)
    print(score(paths, args.score) if args.score else triage(paths))

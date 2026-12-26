"""An input-only prediction pass, independent scoring pass and fixed denominator."""

import argparse
import csv
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

GROUPS = {
    "dev": ("jun21", "sep20"),
    "reg": ("jun20", "sep19", "jun19"),
    "blind": ("sep18", "jun18", "sep17"),
    "csat": ("csat17", "csat18", "csat19"),
}
FIELDS = (
    "paper",
    "digest",
    "item",
    "found",
    "structured",
    "prediction",
    "checked",
    "outcome",
)


def names(group):
    return [base + track for base in GROUPS[group] for track in ("ga", "na")]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def predict(path):
    from ngt import exam, material, problem

    try:
        pages = dict(enumerate(material.read(path), 1))
    except ValueError:
        pages = {}
    stems = defaultdict(list)
    solutions = defaultdict(list)
    for page, text in pages.items():
        for match in exam.NUMBERED.finditer(text):
            stems[match[1]].append((page, match))
    for _, label, solution in exam.analyze(pages, "en"):
        solutions[label].append(solution)
    for item in range(22, 31):
        k = str(item)
        found = len(stems[k]) == 1
        structured = 0
        reason = "boundary"
        if found:
            page, m = stems[k][0]
            task = problem.structure(m[2], page, m.start(2))
            structured = int(not task.hold)
            if "�" in m[2]:
                reason = "glyph"
            elif task.hold:
                reason = (
                    "interpretation" if task.hold == "unmapped clauses" else "ambiguous"
                )
            else:
                try:
                    problem.compute(task)
                except ValueError as exc:
                    reason = (
                        "verification"
                        if type(exc).__name__ == "VerificationError"
                        else "solver"
                    )
                else:
                    reason = "outside_context"
        answer = ""
        checked = 0
        if len(solutions[k]) == 1:
            sol = solutions[k][0]
            if re.fullmatch(r"[+-]?[0-9]{1,12}", sol.value):
                answer = sol.value
                checked = int(sol.status == "Checked normalized expression")
                reason = "attempt"
            else:
                reason = "format"
        elif solutions[k]:
            reason = "multiple"
        yield k, int(found), structured, answer, checked, reason


def freeze(directory, group, output):
    # Write only aggregate diagnostics by label, never material or model prompts.
    with output.open("x", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        for name in names(group):
            path = directory / (name + ".pdf")
            sha = digest(path)
            for row in predict(path):
                writer.writerow((name, sha, *row))
    print(digest(output))


def validate(rows, group):
    expected = {(n, str(i)) for n in names(group) for i in range(22, 31)}
    if (
        len(rows) != len(expected)
        or {(r["paper"], r["item"]) for r in rows} != expected
    ):
        raise ValueError("missing or duplicate item")
    for r in rows:
        if (
            r["outcome"]
            not in (
                "attempt",
                "format",
                "verification",
                "solver",
                "multiple",
                "boundary",
                "outside_context",
                "ambiguous",
                "interpretation",
                "glyph",
            )
            or r["structured"] > r["found"]
        ):
            raise ValueError("bad outcome")
        if (
            r["found"] not in ("0", "1")
            or r["structured"] not in ("0", "1")
            or r["checked"] not in ("0", "1")
            or not re.fullmatch("[a-f0-9]{64}", r["digest"])
        ):
            raise ValueError("malformed metadata")
        if r["prediction"]:
            if (
                not re.fullmatch(r"[+-]?[0-9]{1,12}", r["prediction"])
                or r["outcome"] != "attempt"
            ):
                raise ValueError("malformed prediction")
        elif r["outcome"] == "attempt" or r["checked"] == "1":
            raise ValueError("missing prediction")


def metrics(rows, keys):
    stats = Counter(total=len(rows))
    for row in rows:
        for key in ("found", "structured", "checked"):
            stats[key] += int(row[key])
        stats[row["outcome"]] += 1
        if not row["prediction"]:
            stats["held"] += 1
            continue
        correct = int(row["prediction"]) == keys[row["paper"]][row["item"]]
        stats["correct" if correct else "wrong"] += 1
        stats["wrong_checked"] += int(not correct and row["checked"] == "1")
    for name, count, denom in (
        ("detection_rate", "found", "total"),
        ("structure_rate", "structured", "total"),
        ("attempt_rate", "attempt", "total"),
        ("accuracy", "correct", "total"),
        ("attempt_accuracy", "correct", "attempt"),
        ("error_rate", "wrong", "total"),
        ("hold_rate", "held", "total"),
        ("wrong_among_checked", "wrong_checked", "checked"),
    ):
        stats[name] = round(stats[count] / stats[denom], 5) if stats[denom] else None
    return dict(stats)


def csat_answers(path, track):
    """Only score the uniquely labelled odd track, never assume page order."""
    import subprocess

    data = path.read_bytes()
    if not data.startswith(b"%PDF-") or len(data) > 2**20:
        raise ValueError("key file")
    raw = subprocess.run(
        ["pdftotext", "-layout", "-", "-"],
        input=data,
        capture_output=True,
        check=True,
        timeout=6,
    ).stdout.decode()
    title = f"({'가' if track == 'ga' else '나'}형)과목(홀수)형"
    pages = [p for p in raw.split("\f") if title in "".join(p.split())]
    if len(pages) != 1:
        raise ValueError("ambiguous track")
    table = {}
    for line in pages[0].splitlines():
        cols = line.split()
        if len(cols) not in (9, 12) or not cols[0].isdigit():
            continue
        for col in range(6, len(cols), 3):
            k, v, weight = cols[col : col + 3]
            if k.isdigit() and 22 <= int(k) <= 30:
                if k in table or not v.isdigit() or weight not in ("3", "4"):
                    raise ValueError("ambiguous key")
                table[k] = int(v)
    if len(table) != 9:
        raise ValueError("missing key")
    return digest(path), table


def score(directory, group, output):
    from checks.holdout import answers

    with output.open(encoding="utf8") as f:
        rows = list(csv.DictReader(f))
    validate(rows, group)
    docs = Path(__file__).resolve().parents[1] / "docs"
    pairs = {}
    for file in ("reading-pairs.txt", "pairs31.txt", "csat31-pairs.txt"):
        for line in (docs / file).read_text().splitlines():
            name, paper, key = line.split()
            pairs[name] = (paper, key)
    with (docs / "key-manifest.csv").open() as manifest:
        for row in csv.DictReader(manifest):
            if row["group"] == "second":
                pairs[row["file"].removesuffix("key.pdf")] = (
                    row["paper_sha256"],
                    row["key_sha256"],
                )
    keys = {}
    seen = set()
    for name in names(group):
        sha = digest(directory / (name + ".pdf"))
        if sha in seen or any(r["digest"] != sha for r in rows if r["paper"] == name):
            raise ValueError("paper mismatch")
        seen.add(sha)
        if group == "csat":
            key_sha, keys[name] = csat_answers(
                directory / (name[:-2] + "key.pdf"), name[-2:]
            )
        else:
            key_sha, keys[name] = answers(directory / (name + "key.pdf"))
        if pairs.get(name) != (sha, key_sha):
            raise ValueError("unregistered paper or key")
        print(name, sha, key_sha)
    print(metrics(rows, keys))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["freeze", "score"])
    parser.add_argument("group", choices=GROUPS)
    parser.add_argument("directory", type=Path)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    (freeze if args.action == "freeze" else score)(args.directory, args.group, args.csv)

"""Run the exam reader on a directory of lawfully obtained question PDFs.

Include only question sheets. No key is consumed. Emit a content hash and
predictions to stdout without storing question text or learner data.
"""

import argparse
import csv
import hashlib
import sys
from pathlib import Path

from ngt import exam, material


def benchmark(paths):
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["sha256", "pages", "page", "item", "prediction", "status"])
    for path in paths:
        try:
            pages = material.read(path)
        except (OSError, ValueError):
            print(f"{path.name}: unreadable", file=sys.stderr)
            writer.writerow(["", 0, "", "", "", "unreadable"])
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        print(f"{path.name}: {digest[:12]}", file=sys.stderr)
        results = list(exam.analyze(dict(enumerate(pages, 1)), "en"))
        if not results:
            writer.writerow([digest, len(pages), "", "", "", "no match"])
        for number, label, solution in results:
            writer.writerow(
                [digest, len(pages), number, label, solution.value, solution.status]
            )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    benchmark(parser.parse_args().files)

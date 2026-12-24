"""Rebuild the original typesetting fixture with the actual export pipelines."""

from pathlib import Path

from ngt.render import render

if __name__ == "__main__":
    for role in ("student", "teacher"):
        file = Path("examples/typography") / (role + ".txt")
        lines = file.read_text(encoding="utf-8").splitlines()
        for fmt in ("docx", "pdf"):
            file.with_suffix("." + fmt).write_bytes(render(lines, fmt, role=role))

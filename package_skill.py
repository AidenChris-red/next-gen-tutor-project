import argparse
import re
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parent
FILES = {
    "SKILL.md": "skill/SKILL.md",
    "scripts/check.py": "ngt/stem.py",
    "scripts/diagnose.py": "ngt/diagnosis.py",
    "LICENSE": "LICENSE",
    **{
        "references/" + n + ".md": "skill/references/" + n + ".md"
        for n in ("sample", "checks", "tools")
    },
}


def build(path, *, check=False):
    entries = {k: (ROOT / v).read_bytes() for k, v in FILES.items()}
    for k, b in entries.items():
        if len(b) > 20000 or re.search(
            r"(?i)(?:sk-[A-Za-z0-9_-]{18,}|gh[pousr]_|github_pat_|PRIVATE KEY|bearer\s+\S+|[\w.-]+@[\w.-]+\.\w+|\x00)",
            b.decode(),
        ):
            raise ValueError(k)
    if not entries["SKILL.md"].startswith(b"---\nname: next-gen-tutor\ndescription: "):
        raise ValueError("frontmatter")
    if not check:
        with ZipFile(path, "w", ZIP_DEFLATED) as z:
            for k, b in entries.items():
                z.writestr(ZipInfo(k), b, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as z:
        if (
            len(z.namelist()) != len(entries)
            or z.testzip()
            or {k: z.read(k) for k in z.namelist()} != entries
        ):
            raise ValueError("ZIP")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Build or verify the Agensi skill")
    parser.add_argument(
        "--check", action="store_true", help="verify without changing files"
    )
    build(ROOT / "next-gen-tutor.zip", check=parser.parse_args().check)

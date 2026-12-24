"""Check a model's proposed translation without granting it access to tools."""

import json
from pathlib import Path

from . import material, stem


def review(source, pages, file, lang):
    path = Path(file)
    if not path.is_file() or path.is_symlink() or path.suffix.lower() != ".json":
        raise ValueError("local JSON file required")
    with path.open("rb") as stream:
        raw = stream.read(8193)
    if len(raw) > 8192:
        raise ValueError("8 KiB limit")
    try:
        record = json.loads(raw.decode("utf-8-sig"))
    except RecursionError as exc:
        raise ValueError("invalid JSON") from exc
    if not isinstance(record, dict) or set(record) != {
        "page",
        "quote",
        "problem",
        "answer",
    }:
        raise ValueError("expected page, quote, problem, answer")
    page = record["page"]
    if type(page) is not int or not all(
        isinstance(record[k], str) and record[k].strip() and record[k].isprintable()
        for k in ("quote", "problem", "answer")
    ):
        raise ValueError("invalid proposal")
    selected = material.scope(material.read(source), pages)
    if page not in selected or record["quote"] not in selected[page]:
        raise ValueError("범위 내 원문 불일치 / source not found in scope")
    steps = stem.solve(record["problem"], lang=lang, answer=record["answer"])
    return [
        "후보 검토" if lang == "ko" else "Proposal review",
        f"[{page}] {record['quote']}",
        "원문 문자열 일치 · 수식 변환과 가정은 미검증"
        if lang == "ko"
        else "Literal quote matched. Translation and assumptions unverified.",
        record["problem"],
        *steps.splitlines(),
    ]

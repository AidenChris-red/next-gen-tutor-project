from argparse import ArgumentParser
from pathlib import Path

from . import deck, lesson, material, practice, stem, study
from .history import History
from .render import render


def main():
    p = ArgumentParser(prog="python -m ngt")
    sub = p.add_subparsers(dest="command", required=True)
    inspect = sub.add_parser("inspect")
    inspect.add_argument("source")
    inspect.add_argument("--page", type=int, required=True)
    inspect.add_argument("--item", type=int)
    inspect.add_argument(
        "--coordinates",
        action="store_true",
        help="Review a two-column Korean PDF page locally, including original word boxes",
    )
    inspect.add_argument("--model")
    inspect.add_argument("--confirm-offline-rights-zero-cost", action="store_true")
    inspect.add_argument("--lang", choices=["ko", "en"], default="ko")
    review = sub.add_parser("proposal")
    review.add_argument("source")
    review.add_argument("file")
    review.add_argument("--pages", required=True)
    review.add_argument("--lang", choices=["ko", "en"], default="ko")
    audit = sub.add_parser("audit-scan", help="OCR statistics only, no files saved")
    audit.add_argument("file")
    audit.add_argument("--pages", required=True)
    audit.add_argument("--ocr", choices=["eng", "kor", "kor+eng"], default="eng")
    scan = sub.add_parser("scan")
    scan.add_argument("file")
    scan.add_argument("--page", type=int, required=True)
    scan.add_argument("--ocr", choices=["eng", "kor", "kor+eng"], default="eng")
    for reader in (audit, scan):
        reader.add_argument(
            "--columns",
            action="store_true",
            help="Analyze column order and tentative exercise starts",
        )
    scan.add_argument("--out", type=Path, required=True)
    for cmd in (
        "deck",
        "study",
        "coach",
        "lookup",
        "worked",
        "exam",
        "solve",
        "practice",
        "train",
        "history",
        "web",
    ):
        a = sub.add_parser(cmd)
        if cmd == "web":
            continue
        a.add_argument("--lang", choices=["ko", "en"], default="ko")
        if cmd not in ("lookup", "history", "exam"):
            a.add_argument("--level", choices=stem.LEVELS, default="beginner")
        if cmd in ("deck", "study", "coach", "practice", "worked", "exam", "lookup"):
            a.add_argument("--count", type=int, default=6)
        if cmd == "deck":
            a.add_argument("--out", type=Path, required=True)
        elif cmd not in ("train", "coach"):
            a.add_argument("--out", type=Path)
            a.add_argument("--format", choices=["md", "pdf", "docx"], default="md")
        if cmd in ("deck", "study", "coach", "worked", "exam", "lookup"):
            a.add_argument("file")
            a.add_argument("--pages", default="all")
        if cmd == "lookup":
            a.add_argument("query")
        if cmd in ("deck", "study", "coach"):
            a.add_argument("--focus", default="")
            a.add_argument("--review", action="store_true")
        if cmd == "coach":
            a.add_argument(
                "--due",
                action="store_true",
                help="only previously attempted cards due today",
            )
        if cmd == "study":
            a.add_argument("--mode", choices=["quiz", "notes", "exam"], default="quiz")
        if cmd in ("coach", "train"):
            a.add_argument(
                "--save",
                action="store_true",
                help="동의 후 로컬 기록 / consent to local progress storage",
            )
        if cmd == "solve":
            a.add_argument("problem")
            a.add_argument("--hint", action="store_true")
            a.add_argument("--answer")
        if cmd in ("practice", "train"):
            a.add_argument("model", choices=stem.MODELS)
        if cmd == "history":
            a.add_argument("action", choices=["show", "delete"])
    args = p.parse_args()
    try:
        run(args)
    except (ValueError, OSError, EOFError) as e:
        p.error(str(e))


def run(a):
    if a.command == "inspect":
        import json
        from dataclasses import asdict

        from . import problem, proposal

        if a.coordinates:
            if a.model or a.item is not None:
                raise ValueError("coordinates require page-only local review")
            print(
                json.dumps(material.coordinates(a.source, a.page), ensure_ascii=False)
            )
            return
        text = material.scope(material.read(a.source), str(a.page))[a.page]
        offset = 0
        if a.item is not None:
            import re

            labels = list(re.finditer(r"(?m)^[ \t]*(\d{1,3})\.\s+", text))
            indices = [i for i, m in enumerate(labels) if int(m[1]) == a.item]
            if len(indices) != 1:
                raise ValueError("ambiguous or missing item")
            i = indices[0]
            offset = labels[i].end()
            text = re.sub(
                r"\[\s*\d+\s*점\s*\]\s*$",
                "",
                text[offset : labels[i + 1].start() if i + 1 < len(labels) else None],
            ).rstrip()
            if labels[0].start() != 0:
                raise ValueError("check shared context")
        task = problem.structure(text, a.page, offset)
        if not task.hold and not a.model:
            try:
                result, steps = problem.compute(task, a.lang)
            except ValueError as exc:
                print(
                    json.dumps(
                        {**asdict(task), "hold": str(exc) or "review"},
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                return
        print(json.dumps(asdict(task), ensure_ascii=False, indent=2))
        if a.model:
            print(
                *proposal.generate(
                    task,
                    proposal.Ollama(a.model),
                    a.confirm_offline_rights_zero_cost,
                    a.lang,
                ),
                sep="\n",
            )
        elif not task.hold:
            print(*steps, result, sep="\n")
        return
    if a.command == "proposal":
        from .proposal import review

        for line in review(a.source, a.pages, a.file, a.lang):
            print(line)
        return
    if a.command == "audit-scan":
        import json

        from .scan import audit

        print(json.dumps(audit(a.file, a.pages, a.ocr, columns=a.columns)))
        return
    if a.command == "scan":
        from .scan import inspect_pdf

        return inspect_pdf(a.file, a.page, a.ocr, a.out, columns=a.columns)
    if a.command == "web":
        from .web import serve

        return serve()
    history = History()
    stats = []
    if a.command == "solve":
        docs = {
            "solution": stem.solve(
                a.problem, a.level, a.lang, a.hint, a.answer
            ).splitlines()
        }
    elif a.command == "history":
        if a.action == "delete":
            return history.delete()
        stats = history.rows()
        docs = {
            "progress": [
                "복습 우선순위" if a.lang == "ko" else "Review priority",
                f"{sum(r[2] for r in stats)} / {sum(r[1] for r in stats)}",
            ]
        }
    elif a.command == "train":
        return practice.train(
            a.model,
            a.level,
            a.lang,
            save=(lambda k, ok: history.record(k, ok, consent=True))
            if a.save
            else None,
        )
    elif a.command == "practice":
        docs = practice.exercise(a.model, a.level, a.lang, a.count)
    elif a.command == "exam":
        from .exam import report

        docs = report(material.scope(material.read(a.file), a.pages), a.lang, a.count)
    elif a.command in ("lookup", "worked"):
        selected = material.scope(material.read(a.file), a.pages)
        docs = (
            lesson.worked(selected, a.level, a.lang, a.count)
            if a.command == "worked"
            else lesson.lookup(selected, a.query, a.lang, a.count)
        )
    else:
        selected = material.scope(material.read(a.file), a.pages)
        priority = (
            [key for key, n, h, streak in history.rows() if streak < 2]
            if a.review
            else []
        )
        if a.command in ("coach", "deck"):
            if not 1 <= a.count <= 50:
                raise ValueError("count: 1–50")
            pool = study.cards(selected, a.level, a.focus)
            if not pool:
                raise ValueError("no usable sentences")
            rank = {k: i for i, k in enumerate(priority)}
            pool.sort(key=lambda c: rank.get(c.key, len(rank)))
            if a.command == "deck":
                data = deck.export(pool[: a.count])
                a.out.mkdir(parents=True, exist_ok=True)
                path = a.out / "cards.tsv"
                with path.open("xb") as f:
                    f.write(data)
                print(path)
                return
            if a.due:
                ranks = {key: i for i, key in enumerate(history.due())}
                pool = sorted(
                    (c for c in pool if c.key in ranks), key=lambda c: ranks[c.key]
                )
                if not pool:
                    print(
                        "오늘 복습할 문항이 없습니다."
                        if a.lang == "ko"
                        else "No cards due in this selection."
                    )
                    return
            return study.coach(
                pool[: a.count],
                a.lang,
                a.level,
                save=(lambda k, ok: history.record(k, ok, consent=True))
                if a.save
                else None,
            )
        docs = study.pack(selected, a.mode, a.level, a.lang, a.count, a.focus, priority)
    if not a.out:
        for role, lines in docs.items():
            print(role, *lines, sep="\n")
        for k, n, h, s in stats:
            print(k, f"{h}/{n}", f"{h / n:.0%}", s)
        return
    a.out.mkdir(parents=True, exist_ok=True)
    outputs = {
        a.out / (role + "." + a.format): render(lines, a.format, stats, role=role)
        for role, lines in docs.items()
    }
    if any(path.exists() for path in outputs):
        raise ValueError("새 출력 폴더 필요 / choose a new output folder")
    for path, data in outputs.items():
        with path.open("xb") as f:
            f.write(data)
        print(path)


if __name__ == "__main__":
    main()

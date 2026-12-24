"""Extractive study packs. Keep the evidence alongside every task."""

import re
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from itertools import zip_longest

from .stem import LEVELS
from .terms import headword, mask_term, normalize


@dataclass(frozen=True)
class Card:
    page: int
    quote: str
    prompt: str
    answer: str

    @property
    def key(self):
        return sha256(f"{self.page}\n{self.quote}\n{self.answer}".encode()).hexdigest()[
            :20
        ]


def words(line):
    return list(re.finditer(r"[가-힣]{2,}|[a-zA-Z]{3,}|[+-]?\d+(?:\.\d+)?", line))


STOP = {
    "the",
    "and",
    "for",
    "are",
    "that",
    "from",
    "this",
    "with",
    "when",
    "into",
    "has",
    "its",
    "can",
    "between",
    "through",
    "one",
    "이다",
    "있다",
    "한다",
    "같다",
    "또는",
}


def cards(selection, level="beginner", focus=""):
    if level not in LEVELS or len(focus) > 200:
        raise ValueError("level")
    groups = []
    for page, body in selection.items():
        lines = list(
            dict.fromkeys(
                l.strip()
                for l in re.split(r"\n|(?<=[.!?])\s+", body)
                if 10 <= len(l.strip()) <= 500
                and not l.lstrip().startswith("#")
                and focus.casefold() in l.casefold()
            )
        )
        counts = Counter(m[0].lower() for line in lines for m in words(line))
        batch = []
        for line in lines:
            matches = [m for m in words(line) if m[0].lower() not in STOP]
            if len(matches) < 2:
                continue
            ranked = sorted(
                matches, key=lambda m: (counts[m[0].lower()], len(m[0])), reverse=True
            )
            chosen = ranked[0]
            term = headword(chosen[0])
            mask = mask_term(line, term)
            if mask == line or "_____" in line:
                continue
            if level == "advanced" and len(matches) >= 4:
                start, end = matches[len(matches) // 2].start(), matches[-1].end()
                term = line[start:end]
                mask = line[:start] + "_____" + line[end:]
            batch.append(Card(page, line, mask, term))
        groups.append(
            sorted(
                batch, key=lambda c: -sum(counts[m[0].lower()] for m in words(c.quote))
            )
        )
    ordered = [c for row in zip_longest(*groups) for c in row if c]
    if level == "advanced":
        return ordered
    # Prefer another marked noun when a Korean answer would repeat.
    # Keep the original sentence order and never remove a question.
    seen = set()
    for index, card in enumerate(ordered):
        if normalize(card.answer) in seen:
            for token in words(card.quote):
                term = headword(token[0])
                if term == token[0] or normalize(term) in seen or term in STOP:
                    continue
                prompt = mask_term(card.quote, term)
                if prompt != card.quote:
                    ordered[index] = Card(card.page, card.quote, prompt, term)
                    break
        seen.add(normalize(ordered[index].answer))
    return ordered


def grade(card, response, lang):
    def norm(s):
        return " ".join(normalize(s).split())

    a, b = norm(card.answer), norm(response)
    if a == b:
        return True, "일치" if lang == "ko" else "Match"
    if not b:
        msg = ("무응답 · 핵심어부터", "Blank · recall a keyword")
    elif a.lstrip("+-") == b.lstrip("+-"):
        msg = ("부호 확인", "Check sign")
    elif b in a:
        msg = ("일부 누락", "Incomplete phrase")
    elif b in norm(card.quote):
        msg = ("빈칸 위치 확인", "Check which term is missing")
    else:
        msg = (
            "원문 불일치 · 동의어는 직접 확인",
            "Text mismatch · check synonyms manually",
        )
    return False, msg[lang == "en"]


def pack(
    selection,
    mode="quiz",
    level="beginner",
    lang="ko",
    count=6,
    focus="",
    priorities=(),
):
    if (
        mode not in ("notes", "quiz", "exam")
        or lang not in ("ko", "en")
        or not 1 <= count <= 50
    ):
        raise ValueError("mode, language or count (1–50)")
    t = lambda k, e: k if lang == "ko" else e
    pool = cards(selection, level, focus)
    if not pool:
        raise ValueError("문장 없음 · 범위나 키워드를 확인하세요 / no usable sentences")
    rank = {k: i for i, k in enumerate(priorities)}
    picked = sorted(pool, key=lambda c: rank.get(c.key, len(rank)))[:count]
    header = t("범위", "Scope") + " · " + ", ".join(map(str, selection))
    missing = [str(i) for i, b in selection.items() if not b]
    if missing:
        header += t("  /  추출 실패 ", "  /  No text ") + ", ".join(missing)
    if mode == "notes":
        rows = [t("핵심 문장 · 원문 발췌", "Key sentences · extracts"), header]
        for c in sorted(picked, key=lambda c: c.page):
            rows.append(f"[{c.page}] {c.answer}  —  {c.quote}")
        return {"notes": rows}
    title = (
        t("모의고사", "Practice exam")
        if mode == "exam"
        else t("회상 퀴즈", "Recall quiz")
    )
    student = [
        title,
        header,
        t("빈칸을 원문대로 채우세요.", "Complete each gap verbatim."),
    ]
    key = [
        t("교사용 · 원문 대조", "Instructor · source comparison"),
        header,
        t("교재와의 일치만 채점합니다.", "Grades textual recall only."),
    ]
    if mode == "exam":
        student.append(
            f"{len(picked) * 2} min · {len(picked)} "
            + t("점 (각 1점)", "points (1 each)")
        )
    elif level == "beginner":
        student.append(
            t("보기", "Word bank")
            + " · "
            + " / ".join(sorted({c.answer for c in picked}))
        )
    for i, c in enumerate(picked, 1):
        ref = f"{i}. [{c.page}] "
        student.append(ref + c.prompt)
        key.append(ref + c.answer + "  —  " + c.quote)
        if mode == "exam" or level == "advanced":
            student.append(
                t(
                    "근거와 적용 조건을 설명하세요.",
                    "Explain the evidence and conditions.",
                )
                + "  ____________________"
            )
            key.append(
                t(
                    "서술 피드백 · 원문의 조건과 결론을 구별했는지 확인 (별도 점수 없음)",
                    "Feedback · check premise vs conclusion (unscored)",
                )
            )
    return {"student": student, "teacher": key}


def coach(pool, lang, level, ask=input, show=print, save=None):
    t = lambda k, e: k if lang == "ko" else e
    for card in pool:
        known = (
            ask(
                t(
                    "선수 진단 · 관련 용어나 단위를 설명할 수 있나요?",
                    "Prerequisite · can you explain the terms or units?",
                )
                + " [y/N] "
            ).lower()
            == "y"
        )
        if not known or level == "beginner":
            show(
                t(
                    "먼저 빈칸이 가리키는 대상에 밑줄을 그으세요.",
                    "First identify what the missing phrase describes.",
                )
            )
        show(f"[{card.page}] {card.quote}")
        show(
            [
                t(
                    "주어와 그 성질을 짝지으세요.",
                    "Pair the subject with its property.",
                ),
                t(
                    "조건과 결론을 나눠 보세요.",
                    "Separate conditions from conclusions.",
                ),
                t(
                    "조건을 바꾸면 어떤 반례가 생길까요?",
                    "What changes would produce a counterexample?",
                ),
            ][LEVELS.index(level)]
        )
        ok, msg = grade(card, ask(card.prompt + " > "), lang)
        show(msg + " · " + card.answer)
        if save:
            save(card.key, ok)
        if not ok:
            show(t("복습 · 문장을 재구성하세요", "Review · reconstruct the sentence"))
            again, msg = grade(
                card, ask(card.prompt + " (" + card.answer[:1] + "…) > "), lang
            )
            show(msg + " · " + card.quote)
            if save:
                save(card.key, again)

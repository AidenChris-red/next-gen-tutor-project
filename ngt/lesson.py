"""Grounded retrieval and explicit bridges to the local calculator."""

import re
from collections import Counter

from .stem import solve


def lookup(selection, query, lang, count):
    """Rank sentence spans, retaining exact quotations rather than inferred answers."""
    if not query.strip() or len(query) > 200 or not 1 <= count <= 50:
        raise ValueError("query / count")
    terms = set(re.findall(r"\w+", query.casefold())) - {
        "how",
        "what",
        "is",
        "are",
        "the",
        "to",
        "does",
        "왜",
        "무엇인가",
        "무엇인가요",
    }
    if not terms:
        raise ValueError("검색어 필요 / enter keywords")
    spans = []
    for p, body in selection.items():
        for s in re.split(r"\n|(?<=[.!?])\s+", body):
            s = s.strip()
            if not 2 <= len(s) <= 600 or s.startswith("#"):
                continue
            tokens = set(re.findall(r"\w+", s.casefold()))
            hits = {
                term
                for term in terms
                if term in tokens
                or (re.search("[가-힣]", term) and len(term) >= 2 and term in s)
            }
            if hits:
                spans.append((p, s, hits))
    if not spans:
        return {
            "evidence": [
                "범위에서 근거를 찾지 못했습니다."
                if lang == "ko"
                else "No matching evidence in scope."
            ]
        }
    freq = Counter(term for _, _, hits in spans for term in hits)
    spans.sort(key=lambda item: -sum(1 / freq[t] for t in item[2]))
    title = (
        "관련 원문 · 설명은 별도 확인"
        if lang == "ko"
        else "Matching passages · verify interpretation"
    )
    return {
        "evidence": [title] + [f"[{page}] {quote}" for page, quote, _ in spans[:count]]
    }


def worked(selection, level, lang, count):
    if not 1 <= count <= 30:
        raise ValueError("count: 1–30")
    ko = lang == "ko"
    tasks = ["교재 계산 연습" if ko else "Source problems"]
    key = [
        "풀이 · 교재 식에 계산 모델 적용"
        if ko
        else "Solutions · model applied to source equations"
    ]
    used = 0
    skipped = set()
    for page, text in selection.items():
        for line in text.splitlines():
            raw = line.strip()
            if not ("=" in raw or re.match(r"^(force|energy|voltage|power) ", raw)):
                continue
            expr = raw.replace("²", "^2").replace("−", "-") if "=" in raw else raw
            try:
                result = solve(expr, level, lang)
            except ValueError:
                skipped.add(page)
                continue
            used += 1
            item = f"{used}. [{page}] {raw}"
            tasks.append(item)
            key.extend([item, *result.splitlines()[1:]])
            if level == "beginner":
                tasks.append(solve(expr, level, lang, True).splitlines()[-1])
            if level == "advanced":
                tasks.append(
                    "독립 검산을 보이세요." if ko else "Show an independent check."
                )
            if used == count:
                break
        if used == count:
            break
    if not used:
        raise ValueError("지원 식 없음 / no supported standalone equation")
    if skipped:
        key.append(
            (
                "미검증 · 지원 밖 수식 쪽 "
                if ko
                else "Unchecked · unsupported lines on pages "
            )
            + str(sorted(set(skipped)))
        )
    return {"student": tasks, "teacher": key}

"""Small lexical rules shared by passage retrieval and recall exercises."""

import re
import unicodedata

TOKENS = re.compile(r"[가-힣]+|[a-zA-Z]+|[+-]?\d+(?:\.\d+)?")
PARTICLES = (
    "이란",
    "란",
    "에서는",
    "으로는",
    "에서",
    "으로",
    "은",
    "는",
    "이",
    "가",
    "을",
    "를",
    "의",
    "와",
    "과",
)
# A suffix alone cannot reliably distinguish nouns from inflected words.
NOUN_ENDINGS = ("길이", "높이", "넓이", "깊이", "차이", "결과", "효과", "평가", "사이")


def normalize(text: str) -> str:
    return unicodedata.normalize("NFC", text).casefold()


def headword(token: str) -> str:
    if token.endswith(NOUN_ENDINGS) or not re.fullmatch("[가-힣]+", token):
        return token
    for suffix in PARTICLES:
        if len(token) - len(suffix) >= 2 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


def keywords(text: str) -> set[str]:
    return {headword(token) for token in TOKENS.findall(normalize(text))}


def mask_term(line: str, term: str) -> str:
    """Keep spelling and suffixes intact, even when one word contains another."""

    def replace(match: re.Match[str]) -> str:
        token = match[0]
        if token == term or headword(token) == term:
            return "_____" + token[len(term) :]
        return token

    return TOKENS.sub(replace, line)

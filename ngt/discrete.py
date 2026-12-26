"""Bounded counting from a population, a size and a multiplicity condition."""

import math
import operator
from functools import cache

from .modeling import check, need, rule

NUMERALS = {
    "한": 1,
    "두": 2,
    "세": 3,
    "네": 4,
    "다섯": 5,
    "여섯": 6,
    "일곱": 7,
    "여덟": 8,
    "아홉": 9,
    "열": 10,
}
N = r"(?:[1-9][0-9]?|" + "|".join(NUMERALS) + ")"
OPS = {
    "이상": operator.ge,
    "이하": operator.le,
    "초과": operator.gt,
    "미만": operator.lt,
    "정확히": operator.eq,
}
CONDITION = rf"(?P<times>{N})(?:개|번)(?P<comparison>이상|이하|초과|미만)?"
END = r"(?P<goal>방법의수|경우의수)(?:를|을)구하(?:시오|여라)\."
GRAMMAR = [
    rule(
        "partitions",
        rf"자연수(?P<total>[1-9][0-9]?)(?:을|를)(?P<parity>홀수인|짝수인)?자연수로분할할때,?자연수(?P<part>[1-9][0-9]?)(?:이|가){CONDITION}포함되도록분할하는{END}",
        ("multiplicity",),
        "positive integers",
    ),
    rule(
        "words",
        rf"(?P<size>{N})(?:개의|가지의)?문자(?P<alphabet>[a-z](?:,[a-z]){{1,9}})(?:중에서|에서)중복을(?:허락|허용)하여(?P<length>{N})개를(?:택해|뽑아|택하여)일렬로나열할때,?문자(?P<letter>[a-z])(?:가|이){CONDITION}나오는{END}",
        ("multiplicity",),
        "ordered draws with replacement",
    ),
]


def number(raw):
    return NUMERALS[raw] if raw in NUMERALS else int(raw)


def solve(op, f, t):
    bound = number(f["times"])
    compare = OPS[f.get("comparison", "정확히")]
    if op == "words":
        n = number(f["length"])
        m = number(f["size"])
        alphabet = f["alphabet"].split(",")
        need(len(set(alphabet)) == len(alphabet) == m and f["letter"] in alphabet)
        counts = [math.comb(n, k) * (m - 1) ** (n - k) for k in range(n + 1)]
        # Last letter is either distinguished or from the other m-1 letters.
        dp = [1]
        for _ in range(n):
            dp = [(m - 1) * u + v for u, v in zip([*dp, 0], [0, *dp])]
        check(dp == counts and sum(counts) == m**n)
        strategy = t(
            "먼저 지정 문자의 위치를 고르고 남은 자리를 채웁니다.",
            "Choose the distinguished positions and fill the others.",
        )
        formula = f"C({n},k) × {m - 1}^({n}−k)"
    else:
        n = int(f["total"])
        part = int(f["part"])
        parity = f.get("parity")
        pool = [
            j for j in range(1, n + 1) if not parity or j % 2 == int(parity == "홀수인")
        ]
        # Coefficients of the generating series excluding the distinguished part.
        dp = [1] + [0] * n
        for j in pool:
            if j != part:
                for i in range(j, n + 1):
                    dp[i] += dp[i - j]
        counts = [
            dp[n - part * k] for k in range(1 + (n // part if part in pool else 0))
        ]

        @cache
        def enumerate_parts(total, last, multiplicity):
            if total == 0:
                return int(compare(multiplicity, bound))
            if last < 0:
                return 0
            j = pool[last]
            return enumerate_parts(total, last - 1, multiplicity) + (
                enumerate_parts(total - j, last, multiplicity + int(j == part))
                if total >= j
                else 0
            )

        check(
            sum(c for k, c in enumerate(counts) if compare(k, bound))
            == enumerate_parts(n, len(pool) - 1, 0)
        )
        strategy = t(
            "고정한 수를 k개 뺀 나머지를 다른 수들로 분할합니다. 순서는 세지 않습니다.",
            "Remove k distinguished parts and partition the rest without counting order.",
        )
        formula = f"{n} − {part}k"
    valid = [(k, c) for k, c in enumerate(counts) if compare(k, bound) and c]
    return str(sum(c for k, c in valid)), (
        strategy,
        formula,
        *(f"k={k} → {c}" for k, c in valid[:12]),
        t(
            "별도 점화식으로 합계를 확인했습니다.",
            "Verified the total by a separate recurrence.",
        ),
    )

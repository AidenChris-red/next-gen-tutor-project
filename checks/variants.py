"""Deterministic original exercises generated separately from the solver."""

from fractions import Fraction
from random import Random

from ngt import exam


def cases(seed):
    rng = Random(seed)
    for _ in range(20):
        n = rng.randint(1, 10)
        c = rng.randint(3, 500)
        yield (
            f"함수 f(x)=x^3-{3 * n * n}x+{c}가 x=a에서 극소일 때, a+f(a)의 값을 구하시오.",
            str(n + c - 2 * n**3),
        )
        m = rng.randint(1, 12)
        # Both lobes contribute half of m^4 in total.
        yield (
            f"두 곡선 y=x^3-{m * m}x와 y=0으로 둘러싸인 부분의 넓이를 구하시오.",
            str(Fraction(m**4, 2)),
        )
        b = rng.randint(1, 20)
        v = rng.randint(1, 60)
        yield (
            f"저항 {b} Ω과 {n} Ω을 병렬로 연결하고 {v} V를 걸었을 때, 전체 전류를 구하시오.",
            str(Fraction(v, b) + Fraction(v, n)) + " A",
        )
        yield (
            f"질량이 {b} kg인 물체의 가속도가 -{m} m/s²일 때, 알짜힘을 구하시오.",
            str(-b * m) + " N",
        )
        yield (
            f"두 벡터 u=({b},{v}), v=({n},-{m})의 내적을 구하시오.",
            str(b * n - v * m),
        )


if __name__ == "__main__":
    exercises = list(dict.fromkeys(cases(27017)))
    correct = wrong = 0
    for question, answer in exercises:
        results = list(exam.analyze({1: f"1. {question} [3점]"}))
        if len(results) == 1:
            if results[0][2].value == answer:
                correct += 1
            else:
                wrong += 1
    print(
        len(exercises),
        "distinct cases",
        correct,
        "correct",
        wrong,
        "wrong",
        len(exercises) - correct - wrong,
        "unsolved",
    )
    if correct != len(exercises):
        raise SystemExit(1)

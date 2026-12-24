"""Count terms in a disjoint residue-class recursion without enumerating indices."""

import math
import re
from collections import Counter

PATTERN = re.compile(
    r"수열\{a_n\}은a_1=(\d{1,3}),a_3=(\d{1,3})이고,모든자연수n에대하여"
    r"a_2n=a_n\+(\d{1,3}),a_4n\+3=a_4n\+1=a_n\+(\d{1,3})"
    r"를만족시킨다\.a_k=(\d{1,3})을만족시키는자연수k의개수를구하시오\."
)


def count_terms(
    first: int, third: int, even: int, odd: int, target: int
) -> tuple[int, list[int]]:
    """Count paths by value, then cross-check via binomial path multiplicities."""
    if min(first, third) < 0 or min(even, odd) <= 0 or not 0 <= target <= 120:
        raise ValueError("positive increments and target up to 120 required")
    seeds = Counter([first, third])
    counts = []
    for value in range(target + 1):
        total = seeds[value]
        if value >= even:
            total += counts[value - even]
        if value >= odd:
            total += 2 * counts[value - odd]
        counts.append(total)
    independent = 0
    for start in (first, third):
        for b in range((target - start) // odd + 1):
            a, rem = divmod(target - start - b * odd, even)
            if not rem:
                independent += math.comb(a + b, b) * 2**b
    if counts[target] != independent:
        raise ArithmeticError("inconsistent path counts")
    return independent, counts


def explain(match, lang):
    first, third, even, odd, target = map(int, match.groups())
    value, counts = count_terms(first, third, even, odd, target)
    ko = lang == "ko"
    steps = (
        "1과 3은 시작점입니다. 나머지 양의 정수는 2n, 4n+1, 4n+3 중 정확히 한 꼴이므로 중복이 없습니다."
        if ko
        else "Start at indices 1 and 3. The other indices split uniquely into 2n, 4n+1 and 4n+3 for positive n.",
        (
            "값 v가 나타나는 횟수를 C(v)라 두면 음수에서는 0입니다."
            if ko
            else "Let C(v) count indices attaining v. It is zero for negative v."
        ),
        f"C(v) = [v={first}] + [v={third}] + C(v−{even}) + 2C(v−{odd})",
        (
            "마지막 항의 2는 홀수 인덱스로 가는 두 경로의 수입니다."
            if ko
            else "The factor 2 counts the two odd children."
        ),
        ", ".join(
            f"C({i})={counts[i]}" for i in range(max(0, target - 10), target + 1)
        ),
        (
            "검산은 짝수 이동 a회, 홀수 이동 b회를 배열하는 경우를 모두 더합니다."
            if ko
            else "Cross-check by counting path orderings with a even and b odd steps."
        )
        + f"  {even}a + {odd}b = {target} − start,  Σ binom(a+b,b)·2^b = {value}",
    )
    return value, steps

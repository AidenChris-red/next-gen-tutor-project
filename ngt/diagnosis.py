"""First inequivalent transformation in a real linear or quadratic equation."""

import re

import sympy as sp

from .advanced import parse, x


def equation(line):
    if len(line) > 120 or line.count("=") != 1 or re.search(r"\d\s+\d", line):
        raise ValueError("한 줄에 방정식 하나 / one equation per line")
    line = re.sub(
        r"(?<=\d)\*(?=x)",
        "",
        line.replace(" ", "").replace("²", "^2").replace("−", "-"),
    )
    lhs, rhs = (parse(side) for side in line.split("="))
    poly = sp.Poly(lhs - rhs, x)
    if poly.degree() > 2:
        raise ValueError("일차·이차식만 / degree ≤ 2")
    return poly, sp.solveset(poly.as_expr(), x, domain=sp.S.Reals)


def diagnose(problem, steps, lang):
    def t(ko, en):
        return ko if lang == "ko" else en

    lines = [line.strip() for line in steps.splitlines() if line.strip()]
    if not 1 <= len(lines) <= 12:
        raise ValueError("1–12 steps")
    prev, expected = equation(problem)
    if prev.degree() < 1:
        raise ValueError("원식 확인 / check original equation")
    for i, line in enumerate(lines, 1):
        try:
            poly, actual = equation(line)
        except ValueError:
            return f"{i} · " + t(
                "판독 불가 · 이 줄부터 미검증. 정수 계수의 방정식 한 개를 쓰세요.",
                "Unreadable. Unverified from this line. Use one equation with integer coefficients.",
            )
        if actual != expected:
            if actual.is_proper_subset(expected):
                cause = t(
                    "해 누락 · 0이 될 수 있는 식으로 나눴거나 ± 중 한 쪽을 빠뜨렸는지 확인하세요.",
                    "Lost solutions. Check division by zero and both square root signs.",
                )
            elif expected.is_proper_subset(actual):
                cause = t(
                    "해 추가 · 양변을 제곱하거나 인수를 곱했다면 원식에 대입하세요.",
                    "Extra solutions. Substitute back after squaring or multiplying.",
                )
            elif (
                poly.degree() == prev.degree()
                and poly.monic().nth(0) == -prev.monic().nth(0)
                and prev.nth(0)
            ):
                cause = t(
                    "상수항 부호가 반대입니다. 이항할 때 양변에 같은 수를 더했는지 확인하세요.",
                    "Constant sign reversed. Add the same number on both sides.",
                )
            else:
                cause = t(
                    "해가 달라졌습니다. 직전 줄의 괄호와 계수 계산부터 확인하세요.",
                    "Solution set changed. Check expansion and coefficients.",
                )
            return (
                t(f"처음 달라진 단계 {i}", f"First inequivalent step {i}")
                + f" · {line}\n"
                + cause
            )
        prev = poly
    return t(
        "입력한 단계까지 실수 해집합 일치 · 풀이 완성 여부는 별도 확인",
        "Equivalent real solution sets through these steps. Completion not assessed.",
    )

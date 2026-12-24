"""Closed input grammar. No evaluation of user expressions."""

import re
from fractions import Fraction

LEVELS = ("beginner", "intermediate", "advanced")
MODELS = {
    "force": (
        "kg",
        "m/s²",
        "N",
        "F = m × a",
        "질량 × 가속도",
        "mass times acceleration",
    ),
    "voltage": ("A", "Ω", "V", "V = I × R", "전류 × 저항", "current times resistance"),
    "energy": (
        "kg",
        "m/s",
        "J",
        "K = m × v² / 2",
        "질량 × 속도 제곱의 절반",
        "half mass times squared velocity",
    ),
    "power": ("V", "A", "W", "P = V × I", "전압 × 전류", "voltage times current"),
}
NUMBER = r"[+-]?[0-9]{1,8}(?:\.[0-9]{1,6})?"


def checked_value(model, a, b):
    import sympy as s

    value = a * b * b / 2 if model == "energy" else a * b
    # Check an inverse identity, including the zero-current case.
    x, y, z = map(s.Rational, (a, b, value))
    valid = (
        (2 * z / x == y**2 and z >= 0)
        if model == "energy"
        else (z / x == y if x else z == 0)
    )
    return value, valid


def solve(problem, level="beginner", lang="ko", hint=False, answer=None):
    import sympy as s

    if level not in LEVELS or lang not in ("ko", "en") or len(problem) > 150:
        raise ValueError("invalid options")

    def t(k, e):
        return k if lang == "ko" else e

    if answer is not None and len(answer) > 200:
        raise ValueError("answer too long")
    pieces = problem.split()
    if not pieces:
        raise ValueError("empty problem")
    model = pieces[0]
    result = [t("교재 외 · 계산 모델", "Outside material · calculation model")]
    if model in MODELS:
        u, v, out, formula, k, e = MODELS[model]
        if (
            len(pieces) != 5
            or pieces[2] != u
            or pieces[4] != v
            or not all(re.fullmatch(NUMBER, n) for n in pieces[1::2])
        ):
            raise ValueError(f"{model} 2 {u} 3 {v}")
        a, b = map(Fraction, pieces[1::2])
        if (model in ("force", "energy") and a <= 0) or (model == "voltage" and b < 0):
            raise ValueError("질량 > 0, 저항 ≥ 0 / check domain")
        clues = [
            t(k, e) + " · " + formula,
            t("차원과 방향을 먼저 확인하세요", "Check dimensions and direction")
            + f" · {u}, {v} → {out}",
            t(
                "0과 음수에서 식의 부호를 예측하세요",
                "Predict the sign for zero and negative inputs",
            ),
        ]
        if hint:
            return "\n".join(result + [clues[LEVELS.index(level)]])
        value, valid = checked_value(model, a, b)
        expected = f"{value} {out}"
        if level == "beginner":
            result.append(t(k, e))
        result.extend(
            [
                formula,
                f"{u} × " + (f"({v})²" if model == "energy" else v) + f" → {out}",
                f"({a}) × ({b})"
                + ("² / 2" if model == "energy" else "")
                + " = "
                + expected,
            ]
        )
        if level == "advanced":
            result.append(
                t("역산", "Inverse")
                + (
                    " · 2K/m = v²"
                    if model == "energy"
                    else (f" · ({value}) / ({a}) = {b}" if a else " · 0 × b = 0")
                )
            )
        if answer is not None:
            parts = answer.split()
            correct = (
                len(parts) == 2 and parts[1] == out and rational(parts[0]) == value
            )
    else:
        x = s.Symbol("x", real=True)

        def side(raw):
            if not re.fullmatch(
                r"[+-]?(?:[0-9]{1,6}\*?)?x(?:\^2)?|[+-]?[0-9]{1,6}", raw
            ):
                terms = re.findall(r"[+-]?[^+-]+", raw)
                if not terms or "".join(terms) != raw or len(terms) == 1:
                    raise ValueError("예 / example: 2*x^2-8=0")
                return sum(side(term) for term in terms)
            if "x" not in raw:
                return s.Integer(raw)
            n = raw.split("x")[0].rstrip("*")
            return int(n + "1" if n in ("", "+", "-") else n) * x ** (
                2 if "^" in raw else 1
            )

        if re.search(r"[0-9]\s+[0-9]", problem):
            raise ValueError("ambiguous spacing")
        eq = problem.replace(" ", "").replace("²", "^2").replace("−", "-")
        if eq.count("=") != 1:
            raise ValueError("예 / example: 2*x+1=7")
        left, right = map(side, eq.split("="))
        poly = s.Poly(left - right, x)
        a, b, c = [poly.nth(i) for i in (2, 1, 0)]
        if not (a or b):
            raise ValueError(t("미지수가 소거됩니다", "Variable cancels"))
        D = b * b - 4 * a * c
        clues = [
            t("양변에서 우변을 빼세요", "Subtract the right side from both sides"),
            "D = b² − 4ac" if a else "bx = −c",
            t("근의 개수와 부호를 예측하세요", "Predict root count and signs"),
        ]
        if hint:
            return "\n".join(result + [clues[LEVELS.index(level)]])
        if level == "beginner":
            result.append(clues[0])
        result.append(f"ℝ · {poly.as_expr()} = 0".replace("**2", "²").replace("*", "·"))
        if a:
            result.extend([f"D = ({b})² − 4({a})({c}) = {D}", "x = (−b ± √D) / (2a)"])
            roots = (
                []
                if D < 0
                else [s.simplify((-b + i * s.sqrt(D)) / (2 * a)) for i in (-1, 1)]
            )
        else:
            result.append(f"{b}x = {-c}  →  x = ({-c}) / ({b})")
            roots = [-c / b]
        valid = all(
            s.simplify(left.subs(x, r) - right.subs(x, r)) == 0 for r in roots
        ) and s.FiniteSet(*roots) == s.solveset(left - right, x, domain=s.S.Reals)
        expected = ", ".join(map(str, dict.fromkeys(roots))) or "∅"
        result.append("x ∈ { " + expected + " }" if roots else "ℝ → ∅")
        if level == "advanced" and a:
            result.append(f"x₁ + x₂ = {-b / a}, x₁ × x₂ = {c / a} (ℂ)")
        if answer is not None:
            if any(not r.is_Rational for r in roots):
                raise ValueError("자동 채점은 유리수만 / rational grading only")
            correct = (
                answer.strip() == "∅"
                if not roots
                else {s.Rational(rational(n.strip())) for n in answer.split(",")}
                == set(roots)
            )
    result.append(
        t("검산 통과 · 명시된 모델 내", "Checked within stated model")
        if valid
        else t("미검증", "Unverified")
    )
    if answer is not None and valid:
        result.append(
            t("정답", "Correct")
            if correct
            else t(
                "오답 · 부호, 단위 및 해의 개수 확인",
                "Incorrect · check signs, units and root count",
            )
        )
    return "\n".join(result)


def rational(raw):
    if not re.fullmatch(NUMBER + r"(?:/[1-9][0-9]{0,15})?", raw):
        raise ValueError("정수, 소수 또는 분수 / numeric answer required")
    a, _, b = raw.partition("/")
    return Fraction(a) / int(b or 1)


if __name__ == "__main__":
    import argparse

    p = argparse.ArgumentParser()
    p.add_argument("problem")
    p.add_argument("--lang", choices=["ko", "en"], default="en")
    p.add_argument("--level", choices=LEVELS, default="beginner")
    p.add_argument("--answer")
    p.add_argument("--hint", action="store_true")
    try:
        print(solve(**vars(p.parse_args())))
    except ValueError as exc:
        p.error(str(exc))

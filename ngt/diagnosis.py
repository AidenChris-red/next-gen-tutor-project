"""Bounded equation feedback, also runnable from an extracted skill."""

import ast
import re
from dataclasses import dataclass

import sympy as sp

x = sp.Symbol("x", real=True)


def side(raw):
    """Parse small rational polynomials without evaluating student code."""
    if not re.fullmatch(r"[0-9x.+*/^()-]{1,55}", raw) or re.search(
        r"\d{7}|\*\*|//|[+-]{2}|[x)]\d|\^(?!2)|/1(?![0-9])", raw
    ):
        raise ValueError("syntax")
    code = re.sub(r"(?<=[0-9x)])(?=[x(])", "*", raw).replace("^", "**")

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return sp.Rational(ast.get_source_segment(code, node))
        if isinstance(node, ast.Name) and node.id == "x":
            return x
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -visit(node.operand)
        if isinstance(node, ast.BinOp):
            a, b = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return a + b
            if isinstance(node.op, ast.Sub):
                return a - b
            if isinstance(node.op, ast.Mult):
                return a * b
            if (
                isinstance(node.op, ast.Div)
                and isinstance(node.right, ast.Constant)
                and b
            ):
                return a / b
            if (
                isinstance(node.op, ast.Pow)
                and b == 2
                and isinstance(node.left, ast.Name)
            ):
                return a**2
        raise ValueError("unsupported term")

    try:
        value = visit(ast.parse(code, mode="eval").body)
    except (SyntaxError, TypeError, ZeroDivisionError) as exc:
        raise ValueError("syntax") from exc
    poly = sp.Poly(value, x)
    if poly.degree() > 2 or any(
        abs(c) > 10**8 or c.q > 10**6 for c in poly.all_coeffs()
    ):
        raise ValueError("range")
    return poly.as_expr()


@dataclass(frozen=True)
class Equation:
    left: sp.Expr
    right: sp.Expr
    poly: sp.Poly
    roots: sp.Set

    @property
    def final(self):
        return (self.left == x and self.right.is_number) or (
            self.right == x and self.left.is_number
        )


def equation(line):
    if len(line) > 120 or line.count("=") != 1 or re.search(r"\d\s+\d", line):
        raise ValueError("one equation")
    line = line.replace(" ", "").replace("²", "^2").replace("−", "-")
    lhs, rhs = (side(q) for q in line.split("="))
    poly = sp.Poly(lhs - rhs, x)
    return Equation(lhs, rhs, poly, sp.solveset(poly.as_expr(), x, domain=sp.S.Reals))


def justified(prev, cur, reason):
    if not reason:
        return True
    if reason in ("swap", "양변교환"):
        return prev.left == cur.right and prev.right == cur.left
    if reason in ("expand", "전개", "factor", "인수분해"):
        return (
            sp.expand(prev.left - cur.left) == 0
            and sp.expand(prev.right - cur.right) == 0
        )
    # Parentheses bind the entire operand. Compare the sides separately,
    # then let assess check whether the operation lost or introduced roots.
    expr = re.fullmatch(r"([+*/-])\(([^|]{1,40})\)", reason)
    if expr:
        operand = side(expr[2])
        if expr[1] in "*/" and sp.expand(operand) == 0:
            return False

        def same(a, b):
            if expr[1] == "/":
                return sp.expand(a - b * operand) == 0
            result = {"+": a + operand, "-": a - operand, "*": a * operand}[expr[1]]
            return sp.expand(result - b) == 0

        return same(prev.left, cur.left) and same(prev.right, cur.right)
    if not re.fullmatch(r"[+*/-]-?\d{1,6}", reason):
        raise ValueError("reason")
    n = int(reason[1:])
    if reason[0] in "*/" and not n:
        return False
    op = {
        "+": lambda v: v + n,
        "-": lambda v: v - n,
        "*": lambda v: v * n,
        "/": lambda v: v / n,
    }[reason[0]]
    return op(prev.left) == cur.left and op(prev.right) == cur.right


@dataclass
class Report:
    score: int | None
    first: int | None
    category: str
    notes: list[str]


def assess(problem, steps, lang="ko", *, hint=False):
    def t(ko, en):
        return ko if lang == "ko" else en

    lines = [s.strip() for s in steps.splitlines() if s.strip()]
    if not 1 <= len(lines) <= 12 or any(len(s) > 120 for s in lines):
        raise ValueError("1–12 steps, ≤120 characters each")
    prev = equation(problem)
    if prev.poly.degree() < 1:
        raise ValueError("원식 확인 / check original equation")
    original = prev
    progress = False
    method = False
    carry = 0
    previous_text = problem

    def complexity(text):
        return len(re.sub(r"\s|\*(?=x)", "", text.replace("²", "^2")))

    first = None
    category = ""
    notes = []
    complete = False
    for i, line in enumerate(lines, 1):
        prefix = f"{i} · {line}  "
        try:
            body, sep, reason = line.partition("|")
            body = body.strip()
            if sep and not reason.strip():
                raise ValueError("reason")
            if "±" in body:
                m = re.fullmatch(r"x\s*=\s*±\s*([0-9]+)", body)
                if not m:
                    raise ValueError("signs")
                body = f"x={m[1]} or x=-{m[1]}"
            cases = [equation(q.strip()) for q in re.split(r"\s+or\s+|또는|∨", body)]
            cur = cases[0]
            branch = len(cases) > 1
            if branch and (
                sep
                or len(cases) > 2
                or not all(c.final for c in cases)
                or i != len(lines)
            ):
                raise ValueError("branches")
            zero_divisor = False
            valid_reason = justified(prev, cur, reason.strip())
            if valid_reason and reason.strip().startswith("/("):
                divisor = side(reason.strip()[2:-1])
                if not prev.roots.is_FiniteSet:
                    raise ValueError("infinite domain")
                if (
                    any(divisor.subs(x, r) == 0 for r in prev.roots)
                    and cur.roots == prev.roots
                ):
                    zero_divisor = True
                    valid_reason = False
        except ValueError:
            notes.append(
                prefix
                + t(
                    "판독 또는 근거 미검증 · 교사 검토 요청",
                    "Unverified reading or reasoning. Ask a teacher.",
                )
            )
            return Report(None, first, category or "review", notes)
        actual = sp.Union(*(c.roots for c in cases))
        change = actual != prev.roots
        complete = all(c.final for c in cases)
        if not valid_reason or change:
            if zero_divisor:
                code = "zero_divisor"
                note = t(
                    "원식의 해에서 나누는 식이 0입니다. 그 경우를 따로 확인한 뒤 나누세요.",
                    "The divisor vanishes at a solution. Check the zero case separately before dividing.",
                )
            elif not valid_reason:
                code = "operation"
                note = t(
                    "적어 둔 양변 연산과 결과가 다릅니다. 같은 연산을 양쪽에 적용하세요.",
                    "Declared operation disagrees. Apply it on both sides.",
                )
            elif actual.is_proper_subset(prev.roots):
                code = "lost"
                note = t(
                    "해 누락 · ±와 0으로 나눈 경우를 확인하세요.",
                    "Lost solutions. Check both signs and division by zero.",
                )
            elif prev.roots.is_proper_subset(actual):
                code = "extra"
                note = t(
                    "해 추가 · 원식에 대입하세요.", "Extra solutions. Substitute back."
                )
            elif cur.poly.degree() == prev.poly.degree() == 1 and cur.poly.monic().nth(
                0
            ) == -prev.poly.monic().nth(0):
                code = "sign"
                note = t(
                    "해의 부호가 반대입니다. 이항을 확인하세요.",
                    "Opposite sign. Check transposition.",
                )
            else:
                code = "changed"
                note = t(
                    "해가 달라졌습니다. 계수와 분배법칙을 확인하세요.",
                    "Solutions changed. Check coefficients and distribution.",
                )
            if first is None:
                first, category = i, code
                note = (
                    t(f"처음 달라진 단계 {i}", f"First inequivalent step {i}")
                    + " · "
                    + note
                )
            else:
                if actual == original.roots and valid_reason:
                    note = t(
                        "원래 해로 복귀 · 직전 오류를 고친 근거를 적으세요.",
                        "Original roots restored. Explain the correction.",
                    )
                else:
                    note = (
                        t(
                            "후속 불일치 · 직전 줄에서도 성립하지 않음 · ",
                            "Later mismatch · invalid even from preceding step · ",
                        )
                        + note
                    )
            notes.append(prefix + note + ("" if hint else f" {prev.roots} → {actual}"))
        elif not complete and (
            prev.poly.is_zero or prev.poly.monic() != cur.poly.monic() or not actual
        ):
            notes.append(
                prefix
                + t(
                    "해집합만 일치 · 변형 근거 미검증, 교사 검토",
                    "Same roots only. Justification needs teacher review.",
                )
            )
            return Report(None, first, category or "review", notes)
        else:
            note = t("해집합 일치", "Equivalent roots")
            if first:
                note = t(
                    "직전 줄과 일치 · 이전 오류 영향 가능",
                    "Locally consistent. Check earlier error.",
                )
            elif complete:
                note += t(" · 원식 대입 일치", " · original substitution holds")
            else:
                ratio = cur.poly.LC() / prev.poly.LC()
                note += f" · L₂−R₂ = ({ratio})(L₁−R₁)"
            notes.append(prefix + note)
            changed = (cur.left, cur.right) not in (
                (prev.left, prev.right),
                (prev.right, prev.left),
            )
            simplified = complexity(body) < complexity(previous_text)
            factored = (
                cur.poly.degree() == 2
                and ")(" in body.replace(" ", "")
                and ")(" not in previous_text.replace(" ", "")
            )
            if (
                not first
                and (changed or simplified or factored)
                and reason.strip() not in ("swap", "양변교환")
            ):
                progress = True
                if not complete or sep:
                    method = True
            if first and changed and simplified:
                carry += 1
        prev = cur
        previous_text = body
    if first:
        if actual == original.roots:
            notes.append(
                t(
                    "결론 일치 · 앞의 오류를 먼저 수정하세요.",
                    "Conclusion matches. Repair the earlier error.",
                )
            )
        if not progress and carry >= 2:
            notes.append(
                t(
                    "첫 오류 이후 일관된 두 단계에 과정 점수",
                    "Method credit for two consistent simplifications after the error.",
                )
            )
        return Report(int(progress or carry >= 2), first, category, notes)
    if complete and (progress or len(cases) > 1):
        if any(original.poly.eval(r) != 0 for r in actual):
            raise ValueError("substitution")
        if not method:
            notes.append(
                t(
                    "결론만 확인 · 중간 근거를 추가하세요.",
                    "Answer only. Supply the missing reasoning.",
                )
            )
            return Report(None, None, "reasoning", notes)
        return Report(2, None, "complete", notes)
    notes.append(
        t(
            "미완성 · 각 해를 분리하고 원식에 대입하세요.",
            "Incomplete. Isolate each root and substitute back.",
        )
    )
    return Report(int(progress), None, "partial", notes)


def diagnose(problem, steps, lang, retry="", *, hint=False, points=2, partial=1):
    if not 0 <= partial < points <= 100:
        raise ValueError("0 ≤ partial < points ≤ 100")
    weights = (0, partial, points)
    ko = lang == "ko"

    def show(report):
        score = "—" if report.score is None else f"{weights[report.score]}/{points}"
        return "\n".join(
            [*report.notes, ("참고 점수 " if ko else "Provisional score ") + score]
        )

    before = assess(problem, steps, lang, hint=hint)
    output = show(before)
    if retry.strip():
        after = assess(problem, retry, lang, hint=hint)
        output += ("\n\n재풀이\n" if ko else "\n\nRetry\n") + show(after)
        if None not in (before.score, after.score):
            output += (
                "\n변화 " if ko else "\nChange "
            ) + f"{weights[after.score] - weights[before.score]:+d}"
        if before.first and before.category == after.category:
            output += (
                " · " + ("반복 오류 " if ko else "Repeated issue ") + after.category
            )
    return output


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("problem")
    parser.add_argument("steps")
    parser.add_argument("--lang", choices=["ko", "en"], default="ko")
    parser.add_argument("--retry", default="")
    parser.add_argument("--hint", action="store_true")
    parser.add_argument("--points", type=int, default=2)
    parser.add_argument("--partial", type=int, default=1)
    try:
        print(diagnose(**vars(parser.parse_args())))
    except ValueError as exc:
        parser.error(str(exc))

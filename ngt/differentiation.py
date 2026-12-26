"""Independent forward derivative and symbolic derivative on a bounded grammar."""

import ast
import re
from dataclasses import dataclass

import sympy as s

from .advanced import x


@dataclass(frozen=True)
class Jet:
    expression: s.Expr
    value: s.Expr
    tangent: s.Expr


def evaluate(raw, point, order, lang):
    if not re.fullmatch(r"[0-9x()/+^*a-z√-]{1,55}", raw) or re.search(
        r"\d{6}|\*\*|//|\^(?![2-8](?!\d))|[+-]{2}|\d/x[x0-9]|\d/\d+[x(]", raw
    ):
        raise ValueError("syntax")
    if len(re.findall(r"ln|sin|cos|exp|√|sqrt", raw)) > 4:
        raise ValueError("function count")
    raw = raw.replace("√", "sqrt")
    raw = re.sub(
        r"(sin|cos)(\^[2-8])?x(?![a-z0-9^])", lambda m: m[1] + "(x)" + (m[2] or ""), raw
    )
    if raw.count("/") > 2:
        raise ValueError("quotient depth")
    # exp contains x. Keep the token intact while inserting multiplication.
    code = re.sub(
        r"(?<=[0-9x)])(?=x|ln|sin|cos|sqrt|E|\()", "*", raw.replace("exp", "E")
    ).replace("E", "exp")
    rules = []

    def visit(n, inside=False):
        if isinstance(n, ast.Constant) and type(n.value) is int:
            return Jet(s.Integer(n.value), s.Integer(n.value), s.S.Zero)
        if isinstance(n, ast.Name) and n.id == "x":
            return Jet(x, point, s.S.One)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            v = visit(n.operand, inside)
            return Jet(-v.expression, -v.value, -v.tangent)
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and len(n.args) == 1
            and not n.keywords
            and not inside
        ):
            u = visit(n.args[0], True)
            if abs(u.value) > 10000:
                raise ValueError("argument")
            name = n.func.id
            if name == "sqrt":
                if u.value <= 0:
                    raise ValueError("radical boundary")
                fn, outer = s.sqrt, 1 / (2 * s.sqrt(u.value))
            elif name == "ln":
                if u.value <= 0:
                    raise ValueError("log domain")
                fn, outer = s.log, 1 / u.value
            elif name == "sin":
                fn, outer = s.sin, s.cos(u.value)
            elif name == "cos":
                fn, outer = s.cos, -s.sin(u.value)
            elif name == "exp":
                fn, outer = s.exp, s.exp(u.value)
            else:
                raise ValueError("function")
            rules.append(
                f"{name} · u = {u.value}, u′ = {u.tangent}, D = ({outer})({u.tangent})"
            )
            return Jet(fn(u.expression), fn(u.value), outer * u.tangent)
        if isinstance(n, ast.BinOp):
            a, b = visit(n.left, inside), visit(n.right, inside)
            if isinstance(n.op, (ast.Add, ast.Sub)):
                c = -1 if isinstance(n.op, ast.Sub) else 1
                return Jet(
                    a.expression + c * b.expression,
                    a.value + c * b.value,
                    a.tangent + c * b.tangent,
                )
            if isinstance(n.op, ast.Mult):
                return Jet(
                    a.expression * b.expression,
                    a.value * b.value,
                    a.tangent * b.value + a.value * b.tangent,
                )
            if isinstance(n.op, ast.Div):
                if b.value.is_zero is not False:
                    raise ValueError("zero or unknown denominator")
                return Jet(
                    a.expression / b.expression,
                    a.value / b.value,
                    (a.tangent * b.value - a.value * b.tangent) / b.value**2,
                )
            if (
                isinstance(n.op, ast.Pow)
                and isinstance(n.left, (ast.Name, ast.Call))
                and isinstance(n.right, ast.Constant)
                and b.value in range(2, 9)
            ):
                return Jet(
                    a.expression**b.value,
                    a.value**b.value,
                    b.value * a.value ** (b.value - 1) * a.tangent,
                )
        raise ValueError("expression")

    point = s.sympify(point) if isinstance(point, int) else point
    if not isinstance(point, s.Expr) or point.free_symbols or point.is_real is not True:
        raise ValueError("point")
    try:
        jet = visit(ast.parse(code.replace("^", "**"), mode="eval").body)
    except SyntaxError as exc:
        raise ValueError("syntax") from exc
    formula = s.diff(jet.expression, x, order)
    result = jet.tangent if order else jet.value
    if s.simplify(result - formula.subs(x, point)) != 0 or result.is_finite is not True:
        raise ValueError("derivative check")
    intro = (
        "함숫값과 기울기를 함께 계산하고 기호 미분으로 대조합니다."
        if lang == "ko"
        else "Propagate values and slopes, then compare against symbolic differentiation."
    )
    return str(s.simplify(result)), (
        intro,
        *rules,
        f"D^{order} f = {str(formula).replace('**', '^').replace('*', '·')}",
        f"x = {point} → {result}",
    )

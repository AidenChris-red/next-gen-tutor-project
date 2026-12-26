"""Curve operations using implicit equations and independent substitution."""

import sympy as s

from .advanced import a, fmt, parse, roots, x
from .modeling import COORD, GOAL, INDEX, INT, WHEN, check, need, rule

SIDE = r"[0-9xy^()+-]{1,40}"
POLY = r"[0-9x^()+-]{1,45}"
GRAMMAR = [
    rule(
        "contact",
        rf"(?:곡선|함수의그래프)(?P<left>{SIDE})=(?P<right>{SIDE})(?:위의|상의)점(?P<point>{COORD})에서의(?:접선의)?(?P<goal>기울기|접선의방정식)(?:를|을)구하(?:시오|여라)\.",
        ("x", "y"),
        "regular real point",
    ),
    rule(
        "axis_area",
        rf"곡선y=(?P<first>{POLY})(?:와|과)(?P<axis>x축)(?:으로|로)둘러싸인(?:부분|도형)의(?P<goal>넓이)를구하(?:시오|여라)\.",
        ("x", "y"),
    ),
    rule(
        "inverse",
        rf"(?:일차)?함수f\(x\)=(?P<function>{POLY}){WHEN}(?P<goal>f\^\(-1\)\({INT}\)){GOAL}",
        ("x",),
        "invertible on R",
    ),
    rule(
        "log_boundary",
        rf"(?:곡선|함수)y=log_\{{(?P<base>{INDEX})\}}\((?P<argument>{POLY})\)(?:의그래프)?의점근선이직선x=k이다\.(?P<goal>[0-9k^()+-]{{1,25}}){GOAL}(?:\(단,k는상수이다\.\))?",
        ("x", "k"),
        "log argument > 0",
    ),
    rule(
        "shift_parameter",
        rf"함수y=(?P<function>[0-9x^()+√-]{{1,45}})의그래프를y축의방향으로(?P<parameter>[ak])만큼평행이동시킨그래프가점(?P<point>{COORD})(?:를|을)지난다\.(?P<goal>[ak]){GOAL}(?:\(단,(?P=parameter)는상수이다\.\))?",
        ("x", "y"),
    ),
]


def solve(op, f, t, lang):
    if op == "contact":
        poly = parse(f["left"].replace("y", "a"), True) - parse(
            f["right"].replace("y", "a"), True
        )
        u, v = map(int, f["point"][1:-1].split(","))
        at = {x: u, a: v}
        need(poly.subs(at) == 0)
        dx, dy = [poly.diff(z).subs(at) for z in (x, a)]
        need(dx != 0 or dy != 0)
        if dy == 0:
            need(f["goal"] != "기울기")
            return f"x={u}", (
                f"F_x={dx}, F_y=0",
                t("수직 접선입니다.", "The tangent is vertical."),
            )
        slope = -dx / dy
        # The constant and first-order terms vanish along the candidate line.
        line = v + slope * (x - u)
        check(s.rem(poly.subs(a, line), (x - u) ** 2, x) == 0)
        return str(slope) if f["goal"] == "기울기" else f"y={fmt(line)}", (
            t(
                "두 변의 차를 F로 놓고 접선 방향의 변화율을 0으로 둡니다.",
                "Set F to the difference of the sides. Its directional derivative along the tangent vanishes.",
            ),
            f"F_x={dx}, F_y={dy}",
            f"dy/dx=−F_x/F_y={slope}",
            t(
                "접선을 대입해 일차항까지 소거됨을 확인했습니다.",
                "Substitution cancels the constant and linear terms.",
            ),
        )
    if op == "inverse":
        poly = parse(f["function"])
        need(1 <= s.degree(poly, x) <= 3)
        deriv = poly.diff(x)
        if s.degree(poly, x) > 1:
            need(s.degree(poly, x) == 3 and s.discriminant(deriv, x) <= 0)
        y = int(f["goal"].split(")(")[1][:-1])
        values = roots(poly - y)
        need(len(values) == 1)
        check(poly.subs(x, values[0]) == y)
        return str(values[0]), (
            t(
                "전체 실수에서 단조임을 확인하고 원래 함수의 입력을 찾습니다.",
                "Check global monotonicity and recover the original input.",
            ),
            f"{fmt(poly)}={y}",
            f"f({values[0]})={y}",
        )
    if op == "log_boundary":
        arg = parse(f["argument"])
        base = int(f["base"])
        need(s.degree(arg, x) == 1 and base > 1)
        k = roots(arg)[0]
        direction = "+" if arg.coeff(x) > 0 else "-"
        check(s.limit(s.log(arg, base), x, k, dir=direction) == -s.oo)
        value = parse(f["goal"].replace("k", "x")).subs(x, k)
        return str(value), (
            f"{fmt(arg)}>0",
            f"x={k}",
            t(
                "정의역 안에서 접근하면 로그값이 음의 무한대로 갑니다.",
                "The logarithm tends to negative infinity from inside the domain.",
            ),
        )
    if op == "shift_parameter":
        from .differentiation import evaluate

        need(f["goal"] == f["parameter"])
        u, v = map(int, f["point"][1:-1].split(","))
        # Restrict conversion to independently verified rational values.
        raw, steps = evaluate(f["function"], u, 0, lang)
        try:
            height = s.Rational(raw)
        except (ValueError, TypeError) as exc:
            raise ValueError("irrational shift") from exc
        shift = v - height
        check(height + shift == v)
        return str(shift), (*steps, f"{f['goal']}={v}−({height})")
    raise ValueError("unsupported curve")

"""Source-bound tasks. No text or model expression is executed."""

import re
from dataclasses import asdict, dataclass
from fractions import Fraction
from itertools import pairwise

import sympy as s

from . import (
    advanced,
    constraints,
    curves,
    differentiation,
    discrete,
    modeling,
    quantities,
    relations,
    stem,
)
from .advanced import parse, x


@dataclass(frozen=True)
class Fact:
    role: str
    value: str
    start: int
    end: int


@dataclass(frozen=True)
class Problem:
    page: int
    offset: int
    text: str
    operation: str
    facts: tuple[Fact, ...]
    variables: tuple[str, ...]
    domain: str
    assumptions: tuple[str, ...]
    units: tuple[str, ...]
    choices: tuple[str, ...]
    table: tuple[tuple[str, ...], ...]
    visuals: tuple[str, ...]
    hold: str

    def evidence(self):
        return [asdict(f) for f in self.facts]

    @property
    def command(self):
        return " ".join(
            [
                self.operation,
                *(
                    f.value
                    for f in self.facts
                    if f.role != "goal" or self.operation not in stem.MODELS
                ),
            ]
        )


# Entire input must be consumed. Named groups are source-aligned operands.
POLY = r"[0-9x()+^\-]{1,55}"
N = stem.NUMBER
GRAMMAR = (
    curves.GRAMMAR
    + discrete.GRAMMAR
    + modeling.GRAMMAR
    + relations.GRAMMAR
    + [
        (
            "primitive",
            rf"(?:다항)?함수f\(x\)(?:가|에대하여)f[′']\(x\)=(?P<derivative>{POLY})(?:이고,?|,)f\((?P<point>-?[0-9]{{1,4}})\)=(?P<initial>-?[0-9]{{1,5}})(?:일때|을만족시킬때|를만족시킬때|가성립할때),?(?P<goal>f\(-?[0-9]{{1,4}}\))의값을구하시오\.",
            ("x",),
            "real",
            (),
            (),
        ),
        (
            "log",
            r"(?P<goal>log)_\{(?P<base>[0-9]{1,4})\}(?P<first>[0-9]{1,6}(?:/[1-9][0-9]{0,5})?)(?P<sign>[+-])log_\{(?P<other>[0-9]{1,4})\}(?P<second>[0-9]{1,6}(?:/[1-9][0-9]{0,5})?)의값을구하시오\.",
            (),
            "base > 1, arguments > 0",
            (),
            (),
        ),
        (
            "force",
            rf"질량이(?P<mass>{N}kg)인물체의가속도가(?P<acceleration>{N}m/s²)일때,?(?P<goal>알짜힘)을구하시오\.",
            ("m", "a", "F"),
            "m>0",
            ("constant mass", "inertial frame"),
            ("kg", "m/s²", "N"),
        ),
        (
            "voltage",
            rf"저항이(?P<resistance>{N}Ω)인저항기에(?P<current>{N}A)의전류가흐를때,?(?P<goal>전압)을구하시오\.",
            ("I", "R", "V"),
            "R>=0",
            ("ohmic resistor",),
            ("A", "Ω", "V"),
        ),
        (
            "coefficient",
            rf"(?:다항식)?\((?P<base>{POLY})\)\^(?P<power>[1-9][0-9]?)의전개식에서(?P<goal>x(?:\^[1-9][0-9]?)?)의계수를구하시오\.",
            ("x",),
            "polynomial",
            (),
            (),
        ),
        (
            "area",
            rf"(?:두)?곡선y=(?P<first>{POLY})(?:과|와)(?P<kind>직선|곡선)?y=(?P<second>{POLY})(?:으)?로둘러싸인부분의(?P<goal>넓이)를구하시오\.",
            ("x", "y"),
            "real",
            (),
            (),
        ),
        (
            "evaluate",
            r"(?:다항)?함수f\(x\)=(?P<function>[0-9a-z()*/+^√-]{1,55})(?:일때,|에대하여)(?P<goal>f[′']?\(-?(?:[0-9]{1,4}|π)(?:/[1-9][0-9]?)?\))의값을구하시오\.",
            ("x",),
            "real",
            (),
            (),
        ),
        (
            "roots",
            rf"(?:방정식)?(?P<left>{POLY})=(?P<right>{POLY})(?:,|;)(?P<constraint>x(?:>=|<=|>|<)-?[0-9]{{1,4}})(?:,|;)(?P<goal>solveforx|x를구하시오)\.?",
            ("x",),
            "real",
            (),
            (),
        ),
    ]
)


def linear_system(text, page, offset):
    """An arbitrary list of equations and inequalities with a scalar target."""
    parts = list(re.finditer(r"[^;]+", text))
    if not 2 <= len(parts) <= 10 or ";".join(m[0] for m in parts) != text:
        return
    facts = []
    for i, m in enumerate(parts):
        raw = m[0].strip()
        value = "".join(raw.split()).replace("−", "-")
        if i == len(parts) - 1:
            if not re.fullmatch(r"(?:find|구하기:)[0-9xy+()^-]{1,55}", value):
                return
            role = "goal"
        else:
            if not re.fullmatch(
                r"[0-9xy+()^-]{1,55}(?:<=|>=|<|>|=)[0-9xy+()^-]{1,55}", value
            ):
                return
            role = "constraint" if "<" in value or ">" in value else "equation"
        start = offset + m.start() + m[0].index(raw)
        facts.append(Fact(role, value, start, start + len(raw)))
    variables = tuple(v for v in "xy" if any(v in f.value for f in facts))
    if variables:
        return Problem(
            page,
            offset,
            text,
            "linear",
            tuple(facts),
            variables,
            "real",
            (),
            (),
            (),
            (),
            (),
            "",
        )


def solve_linear(task, lang):
    def expression(raw):
        return parse(raw.replace("y", "a"), parameter=True)

    equations = []
    checks = []
    for fact in task.facts[:-1]:
        left, op, right = re.split(r"(<=|>=|<|>|=)", fact.value)
        residual = expression(left) - expression(right)
        if s.Poly(residual, x, advanced.a).total_degree() > 1:
            raise ValueError("nonlinear")
        if op == "=":
            equations.append(residual)
        checks.append((residual, op))
    symbols = tuple(x if v == "x" else advanced.a for v in task.variables)
    if not equations:
        raise ValueError("missing equation")
    matrix, rhs = s.linear_eq_to_matrix(equations, symbols)
    if matrix.rank() != len(symbols):
        raise ValueError("not uniquely determined")
    solutions = list(s.linsolve((matrix, rhs), symbols))
    if len(solutions) != 1:
        raise ValueError("inconsistent")
    binding = dict(zip(symbols, solutions[0]))
    for residual, op in checks:
        if not s.Rel(residual.subs(binding), 0, "==" if op == "=" else op):
            raise ValueError("constraint conflict")
    target = expression(re.sub(r"^(find|구하기:)", "", task.facts[-1].value))
    value = target.subs(binding)
    return str(value), (
        "독립인 식으로 미지수를 정한 뒤 모든 조건에 대입합니다."
        if lang == "ko"
        else "Solve the independent equations and substitute into every relation.",
        ", ".join(f"{var} = {v}" for var, v in zip(task.variables, solutions[0])),
        task.facts[-1].value + " → " + str(value),
    )


def structure(text, page=1, offset=0):
    if not 0 < len(text) <= 4096:
        raise ValueError("item length")
    choices = tuple(re.findall(r"[①-⑤][^①-⑤\n]*", text))
    table = tuple(
        tuple(c.strip() for c in row.strip("|").split("|"))
        for row in text.splitlines()
        if " | " in re.sub(r"\|\s*a_k\s*\|", "abs", row)
    )
    visuals = tuple(
        re.findall(
            r"그림|그래프|도형|∠[A-Z]{1,3}|[A-Z]?\(-?\d+,\s*-?\d+\)|\d+°|[xy]축(?:\([^)\n]+\))?",
            text,
        )
    )

    def held(reason):
        return Problem(
            page,
            offset,
            text,
            "unknown",
            (Fact("unresolved", text, offset, offset + len(text)),),
            (),
            "unknown",
            (),
            (),
            choices,
            table,
            visuals,
            reason,
        )

    if "�" in text or re.search(r"\d\s+\d", text) or table or choices:
        return held("check symbols, choices or table")
    system = linear_system(text, page, offset)
    if system:
        return system
    positions = [i for i, c in enumerate(text) if not c.isspace()]
    compact = "".join(text[i] for i in positions).replace("−", "-")
    for op, pattern, variables, domain, assumptions, units in GRAMMAR:
        match = re.fullmatch(pattern, compact)
        if not match:
            continue
        facts = []
        for role, value in match.groupdict().items():
            if value is None:
                continue
            start, end = match.span(role)
            if role in ("mass", "acceleration", "current", "resistance"):
                value = re.sub(r"(?<=\d)(?=[kmAΩ])", " ", value)
            facts.append(
                Fact(
                    role,
                    value,
                    offset + positions[start],
                    offset + positions[end - 1] + 1,
                )
            )
        if op == "vector_form":
            variables = tuple(re.findall(r"vec\(([a-z])\)=", match["data"]))
        if op == "log_power":
            variables = (match["var"],)
        if op == "progression":
            variables = ("a_1", "d" if match["kind"] == "등차" else "r")
        if op == "voltage":
            facts[0], facts[1] = facts[1], facts[0]
        return Problem(
            page,
            offset,
            text,
            op,
            tuple(facts),
            variables,
            domain,
            assumptions,
            units,
            choices,
            table,
            visuals,
            "",
        )
    physical = quantities.read(text, offset, Fact)
    if physical:
        facts, variables, assumptions, units = physical
        return Problem(
            page,
            offset,
            text,
            "quantity",
            facts,
            variables,
            "SI",
            assumptions,
            units,
            (),
            (),
            visuals,
            "",
        )
    model = constraints.read(text, offset, Fact)
    if model:
        facts, variables, domain = model
        return Problem(
            page,
            offset,
            text,
            "constraints",
            facts,
            variables,
            domain,
            (),
            (),
            choices,
            table,
            visuals,
            "",
        )
    return held("unmapped clauses")


def compute(problem, lang="ko"):
    """Return value and audit trail only after an independent identity check."""
    if problem.hold:
        raise ValueError(problem.hold)

    def t(k, e):
        return k if lang == "ko" else e

    f = {v.role: v.value for v in problem.facts}
    op = problem.operation
    if op in ("contact", "inverse", "log_boundary", "shift_parameter"):
        return curves.solve(op, f, t, lang)
    if op in ("partitions", "words"):
        return discrete.solve(op, f, t)
    if op == "quantity":
        return quantities.solve(problem, t)
    if op == "constraints":
        return constraints.solve(problem, t)
    if op in modeling.SOLVERS:
        value, steps = modeling.SOLVERS[op](f, t)
        return str(value), steps
    if any(op == row[0] for row in relations.GRAMMAR):
        return relations.solve(op, f, t)
    if op == "linear":
        return solve_linear(problem, lang)
    if op in stem.MODELS:
        steps = stem.solve(problem.command, level="advanced", lang=lang)
        _, a, _, b, _ = problem.command.split()
        value, ok = stem.checked_value(op, Fraction(a), Fraction(b))
        if not ok:
            raise ValueError("inverse")
        return f"{value} {problem.units[-1]}", tuple(steps.splitlines()[1:])
    if op == "log":
        base = int(f["base"])
        a, b = map(Fraction, (f["first"], f["second"]))
        if base <= 1 or base != int(f["other"]) or min(a, b) <= 0:
            raise ValueError("log domain")
        ratio = s.Rational(a / b if f["sign"] == "-" else a * b)
        power = next((j for j in range(-24, 41) if s.Integer(base) ** j == ratio), None)
        if power is None or Fraction(base) ** power != Fraction(ratio):
            raise ValueError("not integral")
        return str(power), (
            t(
                "같은 밑의 로그를 곱 또는 몫으로 합칩니다.",
                "Combine same-base logarithms by product or quotient.",
            ),
            f"log_{base}({ratio})",
            f"{base}^({power}) = {ratio}",
        )
    if op in ("area", "axis_area"):
        second = parse(f.get("second", "0"))
        if f.get("kind") == "직선" and s.Poly(second, x).degree() > 1:
            raise ValueError("line")
        diff = parse(f["first"]) - second
        roots = advanced.roots(diff)
        if len(roots) < 2:
            raise ValueError("no bounded region")
        parts = [abs(advanced.integral(diff, l, r)) for l, r in pairwise(roots)]
        return str(sum(parts)), (
            f"Δy = {advanced.fmt(s.factor(diff))}, x ∈ {roots}",
            t(
                "교점에서 나눠 각 정적분의 절댓값을 더합니다.",
                "Split at crossings and sum absolute integrals.",
            ),
            "A = " + " + ".join(map(str, parts)),
        )
    if op == "coefficient":
        base = parse(f["base"])
        n = int(f["power"])
        k = int(f["goal"].partition("^")[2] or 1)
        if n > 24:
            raise ValueError("power")
        poly = s.Poly(base, x)
        value = (poly**n).nth(k)
        # Independent truncated convolution, without polynomial exponentiation.
        coeff = [1] + [0] * k
        for _ in range(n):
            coeff = [
                sum(c * coeff[j - i] for (i,), c in poly.terms() if i <= j)
                for j in range(k + 1)
            ]
        if value != coeff[k]:
            raise ValueError("coefficient")
        return str(value), (
            t(
                "곱에서 차수의 합이 목표 차수인 항만 모읍니다.",
                "Collect products whose degrees sum to the target.",
            ),
            f"[x^{k}] ({advanced.fmt(base)})^{n}",
            f"c(0…{k}) = {coeff}",
        )
    if op == "primitive":
        derivative = parse(f["derivative"])
        u, v = int(f["point"]), int(f["initial"])
        goal = int(f["goal"][2:-1])
        result = v + advanced.integral(derivative, u, goal)
        primitive = s.integrate(derivative, x)
        solution = primitive - primitive.subs(x, u) + v
        if (
            s.diff(solution, x) != derivative
            or solution.subs(x, u) != v
            or solution.subs(x, goal) != result
        ):
            raise ValueError("initial value check")
        return str(result), (
            t(
                "초기값에 도함수의 정적분을 더합니다.",
                "Add the definite integral of the derivative to the initial value.",
            ),
            f"f({goal}) = {v} + ∫[{u},{goal}] ({advanced.fmt(derivative)}) dx",
            f"f(x) = {advanced.fmt(solution)}",
        )
    if op == "evaluate":
        raw_point = f["goal"].split("(")[1][:-1]
        num, _, den = raw_point.partition("/")
        u = (
            (-1 if num.startswith("-") else 1) * s.pi if "π" in num else s.Integer(num)
        ) / int(den or 1)
        order = int(len(f["goal"].split("(")[0]) == 2)
        if re.search(r"ln|sin|cos|exp|√|sqrt|/|\^[5-8]", f["function"]):
            return differentiation.evaluate(f["function"], u, order, lang)
        poly = parse(f["function"])
        value = s.diff(poly, x, order).subs(x, u)
        if value != s.Poly(poly.subs(x, x + u), x).nth(order):
            raise ValueError("shift")
        return str(value), (
            f"f(x) = {advanced.fmt(poly)}",
            t(
                "평행이동한 식의 계수로 확인합니다.",
                "Cross-check by shifting the origin.",
            ),
            f"{f['goal']} = [x^{order}] f(x+({u}))",
        )
    if op == "roots":
        expr = parse(f["left"]) - parse(f["right"])
        roots = advanced.roots(expr)
        rel, bound = re.fullmatch(r"x([<>]=?)(-?\d+)", f["constraint"]).groups()
        allowed = s.Rel(x, int(bound), rel)
        valid = [u for u in roots if allowed.subs(x, u)]
        if any(expr.subs(x, u) != 0 for u in valid):
            raise ValueError("substitution")
        return ",".join(map(str, valid)) or "∅", (
            f"{advanced.fmt(s.factor(expr))} = 0 → {roots}",
            f"{allowed} → {valid}",
        )
    raise ValueError("unsupported")

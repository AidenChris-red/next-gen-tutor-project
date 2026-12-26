"""Source-aligned scalar constraints with explicit branching and independent checks."""

import re
from dataclasses import dataclass
from itertools import product

import sympy as sp

from .advanced import a, fmt, parse, x
from .modeling import check, need

DOMAIN = r"(실수|양수|음수|정수|자연수|양의정수|음이아닌정수)"
END = r"(?:의값(?:들)?|의해)?(?:을|를)?(?:모두)?(?:구하시오|구하여라|구하라)\."
SIDE = r"[xy0-9()^+-]{1,38}"
REL = re.compile(rf"(\|{SIDE}\||{SIDE})(>=|<=|≥|≤|=|>|<)({SIDE})")
PREFIX = rf"(?:(?:{DOMAIN})(x,y|x|y)(?:에대하여|가|는|이고,?))?(?:연립방정식|방정식|부등식|조건)?"
CONNECT = r"(?:을만족시키는|를만족시키는|일때,?|이면,?|인경우,?|에서|에대하여|;구하기:)"
GOAL = rf"(?P<goal>(?:모든)?(?:실수|정수|자연수|양수|음수)?{SIDE}(?:의합|의곱|의개수)?)"


def read(text, offset, Fact):
    # A single printed superscript occupies one source character but two IR tokens.
    expanded = [
        (i, c)
        for i, glyph in enumerate(text)
        if not glyph.isspace()
        for c in {"²": "^2", "−": "-"}.get(glyph, glyph)
    ]
    indexes = [i for i, c in expanded]
    raw = "".join(c for i, c in expanded)
    if len(raw) > 360:
        return
    head = re.match(PREFIX, raw)
    spans = []
    if head[1]:
        spans.append(("domain", *head.span(1)))
        spans.append(("declaration", *head.span(2)))
    pos = head.end()
    for _ in range(6):
        clause = REL.match(raw, pos)
        if not clause:
            return
        spans.append(("equation" if clause[2] == "=" else "constraint", *clause.span()))
        pos = clause.end()
        connector = re.match(CONNECT, raw[pos:])
        if connector:
            pos += connector.end()
            break
        delim = re.match(r"(?:,|;|이고,?|이며,?|와|과|및)", raw[pos:])
        if not delim:
            return
        pos += delim.end()
    else:
        return
    target = re.fullmatch(GOAL + END, raw[pos:])
    if not target:
        return
    spans.append(("goal", pos + target.start(1), pos + target.end(1)))
    variables = tuple(v for v in "xy" if v in raw)
    if not variables:
        return
    if head[2] and tuple(head[2].split(",")) != variables:
        return
    facts = tuple(
        Fact(role, raw[l:r], offset + indexes[l], offset + indexes[r - 1] + 1)
        for role, l, r in spans
    )
    return facts, variables, head[1] or "실수"


def polynomial(raw):
    value = parse(raw.replace("y", "a"), parameter=True)
    need(sp.Poly(value, x, a).total_degree() <= 2)
    return value


@dataclass(frozen=True)
class Relation:
    left: sp.Expr
    op: str
    right: sp.Expr
    absolute: bool

    def residuals(self):
        if self.absolute:
            return (self.left - self.right, self.left + self.right)
        return (self.left - self.right,)

    def accepts(self, binding):
        left = self.left.subs(binding)
        if self.absolute:
            left = abs(left)
        return bool(sp.Rel(left, self.right.subs(binding), self.op))


def relation(raw):
    m = REL.fullmatch(raw)
    need(m)
    return Relation(
        polynomial(m[1].strip("|")),
        {"=": "==", "≥": ">=", "≤": "<="}.get(m[2], m[2]),
        polynomial(m[3]),
        m[1].startswith("|"),
    )


def domain_ok(n, domain):
    if domain == "실수":
        return True
    if domain == "양수":
        return n > 0
    if domain == "음수":
        return n < 0
    if not n.is_integer:
        return False
    return domain == "정수" or n > 0 or (n == 0 and domain == "음이아닌정수")


def root_candidates(expr, var):
    p = sp.Poly(expr, var)
    need(not p.is_zero)
    if p.degree() == 0:
        return []
    if p.degree() == 1:
        roots = [-p.nth(0) / p.nth(1)]
    else:
        A, B, C = p.all_coeffs()
        delta = B**2 - 4 * A * C
        roots = (
            []
            if delta < 0
            else list({(-B + sign * sp.sqrt(delta)) / (2 * A) for sign in (-1, 1)})
        )
    check(len(roots) == p.count_roots(-sp.oo, sp.oo))
    check(all(sp.simplify(p.eval(u)) == 0 for u in roots))
    return roots


def generate(equations, variables):
    # One linear pivot reduces a two-variable system to a univariate polynomial.
    work = [sp.expand(e) for e in equations if e != 0]
    if any(not e.free_symbols for e in work):
        return []
    need(work)
    if len(variables) == 1:
        v = variables[0]
        return [{v: r} for r in root_candidates(work[0], v)]
    pivot = next((e for e in work if sp.Poly(e, x, a).total_degree() == 1), None)
    need(pivot is not None)
    u, v = (a, x) if pivot.coeff(a) else (x, a)
    replacement = -pivot.subs(u, 0) / pivot.coeff(u)
    reduced = [sp.expand(e.subs(u, replacement)) for e in work]
    return [{u: replacement.subs(v, row[v]), **row} for row in generate(reduced, (v,))]


def solve(task, t):
    relations = [
        relation(f.value) for f in task.facts if f.role in ("equation", "constraint")
    ]
    variables = tuple(x if v == "x" else a for v in task.variables)
    label = task.facts[-1].value
    match = re.fullmatch(rf"(?:모든)?{DOMAIN}?({SIDE})(의합|의곱|의개수)?", label)
    need(match)
    dom, expr, aggregate = match.groups()
    goal = polynomial(expr)
    if dom:
        need(len(variables) == 1 and goal == variables[0])
    cases = [r.residuals() for r in relations if r.op == "=="]
    need(math_product(cases) <= 8)
    rows = set()
    if not cases:
        need(len(variables) == 1)
        rows = integer_interval(relations, variables[0], (task.domain, dom or "실수"))
    for branch in product(*cases) if cases else ():
        for binding in generate(branch, variables):
            if all(
                domain_ok(n, task.domain) and (not dom or domain_ok(n, dom))
                for n in binding.values()
            ) and all(r.accepts(binding) for r in relations):
                rows.add(tuple(binding[v] for v in variables))
    if not rows and aggregate != "의개수":
        return "∅", (
            t(
                "모든 조건을 동시에 만족하는 해가 없습니다.",
                "No candidate satisfies all constraints.",
            ),
        )
    vals = [sp.simplify(goal.subs(dict(zip(variables, row)))) for row in rows]
    if aggregate:
        need(len(variables) == 1 and goal == variables[0])
        result = {"의합": sum(vals), "의곱": sp.prod(vals), "의개수": len(vals)}[
            aggregate
        ]
        answer = fmt(sp.simplify(result))
    else:
        answer = ",".join(fmt(v) for v in sorted(set(vals)))
    return answer, (
        t(
            "부등식이 성립하는 구간에서 정수 후보를 찾습니다.",
            "Find integers in the feasible interval.",
        )
        if not cases
        else t(
            "등식에서 후보를 구하고 절댓값의 두 경우를 나눕니다."
            if any(r.absolute for r in relations)
            else "등식을 소거해 후보를 구합니다.",
            "Solve equations, splitting absolute values when present.",
        ),
        t(
            "각 후보를 원래 등식과 부등식, 정의역에 대입합니다.",
            "Check each candidate against the original equations, inequalities and domain.",
        ),
        *(
            ", ".join(f"{v}={fmt(n)}" for v, n in zip(task.variables, row))
            for row in sorted(rows)
        ),
    )


def math_product(cases):
    return 2 ** sum(len(c) > 1 for c in cases)


def integer_interval(relations, variable, domains):
    """Find a finite integer window by exact sign intervals. Check every point."""
    need(any(d in ("자연수", "정수", "양의정수", "음이아닌정수") for d in domains))
    allowed = sp.S.Reals
    for d in domains:
        if d in ("양수", "자연수", "양의정수"):
            allowed &= sp.Interval.open(0, sp.oo)
        if d == "음이아닌정수":
            allowed &= sp.Interval(0, sp.oo)
        if d == "음수":
            allowed &= sp.Interval.open(-sp.oo, 0)
    for rel in relations:
        lhs = abs(rel.left) if rel.absolute else rel.left
        try:
            values = sp.reduce_inequalities(
                [sp.Rel(lhs, rel.right, rel.op)], variable
            ).as_set()
        except (NotImplementedError, TypeError, AttributeError) as exc:
            raise ValueError("unsupported interval") from exc
        allowed &= values
    if allowed == sp.S.EmptySet:
        return set()
    need(allowed.inf.is_finite and allowed.sup.is_finite)
    lo, hi = int(sp.ceiling(allowed.inf)), int(sp.floor(allowed.sup))
    need(hi - lo <= 500)
    accepted = set()
    for n in range(lo - 1, hi + 2):
        n = sp.Integer(n)
        if all(domain_ok(n, d) for d in domains) and all(
            rel.accepts({variable: n}) for rel in relations
        ):
            accepted.add((n,))
        check(bool(allowed.contains(n)) == ((n,) in accepted))
    return accepted


def canonical(task):
    """Order-independent polynomial signature for comparison only, never a cache of answers."""
    need(task.operation == "constraints")
    conditions = []
    for f in task.facts:
        if f.role not in ("equation", "constraint"):
            continue
        rel = relation(f.value)
        if rel.absolute:
            conditions.append((rel.op, "abs", fmt(rel.left), fmt(rel.right)))
        else:
            residual = rel.left - rel.right
            op = rel.op
            if op in (">", ">="):
                op = {"<": ">", ">": "<", ">=": "<="}[op]
                residual = -residual
            poly = sp.Poly(residual, x, a)
            if not poly.is_zero:
                residual /= poly.LC() if op == "==" else abs(poly.LC())
            conditions.append((op, fmt(residual)))
    return (
        task.variables,
        task.domain,
        tuple(sorted(conditions)),
        task.facts[-1].value.removeprefix("모든"),
    )

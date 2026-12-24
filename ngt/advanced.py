"""Bounded polynomial tasks. Reject ambiguous domains and incomplete root sets."""

import ast
import itertools
import re

import sympy as s

x = s.Symbol("x", real=True)
a = s.Symbol("a", real=True)
P = r"([0-9x^+-]{1,55})"
A = r"([0-9xa^()+-]{1,55})"
I = r"(-?\d{1,4})"
END = r"의값을구하시오\."
CONSTANT = r"(?:\(단,a는상수이다\.\))?"


def parse(raw, parameter=False):
    """Restricted AST, including juxtaposition like 3ax and (a²-2)x."""
    if not re.fullmatch(r"[0-9xa^()+-]{1,55}", raw) or re.search(
        r"\d{6}|[+-]{2}|[xa)]\d|\^\d{2}|\^[^234]", raw
    ):
        raise ValueError("syntax")
    code = re.sub(r"(?<=[0-9xa)])(?=[xa(])", "*", raw).replace("^", "**")

    def visit(node):
        if isinstance(node, ast.Constant) and type(node.value) is int:
            return s.Integer(node.value)
        if isinstance(node, ast.Name) and node.id in (
            ["x", "a"] if parameter else ["x"]
        ):
            return x if node.id == "x" else a
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -visit(node.operand)
        if isinstance(node, ast.BinOp):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if (
                isinstance(node.op, ast.Pow)
                and isinstance(node.left, ast.Name)
                and right in (2, 3, 4)
            ):
                return left**right
        raise ValueError("unsupported term")

    try:
        expr = visit(ast.parse(code, mode="eval").body)
    except SyntaxError as error:
        raise ValueError("syntax") from error
    poly = s.Poly(expr, x, a)
    if (
        poly.total_degree() > 4
        or poly.degree(a) > 2
        or any(abs(c) > 100000 for c in poly.coeffs())
    ):
        raise ValueError("degree or coefficient")
    return poly.as_expr()


def roots(poly, var=x, nonnegative=False):
    """Use independent interval root counting to detect missing real roots."""
    p = s.Poly(poly, var, domain=s.QQ)
    if p.is_zero:
        raise ValueError("infinite")
    r = sorted(u for u in p.ground_roots() if not nonnegative or u >= 0)
    if len(r) != p.count_roots(0 if nonnegative else -s.oo, s.oo):
        raise ValueError("non-rational real root")
    return r


def extrema(f):
    # Confirm each stationary point from the first nonzero Taylor coefficient.
    out = {"극대": [], "극소": []}
    for u in roots(s.diff(f, x)):
        v = f.subs(x, u)
        h = s.Poly(f.subs(x, x + u) - v, x)
        (order,), coef = h.terms()[-1]
        if order < 2:
            raise ValueError("stationarity")
        if order % 2 == 0:
            out["극대" if coef < 0 else "극소"].append((u, v))
    return out


def fmt(f):
    return str(f).replace("**", "^").replace("*", "·")


def integral(f, l, r):
    F = s.integrate(f, x)
    value = F.subs(x, r) - F.subs(x, l)
    if value != sum(
        c * s.Rational(r ** (n + 1) - l ** (n + 1), n + 1)
        for (n,), c in s.Poly(f, x).terms()
    ):
        raise ValueError("integral")
    return value


def solve(q, t, checked):
    m = re.fullmatch(
        r"두곡선y="
        + P
        + r"(?:과|와)y="
        + P
        + r"(?:으)?로둘러싸인부분의넓이를구하시오\.",
        q,
    )
    if m:
        f = parse(m[1]) - parse(m[2])
        r = roots(f)
        if len(r) < 2:
            return None
        areas = [abs(integral(f, l, h)) for l, h in itertools.pairwise(r)]
        return checked(
            sum(areas),
            f"Δy = {fmt(s.factor(f))},  Δy = 0 → x ∈ {r}",
            t(
                "교점마다 구간을 나눠 각 정적분의 절댓값을 더합니다.",
                "Split at every crossing and add absolute signed areas.",
            ),
            "A = " + " + ".join(map(str, areas)),
        )
    m = re.fullmatch(
        I
        + "≤x≤"
        + I
        + r"인모든실수x에대하여부등식-k≤"
        + P
        + "≤k가성립하도록하는양수k의최솟값을구하시오\\.",
        q,
    )
    if m:
        l, r = map(int, m.groups()[:2])
        f = parse(m[3])
        if l >= r:
            return None
        points = [l, *[u for u in roots(s.diff(f, x)) if l < u < r], r]
        values = [f.subs(x, u) for u in points]
        k = max(map(abs, values))
        if not k or not all(-k <= v <= k for v in values):
            return None
        return checked(
            k,
            t(
                "양 끝점과 구간 안의 정지점을 모두 비교합니다.",
                "Compare endpoints and interior stationary points.",
            ),
            f"f′(x) = {fmt(s.factor(s.diff(f, x)))}",
            f"x ∈ {points} → f(x) ∈ {values}",
            f"k = max |f(x)| = {k}",
        )
    m = re.fullmatch(
        r"함수f\(x\)="
        + P
        + r"(?:가|이)x=a에서(극소|극대)일때,a\+f\(a\)"
        + END
        + CONSTANT,
        q,
    )
    if m:
        f = parse(m[1])
        points = extrema(f)[m[2]]
        if len(points) != 1:
            return None
        u, v = points[0]
        return checked(
            u + v,
            t(
                "도함수의 부호 변화를 조사합니다.",
                "Classify by the derivative sign change.",
            ),
            f"f′(x) = {fmt(s.factor(s.diff(f, x)))}, f″({u}) = {s.diff(f, x, 2).subs(x, u)}",
            f"a = {u}, f(a) = {v}",
        )
    m = re.fullmatch(
        r"함수f\(x\)="
        + P
        + "에서x의값이"
        + I
        + "에서"
        + I
        + r"까지변할때의평균변화율과f'\(a\)의값이같게되도록하는"
        + I
        + "<a<"
        + I
        + r"인모든실수a의값의곱은q/p이다\.p\+q"
        + END
        + r"\(단,p와q는서로소인자연수이다\.\)",
        q,
    )
    if m:
        f = parse(m[1])
        l, r, u, v = map(int, m.groups()[1:])
        if l >= r or u >= v:
            return None
        slope = (f.subs(x, r) - f.subs(x, l)) / (r - l)
        g = s.Poly(s.diff(f, x) - slope, x)
        if (
            g.degree() != 2
            or g.discriminant() <= 0
            or g.count_roots(u, v) != 2
            or not g.eval(u)
            or not g.eval(v)
        ):
            return None
        product = g.nth(0) / g.nth(2)
        if product <= 0 or s.simplify(s.prod(g.all_roots()) - product) != 0:
            return None
        return checked(
            product.p + product.q,
            f"m = (f({r}) − f({l}))/({r} − ({l})) = {slope}",
            f"f′(a) − m = {fmt(g.as_expr().subs(x, a))} = 0",
            t(
                "두 근 모두 범위 안에 있으므로 근과 계수의 관계를 씁니다.",
                "Both roots are interior. Apply Vieta’s formula.",
            ),
            f"q/p = {product}",
        )
    m = re.fullmatch(
        r"수직선위를움직이는점P의시각t\(t≥0\)에서의속도v\(t\)가v\(t\)=([0-9t^+-]{1,40})\+k이다\.시각t="
        + I
        + "에서점P의위치는"
        + I
        + "이고,시각t="
        + I
        + "에서점P의위치는"
        + I
        + r"이다\.시각t="
        + I
        + "에서t="
        + I
        + r"까지점P의위치의변화량을구하시오\.\(단,k는상수이다\.\)",
        q,
    )
    if m:
        f = parse(m[1].replace("t", "x"))
        l, y, r, z, b, c = map(int, m.groups()[1:])
        if not (0 <= l < r and 0 <= b < c):
            return None
        k = (z - y - integral(f, l, r)) / (r - l)
        if integral(f + k, l, r) != z - y:
            return None
        return checked(
            integral(f + k, b, c),
            t(
                "변위는 속도의 부호를 유지해 적분합니다.",
                "Integrate signed velocity for displacement.",
            ),
            f"∫[{l},{r}] v(t) dt = {z - y} → k = {k}",
            f"∫[{b},{c}] ({fmt(f + k).replace('x', 't')}) dt",
        )
    return parameters(q, t, checked) or levels(q, t, checked) or lattice(q, t, checked)


def parameters(q, t, checked):
    m = re.fullmatch(
        r"함수f\(x\)="
        + A
        + "이실수전체의집합에서증가하도록하는실수a의최댓값을구하시오\\.",
        q,
    )
    if m:
        f = parse(m[1], True)
        d = s.Poly(s.diff(f, x), x)
        if d.degree() != 2 or not d.LC().is_number or d.LC() <= 0:
            return None
        disc = s.Poly(d.discriminant(), a)
        if disc.degree() != 2 or disc.LC() <= 0:
            return None
        limits = roots(disc.as_expr(), a)
        if not limits:
            return None
        k = max(limits)
        g = d.as_expr().subs(a, k)
        if g.subs(x, -d.nth(1).subs(a, k) / (2 * d.LC())) != 0:
            return None
        return checked(
            k,
            t(
                "도함수가 모든 실수에서 음이 아니려면 판별식이 0 이하여야 합니다.",
                "An upward quadratic derivative is nonnegative iff its discriminant is nonpositive.",
            ),
            f"f′(x) = {fmt(d.as_expr())}",
            f"D = {fmt(s.factor(disc.as_expr()))} ≤ 0 → {min(limits)} ≤ a ≤ {k}",
            f"a = {k} → f′(x) = {fmt(s.factor(g))}",
        )
    m = re.fullmatch(
        r"함수f\(x\)="
        + A
        + r"\+b는x="
        + I
        + r"에서극소이다\.함수f\(x\)의극댓값이"
        + I
        + r"일때,a\+b"
        + END
        + r"\(단,a와b는상수이다\.\)",
        q,
    )
    if m:
        g = parse(m[1], True)
        u, h = map(int, m.groups()[1:])
        condition = s.diff(g, x).subs(x, u)
        if s.degree(condition, a) != 1:
            return None
        (k,) = roots(condition, a)
        f = g.subs(a, k)
        points = extrema(f)
        if u not in dict(points["극소"]) or len(points["극대"]) != 1:
            return None
        v, y = points["극대"][0]
        b = h - y
        if extrema(f + b)["극대"] != [(v, h)]:
            return None
        return checked(
            k + b,
            t(
                "극소점에서 기울기가 0인 조건으로 a를 정합니다.",
                "Use zero slope at the minimum to determine a.",
            ),
            f"f′({u}) = {fmt(condition)} = 0 → a = {k}",
            f"f′(x) = {fmt(s.factor(s.diff(f, x)))}",
            f"f({v}) = {y} + b = {h} → b = {b}",
        )
    maximum = re.fullmatch(
        r"(?:상수a에대하여)?함수f\(x\)="
        + A
        + r"의(극댓값|극솟값)이(a|-?\d{1,4})일때,함수f\(x\)의(극댓값|극솟값)을구하시오\."
        + CONSTANT,
        q,
    )
    target = re.fullmatch(
        r"양수a에대하여함수f\(x\)를f\(x\)="
        + A
        + r"라하자\.함수f\(x\)의(극댓값|극솟값)이(-?\d{1,4}(?:/[1-9]\d{0,3})?)일때,f\("
        + I
        + r"\)"
        + END,
        q,
    )
    m = maximum or target
    if not m:
        return None
    g = parse(m[1], True)
    if s.degree(g, x) != 3 or not s.Poly(g, x).LC().is_number:
        return None
    h = a if m[3] == "a" else s.Rational(m[3])
    disc = s.discriminant(g - h, x)
    candidates = roots(disc, a, nonnegative=bool(target))
    kind = {"극댓값": "극대", "극솟값": "극소"}
    valid = []
    for k in candidates:
        if target and k <= 0:
            continue
        f = g.subs(a, k)
        pts = extrema(f)
        if not pts[kind[m[2]]] or pts[kind[m[2]]][0][1] != h.subs(a, k):
            continue
        value = f.subs(x, int(m[4])) if target else pts[kind[m[4]]][0][1]
        valid.append((k, value, pts))
    if len(valid) != 1:
        return None
    k, value, pts = valid[0]
    return checked(
        value,
        t(
            "극값 높이에서 수평선과 접하므로 중근 조건을 씁니다.",
            "At a local extremum the horizontal line produces a repeated root.",
        ),
        f"discₓ(f − ({h})) = {fmt(s.factor(disc))} = 0 → a ∈ {candidates}",
        t(
            "극대·극소와 부호 조건을 대조합니다.",
            "Check the sign and type of extremum.",
        ),
        f"a = {k}, max (x,y) = {pts['극대']}, min (x,y) = {pts['극소']}",
        f"f(x) = {fmt(g.subs(a, k))}",
    )


def levels(q, t, checked):
    positive = re.fullmatch(
        "방정식"
        + P
        + r"\+k=0의서로다른양의실근의개수가([2-4])가되도록하는정수k의개수를구하시오\.",
        q,
    )
    real = re.fullmatch(
        "방정식"
        + P
        + r"\+k=0이서로다른([2-4])개의실근을갖도록하는자연수k의개수를구하시오\.",
        q,
    )
    m = positive or real
    if not m:
        return None
    f = -parse(m[1])
    if s.degree(f, x) < 2:
        return None
    if real and m[2] == "2" and s.degree(f, x) % 2 == 0 and s.Poly(f, x).LC() > 0:
        return None  # arbitrarily high positive levels still intersect twice
    crit = roots(s.diff(f, x))
    if positive:
        crit = [0, *[u for u in crit if u > 0]]
    cuts = sorted({f.subs(x, u) for u in crit})
    if not cuts or cuts[-1] - cuts[0] > 250:
        return None
    domain = [f.subs(x, u) for u in crit]
    right = s.oo * s.Poly(f, x).LC()
    if not positive:
        domain.insert(0, right * (-1) ** s.degree(f, x))
    domain.append(right)
    valid = []
    for k in range(int(s.ceiling(cuts[0])), int(s.floor(cuts[-1])) + 1):
        if real and k < 1:
            continue
        # One intersection in each open monotone interval plus distinct endpoints.
        count = sum(
            1 for l, r in itertools.pairwise(domain) if min(l, r) < k < max(l, r)
        )
        count += domain[1:-1].count(k)
        poly = s.Poly(f - k, x)
        actual = poly.count_roots(0 if positive else -s.oo, s.oo)
        if positive and poly.eval(0) == 0:
            actual -= 1
        if actual != count:
            return None
        if count == int(m[2]):
            valid.append(k)
    return checked(
        len(valid),
        f"k = {fmt(f)},  x ∈ " + ("(0,∞)" if positive else "ℝ"),
        t(
            "각 단조 구간에서 수평선과의 교점을 세고 극점은 한 번만 셉니다.",
            "Count horizontal crossings on monotone intervals and count each turning point once.",
        ),
        f"x → k : {list(zip(crit, [f.subs(x, u) for u in crit]))}",
        t("다항식 실근 개수로 다시 확인한 후보", "Checked by real root counts")
        + f" k ∈ {valid}",
    )


def lattice(q, t, checked):
    """Monic cubic with no strict change of sign on either parity lattice."""
    rational = r"(-?\d{1,4}(?:/[1-9]\d{0,3})?)"
    m = re.fullmatch(
        r"최고차항의계수가1인삼차함수f\(x\)가다음조건을만족시킨다\.함수f\(x\)에대하여f\(k-1\)f\(k\+1\)<0을만족시키는정수k는존재하지않는다\.f'\("
        + rational
        + r"\)="
        + rational
        + r",f'\("
        + rational
        + r"\)<0일때,f\("
        + I
        + r"\)"
        + END,
        q,
    )
    if not m:
        return None
    r, d, u = map(s.Rational, m.groups()[:3])
    target = int(m[4])
    possible = set()
    for j in range(int(s.floor(u)) - 2, int(s.floor(u)) + 2):
        pair = (x - j) * (x - j - 1)
        coeff = 2 * r - 2 * j - 1
        if coeff == 0:
            if pair.subs(x, r) == d:
                return None
            continue
        z = r + (pair.subs(x, r) - d) / coeff
        if not j - 1 <= z <= j + 2:
            continue
        f = s.expand(pair * (x - z))
        slope = s.diff(f, x)
        if slope.subs(x, u) >= 0 or slope.subs(x, r) != d:
            continue
        # Outside this finite window both sample points lie beyond all roots.
        if any(f.subs(x, k - 1) * f.subs(x, k + 1) < 0 for k in range(j - 2, j + 4)):
            continue
        possible.add(f)
    if len(possible) != 1:
        return None
    f = possible.pop()
    value = f.subs(x, target)
    if s.prod(target - root for root in s.Poly(f, x).all_roots()) != value:
        return None
    return checked(
        value,
        t(
            "짝수열과 홀수열 각각에서 양 끝의 부호는 다릅니다. 이웃한 두 값의 곱이 음수가 아니므로 각 열에 영점이 있습니다.",
            "On each parity lattice the signs at infinity differ. A zero is required on each lattice.",
        ),
        t(
            "두 정수근의 거리가 3 이상이면 각 근의 좌우 1 이내에 다른 근이 필요해 세 번째 근 하나로는 부족합니다. 두 근을 j, j+1로 둡니다.",
            "If the roots were at least 3 apart, each would need another root within distance 1. Hence take j and j+1.",
        ),
        t(
            "세 번째 근 z도 [j−1,j+2] 밖이면 그 근만 가로지르는 정수 간격이 생깁니다. 도함수가 음수인 점은 양 끝 근 사이에 있습니다.",
            "A third root outside [j−1,j+2] permits an isolated sign crossing. Negative slope occurs only between the outer roots.",
        ),
        f"f(x)=(x−j)(x−j−1)(x−z),  {u}−2 < j < {u}+1",
        f"f′({r}) = ({r}−j)({r}−j−1) + (2·({r})−2j−1)({r}−z) = {d}",
        t(
            "정수 후보마다 도함수와 근 주변의 부호 조건을 다시 대입합니다.",
            "Recheck the slope and neighboring signs for every candidate.",
        ),
        f"f(x) = {fmt(s.factor(f))} = {fmt(f)} → f({target}) = {value}",
    )

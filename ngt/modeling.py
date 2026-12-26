"""Small compositional Korean models. No evaluation of user-supplied Python."""

import itertools
import math
import re
from fractions import Fraction

import sympy as sp

from .advanced import fmt, parse, x


class VerificationError(ValueError):
    """An independent check rejected a generated result."""


def check(ok):
    if not ok:
        raise VerificationError("검산 불일치 / independent check failed")


def need(ok):
    if not ok:
        raise ValueError("조건 또는 정의역 확인 / check constraints or domain")


INT = r"-?[0-9]{1,4}"
NUM = rf"{INT}(?:/[1-9][0-9]{{0,3}})?"
INDEX = r"[1-9][0-9]?"
SYMBOL = r"vec\([a-z]\)"
VECTOR = rf"{SYMBOL}=\({INT},{INT}(?:,{INT})?\)"
POINT = rf"(?:a_{INDEX}|S_{INDEX}-S_{INDEX})={NUM}"
GOAL = r"(?:의값|값)?(?:을|를)?(?:구하시오|구하여라|구하라)\."
WHEN = r"(?:일때,?|에대하여|이면,?|인경우,?)"
TRIG = r"(?:sin|cos|tan|sec|csc|cot)"
POLY = r"[0-9xya+()^-]{1,32}"
COORD = rf"\({INT},{INT}\)"


def rule(name, pattern, variables, domain="real", units=()):
    return name, pattern, variables, domain, (), units


AFFINE = r"-?(?:[0-9]{1,3}|[ab])?x(?:[+-](?:[0-9]{1,3}|[ab]))?"
GRAMMAR = [
    rule(
        "asymptotes",
        rf"유리함수y=\((?P<numerator>{AFFINE})\)/\((?P<denominator>{AFFINE})\)의(?:그래프의)?두점근선의교점의좌표가(?P<point>{COORD}){WHEN}(?P<goal>[ab0-9()+^-]{{1,20}}){GOAL}(?:\(단,a,b는상수이다\.\))?",
        ("a", "b"),
        "nonzero denominator, distinct asymptotes",
    ),
    rule(
        "progression",
        rf"(?P<positive>공비가양수인|모든항이양수인)?(?P<kind>등차|등비)수열\{{a_n\}}(?:에대하여|에서|의첫째항부터제n항까지의합을S_n이라하자\.)(?P<data>{POINT}(?:,{POINT}){{1,4}}){WHEN}(?P<goal>[aS]_{INDEX}){GOAL}",
        ("a_1", "d_or_r"),
        "n≥1",
    ),
    rule(
        "vector_form",
        rf"(?P<count>두|세)?벡터(?P<data>{VECTOR}(?:,{VECTOR}){{0,2}}){WHEN}벡터(?P<expression>-?[0-9]{{0,3}}{SYMBOL}(?:[+-][0-9]{{0,3}}{SYMBOL}){{0,4}})의(?P<goal>(?:모든)?성분의합|크기|길이)(?:을|를)구하시오\.",
        (),
        "Euclidean",
    ),
    rule(
        "moment",
        rf"이항분포B\(n,(?P<p>{NUM})\)(?:을|를)따르는확률변수X에대하여(?P<stat>[VE])\((?P<transform>-?(?:[0-9]{{1,3}}(?:/[1-9][0-9]{{0,2}})?)?X(?:[+-][0-9]{{1,3}})?)\)=(?P<value>{NUM}){WHEN}(?P<goal>n){GOAL}",
        ("X", "n"),
        "n≥1, 0<p<1",
    ),
    rule(
        "motion",
        rf"수직선위를움직이는점(?P<body>[A-Z])의시각t\(t(?P<bound>≥|>|>=)0\)에서의(?P<quantity>위치x|속도v\(t\))(?:가|는)(?P<lhs>v\(t\)|x)=(?P<law>[0-9t^()+-]{{1,50}})이다\.t=(?P<time>{INT})에서(?:점(?P=body)의)?(?P<goal>위치|속도|가속도|속력)(?:을|를)구하시오\.",
        ("t",),
        "t constrained by source",
    ),
    rule(
        "translate",
        rf"함수y=(?P<f>{NUM}/x|[0-9x^()+-]{{1,45}})의그래프를(?P<axis>[xy])축의방향으로(?P<delta>{INT})만큼평행이동시킨그래프가점\((?P<point>{INT}),a\)(?:을|를)지난다\.(?P<goal>a){GOAL}",
        ("x", "a"),
    ),
    rule(
        "trig_form",
        rf"(?P<given>{TRIG})θ=(?P<value>{NUM}){WHEN}(?P<goal>{TRIG}(?:\^[234])?θ(?:[×*/+-]{TRIG}(?:\^[234])?θ){{0,5}}){GOAL}",
        ("θ",),
        "all compatible quadrants",
    ),
    rule(
        "log_power",
        rf"양수(?P<var>[a-z])에대하여(?P=var)\^\((?P<exponent>{NUM})\)=(?P<value>{NUM}){WHEN}(?P<goal>log)_\{{(?P<base>{INDEX})\}}(?P=var){GOAL}",
        (),
        "positive reals",
    ),
    rule(
        "product_coefficient",
        rf"(?:다항식)?(?P<product>(?:\([0-9x^+-]{{1,30}}\)(?:\^{INDEX})?){{2,5}})의전개식에서(?P<goal>x(?:\^{INDEX})?)의계수를구하시오\.",
        ("x",),
        "polynomial",
    ),
    rule(
        "matrix",
        rf"(?:두)?행렬A=\[(?P<A>{COORD},{COORD})\](?:,B=\[(?P<B>{COORD},{COORD})\])?{WHEN}(?P<goal>det\(A\)|det\(AB\)|AB|BA|A\^2){GOAL}",
        (),
        "2×2",
    ),
]


def asymptotes(f, t):
    """Recover unknown affine coefficients from horizontal and vertical limits."""
    a, b = sp.symbols("a b", real=True)

    def coeff(raw):
        sign = -1 if raw.startswith("-") else 1
        term = raw.lstrip("+-")
        if term in ("a", "b"):
            return sign * (a if term == "a" else b)
        return sp.Integer(sign * int(term or 1))

    def affine(raw):
        first, second = raw.split("x")
        return coeff(first), coeff(second) if second else sp.Integer(0)

    A, B = affine(f["numerator"])
    C, D = affine(f["denominator"])
    h, k = map(int, f["point"][1:-1].split(","))
    matrix, rhs = sp.linear_eq_to_matrix([C * h + D, A - k * C], (a, b))
    need(matrix.det() != 0)
    binding = dict(zip((a, b), matrix.inv() * rhs))
    A, B, C, D = (v.subs(binding) for v in (A, B, C, D))
    need(C != 0 and A * D - B * C != 0)
    graph = (A * x + B) / (C * x + D)
    check(
        sp.limit(graph, x, sp.oo) == k
        and sp.limit(graph, x, h, dir="+") in (-sp.oo, sp.oo)
    )
    result = parse(f["goal"].replace("b", "x"), parameter=True).subs(
        {x: binding[b], a: binding[a]}
    )
    return result, (
        t(
            "분모의 영점이 수직 점근선이고 최고차항의 계수비가 수평 점근선입니다.",
            "Use the denominator zero and the ratio of leading coefficients.",
        ),
        f"a={binding[a]}, b={binding[b]}",
        t(
            "약분으로 사라지는 점이 없는지 확인하고 극한을 대조했습니다.",
            "Checked non-cancellation and both limits.",
        ),
    )


def vector_form(f, t):
    vectors = {}
    for name, coords in re.findall(r"vec\(([a-z])\)=\(([^)]+)\)", f["data"]):
        need(name not in vectors)
        vectors[name] = tuple(map(int, coords.split(",")))
    need(len({len(v) for v in vectors.values()}) == 1)
    if "count" in f:
        need(len(vectors) == {"두": 2, "세": 3}[f["count"]])
    weights = dict.fromkeys(vectors, 0)
    for sign, mag, name in re.findall(
        r"([+-]?)([0-9]*)vec\(([a-z])\)", f["expression"]
    ):
        need(name in vectors)
        weights[name] += (-1 if sign == "-" else 1) * int(mag or 1)
    matrix = sp.Matrix(list(vectors.values()))
    result = matrix.T * sp.Matrix(list(weights.values()))
    for j, component in enumerate(result):
        check(component == sum(weights[k] * v[j] for k, v in vectors.items()))
    ans = sum(result) if "합" in f["goal"] else result.norm()
    return ans, (
        t(
            "각 벡터에 계수를 곱한 뒤 같은 위치의 성분끼리 더합니다.",
            "Scale the vectors, then add matching coordinates.",
        ),
        str(tuple(result)),
        f"{f['goal']} = {ans}",
    )


def progression(f, t):
    points = []
    for lhs, rhs in re.findall(r"([aS]_\d+(?:-S_\d+)?)=(-?\d+(?:/\d+)?)", f["data"]):
        ids = list(map(int, re.findall(r"\d+", lhs)))
        if len(ids) == 2:
            need(ids[0] == ids[1] + 1)
        points.append((ids[0], sp.Rational(rhs)))
    points.sort()
    need(len({i for i, _ in points}) == len(points))
    (i, u), (j, v) = points[:2]
    linear = f["kind"] == "등차"
    if linear:
        need(not f.get("positive"))
        candidates = [(v - u) / (j - i)]
    else:
        need(u != 0 and v != 0 and j - i <= 24)
        root, exact = sp.integer_nthroot(abs((v / u).p), j - i)
        den, exact2 = sp.integer_nthroot((v / u).q, j - i)
        need(exact and exact2)
        r = sp.Rational(root, den)
        candidates = [r, -r]
    answers = []
    for step in candidates:
        if not linear and f.get("positive") and step <= 0:
            continue
        first = u - (i - 1) * step if linear else u / step ** (i - 1)
        if f.get("positive") == "모든항이양수인" and first <= 0:
            continue
        n = int(f["goal"][2:])
        terms = [first]
        for _ in range(max(n, points[-1][0]) - 1):
            terms.append(terms[-1] + step if linear else terms[-1] * step)
        if any(terms[k - 1] != val for k, val in points):
            continue
        direct = first + (n - 1) * step if linear else first * step ** (n - 1)
        value = terms[n - 1]
        if f["goal"][0] == "S":
            value = sum(terms[:n])
            direct = (
                n * (first + direct) / 2
                if linear
                else first * n
                if step == 1
                else first * (step**n - 1) / (step - 1)
            )
        check(value == direct)
        answers.append((step, first, value))
    need(len({ans[2] for ans in answers}) == 1)
    return answers[0][2], (
        t(
            "항 번호의 차이로 공차 또는 공비를 구합니다. 가능한 부호를 모두 확인합니다.",
            "Use the index gap. Check both signs of a possible ratio.",
        ),
        *(
            f"a_1={start}, {'d' if linear else 'r'}={step}"
            for step, start, _ in answers
        ),
        t(
            "항을 차례대로 만들어 주어진 조건 및 일반항과 대조했습니다.",
            "Checked by iteration and the closed form.",
        ),
    )


def moment(f, t):
    p, y = map(Fraction, (f["p"], f["value"]))
    need(0 < p < 1)
    m = re.fullmatch(r"(-?)([0-9/]+)?X([+-]\d+)?", f["transform"])
    scale = (-1 if m[1] else 1) * Fraction(m[2] or 1)
    offset = int(m[3] or 0)
    need(scale)
    var = f["stat"] == "V"
    n = y / (scale**2 * p * (1 - p)) if var else (y - offset) / (scale * p)
    need(n.denominator == 1 and 1 <= n <= 200)
    n = int(n)
    # Sum the transformed distribution directly, independent of the shortcut.
    pairs = [
        (scale * k + offset, math.comb(n, k) * p**k * (1 - p) ** (n - k))
        for k in range(n + 1)
    ]
    mean = sum(z * w for z, w in pairs)
    check((sum((z - mean) ** 2 * w for z, w in pairs) if var else mean) == y)
    return n, (
        "V(aX+b)=a²np(1−p)" if var else "E(aX+b)=anp+b",
        f"a={scale}, b={offset}, p={p}",
        t(
            "변환된 분포의 확률을 직접 합산해 확인했습니다.",
            "Verified by summing over the transformed distribution.",
        ),
    )


def trig_form(f, t):
    y = sp.Rational(f["value"])
    given = f["given"]
    if given in ("sec", "csc", "cot"):
        need(y != 0)
        given = {"sec": "cos", "csc": "sin", "cot": "tan"}[given]
        y = 1 / y
    if given == "tan":
        c = 1 / sp.sqrt(1 + y * y)
        pairs = [(y * c, c), (-y * c, -c)]
    else:
        need(abs(y) <= 1)
        z = sp.sqrt(1 - y * y)
        pairs = [(y, z), (y, -z)] if given == "sin" else [(z, y), (-z, y)]
    answers = []
    parts = re.findall(rf"([×*/+-]?)({TRIG})(?:\^([234]))?θ", f["goal"])
    for u, v in pairs:
        check(sp.simplify(u * u + v * v) == 1)
        bindings = {"sin": u, "cos": v}
        if u:
            bindings.update(csc=1 / u, cot=v / u)
        if v:
            bindings.update(sec=1 / v, tan=u / v)
        total, term = 0, 1
        for op, name, power in parts:
            need(name in bindings)
            z = bindings[name] ** int(power or 1)
            if op in ("+", "-"):
                total += term
                term = 1 if op == "+" else -1
            if op == "/":
                need(z != 0)
                term /= z
            else:
                term *= z
        value = sp.simplify(total + term)
        angle = sp.atan2(u, v)
        terms = []
        for op, name, power in parts:
            fun = getattr(sp, name)
            atom = fun(angle) ** int(power or 1)
            if op in ("+", "-") or not terms:
                terms.append(-atom if op == "-" else atom)
            elif op == "/":
                terms[-1] /= atom
            else:
                terms[-1] *= atom
        check(abs(sp.N(sum(terms) - value, 25)) < 1e-15)
        answers.append(value)
    need(answers[0] == answers[1])
    return answers[0], (
        "sin²θ + cos²θ = 1",
        t(
            "가능한 두 부호를 모두 대입하고 각도에서 다시 계산했습니다.",
            "Substitute both signs and recompute from the angle.",
        ),
        f"{f['goal']} = {answers[0]}",
    )


def product_coefficient(f, t):
    k = int(f["goal"].partition("^")[2] or 1)
    factors = []
    for body, power in re.findall(r"\(([^()]+)\)(?:\^(\d+))?", f["product"]):
        factors.extend([sp.Poly(parse(body), x)] * int(power or 1))
    need(len(factors) <= 24 and k <= 48)
    terms = [1] + [0] * k
    for p in factors:
        terms = [
            sum(c * terms[n - i] for (i,), c in p.terms() if i <= n)
            for n in range(k + 1)
        ]
    check(math.prod(factors).nth(k) == terms[k])
    return terms[k], (
        t(
            "각 인수의 계수를 차례대로 합성합니다.",
            "Convolve the coefficient lists in order.",
        ),
        f"c(0…{k})={terms}",
        t(
            "다항식 곱셈으로 다시 확인했습니다.",
            "Checked by polynomial multiplication.",
        ),
    )


def matrix(f, t):
    def read(raw):
        return sp.Matrix(2, 2, list(map(int, re.findall(r"-?\d+", raw))))

    left = read(f["A"])
    target = f["goal"]
    need(("B" in target) == ("B" in f))
    right = read(f["B"]) if "B" in f else left
    if target == "BA":
        left, right = right, left
    result = left if target == "det(A)" else left * right

    def det(m):
        return m[0, 0] * m[1, 1] - m[0, 1] * m[1, 0]

    check(result.det() == det(left) * (1 if target == "det(A)" else det(right)))
    if target != "det(A)":
        for i, j in itertools.product(range(2), repeat=2):
            check(result[i, j] == sum(left[i, k] * right[k, j] for k in range(2)))
    return result.det() if target.startswith("det") else str(result.tolist()), (
        t("행과 열의 순서를 유지합니다.", "Keep the row and column order."),
        str(result.tolist()),
        f"det={result.det()}",
    )


def motion(f, t):
    need(f["lhs"] == f["quantity"][2:])
    time = int(f["time"])
    need(time > 0 or (time == 0 and f["bound"] != ">"))
    order = {"위치": 0, "속도": 1, "속력": 1, "가속도": 2}[f["goal"]] - int(
        f["lhs"] == "v(t)"
    )
    need(order >= 0)
    poly = parse(f["law"].replace("t", "x"))
    derivative = poly.diff(x, order)
    value = derivative.subs(x, time)
    check(
        value
        == math.factorial(order) * sp.expand(poly.subs(x, x + time)).coeff(x, order)
    )
    return abs(value) if f["goal"] == "속력" else value, (
        t(
            "위치를 미분하면 속도, 속도를 미분하면 가속도입니다.",
            "Differentiate position for velocity and velocity for acceleration.",
        ),
        fmt(derivative).replace("x", "t"),
        f"t={time}",
        t(
            "시간 원점을 옮긴 뒤 해당 차수의 계수와 비교했습니다.",
            "Checked the shifted polynomial coefficient.",
        ),
    )


def translate(f, t):
    dx, dy = (int(f["delta"]), 0) if f["axis"] == "x" else (0, int(f["delta"]))
    z = int(f["point"])
    poly = sp.Rational(f["f"][:-2]) / x if f["f"].endswith("/x") else parse(f["f"])
    shifted = poly.subs(x, x - dx) + dy
    value = shifted.subs(x, z)
    need(value.is_finite)
    check(value - dy == poly.subs(x, z - dx))
    return value, ("g(x)=f(x−h)+k", f"h={dx}, k={dy}", f"g({z})={value}")


def log_power(f, t):
    exp, y = map(sp.Rational, (f["exponent"], f["value"]))
    base = int(f["base"])
    need(base > 1 and y > 0 and exp != 0 and abs(exp.p) <= 30 and exp.q <= 30)
    k = next((j for j in range(-32, 33) if sp.Integer(base) ** j == y), None)
    need(k is not None)
    result = k / exp
    check(sp.Integer(base) ** (result * exp) == y)
    return result, ("log_b(u^r) = r log_b(u)", f"{exp} × log_{base}({f['var']})={k}")


SOLVERS = {
    fn.__name__: fn
    for fn in (
        progression,
        asymptotes,
        vector_form,
        moment,
        trig_form,
        product_coefficient,
        matrix,
        motion,
        translate,
        log_power,
    )
}

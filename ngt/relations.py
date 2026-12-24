"""Closed Korean relation grammars with independent checks of each candidate."""

import math
import re
from fractions import Fraction

import sympy as s

from .advanced import fmt, integral, parse, roots, x

INT = r"-?[0-9]{1,4}"
NAT = r"[1-9][0-9]{0,2}"
POLY = r"[0-9x()+^-]{1,55}"
END = r"의값을구하시오\."
TERM = rf"(?:{NAT}[CP][0-9]{{1,3}}|[0-9]{{1,3}}!)"
SEEDS = rf"a_{NAT}={INT}(?:,a_{NAT}={INT})?"
INDEX = r"a_(?:\{n\+[12]\}|n)"
SIDE = rf"-?(?:[1-9]?[0-9]?{INDEX}|[0-9]{{0,3}}n|[0-9]{{1,4}})"
EXPR = rf"{SIDE}(?:[+-]{SIDE}){{0,4}}"
LAW = rf"{EXPR}={EXPR}"
GOAL = rf"(?:a_{NAT}(?:[+-]a_{NAT}){{0,8}}의값|\|?a_k\|?={INT}을만족시키는{NAT}이하의자연수k의개수)"
COORD = rf"\({INT},{INT}(?:,{INT})?\)"
LIMIT = rf"lim_\{{x→{INT}[+-]\}}f\(x\)=[0-9a^()+-]{{1,30}}"
GRAMMAR = [
    (
        "continuity",
        rf"함수f\(x\)가x=(?P<point>{INT})에서연속이고(?P<first>{LIMIT}),(?P<second>{LIMIT})(?:을|를)만족시킬때,?(?P<goal>a|(?:a[+-])?f\({INT}\)){END}(?:\(단,a는상수이다\.\))?",
        ("x", "a"),
        "real",
        (),
        (),
    ),
    (
        "series",
        rf"공차가(?P<difference>{INT})인등차수열\{{a_n\}}의첫째항부터제n항까지의합을S_n이라하자\.S_k=(?P<first>{INT}),S_\{{k\+(?P<gap>{NAT})\}}=(?P<second>{INT})(?:을|를)만족시키는자연수k에대하여(?P<goal>a_(?:[1-9][0-9]?)?k){END}",
        ("k", "a_1"),
        "positive integer k",
        (),
        (),
    ),
    (
        "definite",
        rf"(?P<goal>∫)_\{{(?P<lower>{INT})\}}\^\{{(?P<upper>{INT})\}}(?P<function>{POLY})dx{END}",
        ("x",),
        "real",
        (),
        (),
    ),
    (
        "vectors",
        rf"(?:두)?벡터(?:vec\(a\)|a)=(?P<first>{COORD}),(?:vec\(b\)|b)=(?P<second>{COORD})(?:에대하여|일때,?)(?P<goal>(?:vec\(a\)|a)·(?:vec\(b\)|b)|\|a[+-]b\|){END}",
        ("a", "b"),
        "Euclidean",
        (),
        (),
    ),
    (
        "counting",
        rf"(?P<goal>{TERM}(?:[+×*-]{TERM}){{0,7}}){END}",
        (),
        "0 ≤ r ≤ n ≤ 100",
        (),
        (),
    ),
    (
        "harmonic",
        r"함수f\(x\)=(?P<function>[0-9+sincox-]{1,45})의(?P<goal>최댓값|최솟값)을구하시오\.",
        ("x",),
        "real",
        (),
        (),
    ),
    (
        "chord",
        rf"반지름(?:의길이가|이)(?P<radius>{NAT})인원에내접하는삼각형(?P<vertices>[A-Z]{{3}})에서sin(?P<angle>[A-Z])=(?P<sine>{NAT}/{NAT}|1)일때,?선분(?P<goal>[A-Z]{{2}})의길이를구하시오\.",
        ("R", "θ"),
        "0 < θ < π",
        (),
        (),
    ),
    (
        "binomial",
        rf"확률변수X가이항분포B\(n,(?P<probability>{NAT}/{NAT})\)(?:을|를)따르고(?P<moment>[VE])\(X\)=(?P<observed>{NAT}(?:/{NAT})?)일때,?(?P<goal>n){END}",
        ("n", "X"),
        "positive integer n, 0 < p < 1",
        (),
        (),
    ),
    (
        "tangent",
        rf"곡선y=(?P<function>{POLY})위의점\((?P<point>{INT}),(?P<height>{INT})\)에서의접선이점\((?P<target>{INT}),a\)(?:을|를)지날때,?(?P<goal>a){END}",
        ("x", "y", "a"),
        "real",
        (),
        (),
    ),
    (
        "secant",
        rf"함수f\(x\)=(?P<function>{POLY})에서x의값이(?P<start>{INT})에서a까지변할때의평균변화율이f[′']\((?P<point>{INT})\)의값과같게되도록하는(?P<sign>양수|음수|실수)(?P<goal>a){END}",
        ("x", "a"),
        "a distinct from start",
        (),
        (),
    ),
    (
        "intersections",
        rf"곡선y=(?P<function>{POLY})(?:과|와)직선y=(?P<line>{POLY})\+k가서로다른두점에서만만나도록하는모든실수k의값의(?P<goal>곱|합)을구하시오\.",
        ("x", "y", "k"),
        "real",
        (),
        (),
    ),
    (
        "recurrence",
        rf"수열\{{a_n\}}(?:은|이)(?:(?P<initial>{SEEDS})이고,?)?모든자연수n에대하여(?P<relation>{LAW})(?:을|를)만족시킨다\.(?:(?P<given>{SEEDS})일때,?)?(?P<goal>{GOAL})(?:을|를)구하시오\.",
        ("n", "k", "a_n"),
        "n ≥ 1, real terms",
        (),
        (),
    ),
]


def require(condition):
    if not condition:
        raise ValueError("inconsistent or underdetermined relation")


def counting(raw):
    # Maintain products until a sum boundary. The second path uses factorial ratios.
    sums = [0, 0]
    products = [1, 1]
    for op, term in re.findall(rf"([+×*-]?)({TERM})", raw):
        if op in ("+", "-"):
            sums = [a + b for a, b in zip(sums, products)]
            products = [-1 if op == "-" else 1] * 2
        n = int(re.split("[!CP]", term)[0])
        r = n if term.endswith("!") else int(re.split("[CP]", term)[1])
        require(0 <= r <= n <= 100)
        products[0] *= math.comb(n, r) if "C" in term else math.perm(n, r)
        products[1] *= math.factorial(n) // (
            math.factorial(n - r) * (math.factorial(r) if "C" in term else 1)
        )
    require(products[0] + sums[0] == products[1] + sums[1])
    return products[0] + sums[0]


def recurrence(f, t):
    require(bool(f.get("initial")) != bool(f.get("given")))
    raw = f.get("initial") or f["given"]
    seeds = {int(i): Fraction(v) for i, v in re.findall(r"a_(\d+)=(-?\d+)", raw)}
    law = f["relation"]
    require(not re.search("[+-]{2}", law))

    def terms(side):
        parts = re.findall(
            rf"[+-]?(?:[0-9]{{0,2}}{INDEX}|[0-9]{{0,3}}n|[0-9]{{1,4}})", side
        )
        require("".join(parts) == side)
        for part in parts:
            sign, coef, name = re.fullmatch(r"([+-]?)([0-9]*)(.*)", part).groups()
            yield (-1 if sign == "-" else 1) * int(coef or 1), name

    left, right = [list(terms(side)) for side in law.split("=")]
    names = ["a_n", "a_{n+1}", "a_{n+2}"]

    def weight(key):
        return sum(c for c, k in left if k == key) - sum(
            c for c, k in right if k == key
        )

    weights = list(map(weight, names))
    order = 2 if "a_{n+2}" in law else 1
    start = min(seeds)
    require(
        weights[order]
        and sorted(seeds) == list(range(start, start + order))
        and len(seeds) == raw.count("=")
    )
    goal = f["goal"]
    count = re.fullmatch(
        r"(\|?)a_k\1=(-?\d+)을만족시키는(\d+)이하의자연수k의개수", goal
    )
    targets = re.findall(r"([+-]?)a_(\d+)", goal)
    require(count or targets)
    limit = int(count[3]) if count else max(int(i) for _, i in targets)
    require(max(max(seeds), limit) <= 200)
    seq = seeds.copy()

    def derive(n, j):
        require(weights[j])
        rest = (
            weight("")
            + weight("n") * n
            + sum(weights[i] * seq[n + i] for i in range(order + 1) if i != j)
        )
        seq[n + j] = Fraction(-rest, weights[j])

    for n in range(start - 1, 0, -1):
        derive(n, 0)
    for n in range(start, limit - order + 1):
        derive(n, order)
    # Check both original sides without rearranging or combining coefficients.
    for n in range(1, max(seq) - order + 1):
        env = {"": 1, "n": n, **{names[i]: seq[n + i] for i in range(order + 1)}}

        def evaluate(side, env=env):
            return sum(c * env[k] for c, k in side)

        require(evaluate(left) == evaluate(right))
    if count:
        value = sum(
            (abs(seq[i]) if count[1] else seq[i]) == int(count[2])
            for i in range(1, limit + 1)
        )
    else:
        value = sum((-1 if sign == "-" else 1) * seq[int(i)] for sign, i in targets)
    sample = ", ".join(f"a_{i}={seq[i]}" for i in sorted(seq)[:6])
    return str(value), (
        t(
            "주어진 항에서 양방향으로 점화식을 푼다.",
            "Propagate from the given terms in both directions.",
        ),
        law,
        sample,
        t(
            "각 항을 원래 등식 양변에 대입해 확인했다.",
            "Checked both original sides at each index.",
        ),
    )


def parameter_candidates(equation, positive_index=False):
    values = roots(equation)
    if positive_index:
        values = [v for v in values if v > 0 and v.is_integer]
    require(len(values) == 1 and equation.subs(x, values[0]) == 0)
    return values[0]


def continuity(f, t):
    point = int(f["point"])
    forms = {}
    for name in ("first", "second"):
        limit, rhs = f[name].split("=")
        direction = limit.split("}")[0][-1]
        require(int(limit.split("→")[1].split("}")[0][:-1]) == point)
        forms[direction] = parse(rhs.replace("a", "x"))
    require(set(forms) == {"+", "-"})
    a = parameter_candidates(forms["+"] - forms["-"])
    y = forms["+"].subs(x, a)
    require(forms["-"].subs(x, a) == y)
    goals = {"a": a, f"f({point})": y, f"a+f({point})": a + y, f"a-f({point})": a - y}
    require(f["goal"] in goals)
    return str(goals[f["goal"]]), (
        t(
            "연속이므로 좌극한과 우극한이 함수값과 같다.",
            "Continuity equates both limits to the function value.",
        ),
        f"{fmt(forms['-'])} = {fmt(forms['+'])}".replace("x", "a"),
        f"a={a}, f({point})={y}",
    )


def series(f, t):
    d, u, v, g = map(s.Integer, (f["difference"], f["first"], f["second"], f["gap"]))
    # Eliminate the first term by subtracting partial sums over the gap.
    first = (v - u) / g - d * (2 * x + g - 1) / 2
    equation = s.expand(x * (2 * first + (x - 1) * d) / 2 - u)
    k = parameter_candidates(equation, True)
    require(k + g <= 2000)
    initial = first.subs(x, k)
    for n, total in ((k, u), (k + g, v)):
        require(sum(initial + i * d for i in range(int(n))) == total)
    index = int(f["goal"][2:-1] or 1) * k
    require(index > 0)
    return str(initial + (index - 1) * d), (
        t(
            "두 부분합의 차는 사이에 있는 항들의 합이다.",
            "Subtract the partial sums to isolate the intervening terms.",
        ),
        f"S_(k+{g}) − S_k = {v - u}",
        f"a_1 = {fmt(first)}".replace("x", "k"),
        f"k={k}, a_1={initial}",
        t("두 구간 모두 직접 더해 확인했다.", "Checked both sums term by term."),
    )


def solve(op, f, t):
    if op == "continuity":
        return continuity(f, t)
    if op == "series":
        return series(f, t)
    if op == "recurrence":
        return recurrence(f, t)
    if op == "definite":
        lo, hi = int(f["lower"]), int(f["upper"])
        poly = parse(f["function"])
        value = integral(poly, lo, hi)
        anti = s.integrate(poly, x)
        require(s.expand(anti.diff(x) - poly) == 0)
        steps = (
            f"F(x)={fmt(anti)}",
            f"F({hi}) − F({lo})",
            t("항별 적분값과 대조했다.", "Checked by termwise integration."),
        )
    elif op == "vectors":
        a, b = [
            s.Matrix([int(k) for k in f[key][1:-1].split(",")])
            for key in ("first", "second")
        ]
        require(len(a) == len(b))
        dot = a.dot(b)
        require(4 * dot == (a + b).norm() ** 2 - (a - b).norm() ** 2)
        if "·" in f["goal"]:
            value = dot
        else:
            sign = 1 if "+" in f["goal"] else -1
            value = (a + sign * b).norm()
            require(value**2 == a.dot(a) + b.dot(b) + 2 * sign * dot)
        steps = (
            t("같은 위치의 성분을 곱해 더한다.", "Sum coordinate products."),
            f"a·b={dot}",
            "4(a·b)=|a+b|²−|a−b|²",
        )
    elif op == "counting":
        value = counting(f["goal"])
        steps = (
            t(
                "순서는 순열, 순서 없는 선택은 조합으로 계산한다.",
                "Use permutations for ordered selections and combinations otherwise.",
            ),
            f["goal"],
            "P(n,r)=n!/(n-r)!, C(n,r)=P(n,r)/r!",
        )
    elif op == "chord":
        r = int(f["radius"])
        u = Fraction(f["sine"])
        v = set(f["vertices"])
        require(
            len(v) == 3
            and f["angle"] in v
            and v - {f["angle"]} == set(f["goal"])
            and 0 < u <= 1
        )
        value = 2 * r * u
        require(value**2 == 2 * r * r * (1 - (1 - 2 * u * u)) and value <= 2 * r)
        steps = (
            t(
                "내접각의 맞은편 변에 사인 법칙을 쓴다.",
                "Apply the sine rule to the opposite chord.",
            ),
            f"{f['goal']} = 2 × {r} × {u}",
            "c² = 2R²(1 − cos(2θ))",
        )
    elif op == "binomial":
        p, y = map(Fraction, (f["probability"], f["observed"]))
        require(0 < p < 1)
        variance = f["moment"] == "V"
        value = y / (p * (1 - p) if variance else p)
        require(value.denominator == 1 and 1 <= value <= 200)
        n = int(value)
        mu = n * p
        require(
            sum(
                math.comb(n, k)
                * p**k
                * (1 - p) ** (n - k)
                * ((k - mu) ** 2 if variance else k)
                for k in range(n + 1)
            )
            == y
        )
        steps = (
            ("V(X)=np(1−p)" if variance else "E(X)=np"),
            f"p={p}, n={n}",
            t(
                "확률질량함수로 직접 합산해 확인했다.",
                "Summed the probability masses with moment weights.",
            ),
        )
    elif op == "harmonic":
        raw = f["function"]
        require(
            re.fullmatch(
                r"-?(?:[0-9]{0,4}(?:sin|cos)x|[0-9]{1,4})(?:[+-](?:[0-9]{0,4}(?:sin|cos)x|[0-9]{1,4})){0,6}",
                raw,
            )
        )
        coeff = {"sin": 0, "cos": 0, "": 0}
        for term in re.findall("[+-]?[^+-]+", raw):
            kind = next(k for k in coeff if k in term)
            coeff[kind] += (-1 if term.startswith("-") else 1) * int(
                re.match(r"[+-]?(\d*)", term)[1] or 1
            )
        a, b, c = coeff.values()
        radius = s.sqrt(a * a + b * b)
        require(radius != 0)
        delta = radius if f["goal"] == "최댓값" else -radius
        u, v = a / delta, b / delta
        value = c + delta
        require(u * u + v * v == 1 and a * u + b * v + c == value)
        steps = (
            t(
                "단위원에서 내적의 크기는 계수 벡터의 길이 이하다.",
                "Bound the dot product on the unit circle.",
            ),
            f"R=√({a * a}+{b * b})={radius}",
            f"(sin x, cos x)=({u}, {v})",
        )
    else:
        poly = parse(f["function"])
        if op == "intersections":
            line = parse(f["line"])
            g = poly - line
            require(s.degree(line, x) <= 1 and s.degree(g, x) == 3)
            ks = {g.subs(x, u) for u in roots(g.diff(x))}
            require(len(ks) == 2)
            for k in ks:
                require(len(roots(g - k)) == 2)
            value = sum(ks) if f["goal"] == "합" else math.prod(ks)
            steps = (
                t(
                    "삼차식이 서로 다른 두 근을 가지려면 중근이 있다.",
                    "Two distinct cubic roots require a repeated root.",
                ),
                f"g'(x)={fmt(g.diff(x))}=0",
                f"k ∈ {sorted(ks)}",
            )
        else:
            p = int(f["point"])
            slope = poly.diff(x).subs(x, p)
            require(slope == s.expand(poly.subs(x, x + p)).coeff(x, 1))
            if op == "tangent":
                y = int(f["height"])
                require(poly.subs(x, p) == y)
                line = y + slope * (x - p)
                require(s.rem(poly - line, (x - p) ** 2, x) == 0)
                value = line.subs(x, int(f["target"]))
                steps = (
                    f"f'({p})={slope}",
                    f"y={fmt(line)}",
                    t(
                        "접점에서 함수값과 기울기가 모두 일치한다.",
                        "Checked value and slope at contact.",
                    ),
                )
            else:
                start = int(f["start"])
                diff = poly - poly.subs(x, start)
                candidates = [
                    u
                    for u in roots(diff - slope * (x - start))
                    if u != start
                    and (
                        f["sign"] == "실수" or (u > 0 if f["sign"] == "양수" else u < 0)
                    )
                ]
                require(len(candidates) == 1)
                value = candidates[0]
                require(diff.subs(x, value) / (value - start) == slope)
                steps = (
                    f"f'({p})={slope}",
                    f"(f(a)−f({start}))/(a−({start}))={slope}",
                    t(
                        "분모가 0인 값과 부호 조건에 맞지 않는 근을 제외한다.",
                        "Exclude zero denominators and apply the sign constraint.",
                    ),
                )
    return str(value), steps

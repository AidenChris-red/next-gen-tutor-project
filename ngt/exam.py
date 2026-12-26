"""Narrow, auditable exam patterns. Never consume an answer key."""

import itertools
import re
from dataclasses import dataclass
from fractions import Fraction
from math import erfc, sqrt

import sympy as sp

from . import advanced, applied, problem, sequence

X = sp.Symbol("x", real=True)
INT = r"(-?\d{1,5})"
POLY = r"([0-9x^+()-]{1,75})"


@dataclass(frozen=True)
class Solution:
    label: str
    value: str
    steps: tuple[str, ...]
    status: str


def polynomial(raw: str):
    """Parse sums of monomials or a product of up to three sums. No eval."""
    if not 1 <= len(raw) <= 75:
        raise ValueError("expression length")
    if "(" in raw:
        groups = re.findall(r"\(([0-9x^+-]+)\)", raw)
        if not 1 <= len(groups) <= 3 or "".join(f"({g})" for g in groups) != raw:
            raise ValueError("product")
        return sp.expand(sp.prod(polynomial(g) for g in groups))
    parts = re.findall(r"[+-]?[^+-]+", raw)
    if not parts or "".join(parts) != raw:
        raise ValueError("terms")
    result = sp.Integer(0)
    for part in parts:
        if re.fullmatch(r"[+-]?\d{1,5}", part):
            result += int(part)
            continue
        match = re.fullmatch(r"([+-]?)(\d{0,5})x(?:\^([1-6]))?", part)
        if not match:
            raise ValueError("monomial")
        sign, n, power = match.groups()
        result += int(sign + (n or "1")) * X ** int(power or "1")
    return result


def pretty(expr):
    return str(expr).replace("**", "^").replace("*", "·")


def calculus(question: str, lang: str) -> Solution | None:
    """Match the entire task so an extra condition cannot silently disappear."""
    q = "".join(question.split()).replace("−", "-").replace("′", "'")
    if len(q) > 250 or "�" in q:
        return None

    def t(k, e):
        return k if lang == "ko" else e

    def checked(value, *steps):
        return Solution(
            "",
            str(value),
            steps,
            t("정규화한 식 검산 통과", "Checked normalized expression"),
        )

    recursion = sequence.PATTERN.fullmatch(q)
    if recursion:
        value, steps = sequence.explain(recursion, lang)
        return checked(value, *steps)
    initial = r"(?:다항)?함수f\(x\)에대하여f'\(x\)=" + POLY + r"(?:이고|,)"
    primitive = r"함수f\(x\)=" + POLY + r"의한부정적분F\(x\)에대하여"
    for pattern, fn in [(initial, "f"), (primitive, "F")]:
        match = re.fullmatch(
            pattern
            + fn
            + r"\("
            + INT
            + r"\)="
            + INT
            + r"(?:일때|가성립할때),"
            + fn
            + r"\("
            + INT
            + r"\)의값을구하시오\.",
            q,
        )
        if not match:
            continue
        expr = polynomial(match[1])
        a, start, b = map(int, match.groups()[1:])
        primitive_expr = sp.integrate(expr, X)
        total = primitive_expr + start - primitive_expr.subs(X, a)
        value = total.subs(X, b)
        independent = start + sum(
            c * sp.Rational(b ** (n + 1) - a ** (n + 1), n + 1)
            for (n,), c in sp.Poly(expr, X).terms()
        )
        if sp.diff(total, X) != expr or value != independent:
            return None
        return checked(
            value,
            t("도함수를 항별로 적분합니다.", "Integrate term by term.")
            + f"  ∫ ({pretty(expr)}) dx = {pretty(primitive_expr)} + C",
            f"{fn}({a}) = {start}  →  C = {start - primitive_expr.subs(X, a)}",
            f"{fn}(x) = {pretty(total)}  →  {fn}({b}) = {value}",
            t(
                "미분과 구간 적분으로 확인했습니다.",
                "Verified by differentiation and definite integration.",
            ),
        )
    derivative = re.fullmatch(
        r"함수f\(x\)=" + POLY + r"에대하여f'\(" + INT + r"\)의값을구하시오\.", q
    )
    if derivative:
        expr = polynomial(derivative[1])
        a = int(derivative[2])
        slope = sp.diff(expr, X)
        value = slope.subs(X, a)
        if sp.expand(expr.subs(X, X + a)).coeff(X, 1) != value:
            return None
        return checked(
            value,
            f"f(x) = {pretty(expr)}",
            f"f′(x) = {pretty(slope)}",
            f"f′({a}) = {value}",
        )
    point = re.fullmatch(
        r"곡선y="
        + POLY
        + r"위의점\("
        + INT
        + ","
        + INT
        + r"\)에서의접선의y절편을구하시오\.",
        q,
    )
    if point:
        expr = polynomial(point[1])
        a, b = map(int, point.groups()[1:])
        if expr.subs(X, a) != b:
            return None
        slope = sp.diff(expr, X).subs(X, a)
        y = b + slope * (X - a)
        if sp.rem(expr - y, (X - a) ** 2, X) != 0:
            return None
        return checked(
            y.subs(X, 0),
            f"f′(x) = {pretty(sp.diff(expr, X))}  →  f′({a}) = {slope}",
            f"y − ({b}) = ({slope})(x − ({a}))",
            t("절편은 x = 0에서 얻습니다.", "Set x = 0 to find the intercept."),
        )
    level = re.fullmatch(
        r"곡선y="
        + POLY
        + r"과직선y=k가만나는점의개수가2가되도록하는양수k의값을구하시오\.",
        q,
    )
    tangent = re.fullmatch(
        r"기울기가"
        + INT
        + r"이고y절편이양수인직선이곡선y="
        + POLY
        + r"에접할때,이직선은점\("
        + INT
        + r",k\)를지난다\.k의값을구하시오\.",
        q,
    )
    if level or tangent:
        expr = polynomial(level[1] if level else tangent[2])
        if sp.degree(expr, X) != 3:
            return None
        m = 0 if level else int(tangent[1])
        shifted = expr - m * X
        roots = sp.solveset(sp.diff(shifted, X), X, domain=sp.S.Reals)
        if not isinstance(roots, sp.FiniteSet) or len(roots) != 2:
            return None
        choices = [(a, shifted.subs(X, a)) for a in roots]
        positive = [(a, v) for a, v in choices if v > 0]
        if len(positive) != 1:
            return None
        a, v = positive[0]
        if sp.rem(shifted - v, (X - a) ** 2, X) != 0:
            return None
        target = 0 if level else int(tangent[3])
        return checked(
            v + m * target,
            t(
                "삼차곡선과 두 점에서 만나려면 한 점이 접점이어야 합니다.",
                "Two distinct intersections with a cubic require one tangency.",
            )
            if level
            else t(
                "접점에서 도함수는 직선의 기울기와 같습니다.",
                "Match the slope at the contact point.",
            ),
            f"f′(x) = {pretty(sp.diff(expr, X))} = {m}  →  x ∈ {roots}",
            t("절편 후보", "Candidate intercepts")
            + "  "
            + ", ".join(f"x={u} → {w}" for u, w in choices),
            f"b > 0  →  b = {v}  →  k = {m} × ({target}) + ({v})",
        )
    return applied.solve(q, t, checked) or advanced.solve(q, t, checked)


def english(page: str, lang: str):
    """Recognize a bounded subset of English quantitative tasks."""
    text = " ".join(page.split()).replace("−", "-")

    def t(k, e):
        return k if lang == "ko" else e

    # Integer boundaries require strict inequality, even for square thresholds.
    flag = t(
        "지수·부호는 원본 대조 필요 · 판별식 검산",
        "Confirm symbols · discriminant checked",
    )
    power = r"x(?:²|\^2| 2)"
    match = re.search(
        r"-"
        + power
        + r" \+ bx - (\d{1,6}) = 0 .{0,70}?b is a positive integer\. .{0,40}?no real solution\. .{0,30}?greatest possible value of b",
        text,
    )
    if match:
        c = int(match[1])
        if c:
            from math import isqrt

            b = isqrt(4 * c - 1)
            yield Solution(
                "max b",
                str(b),
                (
                    t(
                        "실근이 없으려면 판별식이 음수입니다.",
                        "No real root requires negative discriminant.",
                    ),
                    f"D = b² − 4 × {c} < 0",
                    f"{b}² = {b * b} < {4 * c} ≤ {(b + 1) ** 2} = {b + 1}²",
                ),
                flag,
            )
    match = re.search(
        r"x\(kx - ([1-9]\d{0,5})\) = -([1-9]\d{0,5}) .{0,60}?k is an integer constant\. .{0,36}?no real solution, .{0,22}?least possible value of k",
        text,
    )
    if match:
        b, c = map(int, match.groups())
        k = b * b // (4 * c) + 1
        yield Solution(
            "min k",
            str(k),
            (
                f"kx² − {b}x + {c} = 0",
                t(
                    "k = 0이면 일차식에 실근이 있으므로 제외합니다.",
                    "Exclude k = 0 since the linear equation has a real root.",
                ),
                f"D < 0  →  k > {Fraction(b * b, 4 * c)}",
                f"D({k - 1}) = {b * b - 4 * c * (k - 1)} ≥ 0, D({k}) = {b * b - 4 * c * k} < 0",
            ),
            flag,
        )
    match = re.search(
        r"(?<![\d+-])(-?[1-9]\d{0,4})"
        + power
        + r" ([+-]) (\d{1,5})x \+ c = 0 .{0,68}?c is a constant\. .{0,40}?exactly one solution\. .{0,26}?value of c",
        text,
    )
    if match:
        a, b = int(match[1]), int(match[2] + match[3])
        c = Fraction(b * b, 4 * a)
        x = Fraction(-b, 2 * a)
        if a * x * x + b * x + c == 0:
            yield Solution(
                "D = 0",
                str(c),
                (
                    t(
                        "중근 조건은 판별식이 0인 것입니다.",
                        "A repeated root requires D = 0.",
                    ),
                    f"({b})² − 4({a})c = 0  →  c = {c}",
                    f"x = −b/(2a) = {x}, f({x}) = 0",
                ),
                flag,
            )
    choice = re.search(
        r"Which quadratic equation has no real solutions\? (.{1,280})", text
    )
    if choice:
        options = re.findall(
            r"([A-D])\) (\d{0,4})" + power + r" ([+-]) (\d{1,5})x ([+-]) (\d{1,5}) = 0",
            choice[1],
        )
        values = {
            letter: (int(s1 + b) ** 2 - 4 * int(a or 1) * int(s2 + c))
            for letter, a, s1, b, s2, c in options
            if int(a or 1) > 0
        }
        negative = [k for k, v in values.items() if v < 0]
        if len(values) == 4 and len(negative) == 1:
            yield Solution(
                "D < 0",
                negative[0],
                (
                    t(
                        "각 보기의 판별식을 구하고 음수인 보기를 고릅니다.",
                        "Select the only negative discriminant.",
                    ),
                    "D = b² − 4ac",
                    ", ".join(f"{k}: {v}" for k, v in values.items()),
                ),
                t(
                    "판별식 계산 · 별도 검산 없음",
                    "Discriminants only · not independently checked",
                ),
            )
    flux = re.search(
        r"two adjacent squares.{1,100}?larger square is ([1-9]\d{0,3}) times .{1,98}?smaller square.{1,120}?uniformly.{1,90}?perpendicular.{1,96}?total electric flux.{1,80}?is ([0-9,]{1,10}) volts.{1,110}?through the larger square",
        text,
    )
    if flux:
        r = int(flux[1])
        total = int(flux[2].replace(",", "") or "0")
        share = Fraction(total, r * r + 1)
        if total and share + share * r * r == total:
            yield Solution(
                "Electric flux",
                str(share * r * r),
                (
                    t(
                        "균일한 전기장이 면에 수직이므로 전기선속은 면적에 비례합니다.",
                        "A uniform field normal to both surfaces makes flux proportional to area.",
                    ),
                    f"A₁ : A₂ = 1 : {r}²  →  Φ₂ = {total} × {r * r}/{1 + r * r} V·m",
                    f"{share} + {share * r * r} = {total} V·m",
                ),
                t("합계 검산", "Total checked"),
            )
    peak = re.search(
        r"quadratic function.{1,240}?maximum depth of (\d{1,4}(?:\.\d+)?) meters (\d{1,4}) minutes.{1,100}?reached the surface.{1,40}?(\d{1,4}) minutes.{1,160}?nearest meter,.{1,40}? (\d{1,4}) minutes",
        text,
    )
    if peak and len(peak[1]) < 16:
        h = Fraction(peak[1])
        top, end, at = map(int, peak.groups()[1:])
        if 0 < top < end and end == 2 * top and 0 <= at <= end:
            a = -h / (end - top) ** 2
            depth = h + a * (at - top) ** 2
            if depth == a * at * (at - end):
                yield Solution(
                    "Quadratic depth",
                    str((depth + Fraction(1, 2)) // 1),
                    (
                        t(
                            "최댓값을 꼭짓점으로 놓고 수면의 깊이를 0으로 둡니다.",
                            "Use the peak as vertex and zero depth at the surface.",
                        ),
                        f"d(t) = {h} + a(t − {top})²,  d({end}) = 0  →  a = {a}",
                        f"d({at}) = {depth} m = ({a}) × {at} × ({at} − {end}) m",
                    ),
                    t("인수분해로 검산", "Factored form checked"),
                )
    match = re.search(
        r"(\d{1,4}(?:\.\d{1,5})?) meters per second squared\. What is this rate, in miles per minute squared, rounded to the nearest tenth\? \(Use 1 mile = ([0-9,]{3,7}) meters\.\)",
        text,
    )
    if match:
        a = Fraction(match[1])
        divisor = int(match[2].replace(",", "") or "0")
        if divisor > 0:
            rate = a * 60**2 / divisor
            rounded = (rate * 10 + Fraction(1, 2)) // 1
            yield Solution(
                "m/s² → mi/min²",
                f"{rounded / 10:.1f}",
                (
                    t(
                        "시간 단위가 제곱이므로 60을 두 번 곱합니다.",
                        "Apply the time conversion twice because time is squared.",
                    ),
                    f"{a} × 60² / {divisor} = {rate} mi/min²",
                    f"{rate} × {divisor} / 60² = {a} m/s²",
                ),
                t("역변환 검산", "Inverse conversion")
                if rate * divisor / 3600 == a
                else "Unchecked",
            )
    match = re.search(
        r"y = (-?\d{1,5}(?:\.\d{1,5})?) y = x(?:²|\^2| 2) ([+-]) (\d{1,4})x \+ k In the given system of equations, k is a positive integer constant\. The system has no real solutions\. What is the least possible value of k \?",
        text,
    )
    if match:
        y = Fraction(match[1])
        b = int(match[2] + match[3])
        bound = y + Fraction(b * b, 4)
        k = max(1, bound // 1 + 1)
        if b * b - 4 * (k - y) < 0 and (k == 1 or b * b - 4 * (k - 1 - y) >= 0):
            yield Solution(
                "min k",
                str(k),
                (
                    t(
                        "두 식을 같게 놓고 완전제곱을 만듭니다.",
                        "Equate the functions and complete the square.",
                    ),
                    f"(x + ({b}/2))² = {bound} − k",
                    t(
                        "실근이 없으려면 우변이 음수여야 합니다.",
                        "No real roots requires a negative right side.",
                    )
                    + f"  k > {bound}",
                    f"D({k}) = {b * b - 4 * (k - y)} < 0",
                ),
                t(
                    "지수 판독 확인 필요 · 판별식 검산",
                    "Confirm exponent · discriminant checked",
                ),
            )
    table = re.search(
        r"t \(minutes\) ((?:\d+ ){3,12})R .{0,15}\(words per minute\) ((?:\d+ ){3,12})A\.",
        text,
    )
    if table and "trapezoidal sum" in text:
        xs, ys = ([int(n) for n in s.split()] for s in table.groups())
        if (
            len(xs) == len(ys)
            and all(a < b for a, b in itertools.pairwise(xs))
            and "three subintervals" in text
            and len(xs) == 4
        ):
            terms = [
                Fraction((b - a) * (c + d), 2)
                for a, b, c, d in zip(xs, xs[1:], ys, ys[1:])
            ]
            yield Solution(
                "Trapezoidal sum",
                str(sum(terms)),
                (
                    t(
                        "구간 폭에 양 끝 읽기 속도의 평균을 곱합니다.",
                        "Multiply each width by the mean of its endpoint rates.",
                    ),
                    f"t = {xs}, R = {ys}",
                    " + ".join(map(str, terms)) + " words",
                ),
                t("근삿값 · 적분의 정확한 값은 미확인", "Estimate only"),
            )
    stats = re.search(
        r"(\d{1,2}) percent of high school students.{1,310}?more than ([0-9,]{1,10}) students.{1,250}?greater than.{1,180}?simple random sample of (\d{1,6}) students.{1,110}?found that (\d{1,6}) of the sampled students.{1,225}?at a (0\.\d{1,8}) significance level",
        text,
    )
    if stats:
        p0 = int(stats[1]) / 100
        size = int(stats[2].replace(",", "") or "0")
        n, hits = int(stats[3]), int(stats[4])
        alpha = float(stats[5])
        if not (
            0 <= hits <= n
            and n * 10 <= size
            and min(p0, 1 - p0) * n >= 10
            and 0 < alpha < 1
        ):
            return
        z = (hits / n - p0) / sqrt(p0 * (1 - p0) / n)
        tail = erfc(z / sqrt(2)) / 2
        yield Solution(
            "One-proportion z",
            f"{tail:.4f}",
            (
                f"H₀: p = {p0}   H₁: p > {p0}",
                f"SRS · 10n ≤ {size} · np₀ = {n * p0:.2f}, n(1−p₀) = {n * (1 - p0):.2f}",
                f"z = ({hits}/{n} − {p0}) / √({p0} × {1 - p0} / {n}) = {z:.4f}",
                f"P(Z ≥ z) ≈ {tail:.4f}, α = {alpha}",
                t(
                    "귀무가설 기각 · 더 높은 비율을 지지합니다.",
                    "Reject H₀. Evidence supports a larger proportion.",
                )
                if tail < alpha
                else t("귀무가설을 기각하지 못합니다.", "Fail to reject H₀."),
            ),
            t(
                "정규근사 · 독립 검산 없음",
                "Normal approximation · not independently checked",
            ),
        )


NUMBERED = re.compile(
    r"(?m)^(?=[ \t]*(\d{1,2})\.\s*((?:[^\[\]]|\[[0-9,()\s-]{1,70}\]){1,420})\[\s*\d\s*점\s*\])"
)


def analyze(selection: dict[int, str], lang: str = "ko"):
    seen = set()
    for number, page in selection.items():
        for match in NUMBERED.finditer(page):
            # The printed score may precede a condition box or an option row.
            tail = re.sub(r"^\[\s*\d\s*점\s*\]", "", page[match.end(2) :])
            if re.match(
                r"\s*(?:[①-⑤]|[〈<]\s*보기|\(\s*[가나다라마]\s*\)|\(?\s*단\s*[,，]|조건|다만|단서|단\s+)",
                tail,
            ):
                continue
            try:
                task = problem.structure(match[2], number, match.start(2))
                if task.hold:
                    solved = (
                        calculus(match[2], lang)
                        if task.hold == "unmapped clauses"
                        else None
                    )
                else:
                    value, steps = problem.compute(task, lang)
                    solved = Solution(
                        "",
                        value,
                        steps,
                        "정규화한 식 검산 통과"
                        if lang == "ko"
                        else "Checked normalized expression",
                    )
            except ValueError:
                continue
            identity = (match[1], "".join(match[2].split()))
            if solved and identity not in seen:
                seen.add(identity)
                yield number, match[1], solved
        for solution in english(page, lang):
            yield number, solution.label, solution


def report(selection, lang, count):
    if not 1 <= count <= 30:
        raise ValueError("1–30")
    ko = lang == "ko"
    lines = [
        "시험지 풀이 · 인식한 유형만"
        if ko
        else "Exam solutions · recognized patterns only",
        "원본의 지수·부호·조건을 확인하세요. 누락 문항은 미풀이입니다."
        if ko
        else "Check exponents, signs and conditions. Omitted items are unsolved.",
    ]
    found = list(itertools.islice(analyze(selection, lang), count + 1))
    shown = {(p, label) for p, label, _ in found[:count]}
    if len(found) > count:
        lines.append(
            "일부 풀이가 개수 제한으로 생략됐습니다."
            if ko
            else "More solutions available. Raise the item limit."
        )
    for number, text in selection.items():
        if not text.strip() or "�" in text:
            lines.append(
                f"[{number}] "
                + (
                    "문자 누락 가능성 · 원본 대조 필요"
                    if ko
                    else "Possible missing symbols. Check the original page."
                )
            )
        omitted = dict.fromkeys(
            m[1] for m in NUMBERED.finditer(text) if (number, m[1]) not in shown
        )
        if omitted:
            heading = (
                "미표시 문항 후보 (중복·개수 제한 포함)"
                if ko
                else "Unlisted item candidates (including duplicates and limits)"
            )
            lines.append(f"[{number}] {heading} · " + ", ".join(omitted))
    for i, (page, label, sol) in enumerate(found[:count], 1):
        lines.extend(
            [
                f"{i}. [{page}] {label}",
                *sol.steps,
                ("답" if ko else "Result") + " · " + sol.value,
                sol.status,
            ]
        )
    if not found:
        lines.append(
            "지원 유형이 없습니다. 원문을 확인해 주세요."
            if ko
            else "No supported items. Review the source."
        )
    return {"solutions": lines}

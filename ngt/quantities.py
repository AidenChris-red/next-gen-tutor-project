"""Dimensioned relations shared across Korean problem descriptions and SI feedback."""

import re
from fractions import Fraction

from .modeling import check, need
from .stem import NUMBER

# kg, m, s, A
DIMENSIONS = {
    "kg": (1, 0, 0, 0),
    "m/s²": (0, 1, -2, 0),
    "N": (1, 1, -2, 0),
    "V": (1, 2, -3, -1),
    "A": (0, 0, 0, 1),
    "Ω": (1, 2, -3, -2),
    "W": (1, 2, -3, 0),
}
UNITS = {
    "질량": "kg",
    "가속도": "m/s²",
    "알짜힘": "N",
    "저항": "Ω",
    "전압": "V",
    "전류": "A",
    "전력": "W",
}
PREFIX = {
    "g": ("kg", Fraction(1, 1000)),
    "mA": ("A", Fraction(1, 1000)),
    "kΩ": ("Ω", 1000),
    "mV": ("V", Fraction(1, 1000)),
    "kW": ("W", 1000),
    "m/s^2": ("m/s²", 1),
}
RELATIONS = (
    ("질량", "가속도", "알짜힘", "F=ma"),
    ("전류", "저항", "전압", "V=IR"),
    ("전압", "전류", "전력", "P=VI"),
)
NAMES = "|".join(UNITS)
GIVEN = re.compile(
    rf"({NAMES})(?:이|가|는|은|=)?({NUMBER})(m/s\^2|m/s²|kg|g|mA|A|kΩ|Ω|mV|V|N|kW|W)"
)
TARGET = re.compile(rf"({NAMES})(?:의값)?(?:을|를)?(?:구하시오|구하여라|구하라)\.")


def read(text, offset, Fact):
    positions = [i for i, c in enumerate(text) if not c.isspace()]
    raw = "".join(text[i] for i in positions).replace("−", "-")
    if len(raw) > 280:
        return
    facts = []
    units = []

    def add(role, match):
        facts.append(
            Fact(
                role,
                match[0],
                offset + positions[match.start()],
                offset + positions[match.end() - 1] + 1,
            )
        )

    pos = 0
    for i in range(2):
        m = GIVEN.match(raw, pos)
        if not m:
            return
        add(m[1], m)
        units.append(m[3])
        delimiter = re.compile(
            r"(?:(?:이고|이며|이고또|이고또한),?|,)"
            if not i
            else r"(?:일때,?|이면,?|이다\.|인경우,?)"
        ).match(raw, m.end())
        if not delimiter:
            return
        pos = delimiter.end()
    goal = TARGET.fullmatch(raw, pos)
    if not goal:
        return
    add("goal", goal)
    for left, right, out, law in RELATIONS:
        if {facts[0].role, facts[1].role, goal[1]} == {left, right, out}:
            return tuple(facts), (goal[1],), (law,), (*units, UNITS[goal[1]])


def solve(task, t):
    known = {}
    for fact in task.facts[:-1]:
        name, num, unit = GIVEN.fullmatch(fact.value).groups()
        si, factor = PREFIX.get(unit, (unit, 1))
        need(si == UNITS[name])
        known[name] = Fraction(num) * factor
    goal = TARGET.fullmatch(task.facts[-1].value)[1]
    l, r, out, law = next(row for row in RELATIONS if row[-1] == task.assumptions[0])

    def dims(name):
        return DIMENSIONS[UNITS[name]]

    check(tuple(a + b for a, b in zip(dims(l), dims(r))) == dims(out))
    if goal == out:
        result = known[l] * known[r]
    else:
        divisor = known[r if goal == l else l]
        need(divisor != 0)
        result = known[out] / divisor
    known[goal] = result
    need(known.get("질량", 1) > 0 and known.get("저항", 1) >= 0)
    check(known[l] * known[r] == known[out])
    if known[l]:
        check(known[out] / known[l] == known[r])
    return f"{result} {UNITS[goal]}", (
        law,
        t(
            "접두어를 SI 기본 크기로 환산하고 기준 방향의 부호를 유지합니다.",
            "Convert prefixes and keep the reference sign.",
        ),
        f"({known[l]} {UNITS[l]}) × ({known[r]} {UNITS[r]}) = {known[out]} {UNITS[out]}",
        t(
            "원식과 양변의 차원을 확인했습니다.",
            "Checked the original law and dimensions.",
        ),
    )

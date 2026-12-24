from .stem import MODELS, solve


def problem(model, level, i):
    u, v, *_ = MODELS[model]
    a, b = i + 2, 3 + i % 7
    if level != "beginner":
        if model == "voltage":
            a = -a
        else:
            b = -b
    if level == "advanced":
        a = a + 0.25
    p = f"{model} {a} {u} {b} {v}"
    return p


def exercise(model, level, lang, count):
    if model not in MODELS or not 1 <= count <= 30:
        raise ValueError("model or count")
    _u, _v, out, formula, k, e = MODELS[model]
    ko = lang == "ko"
    title = "교재 외 · SI 응용" if ko else "Beyond source · SI practice"
    student = [
        title,
        "부호와 단위를 포함해 구하세요."
        if ko
        else "Solve with signed values and units.",
    ]
    teacher = [title + " · " + formula, k if ko else e]
    if level == "beginner":
        student.append(formula)
    for i in range(count):
        p = problem(model, level, i)
        item = f"{i + 1}. {p} → {formula[0]} = _____ {out}"
        student.append(item)
        teacher.extend([item, *solve(p, level, lang).splitlines()[1:]])
    return {"student": student, "teacher": teacher}


# Self-authored prerequisites. Answers are SI units, not learner self-assessments.
BACKGROUND = {
    "force": (
        "가속도",
        "acceleration",
        "m/s²",
        "질량은 양수이므로 알짜힘의 방향은 가속도와 같습니다.",
        "Positive mass means net force points along acceleration.",
    ),
    "energy": (
        "속력",
        "speed",
        "m/s",
        "속도를 제곱하므로 방향을 뒤집어도 운동 에너지는 같습니다.",
        "Squaring velocity removes direction, so reversing it leaves kinetic energy unchanged.",
    ),
    "voltage": (
        "저항",
        "resistance",
        "Ω",
        "양의 저항에서 전류가 두 배이면 전압 강하도 두 배입니다.",
        "At fixed positive resistance, doubling current doubles the voltage drop.",
    ),
    "power": (
        "전류",
        "current",
        "A",
        "전류가 양의 단자로 들어갈 때 양의 전력은 흡수를 의미합니다.",
        "Under the passive sign convention positive power means absorption.",
    ),
}


def train(model, level, lang, ask=input, show=print, save=None):
    from hashlib import sha256

    from .stem import checked_value, rational

    ko = lang == "ko"

    def t(k, e):
        return k if ko else e

    k, e, unit, why, why_en = BACKGROUND[model]
    show(t("교재 외 · 선수 진단", "Outside source · prerequisite"))
    known = (
        ask(t(k + "의 SI 단위 기호는? ", "SI symbol for " + e + "? ")).strip() == unit
    )
    show(
        t("일치", "Match")
        if known
        else t("단위를 복습하세요", "Review units") + " · " + unit
    )
    show(t(why, why_en))
    # Start with an easier demonstration after a prerequisite miss.
    demo = "beginner" if not known else level
    show("\n".join(exercise(model, demo, lang, 1)["teacher"]))
    key = sha256(f"train/{model}/{level}".encode()).hexdigest()[:20]
    for i in (1, 2):
        expr = problem(model, level, i)
        a, b = map(rational, expr.split()[1::2])
        value, valid = checked_value(model, a, b)
        if not valid:
            show(t("미검증", "Unverified"))
            return
        expected = solve(expr, level, lang)
        answer = ask(expr + t(" · 수치와 단위 > ", " · value and unit > ")).strip()
        parts = answer.split()
        unit = MODELS[model][2]
        try:
            if len(parts) != 2 or parts[1] != unit:
                feedback = t("결과 단위 확인", "Check output unit") + " · " + unit
            else:
                n = rational(parts[0])

                if n == value:
                    feedback = ""
                elif -n == value:
                    feedback = t("부호 오류", "Sign reversed") + " · " + t(why, why_en)
                else:
                    feedback = t(
                        "대입과 곱셈을 확인하세요",
                        "Check substitution and multiplication",
                    )
        except ValueError:
            feedback = t(
                "정수, 소수 또는 분수로 입력하세요", "Use a number or fraction"
            )
        if save:
            save(key, not feedback)
        show(feedback or t("정답", "Correct"))
        show(expected)
        if not feedback:
            break
        if i == 1:
            show(t("복습 · 수치를 바꿔 다시 시도하세요", "Review · try changed values"))

"""Single-sentence SI and vector templates. Never infer missing units."""

import re
from fractions import Fraction

from .stem import NUMBER, checked_value

N = f"({NUMBER})"


def solve(q, t, checked):
    vector = re.fullmatch(
        r"두벡터(?:u|a)=\("
        + N
        + ","
        + N
        + r"\),(?:v|b)=\("
        + N
        + ","
        + N
        + r"\)의내적을구하시오\.",
        q,
    )
    if vector:
        x, y, u, v = map(Fraction, vector.groups())
        dot = x * u + y * v
        if 2 * dot != (x + u) ** 2 + (y + v) ** 2 - x * x - y * y - u * u - v * v:
            return None
        return checked(
            dot,
            t("같은 축끼리 곱해 더합니다.", "Sum corresponding component products."),
            f"({x})×({u}) + ({y})×({v}) = {dot}",
            f"‖u+v‖² − ‖u‖² − ‖v‖² = {2 * dot}",
        )
    force = re.fullmatch(
        "질량이"
        + N
        + "kg인물체의가속도가"
        + N
        + r"m/s(?:²|\^2)일때,알짜힘을구하시오\.",
        q,
    )
    if force:
        mass, acc = map(Fraction, force.groups())
        if mass <= 0:
            return None
        result, ok = checked_value("force", mass, acc)
        if ok:
            return checked(
                f"{result} N",
                t(
                    "가속도의 부호는 선택한 축의 방향을 나타냅니다.",
                    "Keep the sign of the acceleration.",
                ),
                f"F = ma = {mass} kg × ({acc}) m/s²",
                f"F/m = {acc} m/s²",
            )
    circuit = re.fullmatch(
        "저항"
        + N
        + "Ω(?:과|와)"
        + N
        + "Ω을(직렬|병렬)로연결하고"
        + N
        + r"V를걸었을때,전체전류를구하시오\.",
        q,
    )
    if circuit:
        r, b, volts = map(Fraction, [circuit[1], circuit[2], circuit[4]])
        if min(r, b) <= 0:
            return None
        series = circuit[3] == "직렬"
        resistance = r + b if series else r * b / (r + b)
        current = volts / resistance
        if series:
            valid = current * r + current * b == volts
            check = f"V₁ + V₂ = {current * r} + {current * b} = {volts} V"
        else:
            valid = volts / r + volts / b == current
            check = f"I₁ + I₂ = {volts / r} + {volts / b} = {current} A"
        if valid:
            return checked(
                f"{current} A",
                ("R = R₁ + R₂" if series else "R = R₁R₂/(R₁ + R₂)")
                + f" = {resistance} Ω",
                f"I = V/R = {volts}/{resistance}",
                check,
            )
    return None

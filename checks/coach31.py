"""Generate original coaching notes from live hints, retry and solver output."""

from pathlib import Path

from ngt.diagnosis import diagnose
from ngt.render import render
from ngt.stem import solve


def lesson():
    problem = "4x-7=9"
    review = diagnose(
        problem,
        "4x=16 | +7\nx=-4",
        "ko",
        "4x=16 | +7\nx=4 | /4",
        points=5,
        partial=2,
        hint=True,
    )
    explanation = solve(problem, "beginner", "ko", False, None)
    return [
        "부호를 확인하는 두 가지 방법",
        "1. 등식의 양변에 같은 연산을 적용해 보세요.",
        r"[[4x-7=9]]",
        "첫 시도와 재풀이   /   세로줄 오른쪽은 양변에 적용한 연산입니다.",
        *review.splitlines(),
        "2. 대입으로 확인하기",
        *explanation.splitlines(),
        r"[[x=\frac{9+7}{4}=4,\qquad 4\cdot 4-7=9]]",
        "3. 한 걸음 더   /   제곱하면 부호가 사라집니다. 두 경우를 모두 대입해 보세요.",
        r"[[x^2=16,\qquad x=\pm\sqrt{16}=\pm 4]]",
        "음수도 마지막 식을 만족하지만 처음 일차방정식에서는 양수만 성립합니다.",
    ]


if __name__ == "__main__":
    folder = Path("examples/coach31")
    folder.mkdir(exist_ok=True)
    lines = lesson()
    for fmt in ("docx", "pdf"):
        (folder / f"feedback.{fmt}").write_bytes(render(lines, fmt, role="teacher"))

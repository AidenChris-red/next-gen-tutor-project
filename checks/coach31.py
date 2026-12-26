"""Generate original coaching notes from live hints, retry and solver output."""

from pathlib import Path

from ngt.diagnosis import diagnose
from ngt.render import render
from ngt.stem import solve
from ngt.typesetting import coaching_lines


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
        "첫 시도",
        *coaching_lines(review),
        "2. 대입으로 확인하기",
        *explanation.splitlines()[3:],
        r"원식에 대입하면    [[4\cdot 4-7=9]]",
        "3. 부호와 제곱근",
        "제곱하면 부호가 사라집니다. 두 경우를 모두 대입해 보세요.",
        r"[[x^2=16,\qquad x=\pm\sqrt{16}=\pm 4]]",
        "음수도 마지막 식을 만족하지만 처음 일차방정식에서는 양수만 성립합니다.",
    ]


if __name__ == "__main__":
    folder = Path("examples/coach31")
    folder.mkdir(exist_ok=True)
    lines = lesson()
    for fmt in ("docx", "pdf"):
        (folder / f"feedback.{fmt}").write_bytes(render(lines, fmt, role="teacher"))

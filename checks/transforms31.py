"""Completely authored variants, kept separate from exam scores."""

from collections import Counter

from ngt import problem

CASES = {
    "wording": [
        ("방정식 x^2=25를 만족시키는 모든 양수 x를 구하시오.", "5"),
        ("양수 x에 대하여 25=x²일 때 x의 값을 구하여라.", "5"),
        ("실수 x,y에 대하여 x+y=5,xy=6일 때 x²+y²의 값을 구하시오.", "13"),
        ("xy=6이고 y+x=5이면 y^2+x^2을 구하라.", "13"),
        ("전압은 9V,전류는 3A일 때 저항을 구하시오.", "3 Ω"),
        ("전류가 3000mA이고 전압이 9V이면 저항을 구하여라.", "3 Ω"),
    ],
    "numeric": [
        (
            f"등차수열 {{a_n}}에서 a_2={u},a_7={u + 5 * d}일 때 a_11의 값을 구하여라.",
            str(u + 9 * d),
        )
        for u, d in [(3, 4), (-1, 6), (11, -3), (17, 0)]
    ]
    + [
        (
            f"질량이 {m}g이고 가속도가 {v}m/s²일 때 알짜힘을 구하시오.",
            f"{m * v // 1000} N",
        )
        for m, v in [(250, -8), (800, 5), (700, 0)]
    ],
    "constraints": [
        ("|2x-3|=5일 때 x를 모두 구하시오.", "-1,4"),
        ("|2x-3|=5,x<0일 때 x를 구하시오.", "-1"),
        ("|2x-3|=5,x≥0일 때 x를 구하시오.", "4"),
        ("|2x-3|=5,x>4일 때 x를 구하시오.", "∅"),
        ("부등식 |x-3|≤3을 만족시키는 모든 자연수 x의 합을 구하시오.", "21"),
        ("부등식 |x-3|<3을 만족시키는 모든 정수 x의 개수를 구하여라.", "5"),
    ],
    "must_hold": [
        "전류가 3V이고 저항이 4Ω일 때 전압을 구하시오.",
        "전압=0V,전류=0A일 때 저항을 구하시오.",
        "등비수열 {a_n}에서 a_1=2,a_3=18일 때 a_2의 값을 구하시오.",
        "x^2=4일 때 x를 구하시오. 단, 그림을 참고한다.",
        "cosθ=1/3일 때 sinθ의 값을 구하시오.",
        "행렬 A=[(1,2),(3,4)]일 때 AB의 값을 구하시오.",
    ],
}


def run():
    result = {}
    for group, examples in CASES.items():
        counter = Counter()
        for case in examples:
            raw, expected = (case, None) if isinstance(case, str) else case
            try:
                answer = problem.compute(problem.structure(raw))[0]
            except ValueError:
                answer = None
            counter[
                "match" if answer == expected else "held" if answer is None else "wrong"
            ] += 1
        result[group] = dict(counter)
    return result


if __name__ == "__main__":
    print(run())

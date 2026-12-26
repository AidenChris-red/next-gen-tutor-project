import unittest
from unittest.mock import patch

from checks import practical, transforms31
from ngt import constraints, exam, modeling, problem


class Practical(unittest.TestCase):
    def test_equivalent_conditions(self):
        one = problem.structure("x+y=5,xy=6일 때 x+y를 구하시오.")
        two = problem.structure("6=xy이고 10=2x+2y이면 x+y의 값을 구하여라.")
        self.assertEqual(constraints.canonical(one), constraints.canonical(two))

    def test_transformations(self):
        self.assertEqual(
            transforms31.run(),
            {name: {"match": len(cases)} for name, cases in transforms31.CASES.items()},
        )

    def test_matrix_boundary(self):
        rows = list(
            exam.analyze(
                {1: "8. 행렬 A=[(2,1),(4,-1)]일 때 det(A)의 값을 구하시오. [3점]"}
            )
        )
        self.assertEqual(rows[0][2].value, "-6")

    def test_verification_refusal(self):
        task = problem.structure(
            "부등식 x²<9를 만족시키는 모든 정수 x의 개수를 구하시오."
        )
        with (
            patch.object(constraints.Relation, "accepts", return_value=False),
            self.assertRaises(modeling.VerificationError),
        ):
            problem.compute(task)

    def test_consistent_multiple_solutions(self):
        q = "등비수열 {a_n}에서 a_1=3,a_3=12일 때 a_5의 값을 구하시오."
        self.assertEqual(problem.compute(problem.structure(q))[0], "48")
        with self.assertRaises(ValueError):
            problem.compute(problem.structure(q.replace("12", "12,a_5=49")))

    def test_nonremovable_pole_required(self):
        q = "유리함수 y=(ax+4)/(x+b)의 두 점근선의 교점의 좌표가 (-2,2)일 때 a+b의 값을 구하시오."
        with self.assertRaises(ValueError):
            problem.compute(problem.structure(q))

    def test_multiplicities(self):
        for q, value in [
            (
                "자연수 6을 자연수로 분할할 때, 자연수 2가 한 개 이상 포함되도록 분할하는 방법의 수를 구하시오.",
                "5",
            ),
            (
                "네 문자 a,b,c,d에서 중복을 허용하여 3개를 택하여 일렬로 나열할 때, 문자 d가 두 번 이상 나오는 경우의 수를 구하시오.",
                "10",
            ),
        ]:
            self.assertEqual(problem.compute(problem.structure(q))[0], value)

    def test_multivariable_filter(self):
        value, _ = problem.compute(
            problem.structure("x+y=7,xy=6,y>x일 때 x-y의 값을 구하시오.")
        )
        self.assertEqual(value, "-5")

    def test_metrics_keep_unsupported(self):
        rows = [
            {
                "paper": name,
                "digest": "0" * 64,
                "item": str(i),
                "prediction": "",
                "outcome": "glyph",
                "found": "1",
                "structured": "0",
                "checked": "0",
            }
            for name in practical.names("blind")
            for i in range(22, 31)
        ]
        practical.validate(rows, "blind")
        stats = practical.metrics(rows, {})
        self.assertEqual(stats["held"], 54)
        self.assertIsNone(stats["attempt_accuracy"])
        for malformed in (
            rows[1:],
            rows[:-1] + rows[:1],
            [dict(rows[0], outcome="correct"), *rows[1:]],
        ):
            with self.assertRaises(ValueError):
                practical.validate(malformed, "blind")

    def test_chain_and_quotient(self):
        for expression, point, expected in [
            ("sin^2x", "π/4", "1"),
            ("cos^2x", "π/4", "-1"),
            ("√(x^2+3)", "1", "1/2"),
            ("x/(x-1)", "2", "-1"),
            ("x^6+3x", "-1", "-3"),
        ]:
            task = problem.structure(
                f"함수 f(x)={expression}에 대하여 f′({point})의 값을 구하시오."
            )
            self.assertEqual(problem.compute(task)[0], expected)

    def test_derivative_domain(self):
        for function in ("√(x-2)", "√(x-3)", "(x-2)/(x-2)", "ln(x-2)"):
            task = problem.structure(
                f"함수 f(x)={function}에 대하여 f′(2)의 값을 구하시오."
            )
            with self.assertRaises(ValueError):
                problem.compute(task)

    def test_implicit_contact(self):
        q = "곡선 x^2+2xy=3 위의 점 (1,1)에서의 접선의 기울기를 구하시오."
        self.assertEqual(problem.compute(problem.structure(q))[0], "-2")
        with self.assertRaises(ValueError):
            problem.compute(problem.structure(q.replace("(1,1)", "(1,2)")))

    def test_no_false_inverse(self):
        q = "함수 f(x)=3x-2에 대하여 f^(-1)(10)의 값을 구하시오."
        self.assertEqual(problem.compute(problem.structure(q))[0], "4")
        with self.assertRaises(ValueError):
            problem.compute(problem.structure(q.replace("3x-2", "x^2")))

"""Self-authored checks, independent of third-party exam downloads."""

import unittest
from xml.etree import ElementTree as ET

from ngt import exam, material, sequence
from ngt.pdftext import korean_page


class ExamReading(unittest.TestCase):
    def test_raised_power(self):
        page = ET.fromstring(
            '<page width="200"><line xMin="2" yMin="5"><word yMin="10" yMax="20">x</word><word yMin="8" yMax="14">3</word></line></page>'
        )
        self.assertEqual(korean_page(page), "x ^3")

    def test_demo(self):
        pages = material.read("examples/paper.txt")
        actual = [sol.value for _, _, sol in exam.analyze(material.scope(pages, "1"))]
        self.assertEqual(actual, ["25", "-15"])

    def test_duplicate_form(self):
        page = material.read("examples/paper.txt")[0]
        self.assertEqual(len(list(exam.analyze({1: page, 21: page}))), 2)

    def test_corrupt_exponent(self):
        self.assertIsNone(
            exam.calculus("함수 f(x)=x�에 대하여 f′(3)의 값을 구하시오.", "ko")
        )

    def test_off_curve(self):
        self.assertIsNone(
            exam.calculus(
                "곡선 y=x^2 위의 점 (2,3)에서의 접선의 y절편을 구하시오.", "ko"
            )
        )

    def test_product(self):
        result = exam.calculus(
            "함수 f(x)=(x-3)(x+1)에 대하여 f′(4)의 값을 구하시오.", "ko"
        )
        self.assertEqual(result.value, "6")

    def test_ambiguous_extrema(self):
        self.assertIsNone(
            exam.calculus(
                "곡선 y=x^3-3x+6과 직선 y=k가 만나는 점의 개수가 2가 되도록 하는 양수 k의 값을 구하시오.",
                "ko",
            )
        )

    def test_bad_polynomial(self):
        for bad in ("x^1000", "__import__(1)", "x--2", "x2", "x/(x+1)", "(x+1)" * 10):
            with self.subTest(bad=bad):
                self.assertRaises(ValueError, exam.polynomial, bad)

    def test_cubic_level(self):
        sol = exam.calculus(
            "곡선 y=x^3-3x과 직선 y=k가 만나는 점의 개수가 2가 되도록 하는 양수 k의 값을 구하시오.",
            "en",
        )
        self.assertEqual(sol.value, "2")

    def test_unrecognized(self):
        self.assertIn(
            "No supported", str(exam.report({1: "function not supplied"}, "en", 2))
        )

    def test_square_boundary(self):
        (sol,) = exam.english(
            "-x² + bx - 25 = 0 Here b is a positive integer. There is no real solution. Find the greatest possible value of b",
            "en",
        )
        self.assertEqual(sol.value, "9")

    def test_sequence_with_shared_seed(self):
        result, counts = sequence.count_terms(2, 2, 2, 3, 5)
        self.assertEqual(result, 4)
        self.assertEqual(counts[2], 2)

    def test_sequence_vs_index_enumeration(self):
        # Every transition raises the value by at least 2, so depth 4 suffices.
        values = {1: 2, 3: 5}
        for n in range(1, 1024):
            if n not in values:
                values[n] = values[n // 2] + 2 if n % 2 == 0 else values[n // 4] + 3
        self.assertEqual(
            sequence.count_terms(2, 5, 2, 3, 9)[0], sum(v == 9 for v in values.values())
        )

    def test_zero_cost_cycle(self):
        self.assertRaises(ValueError, sequence.count_terms, 1, 2, 0, 4, 10)


class ExamCoverage(unittest.TestCase):
    def test_omitted_number_excludes_printed_answers(self):
        page = material.read("examples/paper.txt")[0]
        lines = exam.report({8: page + "\n19. 미지원 유형 [4점]"}, "ko", 3)["solutions"]
        self.assertIn("[8] 미표시 문항 후보 (중복·개수 제한 포함) · 19", lines)
        self.assertIn("답 · 25", lines)

    def test_limit_only_warns_when_another_solution_exists(self):
        page = material.read("examples/paper.txt")[0]
        self.assertIn("Raise the item limit", str(exam.report({1: page}, "en", 1)))
        self.assertNotIn("Raise the item limit", str(exam.report({1: page}, "en", 2)))

    def test_corrupt_page_without_solution(self):
        result = str(exam.report({7: "2. x� [3점]"}, "en", 2))
        self.assertIn("[7] Possible missing", result)
        self.assertIn("No supported", result)

    def test_signed_coefficient_in_discriminant(self):
        result = str(
            exam.report(
                {
                    1: "3x^2 - 6x + c = 0 where c is a constant. The equation has exactly one solution. What is the value of c?"
                },
                "en",
                2,
            )
        )
        self.assertIn("(-6)²", result)

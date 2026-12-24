"""Original variations, failure modes and evaluation integrity."""

import csv
import shutil
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree as ET

from checks.score import DOCS, read, score
from ngt import advanced, exam, material, scan, web
from ngt.diagnosis import diagnose
from ngt.pdftext import korean_page


def results(text):
    return [solution.value for _, _, solution in exam.analyze({1: text})]


class Exact(unittest.TestCase):
    def test_transfer(self):
        self.assertEqual(
            results(material.read("examples/transfer.txt")[0]),
            ["1", "-10 N", "9 A", "1/2", "4", "31", "225/2"],
        )

    def test_monotonicity(self):
        self.assertEqual(
            results(
                "1. 함수 f(x)=x^3+ax^2-(a^2-12a)x+5이 실수 전체의 집합에서 증가하도록 하는 실수 a의 최댓값을 구하시오. [3점]"
            ),
            ["9"],
        )

    def test_missing_intersections(self):
        self.assertFalse(
            results("1. 두 곡선 y=x^2과 y=2로 둘러싸인 부분의 넓이를 구하시오. [3점]")
        )

    def test_extreme_on_boundary(self):
        self.assertEqual(
            results(
                "2. -1≤x≤4인 모든 실수 x에 대하여 부등식 -k≤x^2-3≤k가 성립하도록 하는 양수 k의 최솟값을 구하시오. [4점]"
            ),
            ["13"],
        )

    def test_shifted_cubic(self):
        self.assertEqual(
            results(
                "1. 상수 a에 대하여 함수 f(x)=x^3-3x+a의 극댓값이 11일 때, 함수 f(x)의 극솟값을 구하시오. [3점]"
            ),
            ["7"],
        )

    def test_unknown_coefficients(self):
        self.assertEqual(
            results(
                "1. 함수 f(x)=x^4+ax^2+b는 x=2에서 극소이다. 함수 f(x)의 극댓값이 16일 때, a+b의 값을 구하시오. (단, a와 b는 상수이다.) [3점]"
            ),
            ["8"],
        )

    def test_infinite_levels(self):
        self.assertFalse(
            results(
                "1. 방정식 -x^2+k=0이 서로 다른 2개의 실근을 갖도록 하는 자연수 k의 개수를 구하시오. [4점]"
            )
        )

    def test_natural_levels(self):
        self.assertEqual(
            results(
                "1. 방정식 x^4-8x^2+k=0이 서로 다른 4개의 실근을 갖도록 하는 자연수 k의 개수를 구하시오. [4점]"
            ),
            ["15"],
        )

    def test_velocity(self):
        self.assertEqual(
            results(
                "1. 수직선 위를 움직이는 점 P의 시각 t(t≥0)에서의 속도 v(t)가 v(t)=2t+k이다. 시각 t=0에서 점 P의 위치는 1이고, 시각 t=2에서 점 P의 위치는 3이다. 시각 t=2에서 t=4까지 점 P의 위치의 변화량을 구하시오. (단, k는 상수이다.) [3점]"
            ),
            ["10"],
        )

    def test_circuit(self):
        self.assertEqual(
            results(
                "2. 저항 3 Ω과 5 Ω을 직렬로 연결하고 4 V를 걸었을 때, 전체 전류를 구하시오. [3점]"
            ),
            ["1/2 A"],
        )

    def test_invalid_units(self):
        self.assertFalse(
            results(
                "1. 질량이 5 g인 물체의 가속도가 8 m/s²일 때, 알짜힘을 구하시오. [3점]"
            )
        )

    def test_invalid_input(self):
        for source in [
            "__import__('os')",
            "x^500",
            "x2",
            "x^3^3",
            "a/x",
            "a^2x^4",
            "x--2",
            "2**3",
            "0.1x",
        ]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                advanced.parse(source, True)


class Feedback(unittest.TestCase):
    def test_lost_root(self):
        self.assertIn("해 누락", diagnose("3x²=12", "x²=4\nx=2", "ko"))

    def test_extraneous(self):
        self.assertIn("Extra solutions", diagnose("x=2", "x^2=4", "en"))

    def test_first_error(self):
        self.assertIn("단계 2", diagnose("3*x-2=4", "3x=6\nx=-2\nx=2", "ko"))

    def test_identity(self):
        self.assertIn("해 추가", diagnose("x=0", "0=0", "ko"))

    def test_scaled(self):
        self.assertIn("일치", diagnose("x-3=0", "-2x=-6", "ko"))

    def test_abstain(self):
        self.assertIn("미검증", diagnose("x-3=0", "x=3/1", "ko"))

    def test_editor_empty_key(self):
        with self.assertRaises(web.InputError):
            web.revise({"teacher": "  ", "student": "Q", "format": "docx"})


class Layout(unittest.TestCase):
    def test_detached_power(self):
        xml = '<page width="500"><line xMin="10" yMin="20"><word xMin="10" xMax="20" yMin="20" yMax="31">3x</word></line><line xMin="21" yMin="18"><word xMin="21" xMax="25" yMin="18" yMax="25">3</word></line></page>'
        self.assertEqual(korean_page(ET.fromstring(xml)), "3x^3")

    def test_stacked_fraction(self):
        xml = (
            '<page width="100">'
            + "".join(
                f'<line xMin="10" yMin="{y}"><word xMin="10" xMax="20" yMin="{y}" yMax="{y + 10}">{v}</word></line>'
                for y, v in [(10, "5"), (20, "\ue06d"), (24, "11")]
            )
            + "</page>"
        )
        self.assertEqual(korean_page(ET.fromstring(xml)), "5/11")

    @unittest.skipUnless(
        all(shutil.which(x) for x in ["tesseract", "pdfinfo", "pdftoppm"]),
        "optional OCR",
    )
    def test_ocr(self):
        with TemporaryDirectory() as d:
            path = Path(d) / "review"
            scan.inspect_pdf("examples/scan.pdf", 1, "eng", path)
            self.assertIn("Velocity", (path / "draft.txt").read_text(encoding="utf8"))
            self.assertNotEqual(
                (path / "review.png").read_bytes(), (path / "original.png").read_bytes()
            )
            with self.assertRaises(ValueError):
                material.read(path / "draft.txt")

    def test_frozen_results(self):
        for group, hits, missing in [("dev", 43, 123), ("blind", 2, 16)]:
            counts = score(group, DOCS / (group + "-predictions.csv"))
            self.assertEqual((counts["correct"], counts["unsolved"]), (hits, missing))

    def test_wrong_checked_and_conflict(self):
        rows = read(DOCS / "blind-predictions.csv")
        with TemporaryDirectory() as d:
            path = Path(d) / "bad.csv"
            rows[1]["prediction"] = "999"
            rows.append({**rows[2], "prediction": "998"})
            with path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=rows[0].keys())
                w.writeheader()
                w.writerows(rows)
            counts = score("blind", path)
            self.assertEqual(
                (counts["wrong"], counts["wrong_checked"], counts["unsolved"]),
                (1, 1, 17),
            )


class Proposal(unittest.TestCase):
    def test_source_match_separate_from_verification(self):
        from ngt.proposal import review

        result = review("examples/transfer.txt", "1", "examples/proposal.json", "en")
        self.assertIn("Correct", result)
        self.assertIn("Translation and assumptions unverified", str(result))

    def test_quote_from_wrong_source(self):
        from ngt.proposal import review

        with self.assertRaisesRegex(ValueError, "source not found"):
            review("examples/mechanics.md", "1", "examples/proposal.json", "ko")

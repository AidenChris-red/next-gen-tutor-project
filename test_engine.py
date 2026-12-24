import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageFont

from ngt import exam, material, problem, proposal, scan
from ngt.diagnosis import assess, diagnose


class Engine(unittest.TestCase):
    def test_original_sheet(self):
        page = material.read("examples/evidence.txt")[0]
        self.assertEqual(
            [s.value for _, _, s in exam.analyze({1: page})],
            ["-1080", "4", "-34", "3 V", "4/3", "1", "17"],
        )

    def test_forward_derivatives(self):
        for expr, expected in [
            ("2xln(3x+1)", "0"),
            ("sin(3x)+cos(x)", "3"),
            ("2exp(-x)", "-2"),
            ("xexp(x)", "1"),
        ]:
            task = problem.structure(f"함수 f(x)={expr}일 때, f′(0)의 값을 구하시오.")
            self.assertEqual(problem.compute(task)[0], expected)

    def test_no_domain_cancellation(self):
        for expr in ("ln(x)-ln(x)", "ln(-1)", "sin(exp(x))", "__import__(x)"):
            with self.assertRaises(ValueError):
                problem.compute(
                    problem.structure(f"함수 f(x)={expr}일 때, f′(0)의 값을 구하시오.")
                )

    def test_rational_log_and_initial(self):
        self.assertEqual(
            problem.compute(
                problem.structure("log_{2}3/4+log_{2}8/3의 값을 구하시오.")
            )[0],
            "1",
        )
        self.assertEqual(
            problem.compute(
                problem.structure(
                    "함수 f(x)가 f′(x)=2x, f(3)=8을 만족시킬 때, f(-1)의 값을 구하시오."
                )
            )[0],
            "0",
        )

    def test_constraint_at_boundary(self):
        for relation, result in [(">", "∅"), (">=", "2"), ("<=", "-2,2")]:
            self.assertEqual(
                problem.compute(problem.structure(f"x^2=4; x{relation}2; solve for x"))[
                    0
                ],
                result,
            )

    def test_extra_conditions(self):
        for text in (
            "x+y=3; x-y=1; y<0; find x",
            "x+y=3; x-y=1; x=0; find y",
            "x+y=3; find y",
            "xy=4; x=2; find y",
        ):
            with self.assertRaises(ValueError):
                problem.compute(problem.structure(text))

    def test_inconsistent_log(self):
        for raw in (
            "log_{3}27-log_{5}5",
            "log_{1}8+log_{1}9",
            "log_{2}0-log_{2}1",
            "log28-log22",
        ):
            with self.assertRaises(ValueError):
                problem.compute(problem.structure(raw + "의 값을 구하시오."))

    def test_hold_table_and_figure(self):
        obj = problem.structure("∠ABC 40° A(2,3)\nx | y\n0 | 3\n① 1 ② 2")
        self.assertTrue(obj.hold)
        self.assertIn("40°", obj.visuals)
        self.assertEqual(len(obj.choices), 2)
        self.assertEqual(obj.table[1], ("0", "3"))

    def test_geometry(self):
        grid = scan.grid(
            [
                [(0, 0), (100, 0)],
                [(0, 60), (100, 60)],
                [(0, 0), (0, 60)],
                [(100, 0), (100, 60)],
            ]
        )
        self.assertEqual(grid["cell_candidates"][0]["box"], [0, 0, 100, 60])

    @unittest.skipUnless(shutil.which("tesseract"), "optional OCR")
    def test_raster_review(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            image = Image.new("RGB", (720, 160), "white")
            ImageDraw.Draw(image).text(
                (30, 20),
                "Velocity 18",
                fill="black",
                font=ImageFont.load_default(size=60),
            )
            image.save(p / "task.png")
            scan.inspect_pdf(p / "task.png", 1, "eng", p / "out")
            meta = json.loads((p / "out/layout.json").read_text(encoding="utf8"))
            self.assertEqual(meta["status"], "unverified")
            self.assertTrue(meta["words"][0]["box"])
            with self.assertRaises(ValueError):
                material.read(p / "out/draft.txt")

    def test_raster_type(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "task.jpg"
            f.write_bytes(b"broken")
            with self.assertRaises(ValueError):
                scan.inspect_pdf(f, 1, "eng", Path(d) / "out")


class Evidence(unittest.TestCase):
    def setUp(self):
        self.task = problem.structure("x+y=8; x-y=4; x>0; find xy", 2, 11)
        self.candidate = {
            "problem": self.task.command,
            "domain": "real",
            "facts": self.task.evidence(),
            "assumptions": [],
            "answer": "12",
        }

    def test_offsets(self):
        for fact in self.task.facts:
            self.assertEqual(
                self.task.text[fact.start - 11 : fact.end - 11].replace(" ", ""),
                fact.value,
            )

    def test_bad_claims(self):
        for k, v in [
            ("assumptions", ["x=6"]),
            ("facts", self.task.evidence()[:-1]),
            ("domain", "integer"),
            ("answer", "11"),
            ("problem", "x=6"),
            ("facts", list(reversed(self.task.evidence()))),
        ]:
            result = proposal.verify(self.task, {**self.candidate, k: v}, "en")
            self.assertIn("Hold", result[0])
            self.assertNotIn("Correct", result)

    def test_conflict(self):
        t = problem.structure("x+y=8; x-y=4; x<0; find xy")
        self.assertIn(
            "Hold",
            proposal.verify(
                t, {**self.candidate, "problem": t.command, "facts": t.evidence()}, "en"
            )[0],
        )

    def test_crop_duplicate(self):
        record = json.loads(Path("examples/proposal.json").read_text(encoding="utf8"))
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "source.txt"
            for extra in (" [2점]\n단, 가속도는 변한다.", record["quote"]):
                p.write_text(record["quote"] + extra, encoding="utf8")
                self.assertNotIn(
                    "Correct", proposal.review(p, "1", "examples/proposal.json", "en")
                )

    def test_legacy_wrong_translation(self):
        data = json.loads(Path("examples/proposal.json").read_text(encoding="utf8"))
        data["problem"] = "force 5 kg -2 m/s²"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "c.json"
            p.write_text(json.dumps(data), encoding="utf8")
            self.assertNotIn(
                "Correct", proposal.review("examples/transfer.txt", "1", p, "en")
            )

    def test_duplicate_json(self):
        with self.assertRaises(ValueError):
            proposal.decode(b'{"page": 1, "page": 2}')

    def test_denial(self):
        provider = Mock()
        with self.assertRaises(ValueError):
            proposal.generate(self.task, provider, False, "en")
        proposal.generate(problem.structure("unreadable"), provider, True, "en")
        provider.propose.assert_not_called()

    @patch("ngt.proposal.http.client.HTTPConnection")
    def test_loopback(self, connection):
        reply = connection.return_value.getresponse.return_value
        reply.status = 200
        reply.read.return_value = json.dumps(
            {"done": True, "response": json.dumps(self.candidate)}
        ).encode()
        result = proposal.generate(self.task, proposal.Ollama("test"), True, "en")
        self.assertIn("Correct", result)
        connection.assert_called_once_with("127.0.0.1", 11434, timeout=25)
        connection.return_value.close.assert_called_once()

    @patch("ngt.proposal.http.client.HTTPConnection")
    def test_no_redirect(self, connection):
        connection.return_value.getresponse.return_value.status = 302
        with self.assertRaises(ValueError):
            proposal.Ollama("test").propose(self.task)
        connection.return_value.request.assert_called_once()


class Reasoning(unittest.TestCase):
    def test_branches(self):
        for last in ("x=±3", "x=-3 또는 x=3", "x=3 or x=-3"):
            self.assertEqual(assess("2x^2=18", "x^2=9 | /2\n" + last).score, 2)

    def test_operation_false_even_with_right_answer(self):
        result = assess("3x=9", "x=3 | /4")
        self.assertEqual((result.category, result.score), ("operation", 0))

    def test_lucky(self):
        self.assertIn("결론 일치", diagnose("x+2=7", "x=6\nx=5", "ko"))

    def test_copy_then_jump(self):
        self.assertIsNone(assess("3x+6=15", "3x+6=15\nx=3").score)

    def test_copy(self):
        self.assertEqual(assess("x+1=7", "x+1=7").score, 0)

    def test_transcription_hold(self):
        self.assertIsNone(assess("x+1=7", "??").score)

    def test_repeated_root_unexplained(self):
        self.assertIsNone(assess("x=0", "x²=0").score)

    def test_rational_steps(self):
        self.assertEqual(assess("1/4(6x+8)=8", "3/2x+2=8\n3/2x=6\nx=4").score, 2)

    def test_alternate(self):
        self.assertEqual(assess("x²-5x+6=0", "(x-3)(x-2)=0\nx=2 or x=3").score, 2)

    def test_retry(self):
        self.assertIn("Change +1", diagnose("2x+3=11", "2x=8\nx=-4", "en", "2x=8\nx=4"))

    def test_unsafe_input(self):
        for v in ("x=__import__('os')", "x=2**99999", "x=1/0", "x=1/x"):
            self.assertIsNone(assess("x+1=7", v).score)

    def test_packaged_without_repo(self):
        with tempfile.TemporaryDirectory() as d:
            with ZipFile("next-gen-tutor.zip") as z:
                script = z.extract("scripts/diagnose.py", d)
            result = subprocess.check_output(
                [
                    sys.executable,
                    "-I",
                    script,
                    "3x²=27",
                    "x²=9 | /3\nx=3",
                    "--retry",
                    "x²=9 | /3\nx=±3",
                    "--lang",
                    "en",
                ],
                cwd=d,
            )
            self.assertIn(b"Change +1", result)


class Typesetting(unittest.TestCase):
    def test_forbidden_commands(self):
        from ngt.typesetting import allowed

        for tex in (
            r"\href{file}{x}",
            r"\input{secret}",
            r"\def\foo{x}",
            r"\begin{picture}x\end{picture}",
            r"\frac{1}{",
            r"<script>",
            "x" * 241,
        ):
            self.assertFalse(allowed(tex))

    def test_formula_preservation(self):
        from ngt.typesetting import fragments

        for raw in (
            "수식 [[x^2]] 다음 [[1/2]]",
            "[[\\bad]]",
            "[[unclosed",
            "x ∈ { -3/2 }",
            "1. [2] x²-9=0",
        ):
            self.assertEqual("".join(text for text, _ in fragments(raw)), raw)

    def test_no_runtime(self):
        from ngt.typesetting import Sheet

        with patch("ngt.typesetting.worker", side_effect=FileNotFoundError):
            s = Sheet(["[[1/3]]"], "pdf")
            self.assertIn("error", next(s.preview("[[1/3]]")))

    def test_no_silent_fraction_rewrite(self):
        from ngt.typesetting import normalize

        self.assertEqual(normalize("-14/17"), r"-\frac{14}{17}")
        self.assertEqual(normalize("1/2x"), "1/2x")

    @unittest.skipUnless(shutil.which("node"), "optional MathJax worker")
    def test_svg_has_geometry(self):
        from ngt.typesetting import vectors

        tex = r"\frac{1}{\sqrt{x^2+1}}"
        image = vectors([tex])[tex]
        self.assertGreater(image["height"], 3)
        self.assertTrue(image["src"].startswith("data:image/svg+xml;base64,"))

    @unittest.skipUnless(
        shutil.which("node") and shutil.which("pandoc"), "optional Word renderer"
    )
    def test_structured_word(self):
        from io import BytesIO
        from xml.etree import ElementTree as ET

        from ngt.render import render
        from ngt.typesetting import MATH

        lines = (
            Path("examples/typography/student.txt")
            .read_text(encoding="utf8")
            .splitlines()
        )
        with ZipFile(BytesIO(render(lines, "docx", role="student"))) as doc:
            body = ET.fromstring(doc.read("word/document.xml"))
            self.assertFalse(any(p.startswith("word/media/") for p in doc.namelist()))
            self.assertEqual(len(list(body.iter(MATH + "oMath"))), 8)
            for kind in ("f", "rad", "limLow", "m", "sSup", "nary", "acc"):
                self.assertTrue(list(body.iter(MATH + kind)), kind)
            self.assertNotIn("Math error", "".join(body.itertext()))

    def test_bad_formula_kept_in_docx(self):
        from io import BytesIO

        from ngt.render import render

        with ZipFile(BytesIO(render(["제목", "[[\\input{bad}]]"], "docx"))) as z:
            body = z.read("word/document.xml").decode()
            self.assertIn("Math error", body)
            self.assertIn(r"[[\input{bad}]]", body)

    def test_scope(self):
        import base64

        from ngt.web import handle

        req = {
            "data": base64.b64encode(b"PRIVATE\fTitle\n1. Task").decode(),
            "name": "a.txt",
            "pages": "2",
            "mode": "sheet",
            "lang": "en",
            "count": "1",
            "format": "md",
        }
        output = handle(req)["docs"]
        self.assertNotIn("PRIVATE", str(output))
        self.assertNotIn("Task", output["teacher"]["preview"])


class FrozenScore(unittest.TestCase):
    def test_wrong_checked_and_duplicate(self):
        from checks.holdout import evaluate

        row = {
            "sha256": "sample",
            "item": "22",
            "prediction": "9",
            "status": "Checked normalized expression",
        }
        totals = evaluate(
            [row, {**row, "item": "23"}, {**row, "item": "23"}],
            {"sample": {"22": 8, "23": 9, "24": 10}},
        )
        self.assertEqual(totals["wrong_checked"], 1)
        self.assertEqual(totals["unsolved"], 2)
        self.assertEqual(totals["total"], 3)


class LocalAudit(unittest.TestCase):
    @patch("ngt.scan.inspect_pdf")
    def test_only_totals(self, read):
        read.side_effect = [(16, 2), (0, 0)]
        totals = scan.audit("private.pdf", "2,4", "kor+eng")
        self.assertEqual(totals["tokens"], 16)
        self.assertEqual(totals["empty_pages"], 1)
        self.assertEqual(totals["low_confidence"], 2)
        self.assertNotIn("private", str(totals))
        self.assertTrue(all(c.args[-1] is None for c in read.call_args_list))

    def test_bounded_range(self):
        with self.assertRaises(ValueError):
            scan.audit("material.pdf", "1-51", "eng")


class ReadingOrder(unittest.TestCase):
    @staticmethod
    def word(text, x, y, width=180, height=20, confidence=95):
        return {
            "text": text,
            "box": [x, y, width, height],
            "line": (1, 1, y),
            "confidence": confidence,
        }

    def test_cross_column_lines_and_headers(self):
        from ngt.layout import analyze

        tokens = [self.word("Header", 150, 20, 700)]
        for y in range(100, 800, 100):
            for x in (60, 550):
                tokens.append(self.word("body", x, y + 30, 300))
                tokens.append(
                    self.word("02" if x > 500 else "01", x, y, 40, 34)
                    if y == 100
                    else self.word("body", x, y, 300)
                )
        out = analyze(tokens, 1000, 1000)
        self.assertEqual(out["shared_or_ambiguous_lines"], 1)
        self.assertEqual([r["label"] for r in out["regions"]], ["01", "02"])
        for c, region in enumerate(out["regions"]):
            self.assertTrue(
                all(out["lines"][i]["column"] == c for i in region["lines"])
            )
            self.assertEqual(region["status"], "review")
        self.assertEqual(
            sorted(n for r in out["lines"] for n in r["words"]),
            list(range(len(tokens))),
        )

    def test_single_column_number_in_body(self):
        from ngt.layout import analyze

        tokens = [self.word("3", 100, 100, 20), self.word("kg", 150, 100, 40)]
        tokens.extend(self.word("sentence", 100, y, 800) for y in range(140, 820, 40))
        out = analyze(tokens, 1000, 1000)
        self.assertIsNone(out["gutter"])
        self.assertFalse(out["regions"])

    def test_footer_and_weak_word(self):
        from ngt.layout import analyze

        out = analyze(
            [
                self.word("Q12", 60, 110, 60),
                self.word("prompt", 60, 150, 350, confidence=40),
                self.word("13.", 60, 970, 250),
            ],
            1000,
            1000,
        )
        self.assertEqual(len(out["regions"]), 1)
        self.assertEqual(out["regions"][0]["low_confidence"], 1)
        self.assertEqual(out["regions"][0]["lines"], [0, 1])

    def test_empty(self):
        from ngt.layout import analyze

        self.assertEqual(analyze([], 100, 100)["regions"], [])

    @patch("ngt.scan.inspect_pdf")
    def test_counts_only(self, read):
        read.side_effect = [(20, 5, True, 2, 1), (10, 0, False, 1, 0)]
        totals = scan.audit("private.pdf", "2,5", "eng", columns=True)
        self.assertEqual(totals["review_candidates"], 3)
        self.assertEqual(totals["two_column_pages"], 1)
        self.assertEqual(totals["low_confidence_candidates"], 1)
        self.assertNotIn("words", totals)
        self.assertNotIn("private", str(totals))
        self.assertTrue(
            all(c.args[-1] is None and c.kwargs["columns"] for c in read.call_args_list)
        )

    @unittest.skipUnless(shutil.which("tesseract"), "optional OCR")
    def test_review_is_not_a_verified_source(self):
        from checks.columns import fixture

        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            fixture(folder / "two.png")
            out = folder / "out"
            scan.inspect_pdf(folder / "two.png", 1, "eng", out, columns=True)
            with self.assertRaises(ValueError):
                material.read(out / "draft.txt")
            data = json.loads((out / "layout.json").read_text(encoding="utf8"))
            self.assertEqual(data["reading"]["status"], "unverified")
            self.assertEqual(
                sorted(i for r in data["reading"]["lines"] for i in r["words"]),
                list(range(len(data["words"]))),
            )


class SourceReading(unittest.TestCase):
    def test_bounds_and_fragment_order(self):
        from xml.etree import ElementTree as ET

        from ngt.pdftext import korean_page, page_evidence

        page = ET.Element("page", width="400")
        for x, y, w, h, word in [
            (52, 41, 15, 11, "dx"),
            (10, 41, 10, 12, "7."),
            (24, 36, 12, 22, "∫"),
            (37, 34, 6, 7, "3"),
            (34, 54, 7, 7, "-2"),
            (42, 41, 8, 11, "x"),
            (10, 86, 20, 10, "(가)"),
            (10, 108, 24, 12, "〈보기〉"),
            (10, 128, 20, 10, "①"),
            (205, 35, 20, 11, "8."),
        ]:
            line = ET.SubElement(page, "line", xMin=str(x), yMin=str(y))
            ET.SubElement(
                line, "word", xMin=str(x), xMax=str(x + w), yMin=str(y), yMax=str(y + h)
            ).text = word
        self.assertIn("7. ∫_{-2}^{3} x dx", korean_page(page))
        result = page_evidence(page)
        self.assertEqual([item["column"] for item in result["items"]], [0, 1])
        self.assertEqual(
            [p["marker"] for p in result["items"][0]["parts"]],
            ["(가)", "〈보기〉", "①"],
        )
        self.assertEqual(sum(len(r["words"]) for r in result["rows"]), 10)

    def test_confidence_cannot_override_conflict(self):
        from ngt.layout import compare_readings

        region = {"box": [1, 1, 100, 80], "lines": [0]}
        reading = {"lines": [{"words": [0]}], "regions": [region]}
        token = {"confidence": 99, "text": "x>7", "box": [12, 3, 24, 12]}
        compare_readings(reading, [token], [{**token, "text": "x≥7"}])
        self.assertEqual(region["comparison"], "different")
        self.assertEqual(region["status"], "review")
        compare_readings(reading, [token], [token])
        self.assertEqual(region["comparison"], "agree")
        self.assertEqual(region["status"], "review")

    def test_supplement_after_score(self):
        for extra in ["단, n은 홀수이다.", "(가) 조건을 추가한다.", "① 6 ② 9"]:
            self.assertFalse(
                list(exam.analyze({1: "5. 6C2의 값을 구하시오. [2점]\n" + extra}))
            )

    def test_invalid_division_preserves_answer(self):
        report = assess("x²=0", "x=0 | /(x)")
        self.assertEqual(
            (report.first, report.category, report.score), (1, "zero_divisor", 0)
        )
        self.assertEqual(assess("x²=4x", "x=4 | /(x)").category, "lost")

    def test_authorized_transformation(self):
        report = assess("5x+4=3x+18", "2x+4=18 | -(3x)\n2x=14 | -4\nx=7 | /2")
        self.assertEqual(report.score, 2)
        self.assertEqual(assess("5x+4=3x+18", "2x+4=18 | -(x)\nx=7").first, 1)


class RelationChecks(unittest.TestCase):
    def check_answer(self, text, expected):
        task = problem.structure(text, 4, 300)
        for fact in task.facts:
            self.assertEqual(
                "".join(text[fact.start - 300 : fact.end - 300].split()), fact.value
            )
        self.assertEqual(problem.compute(task)[0], expected)
        self.assertEqual(problem.compute(task, "en")[0], expected)

    def test_parameter_domains(self):
        self.check_answer("∫_{3}^{-1}(2x+1)dx의 값을 구하시오.", "-12")
        self.check_answer("함수 f(x)=-4sin x+3cos x+9의 최솟값을 구하시오.", "4")
        self.check_answer("7C2+4P2×3!-5!의 값을 구하시오.", "-27")
        self.check_answer(
            "두 벡터 a=(1,-3,2), b=(2,4,-1)에 대하여 a·b의 값을 구하시오.", "-12"
        )
        self.check_answer(
            "반지름이 9인 원에 내접하는 삼각형 PQR에서 sinR=2/3일 때, 선분 QP의 길이를 구하시오.",
            "12",
        )
        self.check_answer(
            "확률변수 X가 이항분포 B(n,2/5)를 따르고 E(X)=8일 때, n의 값을 구하시오.",
            "20",
        )

    def test_nonunique_and_invalid_inputs(self):
        for text in (
            "두 벡터 a=(1,2), b=(2,4,-1)에 대하여 a·b의 값을 구하시오.",
            "반지름이 5인 원에 내접하는 삼각형 DEF에서 sinE=1/3일 때, 선분 DE의 길이를 구하시오.",
            "확률변수 X가 이항분포 B(n,3/7)를 따르고 V(X)=1일 때, n의 값을 구하시오.",
            "곡선 y=x^2 위의 점 (3,8)에서의 접선이 점 (7,a)를 지날 때, a의 값을 구하시오.",
            "4C8의 값을 구하시오.",
            "함수 f(x)=x^3에서 x의 값이 0에서 a까지 변할 때의 평균변화율이 f′(1)의 값과 같게 되도록 하는 실수 a의 값을 구하시오.",
        ):
            with self.subTest(text=text), self.assertRaises(ValueError):
                problem.compute(problem.structure(text))

    def test_recurrence_propagation(self):
        prefix = "수열 {a_n}이 모든 자연수 n에 대하여 "
        self.check_answer(
            prefix
            + "a_{n+1}=2a_n+1을 만족시킨다. a_4=15일 때, a_2+a_6의 값을 구하시오.",
            "66",
        )
        self.check_answer(
            prefix
            + "a_{n+2}=a_n을 만족시킨다. a_1=-4,a_2=1일 때, | a_k | =4을 만족시키는 17 이하의 자연수 k의 개수를 구하시오.",
            "9",
        )
        with self.assertRaises(ValueError):
            problem.compute(
                problem.structure(
                    prefix
                    + "a_{n+2}=a_n을 만족시킨다. a_1=-4일 때, a_5의 값을 구하시오."
                )
            )

    def test_distinct_limit_sides(self):
        text = "함수 f(x)가 x=-3에서 연속이고 lim_{x→-3+} f(x)=4a+2, lim_{x→-3-} f(x)=6을 만족시킬 때, a-f(-3)의 값을 구하시오."
        self.check_answer(text, "-5")
        for invalid in (text.replace("-3-", "-3+"), text.replace("-3-", "-2-")):
            with self.assertRaises(ValueError):
                problem.compute(problem.structure(invalid))

    def test_series_from_gap(self):
        self.check_answer(
            "공차가 3인 등차수열 {a_n}의 첫째항부터 제n항까지의 합을 S_n이라 하자. S_k=12,S_{k+1}=22를 만족시키는 자연수 k에 대하여 a_3k의 값을 구하시오.",
            "25",
        )

    @unittest.skipUnless(
        shutil.which("node") and shutil.which("pandoc"), "optional Word renderer"
    )
    def test_relation_sheet_holds_contradiction_and_exports_math(self):
        from io import BytesIO
        from xml.etree import ElementTree as ET

        from ngt.render import render
        from ngt.typesetting import MATH

        pages = material.scope(material.read("examples/relations-ko.txt"), "1")
        self.assertEqual(
            [s.value for _, _, s in exam.analyze(pages)], ["-15", "12", "2", "32"]
        )
        lines = exam.report(pages, "ko", 5)["solutions"]
        with ZipFile(BytesIO(render(lines, "docx", role="teacher"))) as doc:
            xml = ET.fromstring(doc.read("word/document.xml"))
            for tag in ("sSub", "sSup", "f", "rad"):
                self.assertTrue(list(xml.iter(MATH + tag)), tag)
            self.assertNotIn("Math error", "".join(xml.itertext()))

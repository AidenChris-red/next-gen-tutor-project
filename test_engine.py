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

import base64
import json
import subprocess
import sys
import unittest as u
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from zipfile import ZipFile

from docx import Document
from jsonschema import ValidationError
from pptx import Presentation
from pptx.util import Inches
from pypdf import PdfReader, PdfWriter

from ngt import material as m
from ngt import stem, study, tools, web
from ngt.history import History
from ngt.practice import exercise
from ngt.render import render
from package_skill import build

SAMPLE = Path("examples/mechanics.md")
PAGES = SAMPLE.read_text(encoding="utf8").split("---")
SELECT = m.scope(PAGES, "1-2")
CARD = study.cards(SELECT)[0]


class Material(u.TestCase):
    def test_markdown(self):
        self.assertEqual(len(m.read(SAMPLE)), 3)

    def test_utf8_bom(self):
        self.assertEqual(m.parse("한.txt", "가\f나".encode("utf-8-sig")), ["가", "나"])

    def test_windows(self):
        self.assertEqual(m.parse("a.txt", b"a\r\n---\r\nb"), ["a", "b"])

    def test_binary(self):
        self.assertRaises(ValueError, m.parse, "a.txt", b"\x00abc")

    def test_encoding(self):
        self.assertRaises(ValueError, m.parse, "a.md", b"\xff")

    def test_name(self):
        self.assertRaises(ValueError, m.parse, "../x.txt", b"a")

    def test_suffix(self):
        self.assertRaises(ValueError, m.parse, "a.exe", b"a")

    def test_size(self):
        self.assertRaises(ValueError, m.parse, "a.txt", bytes(m.LIMIT + 1))

    def test_empty(self):
        self.assertRaises(ValueError, m.parse, "a.md", b"   ")

    def test_bad_pdf(self):
        self.assertRaises(ValueError, m.parse, "a.pdf", b"%PDF-1.4\nbroken")

    def test_scan(self):
        pdf = PdfWriter()
        pdf.add_blank_page(200, 200)
        buf = BytesIO()
        pdf.write(buf)
        self.assertRaises(ValueError, m.parse, "a.pdf", buf.getvalue())

    def test_pdf_korean(self):
        raw = render(["개념", "가속도의 단위는 m/s²이다."], "pdf")
        self.assertIn("가속도", m.parse("a.pdf", raw)[0])

    def test_bad_slides(self):
        self.assertRaises(ValueError, m.parse, "a.pptx", b"PK")

    def test_zip_path(self):
        buf = BytesIO()
        with ZipFile(buf, "w") as z:
            z.writestr("../x", "a")
        self.assertRaises(ValueError, m.extract, ".pptx", buf.getvalue())

    def test_slides_and_table(self):
        pres = Presentation()
        for i in range(2):
            slide = pres.slides.add_slide(pres.slide_layouts[6])
            slide.shapes.add_table(1, 1, 0, 0, Inches(4), Inches(1)).table.cell(
                0, 0
            ).text = f"단원 {i}"
        buf = BytesIO()
        pres.save(buf)
        self.assertEqual(m.parse("a.pptx", buf.getvalue()), ["단원 0", "단원 1"])

    def test_timeout(self):
        with patch(
            "ngt.material.subprocess.run", side_effect=subprocess.TimeoutExpired("a", 1)
        ):
            self.assertRaises(ValueError, m.parse, "a.pdf", b"abc")

    def test_union(self):
        self.assertEqual(list(m.scope(PAGES, "3,1,3")), [1, 3])

    def test_reverse(self):
        self.assertRaises(ValueError, m.scope, PAGES, "2-1")

    def test_outside(self):
        self.assertRaises(ValueError, m.scope, PAGES, "4")

    def test_zero(self):
        self.assertRaises(ValueError, m.scope, PAGES, "0")

    def test_blank_scope(self):
        self.assertRaises(ValueError, m.scope, ["", "b"], "1")


class Stem(u.TestCase):
    def test_linear(self):
        self.assertIn("정답", stem.solve("2*x+1=7", answer="3"))

    def test_both_sides(self):
        self.assertIn("정답", stem.solve("x-1=3*x", answer="-1/2"))

    def test_quadratic(self):
        self.assertIn("정답", stem.solve("x^2-4=0", answer="2,-2"))

    def test_missing_root(self):
        self.assertIn("오답", stem.solve("x^2-4=0", answer="2"))

    def test_double(self):
        self.assertIn("정답", stem.solve("x^2+2*x+1=0", answer="-1"))

    def test_domain(self):
        self.assertIn("정답", stem.solve("x^2+1=0", answer="∅"))

    def test_irrational(self):
        self.assertIn("sqrt(2)", stem.solve("x^2=2"))

    def test_cancel(self):
        self.assertRaises(ValueError, stem.solve, "x=x")

    def test_bad_expression(self):
        self.assertRaises(ValueError, stem.solve, "print(123)=x")

    def test_exponent(self):
        self.assertRaises(ValueError, stem.solve, "x^999=0")

    def test_hint(self):
        self.assertNotIn("42", stem.solve("2*x=84", hint=True))

    def test_forced_failure(self):
        with patch("sympy.solveset", return_value=None):
            self.assertIn("미검증", stem.solve("x=1"))

    def test_force(self):
        self.assertIn("-6 N", stem.solve("force 2 kg -3 m/s²"))

    def test_unit(self):
        self.assertRaises(ValueError, stem.solve, "force 2 g 3 m/s²")

    def test_mass(self):
        self.assertRaises(ValueError, stem.solve, "energy 0 kg 3 m/s")

    def test_resistance(self):
        self.assertRaises(ValueError, stem.solve, "voltage 1 A -1 Ω")

    def test_zero_current(self):
        self.assertIn("검산 통과", stem.solve("voltage 0 A 5 Ω"))

    def test_squared(self):
        self.assertIn("9 J", stem.solve("energy 2 kg -3 m/s"))

    def test_power(self):
        self.assertIn(
            "Correct", stem.solve("power 0.2 V 0.1 A", lang="en", answer="1/50 W")
        )

    def test_wrong_unit(self):
        self.assertIn("오답", stem.solve("power 2 V 3 A", answer="6 V"))

    def test_practice(self):
        docs = exercise("force", "advanced", "en", 2)
        self.assertNotIn("-27/4", str(docs["student"]))
        self.assertIn("-27/4", str(docs["teacher"]))


class Study(u.TestCase):
    def test_reconstruct(self):
        for c in study.cards(SELECT):
            self.assertIn(c.quote, SELECT[c.page])
            self.assertEqual(c.prompt.replace("_____", c.answer), c.quote)

    def test_no_leak(self):
        self.assertNotIn("current", str(study.pack(SELECT)))

    def test_filter(self):
        self.assertTrue(
            all("질량" in c.quote for c in study.cards(SELECT, focus="질량"))
        )

    def test_missing(self):
        self.assertRaises(ValueError, study.pack, SELECT, focus="xyz")

    def test_partial(self):
        self.assertIn("추출 실패 2", str(study.pack({1: PAGES[0], 2: ""})))

    def test_order(self):
        last = study.cards(SELECT)[-1]
        self.assertIn(
            last.quote,
            str(study.pack(SELECT, count=1, priorities=[last.key])["teacher"]),
        )

    def test_exam(self):
        docs = study.pack(SELECT, "exam")
        self.assertNotIn(CARD.quote, str(docs["student"]))
        self.assertIn(CARD.quote, str(docs["teacher"]))

    def test_wrong(self):
        self.assertIn("누락", study.grade(CARD, CARD.answer[:1], "ko")[1])

    def test_retry(self):
        save = Mock()
        study.coach(
            [CARD],
            "ko",
            "beginner",
            Mock(side_effect=["n", "", CARD.answer]),
            Mock(),
            save,
        )
        self.assertEqual([call.args[1] for call in save.call_args_list], [False, True])

    def test_en(self):
        self.assertIn(
            "Key sentences", str(study.pack({3: PAGES[2]}, "notes", lang="en"))
        )

    def test_history(self):
        with TemporaryDirectory() as d:
            h = History(Path(d) / "h")
            self.assertRaises(PermissionError, h.record, CARD.key, True)
            self.assertFalse(h.path.exists())
            h.record("a", True, consent=True)
            h.record("b", False, consent=True)
            self.assertEqual(h.rows()[0], ("b", 1, 0, 0))
            h.delete()
            self.assertFalse(h.path.exists())

    def test_docx(self):
        doc = Document(BytesIO(render(["기록", "m/s²"], "docx", [("abc", 2, 1, 1)])))
        self.assertEqual(doc.paragraphs[1].text, "m/s²")
        self.assertEqual(doc.tables[0].cell(1, 1).text, "1")
        self.assertEqual(len(doc.inline_shapes), 1)

    def test_pdf_graph(self):
        page = PdfReader(
            BytesIO(render(["복습", "F = m × a"], "pdf", [("abc", 2, 1, 1)]))
        ).pages[0]
        self.assertTrue(page.images)
        self.assertIn("Attempts", page.extract_text())

    def test_inert_markdown(self):
        self.assertNotIn(
            "<img", render(["title", '<img src="file:///x">'], "md").decode()
        )

    def test_web(self):
        response = web.handle(
            {
                "name": "a.md",
                "mode": "notes",
                "data": base64.b64encode(SAMPLE.read_bytes()),
                "lang": "ko",
                "level": "beginner",
                "focus": "",
                "count": "5",
                "format": "md",
                "pages": "1",
            }
        )
        self.assertIn(
            "가속도", base64.b64decode(response["docs"]["notes"]["bytes"]).decode()
        )

    def test_zip(self):
        with TemporaryDirectory() as d:
            f = Path(d) / "s.zip"
            build(f)
            with ZipFile(f) as z:
                self.assertEqual(z.namelist().count("SKILL.md"), 1)
                self.assertEqual(z.read("LICENSE"), Path("LICENSE").read_bytes())
                script = z.extract("scripts/check.py", d)
            self.assertIn(
                b"Checked",
                subprocess.check_output([sys.executable, script, "x=3"], cwd=d),
            )

    def test_cli(self):
        with TemporaryDirectory() as d:
            cmd = [
                sys.executable,
                "-m",
                "ngt",
                "study",
                str(SAMPLE),
                "--out",
                d,
                "--pages",
                "2",
            ]
            subprocess.check_output(cmd)
            self.assertTrue((Path(d) / "teacher.md").exists())
            self.assertNotEqual(
                subprocess.run(cmd, capture_output=True, check=False).returncode, 0
            )


class Extensions(u.TestCase):
    def setUp(self):
        self.host = Mock()
        self.host.discover.return_value = {"type": "object", "required": ["q"]}
        self.host.quote.return_value = ("ticket", "0.013")
        self.host.execute.return_value = "result"

    def call(self, approve=lambda *a: True):
        return tools.invoke(self.host, "mock", {"q": "physics"}, approve)

    def test_disabled(self):
        self.host.discover.return_value = None
        self.assertRaises(LookupError, self.call)

    def test_no_consent(self):
        self.assertRaises(PermissionError, self.call, lambda *a: False)
        self.host.quote.assert_not_called()

    def test_deny_cost(self):
        self.assertRaises(
            PermissionError, self.call, lambda stage, *a: stage == "quote"
        )
        self.host.execute.assert_not_called()

    def test_seen(self):
        approve = Mock(return_value=True)
        self.assertEqual(self.call(approve), "result")
        stage, _tool, raw, cost = approve.call_args.args
        self.assertEqual(
            (stage, json.loads(raw)["q"], str(cost)), ("run", "physics", "0.013")
        )

    def test_failure(self):
        self.host.execute.side_effect = TimeoutError
        self.assertRaises(TimeoutError, self.call)
        self.host.execute.assert_called_once()

    def test_price(self):
        self.host.quote.return_value = ("id", "NaN")
        self.assertRaises(ValueError, self.call)

    def test_schema(self):
        self.host.discover.return_value = {"required": ["other"]}
        self.assertRaises(ValidationError, self.call)
        self.host.quote.assert_not_called()

    def test_no_citation(self):
        self.assertRaises(
            ValueError, tools.evidence, "https://example.org", "false", "true"
        )

    def test_citation(self):
        self.assertEqual(
            tools.evidence("https://example.org", "energy", "about energy")["source"],
            "external",
        )


class Integration(u.TestCase):
    def test_transfer(self):
        from ngt.practice import train

        show = Mock()
        save = Mock()
        train(
            "force",
            "intermediate",
            "en",
            Mock(side_effect=["m/s²", "12 N", "-20 N"]),
            show,
            save,
        )
        self.assertIn("Sign reversed", str(show.call_args_list))
        self.assertEqual([item.args[1] for item in save.call_args_list], [False, True])

    def test_checked_source(self):
        from ngt.lesson import worked

        source = m.scope(m.read("examples/lab.txt"), "2")
        docs = worked(source, "advanced", "ko", 6)
        self.assertIn("-3/2", str(docs["teacher"]))
        self.assertIn("미검증", str(docs["teacher"]))
        self.assertNotIn("force", str(docs))

    def test_no_fabrication(self):
        from ngt.lesson import lookup

        self.assertIn("No matching", str(lookup(SELECT, "voltage", "en", 3)))

    def test_lookup(self):
        from ngt.lesson import lookup

        self.assertIn("[1] 가속도는", str(lookup(SELECT, "가속도", "ko", 3)))

    def test_signed_fraction(self):
        self.assertIn("정답", stem.solve("2x=−1", answer="-0.5"))

    def test_spacing(self):
        self.assertRaises(ValueError, stem.solve, "1 2x=3")

    def test_bad_host(self):
        from http.client import HTTPConnection
        from http.server import HTTPServer
        from threading import Thread

        with HTTPServer(("127.0.0.1", 0), web.Handler) as srv:
            thread = Thread(target=srv.handle_request)
            thread.start()
            connection = HTTPConnection(*srv.server_address, timeout=3)
            connection.request(
                "POST",
                "/study",
                body="{}",
                headers={
                    "Origin": "https://example.org",
                    "Content-Type": "application/json",
                },
            )
            self.assertEqual(connection.getresponse().status, 403)
            connection.close()
            thread.join(5)

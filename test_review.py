"""Regression tests for cross-session review, retrieval and import/export."""

import csv
import sqlite3
import unicodedata
import unittest
from datetime import date, timedelta
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from ngt import deck, lesson, study, web
from ngt.history import History, schedule
from ngt.terms import mask_term

TODAY = date(2026, 1, 31)
CARD = study.Card(2, '전류는 "전하"의 흐름이다.', '_____는 "전하"의 흐름이다.', "전류")


class CalendarReview(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.h = History(Path(folder.name) / "test.sqlite")

    def test_empty_read_is_private(self):
        self.assertEqual(self.h.due(), [])
        self.assertFalse(self.h.path.exists())

    def test_repeated_early_success_does_not_skip_a_day(self):
        for _ in range(4):
            self.h.record("one", True, consent=True, today=TODAY)
        self.assertEqual(self.h.due(TODAY), [])
        self.assertEqual(self.h.due(TODAY + timedelta(days=1)), ["one"])

    def test_spaced_intervals_plateau(self):
        state = None
        day = TODAY
        for gap in [1, 3, 7, 14, 30, 30]:
            state = schedule(state, True, day)
            day += timedelta(days=gap)
            self.assertEqual(state[1], day.isoformat())

    def test_miss_resets_interval(self):
        self.assertEqual(schedule((4, "2026-03-01"), False, TODAY), (0, "2026-01-31"))

    def test_legacy_rows_start_due_and_survive_upgrade(self):
        db = sqlite3.connect(self.h.path)
        db.execute(
            "CREATE TABLE progress(id TEXT PRIMARY KEY,attempts INTEGER,hits INTEGER,streak INTEGER)"
        )
        db.execute("INSERT INTO progress VALUES ('old',3,2,1)")
        db.commit()
        db.close()
        self.assertEqual(self.h.due(TODAY), ["old"])
        self.h.record("new", True, consent=True, today=TODAY)
        self.assertEqual(self.h.due(TODAY), ["old"])
        self.assertIn(("old", 3, 2, 1), self.h.rows())

    def test_failed_schedule_rolls_back_attempt(self):
        self.h.record("card", False, consent=True, today=TODAY)
        with (
            patch("ngt.history.schedule", side_effect=ValueError),
            self.assertRaises(ValueError),
        ):
            self.h.record("card", True, consent=True, today=TODAY)
        self.assertEqual(self.h.rows(), [("card", 1, 0, 0)])


class Recall(unittest.TestCase):
    def test_search_inflected_korean(self):
        result = lesson.lookup(
            {2: "가속도는 벡터량이다.", 3: "속도는 벡터량이다."},
            "가속도란 무엇인가요?",
            "ko",
            5,
        )
        self.assertEqual(result["evidence"][1:], ["[2] 가속도는 벡터량이다."])

    def test_no_partial_token_mask(self):
        self.assertEqual(
            mask_term("속도와 가속도는 다르다.", "속도"), "_____와 가속도는 다르다."
        )

    def test_canonical_unicode(self):
        self.assertTrue(
            study.grade(CARD, unicodedata.normalize("NFD", "전류"), "ko")[0]
        )

    def test_tsv_roundtrip(self):
        buf = deck.export([CARD]).decode()
        self.assertIn("#html:false", buf)
        fields = next(csv.reader(StringIO(buf.split("\n", 3)[-1]), delimiter="\t"))
        self.assertEqual(fields, [f"[2] {CARD.prompt}", f"[2] 전류 — {CARD.quote}"])

    def test_duplicate_front(self):
        self.assertRaises(ValueError, deck.export, [CARD, CARD])

    def test_web_feedback(self):
        result = web.check_answer(
            dict(**vars(CARD), response="전", lang="ko") | {"page": "2"}
        )
        self.assertFalse(result["ok"])
        self.assertIn("누락", result["feedback"])

    def test_review_scope(self):
        import base64

        req = {
            "name": "a.md",
            "data": base64.b64encode(
                "생물학은 생명을 연구한다.\n---\n가속도는 속도의 변화율이다.".encode()
            ).decode(),
            "mode": "recall",
            "pages": "2",
            "count": "1",
            "focus": "",
            "level": "beginner",
            "lang": "ko",
        }
        data = web.handle(req)
        self.assertEqual(data["cards"][0]["page"], 2)
        self.assertNotIn("생물학", str(data))


class StudyDesk(unittest.TestCase):
    def test_repeated_answers_use_another_noun_when_available(self):
        from ngt import material

        selection = material.scope(material.read("examples/mechanics.md"), "1-2")
        cards = study.cards(selection)
        self.assertEqual(len(cards), 6)
        self.assertEqual(len({card.answer for card in cards}), 6)
        for card in cards:
            self.assertEqual(card.prompt.replace("_____", card.answer), card.quote)
            self.assertIn(card.quote, selection[card.page])

    def test_attempt_must_include_both_roots(self):
        req = {"problem": "x^2=4", "level": "advanced", "lang": "ko", "answer": "2"}
        self.assertIn("오답", web.calculate(req)["steps"])

    def test_hint_does_not_grade(self):
        req = {
            "problem": "2*x=84",
            "level": "beginner",
            "lang": "ko",
            "hint": "yes",
            "answer": "42",
        }
        result = web.calculate(req)["steps"]
        self.assertNotIn("42", result)
        self.assertNotIn("정답", result)

    def test_preview_rejects_invalid_range_and_format(self):
        with patch("ngt.web.subprocess.run") as worker:
            for page, data in [("0", "JVBERi0="), ("301", "JVBERi0="), ("1", "YWJj")]:
                with self.assertRaises(web.InputError):
                    web.render_page({"page": page, "data": data})
            worker.assert_not_called()

    def test_restricted_or_unknown_permissions_block_raster(self):
        from ngt.pdftext import preview

        for flags in [b"Encrypted: yes (print:yes copy:no)", b""]:
            with patch("ngt.pdftext.subprocess.run") as run:
                run.return_value.stdout = flags
                with self.assertRaises(ValueError):
                    preview(b"%PDF-", 1)
                run.assert_called_once()

    def test_worker_timeout_safe_message(self):
        import subprocess

        with (
            patch(
                "ngt.web.subprocess.run",
                side_effect=subprocess.TimeoutExpired("private", 12),
            ),
            self.assertRaisesRegex(web.InputError, "Poppler"),
        ):
            web.render_page({"page": "1", "data": "JVBERi0="})

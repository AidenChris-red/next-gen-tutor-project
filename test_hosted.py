"""Exercise the actual private handler against loopback, without account access."""

import http.client
import os
import threading
import unittest
from http.server import HTTPServer
from unittest.mock import patch

from api.index import PREVIEW_HOST, handler
from ngt.web import calculate


class PrivateDesk(unittest.TestCase):
    def setUp(self):
        server = HTTPServer(("127.0.0.1", 0), handler)
        self.port = server.server_port
        worker = threading.Thread(
            target=server.serve_forever, args=(0.02,), daemon=True
        )
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)

    def request(
        self,
        path,
        body=None,
        origin="https://" + PREVIEW_HOST,
        configured=True,
        host=PREVIEW_HOST,
        branch="dev/tutor-3.1",
    ):
        headers = {
            "Host": host,
            "Origin": origin,
            "Content-Type": "application/json",
        }
        with patch.dict(
            os.environ,
            VERCEL_ENV="preview" if configured else "production",
            VERCEL_GIT_COMMIT_REF=branch,
        ):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            try:
                conn.request("GET" if body is None else "POST", path, body, headers)
                result = conn.getresponse()
                return result.status, result.read()
            finally:
                conn.close()

    def test_preview_scope_without_second_password(self):
        for path in ["/", "/sample", "/app.js", "/api/index?route=math-key"]:
            self.assertEqual(self.request(path, configured=False)[0], 503)
            self.assertEqual(self.request(path, host="other.invalid")[0], 503)
            self.assertEqual(self.request(path, branch="main")[0], 503)
            self.assertEqual(self.request(path)[0], 200)

    def test_routes(self):
        self.assertIn(b'data-hosted="vercel"', self.request("/api/index?route=")[1])
        self.assertEqual(self.request("/api/index?route=steps-photo", "{}")[0], 404)
        body = '{"problem":"2x=8","lang":"ko","steps":"x=-4"}'
        self.assertEqual(
            self.request("/calculate", body, "https://other.invalid")[0],
            403,
        )
        status, data = self.request("/api/index?route=calculate", body)
        self.assertEqual(status, 200)
        self.assertIn("부호", data.decode())

    def test_weighted_hint(self):
        request = {
            "lang": "ko",
            "problem": "4x-7=9",
            "steps": "4x=16 | +7\nx=-4",
            "points": "5",
            "partial": "2",
        }
        notes = calculate(request)["steps"]
        self.assertNotIn("{4}", notes)
        self.assertIn("2/5", notes)
        request["retry"] = "4x=16 | +7\nx=4 | /4"
        self.assertIn("변화 +3", calculate(request)["steps"])

    def test_readable_trace_and_fallback(self):
        from ngt.typesetting import coaching_lines, reading_rows

        line = "1 · x=1/2 | /2  해집합 일치 · 원식 대입 일치"
        rows = reading_rows(coaching_lines(line))
        self.assertEqual(rows[0][1]["tex"], r"x=\frac{1}{2}")
        self.assertIn("양변을 2로 나누기", rows[0][2]["raw"])
        uncertain = "1 · x=?  판독 또는 근거 미검증 · 교사 검토 요청"
        self.assertEqual(list(coaching_lines(uncertain)), [uncertain])
        self.assertIn("error", reading_rows([r"[[\input{file}]]"])[0][0])

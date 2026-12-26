"""Exercise the actual private handler against loopback, without account access."""

import base64
import http.client
import os
import threading
import unittest
from http.server import HTTPServer
from unittest.mock import patch

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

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
        key = Ed25519PrivateKey.generate()
        self.secret = base64.urlsafe_b64encode(key.sign(PREVIEW_HOST.encode())).decode()
        mock = patch("api.index.PUBLIC_KEY", key.public_key().public_bytes_raw())
        mock.start()
        self.addCleanup(mock.stop)

    def request(
        self,
        path,
        password="",
        body=None,
        origin="https://" + PREVIEW_HOST,
        configured=True,
    ):
        headers = {
            "Host": PREVIEW_HOST,
            "Origin": origin,
            "Content-Type": "application/json",
        }
        if password:
            headers["Authorization"] = (
                "Basic " + base64.b64encode(("owner:" + password).encode()).decode()
            )
        with patch.dict(
            os.environ,
            VERCEL_ENV="preview" if configured else "production",
            VERCEL_GIT_COMMIT_REF="dev/tutor-3.1",
        ):
            conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
            try:
                conn.request("GET" if body is None else "POST", path, body, headers)
                result = conn.getresponse()
                return result.status, result.read()
            finally:
                conn.close()

    def test_no_implicit_public_access(self):
        self.assertEqual(self.request("/", self.secret, configured=False)[0], 503)
        for path in ["/", "/sample", "/app.js", "/api/index?route=math-key"]:
            self.assertEqual(self.request(path)[0], 401)
        self.assertEqual(self.request("/", self.secret + "x")[0], 401)
        self.assertEqual(self.request("/calculate", body="{}")[0], 401)

    def test_routes(self):
        self.assertIn(
            b'data-hosted="vercel"', self.request("/api/index?route=", self.secret)[1]
        )
        self.assertEqual(
            self.request("/api/index?route=steps-photo", self.secret, "{}")[0], 404
        )
        body = '{"problem":"2x=8","lang":"ko","steps":"x=-4"}'
        self.assertEqual(
            self.request("/calculate", self.secret, body, "https://other.invalid")[0],
            403,
        )
        status, data = self.request("/api/index?route=calculate", self.secret, body)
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

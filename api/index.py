"""Private deployment entry. Every asset and operation requires authentication."""

import base64
import hashlib
import hmac
import os
import re
from urllib.parse import parse_qs, urlsplit

from ngt.web import Handler


class handler(Handler):
    profile = "vercel"
    scheme = "https"

    def allowed(self):
        return bool(
            re.fullmatch(r"[a-zA-Z0-9.-]+(?::[0-9]+)?", self.headers.get("Host", ""))
        )

    def authenticate(self):
        expected = os.environ.get("TUTOR_OWNER_SHA256", "")
        if not re.fullmatch("[a-f0-9]{64}", expected):
            self.reply(503, b'{"error":"Private setup required"}')
            return False
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Basic ") and len(auth) < 500:
            try:
                user, secret = base64.b64decode(auth[6:], validate=True).split(b":", 1)
                if (
                    user == b"owner"
                    and len(secret) >= 24
                    and hmac.compare_digest(
                        hashlib.sha256(secret).hexdigest(), expected
                    )
                ):
                    return True
            except ValueError:
                pass
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="Next Gen Tutor"')
        self.send_header("Cache-Control", "private, no-store")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return False

    def dispatch(self, method):
        if not self.authenticate():
            return
        parsed = urlsplit(self.path)
        self.path = parsed.path
        if parsed.path in ("/api/index", "/api/index.py"):
            self.path = "/" + parse_qs(parsed.query).get("route", [""])[0].lstrip("/")
        if self.path in ("/page", "/steps-photo"):
            return self.reply(
                404, b'{"error":"Use the local edition for raster previews and OCR"}'
            )
        method()

    def do_GET(self):
        self.dispatch(super().do_GET)

    def do_POST(self):
        self.dispatch(super().do_POST)

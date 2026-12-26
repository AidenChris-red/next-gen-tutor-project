"""Private deployment entry. Every asset and operation requires authentication."""

import base64
import os
import re
from urllib.parse import parse_qs, urlsplit

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

from ngt.web import Handler

# Only the public verification key is distributed. No signing key is retained.
PREVIEW_HOST = "gyeol-v22-git-dev-tutor-31-aiden-86c5.vercel.app"
PUBLIC_KEY = bytes.fromhex(
    "a4e18ff08ae5dfd09dba33c5823a3772780c7377b1f8f6353f30fd3794701456"
)


class handler(Handler):
    profile = "vercel"
    scheme = "https"

    def allowed(self):
        return bool(
            re.fullmatch(r"[a-zA-Z0-9.-]+(?::[0-9]+)?", self.headers.get("Host", ""))
        )

    def authenticate(self):
        if (
            self.headers.get("Host") != PREVIEW_HOST
            or os.environ.get("VERCEL_ENV") != "preview"
            or os.environ.get("VERCEL_GIT_COMMIT_REF") != "dev/tutor-3.1"
        ):
            self.reply(503, b'{"error":"Private branch preview only"}')
            return False
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Basic ") and len(auth) < 500:
            try:
                user, secret = base64.b64decode(auth[6:], validate=True).split(b":", 1)
                if user == b"owner":
                    signature = base64.b64decode(secret, altchars=b"-_", validate=True)
                    Ed25519PublicKey.from_public_bytes(PUBLIC_KEY).verify(
                        signature, PREVIEW_HOST.encode()
                    )
                    return True
            except (ValueError, InvalidSignature):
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

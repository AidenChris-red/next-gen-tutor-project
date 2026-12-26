"""Private deployment entry. Every asset and operation requires authentication."""

import os
from urllib.parse import parse_qs, urlsplit

from ngt.web import Handler

# The Vercel SSO gateway must protect the entire preview, including assets.
PREVIEW_HOST = "gyeol-v22-git-dev-tutor-31-aiden-86c5.vercel.app"


class handler(Handler):
    profile = "vercel"
    scheme = "https"

    def allowed(self):
        return (
            self.headers.get("Host") == PREVIEW_HOST
            and os.environ.get("VERCEL_ENV") == "preview"
            and os.environ.get("VERCEL_GIT_COMMIT_REF") == "dev/tutor-3.1"
        )

    def dispatch(self, method):
        if not self.allowed():
            return self.reply(503, b'{"error":"Private branch preview only"}')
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

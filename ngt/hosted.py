"""Owner preview behind the Cloud owner's authenticated HTTPS portal."""

import os
import re
from http.server import ThreadingHTTPServer

from .web import Handler


class Preview(Handler):
    profile = "preview"
    scheme = "https"

    def allowed(self):
        host = os.environ.get("CODEX_PREVIEW_HOST", "")
        return bool(
            host
            and self.headers.get("Host") in {host, "127.0.0.1:3000", "localhost:3000"}
        )

    def origin(self):
        return "https://" + os.environ["CODEX_PREVIEW_HOST"]


if __name__ == "__main__":
    host = os.environ.get("CODEX_PREVIEW_HOST", "")
    if not re.fullmatch(r"[a-z0-9-]+--3000--preview\.chatgpt\.site", host):
        raise SystemExit("Authenticated owner preview hostname required")
    with ThreadingHTTPServer(("0.0.0.0", 3000), Preview) as server:
        server.serve_forever()

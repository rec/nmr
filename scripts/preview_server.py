"""Serve registered nmr worktree builds on one localhost port."""

import json
import re
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import BinaryIO
from urllib.parse import quote, unquote, urlsplit


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self) -> BinaryIO | None:
        url = urlsplit(self.path)
        mount, slash, asset = url.path.removeprefix("/").partition("/")
        slug = unquote(mount)
        directory = read_worktrees(REGISTRY).get(slug)
        if directory is None:
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        if not slash:
            location = f"/{quote(slug, safe='')}/"
            if url.query:
                location += "?" + url.query
            self.send_response(HTTPStatus.MOVED_PERMANENTLY)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return None

        self.directory = directory
        self.path = "/" + (asset or "index.html")
        filename = Path(self.translate_path(self.path)).resolve()
        if not filename.is_relative_to(Path(directory).resolve()):
            self.send_error(HTTPStatus.NOT_FOUND)
            return None
        if not filename.is_file():
            if not re.fullmatch(r"[a-zA-Z0-9+:% -]+", unquote(asset)):
                self.send_error(HTTPStatus.NOT_FOUND)
                return None
            self.path = "/index.html"
        return super().send_head()


def read_worktrees(registry: Path) -> dict[str, str]:
    try:
        return json.loads(registry.read_text())
    except FileNotFoundError:
        return {}


ADDRESS = "127.0.0.1"
PORT = 8765
REGISTRY = Path(__file__).with_name("worktrees.json")


if __name__ == "__main__":
    with ThreadingHTTPServer((ADDRESS, PORT), PreviewHandler) as server:
        server.serve_forever()

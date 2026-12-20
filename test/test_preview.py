import json
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from scripts import preview_server


def test_shared_preview_routes_assets_and_permalinks_by_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    registry = tmp_path / "worktrees.json"
    monkeypatch.setattr(preview_server, "REGISTRY", registry)
    worktrees = {}
    for slug in ["first", "second"]:
        web = tmp_path / slug
        web.mkdir()
        (web / "index.html").write_text(f"<title>{slug}</title>")
        (web / "app.js").write_text(f"// {slug}")
        worktrees[slug] = str(web)
    registry.write_text(json.dumps(worktrees))

    with ThreadingHTTPServer(
        (preview_server.ADDRESS, 0), preview_server.PreviewHandler
    ) as server:
        thread = Thread(target=server.serve_forever)
        thread.start()
        origin = f"http://{preview_server.ADDRESS}:{server.server_port}"
        try:
            with urlopen(origin + "/first?mode=name", timeout=2) as page:
                assert page.geturl() == origin + "/first/?mode=name"
                assert page.read() == b"<title>first</title>"
            with urlopen(origin + "/second/chess%3Ain+here", timeout=2) as page:
                assert page.read() == b"<title>second</title>"
            with urlopen(origin + "/second/app.js?v=123", timeout=2) as asset:
                assert asset.read() == b"// second"
            for path in ["/second/missing.js", "/second/%2E%2E/first/app.js"]:
                with pytest.raises(HTTPError, match="404"):
                    urlopen(origin + path, timeout=2)
            del worktrees["first"]
            registry.write_text(json.dumps(worktrees))
            with pytest.raises(HTTPError, match="404"):
                urlopen(origin + "/first/", timeout=2)
        finally:
            server.shutdown()
            thread.join()

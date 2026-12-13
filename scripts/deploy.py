"""Build and publish nmr to https://ax.to/nmr."""

from hashlib import sha256
from pathlib import Path
from subprocess import run
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from uuid import uuid4

import tyro
from pydantic import BaseModel

from nmr.browser_build import build_browser


class Deploy(BaseModel, frozen=True):
    """Verify an isolated release before replacing the public landing page."""

    def run(self) -> None:
        with TemporaryDirectory() as directory:
            release = "release-" + uuid4().hex
            base = f"/nmr/{release}/"
            page = build_browser(Path(directory), base_path=base)
            remote = f"{ROOT}/{release}"
            run(["ssh", HOST, f"install -d -m 755 -o ax -g ax {ROOT}"], check=True)
            run(["ssh", HOST, f"mkdir -m 755 {remote}"], check=True)
            run(
                ["rsync", "-rz", "--chown=ax:ax", f"{directory}/", f"{HOST}:{remote}/"],
                check=True,
            )
            manifest = "".join(
                f"{sha256(i.read_bytes()).hexdigest()}  {remote}/{i.name}\n"
                for i in sorted(page.parent.iterdir())
            )
            run(
                ["ssh", HOST, "sha256sum --check --quiet"],
                input=manifest.encode(),
                check=True,
            )
            for name in ("worker.js", "bridge.py", "python.zip"):
                verify_url(base + name, page.with_name(name))
            for name in (".htaccess", "index.html"):
                staged = f"{ROOT}/.{release}-{name}"
                run(
                    [
                        "ssh",
                        HOST,
                        f"install -o ax -g ax -m 644 {remote}/{name} {staged}",
                    ],
                    check=True,
                )
                run(["ssh", HOST, f"mv -T {staged} {ROOT}/{name}"], check=True)
            verify_url("/nmr", page)
        print("Deployed https://ax.to/nmr")


def verify_url(path: str, expected: Path) -> None:
    with urlopen("https://ax.to" + path, timeout=30) as response:
        if response.read() != expected.read_bytes():
            raise ValueError(f"Unexpected content at {path}")


HOST = "root@ax.to"
ROOT = "/home/ax/public_html/nmr"


if __name__ == "__main__":
    tyro.cli(Deploy, prog="deploy.py").run()

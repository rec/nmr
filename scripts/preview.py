"""Build a worktree preview and keep its static server running with launchd."""

import errno
import os
import plistlib
import re
import sys
from functools import partial
from hashlib import sha256
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from socket import socket
from subprocess import DEVNULL, run
from tempfile import NamedTemporaryFile
from typing import BinaryIO
from urllib.parse import unquote, urlsplit

import tyro
from pydantic import BaseModel


class Preview(BaseModel, frozen=True):
    stop: bool = False
    """Unregister the static server for this worktree."""
    serve_port: int | None = None
    """Serve the built worktree on localhost in the foreground."""

    def run(self) -> None:
        if self.serve_port is not None:
            handler = partial(PreviewHandler, directory=WORKTREE / "dist" / "web")
            with ThreadingHTTPServer((ADDRESS, self.serve_port), handler) as server:
                server.serve_forever()
            return
        if sys.platform != "darwin":
            print("Persistent previews require macOS launchd.")
            return
        if not self.stop:
            run(
                [sys.executable, "-m", "nmr", "--operation", "build-web"],
                cwd=WORKTREE,
                check=True,
            )
        port = configure_agent(self.stop)
        if port is not None:
            print(f"http://{ADDRESS}:{port}/")


class PreviewHandler(SimpleHTTPRequestHandler):
    def send_head(self) -> BinaryIO | None:
        path = unquote(urlsplit(self.path).path)
        if (
            re.fullmatch(r"/[a-zA-Z0-9+:% -]+", path)
            and not Path(self.translate_path(self.path)).exists()
        ):
            self.path = "/index.html"
        return super().send_head()


def configure_agent(stop: bool) -> int | None:
    from fcntl import LOCK_EX, flock

    agents = Path.home() / "Library" / "LaunchAgents"
    agents.mkdir(parents=True, exist_ok=True)
    worktree_id = sha256(os.fsencode(WORKTREE)).hexdigest()[:16]
    label = PREFIX + worktree_id
    plist = agents / f"{label}.plist"
    domain = f"gui/{os.getuid()}"
    service = f"{domain}/{label}"
    with (agents / f".{PREFIX}lock").open("a") as lock:
        # Serialize port allocation across concurrently created Codex worktrees.
        flock(lock, LOCK_EX)
        loaded = (
            run(
                ["launchctl", "print", service],
                stdout=DEVNULL,
                stderr=DEVNULL,
            ).returncode
            == 0
        )
        if stop:
            if loaded:
                run(["launchctl", "bootout", service], check=True)
            plist.unlink(missing_ok=True)
            return None

        if plist.exists():
            port = agent_port(plist)
            with plist.open("rb") as source:
                current = plistlib.load(source)["ProgramArguments"]
            if current != server_command(port):
                if loaded:
                    run(["launchctl", "bootout", service], check=True)
                    loaded = False
                write_agent(plist, label, port)
        else:
            port = available_port(agents)
            write_agent(plist, label, port)
        if not loaded:
            run(["launchctl", "bootstrap", domain, str(plist)], check=True)
        return port


def available_port(agents: Path) -> int:
    reserved = {agent_port(i) for i in agents.glob(f"{PREFIX}*.plist")}
    for port in range(8765, 65536):
        if port in reserved:
            continue
        with socket() as listener:
            try:
                listener.bind((ADDRESS, port))
            except OSError as error:
                if error.errno != errno.EADDRINUSE:
                    raise
            else:
                return port
    raise OSError("No available localhost port for the preview")


def agent_port(plist: Path) -> int:
    with plist.open("rb") as source:
        return int(plistlib.load(source)["ProgramArguments"][3])


def server_command(port: int) -> list[str]:
    return [sys.executable, str(Path(__file__).resolve()), "--serve-port", str(port)]


def write_agent(plist: Path, label: str, port: int) -> None:
    with NamedTemporaryFile(dir=plist.parent, delete=False) as target:
        temporary = Path(target.name)
        plistlib.dump(
            {
                "Label": label,
                "ProgramArguments": server_command(port),
                "KeepAlive": True,
            },
            target,
        )
    temporary.replace(plist)


WORKTREE = Path(__file__).resolve().parents[1]
PREFIX = "org.unusualsuspects.nmr.preview."
ADDRESS = "127.0.0.1"

if __name__ == "__main__":
    tyro.cli(Preview, prog="preview.py").run()

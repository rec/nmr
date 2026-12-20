"""Build a worktree preview and keep its static server running with launchd."""

import errno
import os
import plistlib
import sys
from hashlib import sha256
from pathlib import Path
from socket import socket
from subprocess import DEVNULL, run
from tempfile import NamedTemporaryFile

import tyro
from pydantic import BaseModel


class Preview(BaseModel, frozen=True):
    stop: bool = False
    """Unregister the static server for this worktree."""

    def run(self) -> None:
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


def write_agent(plist: Path, label: str, port: int) -> None:
    with NamedTemporaryFile(dir=plist.parent, delete=False) as target:
        temporary = Path(target.name)
        plistlib.dump(
            {
                "Label": label,
                "ProgramArguments": [
                    sys.executable,
                    "-m",
                    "http.server",
                    str(port),
                    "--bind",
                    ADDRESS,
                    "--directory",
                    str(WORKTREE / "dist" / "web"),
                ],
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

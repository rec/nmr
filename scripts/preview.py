"""Register this worktree with the shared macOS preview server."""

import errno
import json
import os
import plistlib
import sys
from pathlib import Path
from socket import SO_REUSEADDR, SOL_SOCKET, socket
from subprocess import DEVNULL, run
from tempfile import NamedTemporaryFile
from urllib.parse import quote

import tyro
from preview_server import ADDRESS, PORT, read_worktrees
from pydantic import BaseModel


class Preview(BaseModel, frozen=True):
    stop: bool = False
    """Unregister the preview for this worktree."""

    def run(self) -> None:
        if sys.platform != "darwin":
            print("Persistent previews require macOS launchd.")
            return
        slug = (
            WORKTREE.parent.name
            if WORKTREE.parent.parent.name == "worktrees"
            else WORKTREE.name
        )
        if not self.stop:
            run(
                [sys.executable, "-m", "nmr", "--operation", "build-web"],
                cwd=WORKTREE,
                check=True,
            )
        configure_agent(slug, self.stop)
        if not self.stop:
            print(f"http://{ADDRESS}:{PORT}/{quote(slug, safe='')}/")


def configure_agent(slug: str, stop: bool) -> None:
    from fcntl import LOCK_EX, flock

    library = Path.home() / "Library"
    state = library / "Application Support" / "nmr" / "preview"
    agents = library / "LaunchAgents"
    registry = state / "worktrees.json"
    plist = agents / f"{LABEL}.plist"
    domain = f"gui/{os.getuid()}"
    service = f"{domain}/{LABEL}"
    if stop and not registry.exists():
        return
    state.mkdir(parents=True, exist_ok=True)
    with (state / "lock").open("a") as lock:
        flock(lock, LOCK_EX)
        worktrees = read_worktrees(registry)
        if slug in worktrees and worktrees[slug] != str(DIST):
            raise ValueError(
                f"Preview name {slug!r} is already registered for {worktrees[slug]}"
            )
        loaded = (
            run(
                ["launchctl", "print", service], stdout=DEVNULL, stderr=DEVNULL
            ).returncode
            == 0
        )
        if stop:
            if slug not in worktrees:
                return
            if len(worktrees) == 1:
                if loaded:
                    run(["launchctl", "bootout", service], check=True)
                plist.unlink(missing_ok=True)
            del worktrees[slug]
            write_atomic(registry, json.dumps(worktrees).encode())
            return

        if not loaded:
            with socket() as listener:
                listener.setsockopt(SOL_SOCKET, SO_REUSEADDR, 1)
                try:
                    listener.bind((ADDRESS, PORT))
                except OSError as error:
                    if error.errno != errno.EADDRINUSE:
                        raise
                    sys.exit(
                        f"Port {PORT} is already in use. Stop its server and try again."
                    )
        worktrees[slug] = str(DIST)
        server = state / "preview_server.py"
        script = Path(__file__).with_name(server.name).read_bytes()
        configuration = plistlib.dumps(
            {
                "Label": LABEL,
                "Program": str(Path(sys.executable).resolve()),
                "ProgramArguments": ["nmr-preview", "-I", str(server)],
                "KeepAlive": True,
            }
        )
        if not (
            server.is_file()
            and server.read_bytes() == script
            and plist.is_file()
            and plist.read_bytes() == configuration
        ):
            if loaded:
                run(["launchctl", "bootout", service], check=True)
                loaded = False
            agents.mkdir(parents=True, exist_ok=True)
            write_atomic(server, script)
            write_atomic(plist, configuration)
        write_atomic(registry, json.dumps(worktrees).encode())
        if not loaded:
            run(["launchctl", "bootstrap", domain, str(plist)], check=True)


def write_atomic(path: Path, data: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as target:
        temporary = Path(target.name)
        target.write(data)
    temporary.replace(path)


WORKTREE = Path(__file__).resolve().parents[1]
DIST = WORKTREE / "dist" / "web"
LABEL = "org.unusualsuspects.nmr.preview"


if __name__ == "__main__":
    tyro.cli(Preview, prog="preview.py").run()

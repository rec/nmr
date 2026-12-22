"""Command configuration and stream processing; conversion stays in the core."""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, TextIO

import tyro
from pydantic import BaseModel, Field

from .nmr import Nmr
from .words import FILE


class Conversion(BaseModel, frozen=True):
    value: Annotated[list[str], tyro.conf.Positional] = Field(default_factory=list)
    """One input, joined with spaces. Omit to read one input per line from stdin."""
    json_output: bool = False


class Encode(Conversion, frozen=True):
    """Convert a value to its true name."""

    type_name: Annotated[str, tyro.conf.arg(name="type")]
    """Type name, optionally qualified by parent categories."""
    scope: str | None = None
    """Encoding prefix scope. Default: type name. Empty string: no prefix."""


class Decode(Conversion, frozen=True):
    """Recover the value of a canonical true name."""

    expect_vocabulary: str | None = None


class Browse(Decode, frozen=True):
    """Decode a name for browsing and print the canonical name to stderr."""


class Build(BaseModel, frozen=True):
    """Build the static web app."""

    destination: Path = Path("dist/web")
    """Directory in which to build the web app."""


class Main(BaseModel, frozen=True):
    word_file: Path | None = None
    word_count: int | None = Field(default=None, ge=1)
    case_sensitive: bool = False
    center_on_zoot: bool = True
    """Center Date and DateTime on 2027-01-01 00:00:00 UTC."""
    list_types: bool = False
    vocabulary_info: bool = False
    export_words: Path | None = None
    command: Annotated[
        Encode | Decode | Browse | Build, tyro.conf.OmitSubcommandPrefixes
    ] = Decode()

    def run(self, source: TextIO, output: TextIO, errors: TextIO) -> int:
        command = self.command
        if isinstance(command, Build):
            from .browser_build import build_browser

            print(build_browser(command.destination), file=output)
            return 0
        engine = Nmr(
            self.word_file,
            self.word_count,
            not self.case_sensitive,
            center_on_zoot=self.center_on_zoot,
        )
        if self.list_types:
            for path, description in engine.types().items():
                print(f"{path.rsplit(':', 1)[-1]}\t{description}", file=output)
            return 0
        if self.vocabulary_info:
            print(
                json.dumps(
                    {
                        "identifier": engine.identifier,
                        "center_on_zoot": engine.center_on_zoot,
                        "words": engine.count,
                        "maximum_payload_words": engine.count,
                    }
                ),
                file=output,
            )
            return 0
        if self.export_words is not None:
            target = self.export_words
            if target.exists() and target.samefile(self.word_file or FILE):
                raise ValueError("Cannot export over the input vocabulary")
            with TemporaryDirectory(dir=target.parent) as directory:
                complete = Path(directory) / "words.txt"
                complete.write_bytes(engine.export().encode())
                complete.replace(target)
            return 0
        argument = " ".join(command.value) if command.value else None
        encode = isinstance(command, Encode)
        browse = isinstance(command, Browse)
        status = 0
        interactive = argument is None and source.isatty()
        while True:
            if argument is not None:
                value = argument
            else:
                if interactive:
                    print("In: ", end="", file=errors, flush=True)
                if not (line := source.readline()):
                    break
                value = line.removesuffix("\n").removesuffix("\r")
            try:
                if encode:
                    result = engine.encode(value, command.type_name, command.scope)
                else:
                    result = engine.decode(value, browse, command.expect_vocabulary)
            except ValueError as error:
                print(f"ERROR: {error}", file=errors)
                status = 1
            else:
                if command.json_output:
                    print(
                        json.dumps(
                            {
                                **result.model_dump(),
                                "center_on_zoot": engine.center_on_zoot,
                            },
                            ensure_ascii=False,
                        ),
                        file=output,
                    )
                else:
                    print(result.truename if encode else result.value, file=output)
                    if browse:
                        print(f"Canonical truename: {result.truename}", file=errors)
            if argument is not None:
                break
        return status


def main(args: Sequence[str] | None = None) -> int:
    options = tyro.cli(
        Main, prog="nmr", args=args, config=(tyro.conf.CascadeSubcommandArgs,)
    )
    try:
        return options.run(sys.stdin, sys.stdout, sys.stderr)
    except (ValueError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

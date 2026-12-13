"""Command configuration and stream processing; conversion stays in the core."""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, Literal, TextIO

import tyro
from pydantic import BaseModel, Field

from .nmr import Nmr
from .words import FILE


class Main(BaseModel, frozen=True):
    operation: Literal["encode", "decode", "browse", "build-web"] = "decode"
    """Canonical decode is the default; browsing must be explicitly selected."""
    value: str | None = None
    """One input value. Omit to read one value per line from stdin or interactively."""
    type_name: Annotated[str | None, tyro.conf.arg(name="type")] = None
    """Type name, optionally qualified by parent categories; required for encoding."""
    scope: str | None = None
    """Encoding prefix scope. Default: type name. Empty string: no prefix."""
    word_file: Path | None = None
    word_count: int | None = Field(default=None, ge=1)
    case_sensitive: bool = False
    center_on_zoot: bool = True
    """Center Date and DateTime on 2027-01-01 00:00:00 UTC."""
    expect_vocabulary: str | None = None
    json_output: bool = False
    list_types: bool = False
    vocabulary_info: bool = False
    export_words: Path | None = None
    destination: Path = Path("dist/web")
    """Directory for --operation build-web; serve its static files over HTTP."""

    def run(self, source: TextIO, output: TextIO, errors: TextIO) -> int:
        if self.operation == "build-web":
            from .browser_build import build_browser

            print(build_browser(self.destination), file=output)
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
        if self.operation == "encode" and self.type_name is None:
            raise ValueError("Encoding requires --type")
        status = 0
        interactive = self.value is None and source.isatty()
        while True:
            if self.value is not None:
                value = self.value
            else:
                if interactive:
                    print("In: ", end="", file=errors, flush=True)
                if not (line := source.readline()):
                    break
                value = line.removesuffix("\n").removesuffix("\r")
            try:
                if self.operation == "encode":
                    result = engine.encode(value, self.type_name or "", self.scope)
                else:
                    result = engine.decode(
                        value, self.operation == "browse", self.expect_vocabulary
                    )
            except ValueError as error:
                print(f"ERROR: {error}", file=errors)
                status = 1
            else:
                if self.json_output:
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
                    print(
                        result.truename if self.operation == "encode" else result.value,
                        file=output,
                    )
                    if self.operation == "browse":
                        print(f"Canonical truename: {result.truename}", file=errors)
            if self.value is not None:
                break
        return status


def main(args: Sequence[str] | None = None) -> int:
    options = tyro.cli(Main, prog="nmr", args=args)
    try:
        return options.run(sys.stdin, sys.stdout, sys.stderr)
    except (ValueError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1

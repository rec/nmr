"""Command configuration and stream processing; conversion stays in the core."""

import json
import sys
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Annotated, TextIO

import tyro
from pydantic import BaseModel, Field

from .nmr import Nmr, Result, unmark_truename
from .types.string import String
from .words import FILE


class Encode(BaseModel, frozen=True):
    """Convert a value to its true name."""


class Decode(BaseModel, frozen=True):
    """Recover the value of a canonical true name."""


class Browse(BaseModel, frozen=True):
    """Decode a name for browsing and print the canonical name to stderr."""


class Build(BaseModel, frozen=True):
    """Build the static web app."""

    destination: Path = Path("dist/web")
    """Directory in which to build the web app."""


class Options(BaseModel, frozen=True):
    value: Annotated[list[str], tyro.conf.Positional] = Field(default_factory=list)
    """One input, joined with spaces. Omit to read one input per line from stdin."""
    type_name: Annotated[str | None, tyro.conf.arg(name="type")] = None
    """Type to use when encoding."""
    scope: str | None = None
    """Encoding prefix scope. Default: type name. Empty string: no prefix."""
    expect_vocabulary: str | None = None
    json_output: bool = False
    word_file: Path | None = None
    word_count: int | None = Field(default=None, ge=1)
    case_sensitive: bool = False
    center_on_zoot: bool = True
    """Center Date and DateTime on 2027-01-01 00:00:00 UTC."""
    list_types: bool = False
    vocabulary_info: bool = False
    export_words: Path | None = None
    command: Annotated[Encode | Decode | Browse | Build | None, tyro.conf.Suppress] = (
        None
    )

    def run(self, source: TextIO, output: TextIO, errors: TextIO) -> int:
        command = self.command
        if isinstance(command, Build):
            if self.value:
                raise ValueError("Build takes no positional input. Use --destination.")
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
        argument = " ".join(self.value) if self.value else None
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
                encode = isinstance(command, Encode) or (
                    command is None and not _looks_like_truename(engine, value)
                )
                if encode:
                    result = _encode(engine, value, self.type_name, self.scope)
                else:
                    result = engine.decode(value, browse, self.expect_vocabulary)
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
                    print(result.truename if encode else result.value, file=output)
                    if browse:
                        print(f"Canonical truename: {result.truename}", file=errors)
            if argument is not None:
                break
        return status


class Main(Options, frozen=True):
    command: Annotated[
        Encode | Decode | Browse | Build | None,
        tyro.conf.DisallowNone,
        tyro.conf.OmitSubcommandPrefixes,
    ] = None


def main(args: Sequence[str] | None = None) -> int:
    arguments = sys.argv[1:] if args is None else args
    # Tyro can otherwise select a subcommand from the middle of a positional value.
    model = Main if _uses_subcommands(arguments) else Options
    options = tyro.cli(
        model, prog="nmr", args=arguments, config=(tyro.conf.CascadeSubcommandArgs,)
    )
    try:
        return options.run(sys.stdin, sys.stdout, sys.stderr)
    except (ValueError, OSError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1


def _uses_subcommands(args: Sequence[str]) -> bool:
    remaining = iter(args)
    for token in remaining:
        if token in {"-h", "--help"}:
            return True
        if token == "--":
            return False
        if token.replace("_", "-") in VALUE_OPTIONS:
            next(remaining, None)
        elif not token.startswith("--"):
            return token in {"encode", "decode", "browse", "build"}
    return False


def _looks_like_truename(engine: Nmr, value: str) -> bool:
    name, _ = unmark_truename(value)
    prefix, colon, payload = name.rpartition(":")
    if colon:
        try:
            engine.root.lookup(prefix.casefold())
        except ValueError:
            return False
    words = payload.split()
    return bool(words) and all(engine.token(i) in engine.inverse for i in words)


def _encode(
    engine: Nmr, value: str, type_name: str | None, scope: str | None
) -> Result:
    if type_name is not None:
        return engine.encode(value, type_name, scope)

    prefix, colon, payload = value.lstrip().partition(":")
    if colon:
        try:
            engine.find_type(prefix)
        except ValueError:
            pass
        else:
            return engine.encode(payload.lstrip(), prefix, scope)

    matches = []
    for path, _, codec in engine.root.leaves():
        if codec is String:
            continue
        try:
            matches.append(engine.encode(value, path))
        except ValueError:
            continue
    if not matches:
        raise ValueError("No matching type. Specify --type or a type: prefix.")
    if len(matches) > 1:
        names = ", ".join(i.type for i in matches)
        raise ValueError(
            f"Multiple matching types: {names}. Specify --type or a type: prefix."
        )
    result = matches[0]
    return result if scope is None else engine.encode(value, result.type, scope)


VALUE_OPTIONS = {
    "--type",
    "--scope",
    "--expect-vocabulary",
    "--word-file",
    "--word-count",
}

"""Shape-based recognition for the browser's single controlled input."""

import json
import re

from pydantic import BaseModel

from .category import Category, label
from .nmr import Nmr
from .types.chord import PITCH
from .types.color import HEX_COLOR
from .types.temporal import TIME


class Recognition(BaseModel, frozen=True):
    truename: str | None = None
    kind: str | None = None
    message: str = ""


def describe_input(value: str, engine: Nmr) -> Recognition:
    if not value:
        return Recognition()
    prefix, separator, payload = value.lstrip().partition(":")
    node = None
    if separator:
        try:
            node, _ = engine.root.lookup(prefix.strip().casefold())
        except ValueError:
            pass
    if node is not None and not isinstance(node, Category):
        kind = label(node)
        try:
            payload = payload.removeprefix(" ")
            if kind == "string":
                decoded: object = json.loads(payload)
                if not isinstance(decoded, str):
                    raise ValueError("Expected a quoted string")
                payload = decoded
            result = engine.encode(payload, kind)
        except ValueError:
            return Recognition(kind=kind, message=f"Not yet a valid {kind}")
        return Recognition(truename=result.truename, kind=kind)
    kind = None
    if value.startswith("+") and any(i.isdecimal() for i in value):
        kind = "phone"
    elif (
        re.fullmatch(r"[0-9]+(?:[ -][0-9]+)+", value)
        and sum(i.isdigit() for i in value) == 12
    ):
        kind = "upc"
    elif re.fullmatch(
        r"(?:[0-9]{4}-[0-9]{2}-[0-9]{2}[T ])?" + TIME + r"\.[0-9]+", value
    ):
        return Recognition(message="Use whole seconds, without a fractional part")
    else:
        for pattern, candidate in PATTERNS:
            if re.fullmatch(pattern, value):
                kind = candidate
                break
    if kind is None:
        if any(re.fullmatch(i, value) for i in INCOMPLETE_TYPES):
            return Recognition()
        kind = "string"
    try:
        result = engine.encode(value, kind)
    except ValueError:
        return Recognition(kind=kind, message=f"Not yet a valid {kind}")
    message = (
        "Slash pairs are fractions; use YYYY-MM-DD for dates." if kind == "frac" else ""
    )
    return Recognition(truename=result.truename, kind=kind, message=message)


PATTERNS: list[tuple[str, str]] = [
    (HEX_COLOR, "color"),
    (r"-?[0-9]+", "int"),
    (r"[+-]?[0-9]+\s*/\s*[+-]?[0-9]+", "frac"),
    (r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "date"),
    (
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}[T ]" + TIME,
        "datetime",
    ),
    (TIME, "time"),
    (r"[+-]?[0-9]+(?:\.[0-9]+)?\s*,\s*[+-]?[0-9]+(?:\.[0-9]+)?", "latlong"),
    (
        r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}",
        "uuid",
    ),
    (r"[0-9]{1,3}(?:\.[0-9]{1,3}){3}", "ip"),
    (r"[0-9a-fA-F:.]*:[0-9a-fA-F:.]*", "ip"),
    (r"v?[0-9]+\.[0-9]+\.[0-9]+(?:[-+].+)?", "semver"),
    (r"[0-9Xx]+(?:-[0-9Xx]+)+", "isbn"),
    (r"@.+", "tune"),
    (rf"{PITCH}(?:\s+{PITCH})+", "chord"),
    (r"(?:\([^()]*\)\s*)+", "cards"),
    (r"(?:9x9|13x13|19x19):.*", "go"),
    (r"(?:[a-h][1-8].*|[KQRBN][a-h1-8x].*|O-O.*)", "chess"),
]

INCOMPLETE_TYPES: list[str] = [
    r"(?:\([^()]*\)\s*)*\([^()]*",
    r"[+@-]",
    r"-?[0-9]+[./,-]",
    r"v?[0-9]+(?:\.[0-9]*){1,3}",
    r"v[0-9]+",
    r"[+-]?[0-9]+\s*/\s*[+-]?",
    r"[+-]?[0-9]+(?:\.[0-9]+)?\s*,\s*[+-]?",
    r"[KQRBN]",
]

"""Rank opaque 24-bit sRGB colors in RGB byte order."""

import re

from ..type_name import TypeNamer
from .bounded import bounded


class Color(TypeNamer):
    label = "color"
    description = "Opaque sRGB color in #RGB or #RRGGBB hexadecimal notation"

    @staticmethod
    def str_to_index(value: str) -> int:
        if not re.fullmatch(HEX_COLOR, value):
            raise ValueError(
                "Expected an opaque sRGB color in #RGB or #RRGGBB notation"
            )
        digits = value[1:]
        if len(digits) == 3:
            digits = "".join(i * 2 for i in digits)
        return int(digits, 16)

    @staticmethod
    def index_to_str(index: int, browse: bool = False) -> str:
        return f"#{bounded(index, 1 << 24, browse):06x}"


HEX_COLOR = r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})"

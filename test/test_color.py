import json

import pytest

from nmr.nmr import Nmr
from nmr.recognition import describe_input
from nmr.types.color import Color
from nmr.web import bridge


@pytest.mark.parametrize(
    "value,index,canonical",
    [
        ("#000", 0, "#000000"),
        ("#000001", 1, "#000001"),
        ("#00ff00", 0x00FF00, "#00ff00"),
        ("#AbC", 0xAABBCC, "#aabbcc"),
        ("#AABBCC", 0xAABBCC, "#aabbcc"),
        ("#FFF", 0xFFFFFF, "#ffffff"),
    ],
)
def test_colors_rank_in_rgb_byte_order(value: str, index: int, canonical: str) -> None:
    assert Color.str_to_index(value) == index
    assert Color.index_to_str(index) == canonical


@pytest.mark.parametrize(
    "value", ["abc", "#ab", "#abcd", "#aabbcc80", "#12x", "red", "rgb(0, 0, 0)"]
)
def test_color_accepts_only_opaque_hex(value: str) -> None:
    with pytest.raises(ValueError, match="opaque sRGB"):
        Color.str_to_index(value)


def test_color_browsing_wraps_without_changing_the_source_index() -> None:
    index = 1 << 24
    with pytest.raises(ValueError, match="outside the canonical domain"):
        Color.index_to_str(index)
    result = json.loads(
        bridge.count(json.dumps({"value": str(index), "type_name": "play:color"}))
    )
    assert result["index"] == str(index)
    assert result["display"] == {"kind": "color", "value": "#000000"}
    assert Nmr().decode(result["browsed"]["truename"]).value == "#000000"


def test_recognition_names_hex_as_a_color() -> None:
    engine = Nmr()
    result = describe_input("#AbC", engine)
    assert result.kind == "color"
    assert result.truename == engine.encode("#aabbcc", "color").truename

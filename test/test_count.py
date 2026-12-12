import json
import math
from collections import Counter
from datetime import datetime, timedelta

import pytest

from nmr.nmr import Nmr
from nmr.web import bridge


@pytest.mark.parametrize("index", [0, 1, 42, 2**120])
def test_count_names_the_index_itself_and_browses_for_an_object(index: int) -> None:
    result = json.loads(bridge.count(json.dumps({"value": str(index)})))
    engine = Nmr()
    assert engine.truename_index(result["truename"]) == index
    assert (
        result["browsed"] == engine.decode(result["truename"], browse=True).model_dump()
    )


def test_count_keeps_the_truename_when_browsing_cannot_construct_an_object() -> None:
    engine = Nmr()
    index = engine.truename_index("tune:" + " ".join(engine.to_truename(2**4096)))
    result = json.loads(bridge.count(json.dumps({"value": str(index)})))
    assert engine.truename_index(result["truename"]) == index
    assert result["browse_error"]
    assert "browsed" not in result


@pytest.mark.parametrize("value", ["-1", "1.5", "abc"])
def test_count_rejects_invalid_indices(value: str) -> None:
    with pytest.raises(ValueError):
        bridge.count(json.dumps({"value": value}))


@pytest.mark.parametrize(
    "type_name,index",
    [
        ("time", 86401),
        ("cards", 42),
        ("int", 2**120),
        ("real:time:time", 86401),
        ("play:game:cards", 42),
        ("data:id:string", 42),
    ],
)
def test_scoped_count_preserves_source_index_and_wraps_objects(
    type_name: str, index: int
) -> None:
    result = json.loads(
        bridge.count(json.dumps({"value": str(index), "type_name": type_name}))
    )
    engine = Nmr()
    assert result["index"] == str(index)
    assert engine.truename_index(result["truename"], False) == index
    label = type_name.rsplit(":", 1)[-1]
    assert result["truename"].split(":") == [label, " ".join(engine.to_truename(index))]
    assert result["browsed"]["type"] == label
    if label == "time":
        assert result["browsed"]["value"] == "00:00:01"
        assert engine.decode(result["browsed"]["truename"]).value == "00:00:01"


@pytest.mark.parametrize(
    "start,distinct,integer,semver,played_types",
    [
        (-64, 19, 8, 1, 9),
        (0, 18, 9, 0, 11),
    ],
)
def test_clock_object_sampling_around_zoot(
    start: int, distinct: int, integer: int, semver: int, played_types: int
) -> None:
    epoch = datetime(2027, 1, 1)
    counts: Counter[str] = Counter()
    music: Counter[str] = Counter()
    next_tune = start
    for offset in range(start, start + 64):
        result = json.loads(
            bridge.count(
                json.dumps(
                    {
                        "value": "0",
                        "source_type": "datetime",
                        "source_value": (epoch + timedelta(seconds=offset)).isoformat(),
                    }
                )
            )
        )
        kind = result["browsed"]["type"]
        counts[kind] += 1
        if offset == next_tune:
            preview = json.loads(
                bridge.preview_truename(
                    json.dumps({"value": result["truename"], "root": 53, "bpm": 180})
                )
            )
            duration = max(
                note["onset"] + note["duration"] for note in preview["playback"]
            )
            music[kind] += 1
            # Model the audio lead-in and shared delay with zero worker latency.
            next_tune = offset + math.floor(0.05 + duration + 2) + 1
    assert len(counts) == distinct
    assert counts["int"] == integer
    assert counts["semver"] == semver
    assert music.total() == 18, music
    assert len(music) == played_types, music


@pytest.mark.parametrize("scope", ["", "cards"])
def test_clock_index_is_relative_to_its_source_and_independent_of_target(
    scope: str,
) -> None:
    result = json.loads(
        bridge.count(
            json.dumps(
                {
                    "value": "0",
                    "source_type": "time",
                    "source_value": "00:00:42",
                    "type_name": scope,
                }
            )
        )
    )
    engine = Nmr()
    assert result["index"] == "42"
    assert engine.truename_index(result["truename"], not bool(scope)) == 42
    assert (
        result["browsed"] == engine.decode(result["truename"], browse=True).model_dump()
    )


@pytest.mark.parametrize("type_name", ["int", "pure:math:int"])
def test_scoped_name_fields_convert_in_both_directions(type_name: str) -> None:
    encoded = json.loads(
        bridge.recognize(json.dumps({"value": "42", "type_name": type_name}))
    )
    decoded = json.loads(
        bridge.recognize(
            json.dumps(
                {
                    "value": encoded["truename"],
                    "mode": "truename",
                    "type_name": type_name,
                }
            )
        )
    )
    assert decoded["browsed"]["value"] == "42"
    assert encoded["truename"].startswith("int:")
    assert decoded["truename"] == encoded["truename"]
    assert encoded["full_truename"] == Nmr().encode("42", "int", "").truename


@pytest.mark.parametrize("value", ["date:the", "unknown:the", "name:the"])
def test_selected_type_cannot_override_a_pasted_prefix(value: str) -> None:
    request = {"value": value, "mode": "truename", "type_name": "int"}
    result = json.loads(bridge.recognize(json.dumps(request)))
    assert result["browse_error"]
    assert result["truename"] is None
    assert "browsed" not in result


@pytest.mark.parametrize("value", ["the", ":pure:math:int:the", "int:the"])
def test_agreeing_prefix_and_bare_words_select_the_same_integer(value: str) -> None:
    request = {"value": value, "mode": "truename", "type_name": "int"}
    result = json.loads(bridge.recognize(json.dumps(request)))
    assert result["browsed"]["value"] == "0"


@pytest.mark.parametrize("type_name", ["cards", "play:game:cards"])
def test_scoped_card_action_returns_a_local_index(type_name: str) -> None:
    result = json.loads(
        bridge.count_action(
            json.dumps(
                {
                    "value": "0",
                    "type_name": type_name,
                    "action": "swap",
                    "first": 0,
                    "second": 1,
                }
            )
        )
    )
    decoded = json.loads(
        bridge.count(json.dumps({"value": result["index"], "type_name": "cards"}))
    )
    assert decoded["browsed"]["value"] == "(1 2)"

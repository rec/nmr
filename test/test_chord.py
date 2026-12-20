import json

import pytest

from nmr.nmr import Nmr
from nmr.recognition import describe_input
from nmr.types.chord import Chord
from nmr.web import bridge


@pytest.mark.parametrize(
    "value,canonical",
    [
        ("G3 C3 E3 G3", "C4 E4 G4"),
        ("C5 E5 G5", "C4 E4 G4"),
        ("G3 C4 E4", "G3 C4 E4"),
        ("B3 C4", "B4 C5"),
        ("B4 C#5", "B3 C#4"),
        ("Db-2 Gb-2 Db-1", "C#4 F#4 C#5"),
    ],
)
def test_chord_normalizes_octave_and_note_order(value: str, canonical: str) -> None:
    assert Chord.index_to_str(Chord.str_to_index(value)) == canonical


@pytest.mark.parametrize("value", ["", "C4 C4", "C E G", "C4 H4"])
def test_chord_rejects_invalid_pitch_lists(value: str) -> None:
    with pytest.raises(ValueError):
        Chord.str_to_index(value)


def test_chord_has_dense_inverse_across_dyads_and_larger_voicings() -> None:
    assert Chord.index_to_str(0) == "C4 F4"
    assert Chord.index_to_str(1) == "C4 D#4"
    assert Chord.index_to_str(60) == "C4 F#4"
    assert Chord.index_to_str(72) == "C4 F4 A#4"
    for i in range(4096):
        assert Chord.str_to_index(Chord.index_to_str(i)) == i


def test_compact_voicings_precede_wide_voicings() -> None:
    ranks = [
        Chord.str_to_index(i)
        for i in (
            "C4 E4 G4",
            "C4 E4 G4 A#4",
            "C4 C5",
            "C4 C#5",
            "E3 C4 C5 C7",
        )
    ]
    assert ranks == sorted(set(ranks))


@pytest.mark.parametrize("index", [2160, 6300, 10**100, 2**1000 + 123])
def test_chord_inverts_wider_gap_distributions(index: int) -> None:
    assert Chord.str_to_index(Chord.index_to_str(index)) == index


def test_chord_work_limit_reports_extreme_inputs() -> None:
    with pytest.raises(ValueError, match="work limit"):
        Chord.str_to_index("C4 C10000")
    with pytest.raises(ValueError, match="work limit"):
        Chord.index_to_str(2**20000, browse=True)


def test_chord_preview_plays_together_and_preserves_full_index_projection() -> None:
    engine = Nmr()
    encoded = engine.encode("G3 C3 E3", "chord")
    assert describe_input("G3 C3 E3", engine).truename == encoded.truename
    request = {"value": str(Chord.str_to_index(encoded.value)), "type_name": "chord"}
    counted = json.loads(bridge.count(json.dumps(request)))
    assert counted["browsed"]["truename"] == encoded.truename
    preview = json.loads(
        bridge.preview_truename(json.dumps({"value": encoded.truename}))
    )
    assert counted["display"]["score"] == preview["score"]
    assert counted["display"]["playback"] == preview["playback"]
    assert preview["score"]["measures"][0][0]["pitches"] == [60, 64, 67]
    assert [i["pitch"] for i in preview["playback"]] == [60, 64, 67]
    assert all(i["onset"] == 0 and i["duration"] == 0.5 for i in preview["playback"])
    melody = json.loads(
        bridge.preview_truename(json.dumps({"value": encoded.truename, "melody": True}))
    )
    words = encoded.truename.split(":", 1)[1]
    assert melody == json.loads(bridge.preview_truename(json.dumps({"value": words})))
    full = json.loads(
        bridge.preview_truename(
            json.dumps({"value": encoded.truename, "absolute": True})
        )
    )
    assert full["value"] == engine.to_tune(encoded.truename, absolute=True).text()

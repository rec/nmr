"""Scores preserve audio timing and attacks, with pitches displayed one octave up."""

import json
from fractions import Fraction
from typing import Literal

import pytest
from pydantic import ValidationError

from nmr.nmr import Nmr
from nmr.types.chord import parse_pitches
from nmr.types.tune import Tune
from nmr.web import bridge
from nmr.web.music_notation import TimeSignature, score_plan


def test_score_spelling_across_octaves_and_enharmonics() -> None:
    pitches = parse_pitches("B♯3 C4 C♭4 B3 D♭4 C♯4")
    assert pitches == [59, 60, 61]
    score = score_plan(Tune.from_text("@1"), 60, "start", TimeSignature())
    assert [score["pitch_names"][i % 12] for i in pitches] == ["b", "c", "c#"]


@pytest.mark.parametrize("kind", ["tune", "chord"])
def test_name_and_count_share_score_settings(kind: str) -> None:
    settings = dict(type_name=kind, root=57, position="end", time_signature={"top": 3})
    counted = json.loads(bridge.count(json.dumps(dict(settings, value="42"))))
    payload = dict(settings, value=counted["truename"], mode="truename")
    named = json.loads(bridge.recognize(json.dumps(payload)))
    assert named["display"] == counted["display"]
    assert named["display"]["score"]["top"] == "3"


@pytest.mark.parametrize("bottom", [1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64])
@pytest.mark.parametrize("position", ["start", "middle", "end"])
def test_scores_preserve_attacks_pitches_rests_and_exact_timing(
    bottom: int, position: Literal["start", "middle", "end"]
) -> None:
    tune = Tune.from_text("@5 2@3/2 r@1/3 -1@2/3 @1/16 4@1/24")
    meter = TimeSignature(top=3, bottom=bottom)
    score = score_plan(tune, 53, position, meter)
    assert score["clef"] == "treble"
    cursor = Fraction(0)
    attacks = []
    for measure in score["measures"]:
        length = Fraction(0)
        for symbol in measure:
            duration = Fraction(symbol["duration"])
            written = Fraction(4, int(symbol["glyph"])) * sum(
                (Fraction(1, 2**i) for i in range(symbol["dots"] + 1)),
                Fraction(0),
            )
            assert written / Fraction(*symbol["ratio"]) == duration
            if symbol["pitch"] is not None:
                if symbol["tie"]:
                    assert attacks[-1]["pitch"] == symbol["pitch"]
                    assert attacks[-1]["onset"] + attacks[-1]["duration"] == cursor
                    attacks[-1]["duration"] += duration
                else:
                    attacks.append(
                        {
                            "pitch": symbol["pitch"],
                            "onset": cursor,
                            "duration": duration,
                        }
                    )
            cursor += duration
            length += duration
        assert length <= Fraction(4 * meter.top, bottom)
    expected = [
        dict(
            pitch=i["pitch"] + 12,
            onset=Fraction(i["onset"]),
            duration=Fraction(i["duration"]),
        )
        for i in tune.events(53, position)
    ]
    assert attacks == expected
    playback = tune.playback(53, 180, position)
    for actual, audio in zip(attacks, playback, strict=True):
        assert actual["pitch"] == audio["pitch"] + 12
        assert float(actual["onset"] / 3) == pytest.approx(audio["onset"])
        assert float(actual["duration"] / 3) == pytest.approx(audio["duration"])


def test_meter_defaults_and_validation() -> None:
    assert TimeSignature().model_dump() == {"top": 4, "bottom": 4}
    assert TimeSignature(top=10**100).top == 10**100
    for parameters in [{"top": 0}, {"top": -1}, {"bottom": 5}]:
        with pytest.raises(ValidationError):
            TimeSignature(**parameters)


def test_preview_limits_report_instead_of_rounding() -> None:
    tune = Tune.from_text("@1 r@1/1048576 @1")
    with pytest.raises(ValueError, match="tuplet ratio"):
        score_plan(tune, 53, "middle", TimeSignature())


def test_count_object_score_matches_the_decoded_tune() -> None:
    engine = Nmr()
    index = engine.truename_index(engine.encode("@1 2@1", "tune", scope="").truename)
    result = json.loads(
        bridge.count(
            json.dumps(
                {
                    "value": str(index),
                    "root": 55,
                    "position": "end",
                    "time_signature": {"top": 7, "bottom": 8},
                }
            )
        )
    )
    assert result["display"]["kind"] == "tune"
    assert result["display"]["score"] == score_plan(
        Tune.from_text("@1 2@1"), 55, "end", TimeSignature(top=7, bottom=8)
    )

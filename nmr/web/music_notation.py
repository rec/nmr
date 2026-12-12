"""Exact engraving plans in quarter-note beats, shared with tune playback."""

from collections.abc import Iterable
from fractions import Fraction
from typing import Literal

from pydantic import BaseModel, Field

from ..types.chord import PITCH_NAMES
from ..types.tune import Event, Tune, validate_pitches


class TimeSignature(BaseModel, frozen=True):
    top: int = Field(default=4, gt=0)
    bottom: Literal[1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64] = 4


def score_plan(
    tune: Tune,
    root: int,
    position: Literal["start", "middle", "end"],
    meter: TimeSignature,
) -> dict[str, object]:
    """Engrave playback events one octave higher without changing their timing.

    Preview limits bound the number of SVG elements, not the accepted meter.
    Unusually tiny durations use an explicit tuplet rather than rounding.
    """
    events = tune.exact_events(root, position)
    validate_pitches(events)
    return score_events(events, meter)


def score_events(events: list[Event], meter: TimeSignature) -> dict[str, object]:
    return engrave(
        ((i.onset, i.duration, i.pitch + 12) for i in events),
        meter,
    )


def chord_score(pitches: list[int], meter: TimeSignature) -> dict[str, object]:
    if pitches[0] < 0 or pitches[-1] > 127:
        raise ValueError("Chord pitches are outside the MIDI preview range (0–127)")
    return engrave([(Fraction(0), Fraction(1), pitches)], meter)


def engrave(
    events: Iterable[tuple[Fraction, Fraction, int | list[int]]],
    meter: TimeSignature,
) -> dict[str, object]:
    measures: list[list[dict[str, object]]] = [[]]
    bar = Fraction(4 * meter.top, meter.bottom)
    cursor = Fraction(0)
    end = Fraction(0)
    count = 0
    for attack, (onset, length_in_beats, pitches) in enumerate(events):
        for duration, pitch in [(onset - end, None), (length_in_beats, pitches)]:
            continuation = False
            while duration:
                if cursor == bar:
                    measures.append([])
                    cursor = Fraction(0)
                if len(measures) > 512 or count >= 4096:
                    raise ValueError(
                        "This score exceeds the notation preview limit "
                        "(512 bars or 4096 symbols)."
                    )
                remaining = min(duration, bar - cursor)
                ratio = [3, 2] if remaining.denominator % 3 == 0 else [1, 1]
                written = remaining * Fraction(*ratio)
                candidates = [i for i in GLYPHS if i[0] <= written]
                if candidates:
                    length, glyph, dots = max(candidates)
                    actual = length / Fraction(*ratio)
                else:
                    glyph, dots = "128", 0
                    actual = remaining
                    multiplier = Fraction(1, 32) / actual
                    ratio = [multiplier.numerator, multiplier.denominator]
                    if max(ratio) > 1024:
                        raise ValueError(
                            "This score needs a tuplet ratio too large "
                            "for the notation preview."
                        )
                measures[-1].append(
                    {
                        "pitches" if isinstance(pitch, list) else "pitch": pitch,
                        "duration": str(actual),
                        "glyph": glyph,
                        "dots": dots,
                        "ratio": ratio,
                        "attack": attack if pitch is not None else None,
                        "tie": continuation,
                    }
                )
                continuation = pitch is not None
                duration -= actual
                cursor += actual
                count += 1
        end = onset + length_in_beats
    return {
        "top": str(meter.top),
        "bottom": meter.bottom,
        "clef": "treble",
        "pitch_names": [i.lower() for i in PITCH_NAMES],
        "measures": measures,
    }


GLYPHS = [
    (Fraction(4, 2**k) * Fraction(2 ** (d + 1) - 1, 2**d), str(2**k), d)
    for k in range(8)
    for d in range(3)
]

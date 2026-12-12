"""Independent enumeration checks the rational counts and the entire ordering."""

from fractions import Fraction
from functools import cache

import pytest

from nmr.types.string import string_counts
from nmr.types.tune import Note, Tune, duration_cost
from nmr.types.tune_count import tune_counts


def test_rank_tables_and_phrase_cannot_be_edited() -> None:
    tables = tune_counts(6)
    with pytest.raises(TypeError):
        tables["starts"][1] = 4
    with pytest.raises(TypeError):
        tables["starts"] = ()
    with pytest.raises(TypeError):
        string_counts(3)[0][0] = 0
    phrase = Tune.from_text("@1")
    with pytest.raises(TypeError):
        phrase.notes.clear()
    assert phrase.index() == 0


@cache
def durations_through(cost: int) -> tuple[tuple[Fraction, int], ...]:
    values = []
    for weight in range(cost + 1):
        for h in range(weight // 4 + 1):
            for b in (0, 1):
                a = weight - 4 * h - 3 * b
                if a < 0:
                    continue
                for u in range(2**h, 2 ** (h + 1)):
                    value = Fraction(u, 2**a * 3**b)
                    if value.numerator == u:
                        values.append((value, duration_cost(value)))
    return tuple(values)


@cache
def suffixes(cost: int) -> tuple[tuple[Note, ...], ...]:
    if cost == 0:
        return ((),)
    result = []
    # Each attack costs one, so larger duration weights cannot fit this suffix.
    durations = durations_through(cost - 1)
    sounding = [(i, w) for i, w in durations if i >= MIN_SOUNDING]
    steps = [0, *[s for i in range(1, cost + 2) for s in (i, -i)]]
    gaps = [(Fraction(0), 0), *((i, w + 1) for i, w in durations)]
    for step in steps:
        for gap, gap_weight in gaps:
            for duration, weight in sounding:
                remaining = cost - 1 - max(0, abs(step) - 2) - gap_weight - weight
                if remaining >= 0:
                    note = Note(step=step, gap=gap, duration=duration)
                    result.extend((note, *s) for s in suffixes(remaining))
    return tuple(result)


def test_rational_series_matches_every_small_tune_in_order() -> None:
    tables = tune_counts(6)
    index = 0
    for cost in range(1, 7):
        assert tables["starts"][cost] == index
        durations = durations_through(cost - 1)
        for duration, weight in durations:
            if duration < MIN_SOUNDING:
                continue
            rest = cost - 1 - weight
            for suffix in suffixes(rest):
                tune = Tune(notes=[Note(duration=duration), *suffix])
                assert tune.index() == index
                assert Tune.from_index(index) == tune
                index += 1
        assert tables["starts"][cost + 1] == index


def test_duration_rational_series_matches_independent_group_counts() -> None:
    tables = tune_counts(24)
    durations = durations_through(24)
    for cost in range(25):
        assert tables["duration"][cost] == sum(w == cost for _, w in durations)
        assert tables["duration_starts"][cost] == sum(w < cost for _, w in durations)
        assert tables["note_duration"][cost] == sum(
            w == cost and i >= MIN_SOUNDING for i, w in durations
        )
        assert tables["note_duration_starts"][cost] == sum(
            w < cost and i >= MIN_SOUNDING for i, w in durations
        )


def test_more_simple_notes_outrank_fewer_complex_notes() -> None:
    repeated = Tune.from_text("@1 " * 8)
    assert repeated.index() < Tune.from_text("@128").index()
    assert repeated.index() < Tune.from_text("@1 12@1").index()


@pytest.mark.parametrize("cost", [32, 33, 64, 65, 128, 129, 256])
def test_tune_layer_boundaries_keep_their_first_index(cost: int) -> None:
    first = tune_counts(cost)["starts"][cost]
    phrase = Tune.from_index(first)
    assert phrase.text().split() == ["@1"] * cost
    assert phrase.index() == first


def test_in_range_cost_can_still_exceed_the_index_limit() -> None:
    with pytest.raises(ValueError, match="4096 bits"):
        Tune.from_text("@1 2048@1").index()


def test_out_of_limit_tunes_keep_their_indices_in_the_mathematical_order() -> None:
    tables = tune_counts(514)
    # The first tune at cost 257 consists of 257 repeated one-beat notes.
    with pytest.raises(ValueError, match="256 attacked"):
        Tune.from_index(tables["starts"][257])
    # Last first-duration block at cost 514 starts with duration weight 513.
    index = (
        tables["starts"][514] + tables["after_gap"][513] - tables["note_duration"][513]
    )
    with pytest.raises(ValueError, match="duration weight"):
        Tune.from_index(index)


MIN_SOUNDING = Fraction(1, 24)

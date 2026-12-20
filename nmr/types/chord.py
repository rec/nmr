"""Rank octave-equivalent voicings by voice count, spacing and fourths."""

import re
from bisect import bisect_right
from collections.abc import Iterator
from itertools import accumulate, islice, pairwise

from ..type_name import TypeNamer


class Chord(TypeNamer):
    label = "chord"
    description = "Simultaneous pitches such as C4 E4 G4, normalized by octave"

    @staticmethod
    def str_to_index(value: str) -> int:
        pitches = parse_pitches(value)
        gaps = [high - low for low, high in pairwise(pitches)]
        cost = VOICE_COST * (len(gaps) - 1) + sum(gap_cost(i) for i in gaps)
        if cost > MAX_COST:
            raise ValueError("Chord exceeds the enumeration work limit")

        start, block, totals = next(islice(chord_layers(), cost, None))
        bass = FOURTHS.index(pitches[0] % 12)
        rank = rank_gaps(gaps, totals)
        return start + bass * block + reflect(rank, block, bass)

    @staticmethod
    def index_to_str(index: int, browse: bool = False) -> str:
        if index < 0:
            raise ValueError("Expected a nonnegative index")
        for cost, (start, block, totals) in enumerate(chord_layers()):
            if index < start + 12 * block:
                bass, rank = divmod(index - start, block)
                gaps = unrank_gaps(reflect(rank, block, bass), cost, totals)
                break
        else:
            raise ValueError("Chord exceeds the enumeration work limit")
        pitches = list(accumulate(gaps, initial=FOURTHS[bass]))
        voices = len(pitches)
        median_twice = pitches[(voices - 1) // 2] + pitches[voices // 2]
        shift = -12 * ((median_twice - 120) // 24)
        return " ".join(
            f"{PITCH_NAMES[(i + shift) % 12]}{(i + shift) // 12 - 1}" for i in pitches
        )


def parse_pitches(value: str) -> list[int]:
    pitches = set()
    for token in value.split():
        if (match := re.fullmatch(PITCH, token)) is None:
            raise ValueError("Expected pitches with octaves, such as C4 E4 G4")
        letter, accidental, octave = match.groups()
        pitch = NATURALS[letter.upper()] + (accidental in ("#", "♯"))
        pitch -= accidental in ("b", "♭")
        pitches.add(12 * (int(octave) + 1) + pitch)
    if len(pitches) < 2:
        raise ValueError("A chord needs at least two distinct pitches")
    return sorted(pitches)


def chord_layers() -> Iterator[tuple[int, int, list[int]]]:
    # totals[c] counts optional suffixes of cost <= c. A suffix is empty
    # or starts with an extra voice followed by one mandatory gap and a suffix.
    # Hence a mandatory gap and its suffix give the increment at cost c + 2.
    totals = [1] * VOICE_COST
    start = 0
    for cost in range(MAX_COST + 1):
        previous = totals[cost - 1] if cost else 0
        block = FREE_GAP * (totals[cost] - previous) + previous
        yield start, block, totals
        totals.append(totals[-1] + block)
        start += 12 * block


def rank_gaps(gaps: list[int], totals: list[int]) -> int:
    rank = remaining = 0
    for gap in reversed(gaps):
        block = suffix_count(totals, remaining)
        cost = remaining + gap_cost(gap)
        if gap <= FREE_GAP:
            digit = CLOSE_GAPS.index(gap)
            skipped = digit * block
        else:
            digit = gap - 1
            skipped = (
                FREE_GAP * suffix_count(totals, cost)
                + totals[cost - 1]
                - totals[remaining]
            )
        rank = skipped + reflect(rank, block, digit)
        remaining = cost + VOICE_COST
    return rank


def unrank_gaps(rank: int, cost: int, totals: list[int]) -> list[int]:
    gaps = []
    while True:
        block = suffix_count(totals, cost)
        close = FREE_GAP * block
        if rank < close:
            digit, rank = divmod(rank, block)
            gap = CLOSE_GAPS[digit]
        else:
            # Wide gaps are ordered by width, leaving successively less
            # cost for the suffix. Search the cumulative suffix counts.
            rank -= close
            end = totals[cost - 1]
            remaining = bisect_right(totals, end - 1 - rank, hi=cost)
            rank -= end - totals[remaining]
            gap = FREE_GAP + cost - remaining
            digit = gap - 1
            cost = remaining
            block = suffix_count(totals, cost)
        gaps.append(gap)
        if cost == 0:
            return gaps
        rank = reflect(rank, block, digit)
        cost -= VOICE_COST


def suffix_count(totals: list[int], cost: int) -> int:
    return totals[cost] - totals[cost - 1] if cost else 1


def gap_cost(gap: int) -> int:
    return max(0, gap - FREE_GAP)


def reflect(rank: int, block: int, digit: int) -> int:
    return block - 1 - rank if digit % 2 else rank


MAX_COST = 8192
VOICE_COST = 2
FREE_GAP = 5
PITCH = r"([A-Ga-g])([#b♯♭]?)(-?[0-9]+)"
NATURALS = dict(zip("CDEFGAB", (0, 2, 4, 5, 7, 9, 11), strict=True))
FOURTHS = tuple(5 * i % 12 for i in range(12))
CLOSE_GAPS = tuple(i for i in FOURTHS if 0 < i <= FREE_GAP)
PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

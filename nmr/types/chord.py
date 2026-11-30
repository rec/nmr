"""Rank octave-equivalent voicings by voice count, spacing and fourths."""

import re
from itertools import accumulate, pairwise
from math import comb

from ..type_name import TypeNamer


class Chord(TypeNamer):
    label = "chord"
    description = "Simultaneous pitches such as C4 E4 G4, normalized by octave"

    @staticmethod
    def str_to_index(value: str) -> int:
        pitches = parse_pitches(value)
        voices = len(pitches)
        bands = []
        digits = [FOURTHS.index(pitches[0] % 12)]
        for low, high in pairwise(pitches):
            band, residue = divmod(high - low - 1, 12)
            bands.append(band)
            digits.append(GAPS.index(residue + 1))
        octaves = sum(bands)
        cost = 2 * (voices - 2) + octaves
        if cost > MAX_COST:
            raise ValueError("Chord exceeds the enumeration work limit")

        index = preceding_layers(cost)
        for size in range(cost // 2 + 2, voices, -1):
            index += voice_block(cost, size)
        band_rank = 0
        for remaining, band in zip(range(voices - 1, 1, -1), bands[:-1], strict=True):
            band_rank += skipped_bands(octaves, remaining, band)
            octaves -= band

        reflected = 0
        block = 1
        for digit in reversed(digits):
            if digit % 2:
                reflected = block - 1 - reflected
            reflected += digit * block
            block *= 12
        return index + band_rank * block + reflected

    @staticmethod
    def index_to_str(index: int, browse: bool = False) -> str:
        if index < 0:
            raise ValueError("Expected a nonnegative index")
        if index >= preceding_layers(MAX_COST + 1):
            raise ValueError("Chord exceeds the enumeration work limit")
        low, high = 0, min(index.bit_length() + 1, MAX_COST + 1)
        while high - low > 1:
            middle = (low + high) // 2
            if preceding_layers(middle) <= index:
                low = middle
            else:
                high = middle
        cost = low
        index -= preceding_layers(cost)
        for voices in range(cost // 2 + 2, 1, -1):
            size = voice_block(cost, voices)
            if index < size:
                break
            index -= size

        block = 12**voices
        band_rank, reflected = divmod(index, block)
        octaves = cost - 2 * (voices - 2)
        bands = []
        for remaining in range(voices - 1, 1, -1):
            low, high = 0, octaves + 1
            while high - low > 1:
                middle = (low + high) // 2
                if skipped_bands(octaves, remaining, middle) <= band_rank:
                    low = middle
                else:
                    high = middle
            band_rank -= skipped_bands(octaves, remaining, low)
            bands.append(low)
            octaves -= low
        bands.append(octaves)

        digits = []
        for _ in range(voices):
            block //= 12
            digit, reflected = divmod(reflected, block)
            if digit % 2:
                reflected = block - 1 - reflected
            digits.append(digit)
        gaps = [12 * i + GAPS[j] for i, j in zip(bands, digits[1:], strict=True)]
        pitches = list(accumulate(gaps, initial=FOURTHS[digits[0]]))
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


def preceding_layers(cost: int) -> int:
    # The layer series is 144 / (1 - z - 12*z²), with roots 4 and -3
    # for its coefficient recurrence. Sum their geometric series.
    positive = (4 ** (cost + 1) - 4) // 3
    negative = (3 * (1 - (-3) ** cost)) // 4
    return 144 * (positive + negative) // 7


def voice_block(cost: int, voices: int) -> int:
    octaves = cost - 2 * (voices - 2)
    return comb(octaves + voices - 2, voices - 2) * 12**voices


def skipped_bands(octaves: int, gaps: int, first: int) -> int:
    return comb(octaves + gaps - 1, gaps - 1) - comb(
        octaves - first + gaps - 1, gaps - 1
    )


MAX_COST = 8192
PITCH = r"([A-Ga-g])([#b♯♭]?)(-?[0-9]+)"
NATURALS = dict(zip("CDEFGAB", (0, 2, 4, 5, 7, 9, 11), strict=True))
FOURTHS = tuple(5 * i % 12 for i in range(12))
GAPS = (*FOURTHS[1:], 12)
PITCH_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

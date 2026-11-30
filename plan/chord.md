# Chord identity and musical ordering

A Chord names a voicing. C–E–G and F–A–C have different names. C3–E3–G3 and C5–E5–G5 share one. Moving just the G up an octave gives a different voicing. Two decisions matter for Count: which voicings deserve short names, and what the listener hears when advancing one index.

## One canonical octave

Use integer semitone pitches with C4 = 60. Sort the pitches in ascending order. Treat simultaneous unisons as one pitch and retain octave doublings. I propose starting at two distinct pitches. With no fixed keyboard boundary, every voicing can be shifted by any whole number of octaves. MIDI range is a playback constraint.

For a sorted voicing of length `n`, let `s = p[(n-1)//2] + p[n//2]`. Then `s/2` is the exact median, including half-semitones. Add `12 * ((s - 120) // 24) * -1` to **every** pitch, using floor division. The resulting median lies in the half-open interval from C4 through just below C5. Adding 12 to every input adds 24 to `s`, so normalization removes precisely that octave. No rounding decision is needed.

| Input | Canonical output | Reason |
| --- | --- | --- |
| C3 E3 G3 | C4 E4 G4 | The middle pitch is E3. |
| G3 C4 E4 | G3 C4 E4 | The inversion already has its middle pitch in octave 4. |
| B3 C4 | B4 C5 | The midpoint is 59.5, just below C4. |
| B4 C5 | B4 C5 | The midpoint is 71.5, still below C5. |
| B4 C#5 | B3 C#4 | The midpoint is exactly C5 and moves to C4. |

## Count by voices and spacing

Represent each voicing by its **bass pitch class** and its successive positive semitone gaps. These data recover every interval and determine the whole chord up to octave transposition. For example, C4 E4 G4 has bass C and gaps (4, 3). E4 G4 C5 has bass E and gaps (3, 5). An octave gap is 12 and survives intact.

As in the [tune enumeration](../doc/tunes.md#encode-melody-and-rhythm-together), visit finite complexity layers so small musical objects occur early. My starting cost is

    cost = 2 * (voices - 2) + sum((gap - 1) // 12 for gap in gaps)

The first two voices cost zero. Each extra voice costs two, and each additional octave of space between adjacent voices costs one. Thus ordinary dyads come first. A compact triad and a dyad spanning 25–36 semitones enter at the same cost. A compact four-note chord costs four. This lets larger chords enter after finitely many dyads. The coefficient two is a listening-trial choice. Measure its effect on real names before freezing it.

## Use fourths to move one voice at a time

For each gap, write `gap = 12*q + r` with `1 <= r <= 12`. The octave band `q` contributes to cost. Within the band, order `r` by repeatedly adding five modulo twelve, using 12 for residue zero. Start at a fourth:

    5, 10, 3, 8, 1, 6, 11, 4, 9, 2, 7, 12

Within a cost layer, visit voice counts in descending order so the newly affordable voicings come first. For each voice count, visit the tuples of octave bands in lexicographic order. For each tuple, enumerate the bass pitch class (C, F, B♭, …), then the gap residues from bottom to top, with the last residue changing fastest. Use reflected order: after visiting the suffix for one digit, visit the suffix for the next digit in reverse. Thus the upper voice walks back along the circle on alternating runs, without jumping from the end of one run to the start of another.

The first dyads, written in canonical register, are C4–F4, C4–B♭4, C4–E♭4, C4–A♭4. In the first compact triad block the lower pitches C4–F4 stay fixed while the upper pitch visits B♭4, E♭5, A♭4, C#5. Each of those triads shares two exact pitches with its predecessor. A global transposition of the entire chord by a fourth at every step would lose that common-tone benefit.

Within a fixed band tuple, eleven of every twelve transitions in a run of twelve vary only the top voice (counting a possible boundary after each run). Across runs a lower gap can change, moving voices above it together. Across bass, band, voice-count or cost boundaries there can be larger jumps. Octave normalization can also shift the displayed register. The circle controls pitch-class proximity. It does not guarantee small physical movements or make every early chord consonant.

## Rank and unrank directly

For cost `c` and `n` voices there are `m = n-1` gaps and `Q = c - 2*(n-2)` octaves to distribute. Skip negative `Q`. The number of band tuples is `comb(Q+m-1, m-1)`. Each tuple has exactly `12**n` voicings, from twelve bass choices and twelve residues per gap. For example, costs zero and one have 144 dyads each. Index 288 starts the compact triads. Since each gap has a unique band and residue, no two entries describe the same normalized voicing.

Rank by adding the sizes of preceding layers, voice counts and band tuples. Rank a band tuple by counting the weak compositions under each possible prefix. For the final base-12 block, use digit positions in the fourths lists. At each digit `d` with suffix block size `B`, its offset is `d*B + t` for even `d`, or `d*B + B-1-t` for odd `d`, where `t` is the recursively ranked suffix. Invert with division and remainder, undoing the reflection before reading the next digit. Rebuild the pitches from the bass and gaps, then normalize once. Neither direction needs a catalogue of earlier chords.

## Implementation and listening checks

The first implementation uses the two-unit extra-voice cost and the
`play:music:chord` slot. Browser chord previews sound for one beat, and
the codec accepts costs through 8,192. The listening trials below remain
useful for evaluating the ordering.

1. Check round trips exhaustively through the compact-triad layer. Include octave shifts in both directions, reordered inputs, enharmonic spellings, octave doublings, inversions, and both sides of the median boundary. Verify uniqueness, the layer counts and first/last entries in reflected blocks.
2. Measure where root-position major and minor triads, open fifths, suspended chords, dominant sevenths, and open voicings land. Record their scoped word lengths. Compare extra-voice costs one and two. Equal-cost chromatic intervals give simple counting, but may put familiar harmonies too far back.
3. Audition consecutive runs at a fixed instrument, tempo and loudness. Include the first dyads, index 288, an inner reversal, a bass change and a cost boundary. Compare the fourths walk with chromatic order over exactly the same voicings. Record shared pitch classes and minimum total semitone motion after allowing a whole-chord octave shift. Compare equal voice counts for that motion measure. Listen separately for harmonic continuity and distracting register jumps.
4. Check scoped Chord playback and the full-index tune projection separately. Use the same source truename for both, and verify that each score represents the pitches it plays.

Additional work beyond the prompt: None.

# What each name preserves

These examples use the same vocabulary, type, scope, and codec settings.

| Type | Same name | Different names |
| --- | --- | --- |
| Int | `007` and `7` | `7` and `-7` |
| Frac | `02/04` and `2/4` | `2/4` and `1/2` |
| Date | Re-entering the same Gregorian date | Consecutive days |
| Time | `12:34` and `12:34:00` | Consecutive seconds |
| DateTime | `2000-02-29 12:34` and `2000-02-29T12:34:00` | Different dates at the same wall-clock time |
| LatLong | `0,180` and `0,-180` | `0,0` and `0,90` |
| Phone | `+442079460958` and `+44 20 7946 0958` | Extensions `004` and `4` |
| IP | `2001:db8::1` and `2001:0db8:0:0:0:0:0:1` | `192.0.2.1` and `::ffff:192.0.2.1` |
| UUID | Uppercase and lowercase spellings | Two UUIDs differing in one bit |
| SemVer | `v1.2.3` and `1.2.3` | `1.2.3+build1` and `1.2.3+build2` |
| ISBN | `0-306-40615-2` and `0306406152` | `0306406152` and `9780306406157`, even for the same edition |
| UPC | `0-36000-29145-2` and `036000291452` | Valid codes with different bodies |
| Chess | `e4 e5 Nf3` and `e2e4 e7e5 g1f3` | Different legal histories ending on the same board |
| Go | `D4 E4` and `19x19:D4 E4` | `9x9:D4 E4` and `19x19:D4 E4` |
| Cards | `(4 3)(2 1)` and `(1 2) (3 4)` | `(1 2 3)` and `(1 3 2)` |
| Color | `#AbC` and `#aabbcc` | `#aabbcc` and `#aabbcd` |
| Tune | `@1 2@1/2` and `@1 2@2/4` | A two-semitone step and a fourteen-semitone step |
| Chord | `G3 C3 E3` and `C4 E4 G4` | `C4 E4 G4` and the inversion `E4 G4 C5` |
| String | The exact same Unicode code points | `A` and `a`, or a precomposed accented letter and its decomposed spelling |

## Three limits

1. **Can the type express it?** Dates require a four-digit Gregorian year.
   Coordinates recover a grid point. Tunes require a monophonic phrase with
   supported beat fractions.
2. **Can the encoder produce a name?** Integers and strings have unbounded
   mathematical domains. Each vocabulary has finite capacity because its words
   cannot repeat within a name. Some codecs also have work limits.
3. **Can the browser render or play it?** The score and audio have separate
   requirements. A valid name can recover its object even when a tune has
   pitches outside the playable MIDI range or lacks a renderable score.

See the [full input and limit details](../README.md#supported-details).

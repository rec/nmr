# Name a melody

Start with a one-beat note, go up two semitones for half a beat, rest for
a third of a beat, then go down one semitone for two thirds of a beat.

```python
from nmr.nmr import Nmr

phrase = "@1 2@1/2 r@1/3 -1@2/3"
print(Nmr().encode(phrase, "tune").truename)  # tune:store shade chess flash
```

- Start with `@beats`. The first note can be any pitch.
- Write each step from the previous sounding note. Use `@1` to repeat
  that pitch for one beat.
- Use `r@beats` between notes. Adjacent rests merge and trailing rests disappear.
- Give each note at least `1/24` beat. Rests can be shorter.
- Use whole beats or fractions. After reduction, the denominator must be
  a power of two or three times a power of two. Try `1/6` for a triplet.

To listen, [open the name](browser.md), select **Tune** and unmute.
Changing key or playback tempo keeps the name. Doubling the written beat
lengths changes it.

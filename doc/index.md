# nmr

Turn a value into a short sequence of words called a *truename*. Give someone
`date:or music` and they can recover the date 29 February 2000.

```python
from nmr.nmr import Nmr

print(Nmr().decode("date:or music").value)  # 2000-02-29
```

- [Install nmr and name your first value](start.md)
- [Choose a type and check what survives](type-identity.md)
- [Share a name and recover older names](sharing.md)
- [Open a name in the browser](browser.md)
- [Write a melody in beats and semitones](tunes.md)

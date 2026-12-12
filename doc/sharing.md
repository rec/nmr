# Share a truename

Send the complete name, including any prefix. Use the same nmr revision
and vocabulary at both ends. Anyone with those settings can recover the
value. Keep private names out of URLs and decode them offline.

For a custom vocabulary, send the same UTF-8 word file in the same order,
one word per line. Compare the vocabulary identifiers before decoding.

```sh
nmr --word-file words.txt --vocabulary-info
```

For dates and date-times, also compare `center_on_zoot` in that output.
If the sender disabled it, use `--no-center-on-zoot` when decoding.

## Recover a name from the 1,627-word list

If the sender used the bundled list with combined `a/an` before `lime`
was added, decode with that word count. Then encode the value with today's
defaults.

```python
from nmr.nmr import Nmr

old = Nmr(count=1627).decode("date:the")
print(Nmr().encode(old.value, "date").truename)
```

# Choose a type

Choose the type that preserves the details you care about. For example,
use `string` to keep leading zeros in a product code.

```python
from nmr.nmr import Nmr

nmr = Nmr()
print(nmr.encode("007", "int").value)     # 7
print(nmr.encode("007", "string").value)  # 007
```

Check the returned `value` before sharing. It shows what the recipient will get.

| To keep | Choose | What to expect |
| --- | --- | --- |
| A fraction as written | `frac` | `2/4` stays distinct from `1/2`. |
| A date and local time | `datetime` | Use whole seconds without a time zone. |
| A phone number | `phone` | Include the country code. Formatting disappears. |
| A location | `latlong` | Coordinates round to a grid point. |
| A color | `color` | `#AbC` comes back as `#aabbcc`. |
| A chess game | `chess` | The moves matter even when the final board is identical. |
| A chord | `chord` | `G3 C3 E3` comes back as `C4 E4 G4`. Inversions stay distinct. |

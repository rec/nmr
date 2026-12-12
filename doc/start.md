# Name your first value

With Python 3.10 or later, install nmr in your project's environment.

```sh
uv pip install git+ssh://git@github.com/rec/nmr.git
```

Pass the value as text and choose its type. Keep the whole name, including
the prefix.

```python
from nmr.nmr import Nmr

nmr = Nmr()
name = nmr.encode("2000-02-29", "date").truename
print(name)                    # date:or music
print(nmr.decode(name).value)  # 2000-02-29
```

The same installation provides a command line tool.

```sh
nmr --operation encode --type date --value 2000-02-29
nmr --value 'date:or music'
```

Run `nmr --list-types` to see the available types.

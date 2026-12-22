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
nmr encode --type date 2000-02-29
nmr decode date:or music
```

You can put the type before a colon instead of using `--type`.

```sh
nmr encode chess:e4 e5 Nf3
# chess:in here
```

You can also leave out the command. `nmr chess:in here` decodes because `in`
and `here` are vocabulary words. `nmr chess:e4 e5 Nf3` encodes because the
moves aren't vocabulary words. Without a type prefix or `--type`, encoding
tries every type except `string` and requires exactly one match. Use
`encode` explicitly when your value consists of vocabulary words.

The CLI joins positional arguments with a space. Quote an argument to
preserve spaces within it. Use `--` before input that starts with a dash,
as in `nmr encode --type frac -- -1/2`. With no input arguments,
the conversion commands read one input per line from stdin.

Run `nmr --list-types` to see the available types and `nmr --help` for all commands.

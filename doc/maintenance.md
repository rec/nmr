# Working on nmr

## Publish the browser

From the checkout run `uv run --frozen --no-editable python -m scripts.deploy`
only when publishing to https://ax.to/nmr. This requires rsync, SSH access
as root to ax.to, and an Apache 2.4 site with mod_rewrite and overrides
for FileInfo, Indexes and Options. The server needs sha256sum and GNU mv.

The helper uploads a new release directory under /home/ax/public_html/nmr,
checks file digests and downloads the worker, bridge and archive for comparison.
It installs the routing rules and replaces the landing page last. Older
directories remain available for open tabs. An interrupted upload may leave
an unused directory. If the final public check fails, inspect the live page
before retrying because the switch may already have taken place.

## Compare Clock sampling

For example, the 64 UTC seconds immediately before zoot display all 19 types
and include eight integers. The first 64 seconds starting at zoot display 18
types, including nine integers and no SemVer values. A playback model starting
a phrase at the first second of each interval, with the default delay and
zero worker latency, selects 18 phrases in each interval. Those phrases
correspond to nine object types before zoot and eleven starting at zoot.

## Tuple order

Integer tuples are ranked directly by total sum. For `n` nonnegative integers
with total `S`, preceding sum layers contain `comb(S + n - 1, n)` tuples; the
remaining offset is the rank of the tail tuple. For example, `(2, 1, 3)` has
rank 69. Inversion uses integer binomial comparisons and binary search. One-part
tuples are unchanged, and two-part tuples retain the Cantor pairing order.
Semantic versions pack major, minor, patch, prerelease, and build indices as five
components without nested pairing. This balances by sum, not by component bit
length; it does not guarantee a shorter truename for every object.

## Format and development

The four root slots are `pure`, `real`, `data`, and `play`. Every category has
radix four. Slots 0–2 may hold leaves or categories; slot 3 can only be empty or a
category. This rule applies at every depth, including the root. The unnamed root
cannot be nested. Published allocations never move, and leaves never turn into
categories.

The exact allocations are in `nmr/registry.py`, using positional constructors
such as `Category("game", Chess, Go)`. Children are stored in an immutable tuple
of categories or codec classes. Tuple positions define the slots; unused slots
follow the last child. Categories require one to four children, with no `None`
entries or empty placeholder categories. Prefixes are ordinary paths
through that tree. At each edge, `parent_index = slot + 4 * child_index`.
A fuller prefix removes more of those routing components from the word payload.
`test/format.json` freezes shared Python and WebAssembly examples.

```sh
uv sync --frozen --no-editable
uv run --frozen --no-editable pytest
uv run --frozen --no-editable ruff check --select B,E,F,I nmr test scripts
uv run --frozen --no-editable ruff format --check nmr test scripts
uv run --frozen --no-editable ty check nmr
uv run --frozen --no-editable coverage run -m pytest
uv run --frozen --no-editable coverage combine
uv run --frozen --no-editable coverage report
uv build
```

Pytest runs with four workers by default. Pass `-n 0` for a serial run.

For WebAssembly checks, install `pyodide@0.29.3` in a temporary npm directory,
make it available through `NODE_PATH`, build `dist/web`, and run
`node test/runtime_smoke.cjs`. Browser interaction checks also need Playwright and
Chrome, or `NMR_BROWSER_CHANNEL=chromium` with Playwright's Chromium installed.
The workflow in `.github/workflows/check.yml` runs WebAssembly checks automatically
and offers browser interactions as a manual workflow-dispatch job.

For native audio regression checks, run `node test/tune-audio.cjs` with Chrome
installed on macOS, or supply its executable path as the first argument.
This renders 48 kHz WAV files in a temporary directory and checks Evolve levels
and held-note variation, including switching Evolve during playback.

See [the implementation plan](../plan/nmr.md) for the contract, design rationale,
and resolved first-release decisions.

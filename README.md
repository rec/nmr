# nmr

Find reversible truenames made from ordinary words for a birthday,
short tune, phone number, coordinate, fraction, identifier, or legal chess game,
then let a friend recover it with the same vocabulary and format settings.

A truename contains a readable type prefix and a payload without repeated words:

```text
date:or music
```

That truename means `2000-02-29`. Canonical decoding is the default. Browsing is an
explicit operation for discovering objects from other word combinations.

## Install and try

Requires Python 3.10 or newer and [uv](https://docs.astral.sh/uv/).
This checkout contains the new 1.0 format; it has not been published to PyPI.

```sh
git clone git@github.com:rec/nmr.git
cd nmr
uv sync --frozen
uv run --frozen nmr --operation encode --type date --value 2000-02-29
uv run --frozen nmr --value 'date:or music'
```

To install the CLI outside the checkout, run `uv tool install .`.
Use `nmr --help` for the complete options and `nmr --list-types` for type names.
Frozen development commands use the checked-in package versions independently of
machine-local resolution settings. Regenerate the lock deliberately when changing
dependencies.

## Encode, decode, and browse

```sh
# Preserve the actual fraction pair, including zero denominators.
nmr --operation encode --type frac --value '2/4'
# frac:his
nmr --value 'frac:his'
# 2/4

# The scope controls how much type information stays in the word payload.
nmr --operation encode --type chess --value 'e4 e5 Nf3'
# chess:in here
nmr --operation encode --type chess --value 'e4 e5 Nf3' --scope play
# play:year wing
nmr --operation encode --type chess --value 'e4 e5 Nf3' --scope ''
# nude grow

# Explore a noncanonical truename. The stable truename is printed to stderr.
nmr --operation browse --value 'pure:to'
# 0
# Canonical truename: pure:the

# One value per line; errors go to stderr and produce exit status 1.
printf '2000-02-29\n2024-12-31\n' | nmr --operation encode --type date

# JSON includes the canonical value, vocabulary ID, and date-centering setting.
nmr --operation encode --type phone --value '+442079460958' --json-output
```

Without `--value`, the CLI reads stdin, or prompts when used in a terminal.
`--value` preserves its entire argument, including whitespace, `#`, and newlines.
There is no implicit type guessing or country inference.

If you call `describe_input` from Python, bare digits select an integer and
a leading plus selects a phone number. Use `int: +42` or `upc: 036000291452`
to force a type. A grouped UPC such as `0-36000-29145-2` is recognized
automatically. Times must use whole seconds.

The convenience marker `name:` explicitly identifies a truename. It adds no
category or radix step: `name:the of` and `the of` have the same index, as do
`name:tune:the` and `tune:the`. Matching the marker ignores case. Use `--scope name`
to encode a full root truename with the marker. In the browser, All types
uses the root scope and a selected type uses its type prefix.

Category and type names are unique except for the `time` category and Time type.
Bare `time:` selects the type; `real:time:` selects the category containing Date,
Time, and DateTime. DateTime combines calendar days and whole seconds before
centering the result on zoot, without a timezone in its input text.
It accepts `YYYY-MM-DDTHH:MM[:SS]` (or a space in place of `T`)
and prints the canonical form with `T`. Outputs use a single `time:` for the type and keep `real:time:`
when that category scope is needed. Parent categories
are optional in input: `chess:in here`, `game:chess:in here`, and
`:play:game:chess:in here` all read identically and print as `chess:in here`.
Category scopes behave the same way: `play:game:your live` prints as
`game:your live`, with the same payload. Results also use
short type labels. Internal tree paths still determine routing; shortening a
prefix never changes its scope or the encoded number.

Canonical decoding rejects unassigned type slots, invalid values, and
noncanonical encodings. It never silently switches to browsing. Browsing may
redirect those indices, returns a real supported object, and supplies its
canonical truename. Exploratory inputs can discover different objects as the tree
expands; save the canonical output instead.

## Supported details

See [type identity examples](doc/type-identity.md) for inputs that share a
name, distinctions that survive decoding, and the limits of coverage.

| Type or path | Input and identity |
| --- | --- |
| `int` | Signed decimal integer, including very large integers within vocabulary capacity. |
| `frac` | Signed numerator/denominator pair; `1/2`, `2/4`, `0/2`, `0/0`, and `1/0` are distinct objects. |
| `date` | Gregorian `YYYY-MM-DD`, years 0001 through 9999. |
| `time` | `HH:MM[:SS]`, no timezone, hours 00 through 23. |
| `datetime` | Gregorian date and time `YYYY-MM-DDTHH:MM[:SS]`, no timezone; a space may replace `T`. |
| `latlong` | `latitude,longitude` in decimal degrees, rounded to a globe-wide cube grid with less than 0.63 m of quantization error on WGS84. |
| `phone` | International `+` number of up to 15 digits, optional `;ext=004`; extension zeroes are preserved. |
| `ip` | IPv4 or IPv6 addresses, with a `use_ip6` family flag; interface scopes are unsupported. |
| `uuid` | All 128 bits, without imposing version restrictions. |
| `semver` | Complete semantic version, including prerelease and build metadata; optional input `v`. |
| `isbn` | ISBN-10 or ISBN-13 with check digits; ISBN-13 begins 978 or 979. |
| `upc` | UPC-A, including the check digit and leading zeroes. |
| `chess` | Legal SAN/UCI sequence or PGN main line from the standard starting position; output uses UCI. |
| `go` | Legal Go sequence from an empty 19×19 (default), 9×9, or 13×13 board. |
| `cards` | Every ordering of a 52-card deck, described by changed-position cycles; `()` is the ordered deck. |
| `color` | Opaque sRGB with three eight-bit channels. Accepts `#RGB` or `#RRGGBB` and returns lowercase six-digit hex. |
| `tune` | Monophonic melody and rhythm, using successive semitone steps and exact beat durations. |
| `chord` | Two or more simultaneous pitches such as `C4 E4 G4`, with whole-chord octave shifts treated as equivalent. |
| `string` | Unicode text, preserving case and allowed spaces; excludes U+0000–001F, U+007F–009F, and surrogates. The empty string is supported. No Unicode normalization is applied. |

String character indices count `a`–`z`, then `A`–`Z`, then the remaining allowed
U+0020–00FF characters in code-point order, then higher Unicode scalar values.
Strings are ordered by total character cost, then lexicographically by those
character indices. Character index `c` costs
`1 + floor(log2(1 + floor(c / 52)))`: all ASCII letters cost one, while later
characters cost progressively more. Longer common-letter strings therefore
precede rare single characters. Exact completion counts support direct ranking
and unranking. Every nonnegative index is canonical, including one empty string
at zero; Browse uses the same mapping. For example, `dfasdfasdf` is
`string:the wood doll reach input bull`. This ordering changes previous string
truenames; other type mappings are unchanged.

Time and DateTime use whole seconds. Fractional-second input is
rejected, not rounded. Coordinates select a cube face, round each projected
coordinate to its nearest grid value, and print up to nine decimal places to recover the
same index. The first six positions are `0,0`, `0,90`, `0,-180`, `0,-90`,
`90,0`, and `-90,0`; later positions progressively fill gaps across all six faces.
The two antimeridian spellings and longitudes at either pole share one identity.
Phone and retail-code validity is structural;
no assignment, ownership, or reachability checks are made.

Date and DateTime default to `center_on_zoot=True`. Zoot is **2027-01-01
00:00:00 UTC**: Date counts days from that date, and DateTime counts seconds
from that instant. Their factor-three mapping orders offsets as
`0, 1, 2, -1, 3, 4, -2, 5, 6, -3, ...`. DateTime applies this mapping
once to the combined offset. This gives nearby values small indices and earlier
tunes in the musical-complexity enumeration. Time is unchanged.

Use `Nmr(center_on_zoot=False)` or the CLI flag `--no-center-on-zoot` to retain
the enumeration from `0001-01-01`. The browser bridge accepts the same boolean
in its configuration; the browser app uses the default. Encoding and decoding
must use the same setting. Years remain limited to 0001–9999; canonical decoding
rejects centered indices outside that range, while browsing wraps calendar values.

Formatted phone input is normalized with `phonenumberslite`, using international
E.164 digits plus our `;ext=digits` suffix. For example,
`+44 (0)20 7946 0958 ext. 004` becomes `+442079460958;ext=004`. The library
handles national trunk prefixes, significant leading zeroes, Unicode digits,
and vanity letters. Review the normalized result before sharing its truename.
An explicit `+` country code is still required; nmr does not guess a region.
Already canonical `+digits` values are literal identifiers, including unassigned
or short values, so established truenames do not depend on changing library metadata.
This is input normalization, not a check that a number is assigned or reachable.

Chess truenames preserve the move sequence, including unfinished games and the empty
game. PGN comments, headers, variations, and stated results are not included in the truename. Automatic
endings apply, including fivefold repetition and the 75-move rule; claimable draws
are not automatic endings. Moves are ordered lexically by UCI, independent of
library iteration order. Work is limited to 4096 plies per operation.

Go accepts coordinates with columns A through T, skipping I, rows counted from
the bottom, and `pass`. Black plays first. Use `9x9:D4 E4 pass pass` or
`13x13:J10`; an omitted size means 19×19. Canonical output always includes the
size. Captures apply before checking suicide, which is forbidden. Situational
superko forbids repeating a previous board with the same player to move; passes
are exempt, and two consecutive passes end the encoded play sequence. These move
legality conventions follow the [AGA rules](https://www.usgo-archive.org/files/pdf/conciserules.pdf).
Scoring, results, komi, handicap setups, SGF, and resumption after scoring are not
part of this format. Empty and unfinished sequences are supported, with a
4096-ply work limit. For example, `9x9:D4 E4 pass pass` has the truename
`go:they clerk she` with the default vocabulary.

Cards use `play:game:cards`. The baseline deck is clubs, diamonds, hearts,
then spades, each ordered A, 2, 3, …, 10, J, Q, K, without jokers. Positions
are numbered 1–52. Only displaced cards are described:

| Description | Meaning |
| --- | --- |
| `()` | The ordered deck. |
| `(1 2)` | Swap the first two cards, the ace and two of clubs. |
| `(1 2 3)` | Move the card originally at 1 to position 2, 2 to 3, and 3 to 1. |
| `(1 2) (3 4)` | Two independent swaps. |

Cycles must be disjoint and contain at least two positions. Canonical output
starts each cycle at its smallest position and sorts cycles by that position.
For example, `(4 3)(2 1)` normalizes to `(1 2) (3 4)`. In the browser,
select Cards to explore decks. In Name and Count, select two cards to swap them.

The enumeration first groups decks by displaced-card count. Within a group,
displaced-position subsets are ordered lexicographically, then the destination
positions of those cards, read in ascending original-position order, are ordered
lexicographically. Index 0 is `()`, index 1 is `(1 2)`, and indices 1–1326
cover all single swaps. All `52!` permutations occur exactly once. Canonical
indices stop at `52! - 1`; browsing wraps modulo `52!`.

Tunes use the `tune` prefix. For example:

```sh
nmr --operation encode --type tune --value '@1 2@1/2 r@1/3 -1@2/3'
# tune:store shade chess flash
nmr --value 'tune:store shade chess flash'
# @1 2@1/2 r@1/3 -1@2/3
```

The first note starts with `@duration`. Later steps are signed semitone differences
from the previous sounding note; omit a zero step. `r@duration` adds a rest.
Durations are exact beats, with reduced denominators containing powers of two and
at most one factor of three. Thus `1/6` is allowed, `1/9` is not, and `3/9` becomes
`1/3`. Sounding notes must last at least `1/24` beat, a triplet 64th note;
rests may be shorter. Transposition, playback tempo, and the center note do not change a truename;
octave distances, beat scaling, and repeated attacks do. Adjacent rests merge,
trailing rests disappear, and a phrase must start with a sounding note.

To name a melody, use the CLI's tune encoder above. To open its result in the
browser, switch to Name, select `tune`, and paste its truename. The Python
library's `Nmr.to_tune()` supports both prefix-relative and absolute
interpretations. Browser playback runs at 180 BPM and defaults to F3 (MIDI 53)
as the center pitch.

Tunes are ordered by total complexity: one per attack, no extra pitch cost for
steps from -2 through +2 semitones, and `abs(step)-2` for larger steps,
duration weight `4h+a+3b`, and one plus duration weight for positive gaps. More
simple notes compete with fewer complicated ones. Exact rational generating
functions count all layers and completions; there is no separate length header.
The six weights and free-step radius are centralized in `nmr/types/tune_count.py` for design changes
before release. They are not runtime switches: changing them changes truenames.

Current codec work limits are 256 attacked notes, 20,000 text characters,
duration weight 512, total complexity 4,096, and tune indices of 4,096 bits.
A refusal reports a work limit and never substitutes another tune. Browser previews allow 20–400 BPM,
and MIDI pitches 0–127. Playback has no limit on total tune duration;
the minimum note length is in beats and follows the selected tempo.
A tune can receive a truename even when its preview is unavailable. Measured 4-, 8-, and
16-note motifs with the default vocabulary take 4, 10, and 19 payload words in
the examples in `plan/tunes.md`; these are measurements, not general bounds.

Prefixes remove type-routing overhead but cannot eliminate the information in
the value. A phone fits in four payload words in the example above.

Color uses `play:color`. Its index is the RGB value read as a 24-bit integer
in red, green, blue byte order. Indices start at 0 for `#000000` and end at
16,777,215 for `#ffffff`. Browsing wraps at 16,777,216. Use quotes around the
hex value in a shell command.

```sh
nmr --operation encode --type color --value '#AbC'
# color:to daily pale
nmr --value 'color:to daily pale'
# #aabbcc
```

In the browser, select Color to see its swatch and exact hex value in Name,
Count, or Clock.

## Chords

```sh
nmr --operation encode --type chord --value 'G3 C3 E3'
# chord:adult
nmr --value 'chord:adult'
# C4 E4 G4
```

Input pitches use letter names, optional sharps or flats, and signed octave
numbers. Decoding prints pitches from low to high with sharps. Chord ignores
entry order and merges identical pitches. It preserves inversions and octave
doublings. A whole-chord octave shift places the exact median of the pitches
in the range from C4 inclusive to C5 exclusive.

Each voice beyond the first two adds two units of complexity. Every complete
extra octave of spacing between adjacent pitches adds one. Within a group
of equally spaced octave bands, the interval choices follow the circle of
fourths in alternating directions. The codec accepts costs through 8,192.
The complete ordering and inverse are in [the Chord plan](plan/chord.md).

In the browser, select Chord to hear all notes sound together for one beat
at their normalized register. The score shows the same pitches. Voicings
outside the MIDI preview range can still be encoded and decoded. In All types,
a displayed Chord uses the full-index tune projection for playback.

## Your own vocabulary

Use a UTF-8 file with one word per line. Order matters. Empty lines and lines
beginning with `#` are ignored. Tokens cannot contain whitespace or `:`.
NFC normalization and Unicode case folding are the defaults; `--case-sensitive`
retains case. Duplicate normalized words are rejected. The same policy and
selected word count must be used by both people.

```sh
nmr --word-file private.txt --vocabulary-info
nmr --word-file private.txt --operation encode --type phone --value '+442079460958'
nmr --word-file private.txt --value 'phone:YOUR WORDS HERE'
nmr --word-file private.txt --export-words normalized-private.txt
```

`--word-count N` selects the first N validated words. The default vocabulary uses
1,628 words. `--vocabulary-info` gives its SHA-256 identifier; a recipient can
require it with `--expect-vocabulary IDENTIFIER`. When sharing Date or DateTime,
send the `center_on_zoot` setting too. Both `--json-output` and
`--vocabulary-info` report it. Pass `--center-on-zoot` for `true` or
`--no-center-on-zoot` for `false`. For example, `date:the` means
2027-01-01 with the first flag and 0001-01-01 with the second, even when the
vocabulary identifier matches. The hosted browser always uses centering.

Adding `lime` as word 1,628 changes multiword names. For a name made with
the preceding bundled list that combined a/an, decode with `--word-count 1627`
and encode the resulting value again with the default list. Six words now
cover every unsigned 64-bit index. Adding category information to an index
can still require a seventh word.

The bundled vocabulary treats **a/an** as one entry: it displays **an** before
a vowel letter (`a`, `e`, `i`, `o`, `u`), and **a** otherwise or at the end.
This spelling rule applies only to the bundled list; exported or custom word
lists use literal words. The identifier includes this rule as well as word
order and case policy. Export the normalized ordered list and share it through an
already trusted channel. Custom vocabulary tools are available through the CLI
and Python library; the minimal browser uses the default vocabulary.

A private vocabulary provides obscurity, not reliable encryption. Repeated values
produce repeated truenames; prefixes reveal types; a wrong vocabulary can produce a
plausible result. The vocabulary identifier detects a mismatch when supplied,
but does not authenticate the sender or the message. Verify important details.

Truenames never repeat a word, so a vocabulary has finite capacity:
`sum(W! / (W-k)!, k=1..W)`. Overflow produces an error; a larger vocabulary may be
needed. Many mistyped truenames are rejected, but another valid canonical truename cannot
be distinguished from an intentional one without additional information.

## Browser tool

Build a mobile-friendly static tool from the installed core:

```sh
nmr --operation build-web --destination dist/web
python -m http.server 8765 --bind 127.0.0.1 --directory dist/web
```

Open `http://127.0.0.1:8765` locally, or host those files on an ordinary static
HTTPS server for friends. Direct `file:` loading does not support the worker and
asset loading used here. No conversion server or account is needed.

To build and deploy to `https://ax.to/nmr`, run from the checkout:

```sh
uv run --frozen python script/deploy.py
```

This uses your SSH keys for `root@ax.to`, uploads changed files with rsync to
`/home/ax/public_html/nmr/`, and sets the deployed directory and all its contents
to owner `ax` and group `ax`. Files already on the server are not deleted.
The deployment sets the asset base to `/nmr/` and includes `.htaccess`: Apache
serves `/nmr` directly and redirects `/nmr/` to `/nmr`, preserving the query.
Apache 2.4 must enable `mod_rewrite` and allow the `FileInfo`, `Indexes`, and
`Options` override classes for this directory. Local builds retain relative assets.

The page downloads pinned Pyodide 0.29.3 and its Pydantic packages. First load
requires a connection and a WebAssembly-capable modern browser. The project,
chess library, and semantic-version library are bundled from the same installation
that builds the site. Conversion runs locally in a worker. The heading is a button that cycles
through **Clock**, **Count**, and **Name**. A fresh page starts in Clock.
Click the date/time to alternate between the live time and its index.

To name a birthday, run the encode command in [Install and try](#install-and-try).
To recover that birthday in the browser, switch to **Name**, select `date`,
and paste `date:or music`. A recipient can open
`/nmr?mode=name&type=real%3Atime%3Adate&value=date%3Aor+music` on the deployed
site to see the same date. The page uses the default vocabulary and centering.

In Name mode, edit the true name to display its object. The name editor retains
vocabulary completion with Space, Left/Right, and Up/Down. Select a Type to edit
a short name, or select All types for full names.

Count continuously iterates an exact nonnegative integer. It plays the current index,
waits the configurable delay after the tune finishes, increments, and plays again.
Delay between tunes (s) defaults to two seconds and is shared with Clock. Increment
is a compact positive-integer setting in Settings. Changing Type preserves the
index and decodes it in the selected type. Finite types wrap using the codecs'
existing browsing rules; the source index is preserved.

Clock derives an index relative to Time or DateTime, controlled by Time only in
Settings. Entering Clock selects All types by default. It decodes that index
globally under All types or within the selected
Type otherwise, including non-temporal types. Display UTC affects presentation;
the source uses UTC. Clock plays its first tune immediately. After each tune
finishes, it waits the shared delay, then selects the tune for the next new
whole second. The clock display continues updating during playback and the wait.
All types follows numeric routing, so types occur at different frequencies.
For example, the 64 UTC seconds immediately before zoot display all 19 types
and include eight integers. The first 64 seconds starting at zoot display 18
types, including nine integers and no SemVer values. A playback model starting
a phrase at the first second of each interval, with the default delay and
zero worker latency, selects 18 phrases in each interval. Those phrases
correspond to nine object types before zoot and eleven starting at zoot.

The current object's bounded display supports chess moves and promotions, Go
moves, Pass and Undo, card interchanges, and the bundled world map. Interactive
changes work in Name and Count modes. Clock's object display is read-only.

The **Object name** below the displayed value is its canonical truename.
Copy the words and prefix shown there to send this exact object. A Count or
Clock index may browse to a different canonical index. The music area has its
own name, score and playback status. Selected types play short names, and
All types plays full names. Highlighting defaults to orange.
The current tune finishes when mode or Type changes. The speaker button starts
muted and toggles sound without stopping Count or Clock progression.
Keep last played music in Settings is enabled by default; disabling it
clears the name and score at playback end while reserving their space.

Settings also contains volume, root, position, time signature, and playing-note
color. Existing playback, notation, and codec work limits still apply and are
reported in the status region. VexFlow and its licensed fonts are bundled locally.

Evolve is enabled by default. The fundamental and total harmonic energy stay
steady while a 12-second cycle shifts the harmonic mix between odd and even
harmonics, including during held notes.
Slower native modulation varies stereo position and a quiet 190 ms echo across
tune boundaries. Note pitches, onsets, durations, and volume envelopes
are unchanged. Echo tails can continue after a note ends; mute silences the
effects as well as the notes. Disabling Evolve smoothly bypasses the effects and
returns to a fixed triangle-like tone, including during the current note.

The play/pause icon to the left of mute starts in the running state. Pausing
freezes Clock and Count and suspends the current audio. Resuming Clock catches
up to the current time; Count continues from its paused number. The button is
hidden in Name mode, which remains playable. Pause and mute are independent.

New share links use separate mode and type parameters, an index and increment,
and a Name value when applicable. Back and Forward restore the new link state.
Opening a Clock or running Count link starts progression. To share a fixed
object with the fewest moving parts, share its **Object name** as plain text.
A truename is reversible and can reveal a private coordinate or phone number.
Opening or reloading a link sends the query to the host. The worker processes
edits locally, and cold starts download runtime assets. Use the installed CLI
to decode offline.

Settings are kept in memory for the current page session.

Rebuild after source changes before testing the local site. Automated tests do
not establish audible quality or live visual synchronization. The browser smoke
check is separate: run test/browser_smoke.cjs against freshly built assets where
Playwright is available. The deployment helper script/deploy.py builds and
publishes to https://ax.to/nmr; a local rebuild does not deploy the hosted site.

## Python library

```python
from nmr.nmr import Nmr
from nmr.types.fraction import Frac

engine = Nmr()
encoded = engine.encode("2/4", "frac")
assert encoded.truename == "frac:his"
assert engine.decode(encoded.truename).value == "2/4"

explored = engine.decode("pure:to", browse=True)
assert engine.decode(explored.truename).value == explored.value

fraction = Frac(numerator=2, denominator=4)
assert fraction.float() == 0.5
assert fraction.fraction().numerator == 1
```

`Frac` has no arithmetic or implicit numerical conversion. Its identity is the
stored pair. `.float()` returns infinities or NaN for zero denominators, and
otherwise delegates to the standard rational conversion; finite overflow raises
`OverflowError`. `.fraction()` returns `fractions.Fraction` and raises
`ZeroDivisionError` for zero denominators. Neither method changes the pair.
`Int` lives in `nmr.types.integer`.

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
uv sync --frozen
uv run --frozen pytest
uv run --frozen ruff check --select B,E,F,I nmr test scripts
uv run --frozen ruff format --check nmr test scripts
uv run --frozen ty check nmr
uv run --frozen coverage run -m pytest
uv run --frozen coverage combine
uv run --frozen coverage report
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

See [the implementation plan](plan/nmr.md) for the contract, design rationale,
and resolved first-release decisions.

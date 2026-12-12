# nmr issue review

Reviewed main at `2909b3a` on 2026-12-12. This is a static review of the Python
code, browser, tests, build, deployment and documentation. The examples below
are regression cases derived from the source. Timing and resource risks still
need measurement. No application, deployment or test suite was run.

## Fix first

1. **A selected type can silently change a pasted object's identity.**
   In Name, select `int` and paste `date:the`. The editor retains the date
   prefix, but [recognize](../nmr/web/bridge.py#L219) discards everything
   through the last colon and decodes `int:the`. The user sees the date name
   beside integer zero. Even an unknown prefix can disappear this way.
   Resolve explicit prefixes before applying the selection. Reject a conflict
   visibly or synchronize the selector with the pasted name. Test qualified
   aliases, unprefixed input, the displayed name and the copied URL together.

2. **A slow Clock worker can fall permanently behind.**
   [tick and refresh](../nmr/web/app.js#L143) submit a conversion every second
   and invalidate every older response. With a steady 1.2-second service time,
   even the first response is obsolete when it arrives. The display can freeze,
   playback preparation can starve, and the worker queue and [pending
   map](../nmr/web/runtime.js#L3) grow. Keep one conversion in flight and one
   replaceable latest reading. Let completed work advance the display while
   still rejecting results from a different mode, type or pause generation.
   Test several slow ticks, then a type change and recovery.

3. **One long tune can block every later selection.**
   [playCurrent](../nmr/web/app.js#L205) makes each new request wait on the
   current playback promise. Entering a different name, switching modes and
   muting all leave that promise alive. A valid `@86400` at 180 BPM occupies
   it for eight hours, even in the silent timer path. Each additional edit
   that reaches playback attaches another waiting callback. Keep the intended
   finish-on-mode-change behavior, but provide an explicit way to end the
   current phrase, cancel its timer or voices, and retain only the latest
   waiting selection. Check that a late completion cannot end its successor.

4. **An oversized string can exhaust memory before vocabulary overflow is detected.**
   [String.str_to_index](../nmr/types/string.py#L16) builds two tables up to
   the full input cost. Each new count has at least as many bits as the
   corresponding power of 52. Total storage grows quadratically in cost,
   and the one-entry cache retains the last tables. A 100,000-letter line
   requires over 3 GB just for the integer bits in `counts`, before `starts`
   and Python overhead. [Nmr.encode](../nmr/nmr.py#L40) checks vocabulary
   capacity only after ranking and decoding the string again. Use a cheap
   lower bound on the layer's first index against available payload capacity
   before allocating. Preserve exact ranking for values that can fit.

5. **Deployment can publish unrelated local files and mixed versions.**
   [build_browser](../nmr/browser_build.py#L12) reuses the destination and
   copies every top-level file in the web source directory. [Deploy.run](../script/deploy.py#L15)
   uploads the entire existing `dist/web` tree. A diagnostic recording or
   obsolete script left there goes public on the next deploy. Query-string
   revisions still refer to the same filenames during a partial upload.
   Build a fresh, explicit release set, verify its referenced assets, then
   switch the served release together. Test with an unrelated sentinel file
   and an interrupted upload. An HTTP success on the landing page alone
   cannot establish that the worker and Python archive match.

## Input, identity and data loss

6. **A rejected bookmark can be replaced with the preceding name.**
   [readURL](../nmr/web/app.js#L284) ignores the boolean from
   [load](../nmr/web/truename-editor.mjs#L37). On Back or Forward, a failed
   load leaves the old editor intact. Activation then writes that old text
   over the incoming URL. On a fresh page the replacement can be empty.
   Invalid paste also gives no feedback. Preserve the rejected text or link,
   show an error, and never present the previous object as its result.

7. **The final pasted word can bypass duplicate detection.**
   In [TruenameEditor.load](../nmr/web/truename-editor.mjs#L37), `the the`
   passes because unused `there` starts with `the`. The next check accepts
   the exact repeated word and appends a space. Likewise `a an` becomes
   `a a` and passes via `alpha`. Python later rejects the name. Check exact
   completed words against the used set before allowing a partial suffix.

8. **A partial word can become a different accepted word on reload.**
   [writeURL](../nmr/web/app.js#L134) saves displayed text. The editor trims
   it and auto-accepts any exact vocabulary match on load. While completing
   `there`, stopping at `the` can therefore change the decoded object after
   reload. Similarly `an` can be a prefix of `and` or the article. Preserve
   the boundary between accepted words and the unfinished token. Check
   `accepted` before and after restoring a link, including the article case.

9. **The CLI can destroy its input vocabulary.**
   [Main.run](../nmr/_main.py#L65) writes directly to the export path.
   Using the same path for `--word-file` and `--export-words` with
   `--word-count 10` replaces the original with ten normalized words and
   discards comments and the rest of the list. Reject the same file,
   including aliases, before opening it for writing. Publish completed
   exports atomically so a write failure preserves any existing file.

10. **Configuration can change while its cached identity stays fixed.**
    [Words](../nmr/words.py#L46) exposes mutable `inverse`, `ignore_case`
    and `article_variants` alongside a cached fingerprint. After reading
    `identifier`, changing the article flag changes output under the same ID.
    Keep the vocabulary and its derived lookup state immutable together.
    Separately, [Tune.notes](../nmr/types/tune.py#L35) is a mutable list in
    a frozen model. Clearing it bypasses validation and makes `index()`
    access a missing first note. Cover mutation through the public attributes.

11. **Custom registry paths can be valid yet impossible to print.**
    [Category](../nmr/category.py#L20) requires unique siblings only.
    Two branches can each have an `item` leaf. Even with a fully qualified
    input, [short_prefix](../nmr/nmr.py#L144) calls `lookup("item")`, which
    raises before the full path can be retained. Reusing the same codec in
    two branches also makes `decode` choose its first path by class identity.
    Preserve the resolved slots through decoding and shorten only when
    unambiguous. Test both branches and the existing `time` exception.

12. **Recognition misclassifies syntactically distinct inputs.**
    In [describe_input](../nmr/recognition.py#L20), every bare 12-digit
    UPC matches the integer rule. Its hyphenated spelling matches ISBN.
    No automatic rule selects UPC. A leading plus also commits `+42` to
    phone even though the integer codec accepts it. The time pattern accepts
    fractional seconds that the time codec rejects. Document ambiguous
    cases, show how to force a type, and align time validation. This affects
    description-mode callers. The current Name page requests truename mode.

## Playback, timing and resource ownership

13. **Silent playback keeps running through Pause.**
    [playCurrent](../nmr/web/app.js#L235) uses a fixed wall-time deadline
    before the audio context is unlocked. Pause suspends the context but
    leaves that timer running. The status can change to Last played during
    the pause, and Count's delay may also expire. Unmuting during that silent
    phrase cannot create the missing voices. Track remaining playback time
    across suspension and distinguish silent preview from audible playback.
    Test pause longer than the phrase, both before and after audio unlock.

14. **Audio failure can stop a numeric counter.**
    If construction of [TunePlayer](../nmr/web/app.js#L61) fails,
    `playCurrent` rejects before reaching the silent timing path.
    [CountRunner.step](../nmr/web/count-runner.mjs#L39) stops on rejection.
    Clock's first rejection also bypasses the finalizer that schedules its
    next phrase. A rejected preview for an out-of-range tune likewise stops
    Count, while a returned `playback_error` allows it to continue. Give
    unavailable audio and unplayable items a consistent progression policy.
    Exercise missing audio, a failed preview, and a subsequent valid item.

15. **A late failure can stop a restarted Count.**
    [CountRunner.stop](../nmr/web/count-runner.mjs#L24) leaves `playing`
    in place. Start Count, hold the preview, switch type and reject the old
    preview. The old rejection handler calls `stop()` on the new run.
    [Object actions](../nmr/web/app.js#L71) also guard successes by revision
    but report stale errors unconditionally. Check generation on both paths
    and ensure the new run gets its next step.

16. **Delay semantics diverge across modes.**
    [Settings](../nmr/web/index.html#L52) accepts any nonnegative delay.
    Count passes milliseconds straight to a single browser timer. A delay
    of 2,147,484 seconds exceeds its signed 32-bit range, despite the existing
    chunking for long silent tunes. Clock uses an absolute deadline, but
    changing Type during the gap clears it and starts immediately in
    [activate](../nmr/web/app.js#L261). Share the deadline handling and
    decide whether changing Type should interrupt a pending wait.

17. **A worker that never answers leaves promises pending indefinitely.**
    [runtime.js](../nmr/web/runtime.js#L7) registers each request before
    posting. A synchronous cloning failure rejects the promise but leaves
    its map entry. A stalled [startup fetch](../nmr/web/worker.js#L4) or
    missing reply has no completion path. Worker errors do clear the map.
    Remove failed posts immediately and give stalled startup a visible,
    recoverable failure state. Bound queued work independently of timeouts.

18. **Audio cleanup depends on the page living exactly as long as one player.**
    [masterOutputs](../nmr/web/tune.js#L2) strongly retains every context
    and gain. Registration precedes the remaining constructor work. Continuous
    modulation sources and a state listener have no disposal path. This is
    bounded for today's single successful instance, but failed construction
    or repeated construction in one page can retain graphs. Register only
    after successful setup and close owned resources on failure or disposal.
    Also check `stop()` followed by delayed voice callbacks. Each stopped
    voice can signal completion again when the shared set is empty.

19. **Clock writes browser history twice per successful tick.**
    [refresh](../nmr/web/app.js#L143) first saves the previous index and
    then the new one. Key repeats also write on every refresh. A synchronous
    history exception in `tick` occurs before the next timer is scheduled.
    Save only committed, changed state and keep scheduling independent of
    history availability. Test with a history writer that rejects a write.

## Computation, duplication and naming

20. **Rendering depends on which screen requested the same object.**
    [count](../nmr/web/bridge.py#L114) adds a separate tune-score branch
    after calling [display_value](../nmr/web/value_display.py#L21).
    [recognize](../nmr/web/bridge.py#L219) omits that branch, so Name gets
    tune text. Name also supplies no meter to its chord display, so a 3/4
    selection can show a 4/4 object above a 3/4 playback score. Use one
    object renderer with explicit settings. Compare the same scoped name in
    both modes. Keep the independently playing phrase separate.

21. **A preview computes the same events repeatedly.**
    [preview_truename](../nmr/web/bridge.py#L259) serializes and immediately
    parses `render_tune` output. That function computes events directly and
    again through playback. [score_plan](../nmr/web/music_notation.py#L17)
    calls playback at a hardcoded tempo and then computes events again.
    That is four passes just for one preview, with fractions repeatedly
    converted to strings and back. Compute exact events once, validate pitch
    once, derive seconds and notation separately, and serialize at the worker
    boundary. Guard existing event, notation and error fixtures.

22. **Go repeats expensive move generation for every board display.**
    [GoBoard.legal_moves](../nmr/types/go.py#L104) copies a board and
    explores groups for every candidate. A browsed game is decoded,
    re-encoded for canonicality, then replayed again in
    [display_value](../nmr/web/value_display.py#L48), enumerating every
    alternative to apply each known move. Extract the single-point legality
    calculation for replay. Keep the full ordered enumeration for ranking.
    Compare captured stones, passes and superko on long 19×19 games.

23. **Work limits come after expensive parsing.**
    [Chess.str_to_index](../nmr/types/chess.py#L17) builds the PGN tree,
    including variations, then materializes the main line before checking
    4,096 plies. A short main line can hide substantial parsing work.
    Skip variations when only the main line matters and enforce the ply
    limit as moves arrive. Also reject negative indices at the start of
    `Chess.index_to_str`. For `-1` the quotient stays negative, so decoding
    walks an unrelated game until termination or the work limit.

24. **Repeated normalization and quadratic word ranking.**
    [from_truename and is_truename](../nmr/words.py#L105) duplicate the
    article conversion and normalize most bundled tokens twice. Share the
    token conversion, keeping strict canonical spelling in `Nmr.decode`.
    Ranking also copies and scans every preceding slice, while unranking
    scans the used positions. Remove the slice copies first. For large
    custom vocabularies, benchmark a count tree for rank and selection
    against the existing short-name path before taking on added complexity.

25. **Cached enumeration tables are writable shared state.**
    [string_counts](../nmr/types/string.py#L55) and
    [tune_counts](../nmr/types/tune_count.py#L105) return cached mutable
    lists or dictionaries. A caller modifying a coefficient changes later
    conversions in the same process. Calling the tune helper with a different
    limit also evicts the expensive production table. Protect shared results
    and separate small exploratory calculations from the production cache.

26. **Two editors and obsolete audio paths obscure what actually runs.**
    [editor.mjs](../nmr/web/editor.mjs) is exercised by tests and shipped by
    the build, while the page imports [truename-editor.mjs](../nmr/web/truename-editor.mjs).
    [The cache invalidation test](../test/test_browser_build.py#L80) even
    changes the unused editor. Target the live editor and check external
    consumers before retiring the legacy module. No page caller sets
    `TunePlayer.setIntro`, calls its `tick`, or uses `ValueDisplay.highlight`.
    [scaled_string](../nmr/types/bounded.py#L30) has no repository caller.
    The companion `scaled_integer` appears only in a test. Avoid preserving
    unused production paths solely to satisfy tests.

27. **Several names conceal different units or scopes.**
    In [app.js](../nmr/web/app.js#L16), `field` is the count input,
    `time` is a DOM element, `ended` is a promise resolver, and
    `clockNextSecond` uses epoch seconds while `clockResumeAt` uses epoch
    milliseconds. Prefer `countInput`, `clockTimeElement`, `resolvePlayback`,
    `nextPhraseEpochSecond` and `resumeAtMs`. The 417-line file mixes URL
    restoration, conversion, transport and rendering. Isolate scheduling
    decisions first, where stale responses and timer ownership intersect.
    In [bridge.py](../nmr/web/bridge.py#L219), `full_truename` sometimes
    contains a scoped name. Reserve “full” for the root scope. In the
    registry, `real:time:time` is confusing but already public. Retain the
    allocation and distinguish category paths from leaf labels in diagnostics.

28. **Reuse existing libraries selectively.**
    [Chord.parse_pitches](../nmr/types/chord.py#L95) and the score renderer
    both define chromatic spellings. The sibling `ufor/ufor/scale.py`
    provides `Scale.to_number` and `to_name`, but uses configurable offsets
    and scales. Compare octave boundaries, Unicode accidentals and enharmonic
    spellings before sharing any implementation. No direct replacement for
    the reversible ranking functions surfaced in the sibling search. Keep
    the existing chess, IP, UUID and SemVer libraries. Their parsing work
    is separate from nmr's published ordering.

## Documentation, packaging and verification

29. **The six-word capacity changed.** The historical
    [initial assessment](nmr.md#initial-repository-assessment) uses 1,628
    words. With [1,627 entries](../nmr/words.py#L14), summing the products
    of the first one through six descending factors gives
    18,390,125,331,924,727,879 payloads. That falls short of 2⁶⁴ by
    56,618,741,784,823,737, even before routing. The first index equal to
    that capacity needs seven words. Mark the old figure as historical.
    Changing the vocabulary again would change names and needs a separate
    format decision.

30. **The browsing promise is stronger than the implementation.**
    The [README](../README.md#encode-decode-and-browse) says browsing returns
    a supported object. [The Count test](../test/test_count.py#L22) shows
    a valid name with no object because its tune exceeds the index limit.
    Explain how to recognize this outcome and which name can still be shared.
    [Help](../nmr/web/help.md#type) also promises that changing Type preserves
    the index. In Name, the handler can replace the prefix while retaining
    payload words, changing the root index. Limit that promise to Count or
    specify the scope of the index.

31. **Some documentation points at the wrong workflow.**
    [doc/index.md](../doc/index.md) tells readers how to publish documentation
    but gives no conversion example. [sample-config.toml](../doc/sample-config.toml)
    has no CLI loader, and its empty vocabulary and zero count would fail
    validation. Replace the sample with a working command or remove it.
    The README still calls this the new 1.0 format while the package is
    1.1.0. Distinguish format and distribution versions explicitly.
    [new-issues.md](new-issues.md) still describes the old birthday example
    and radio buttons as current defects. Both have since been corrected.

32. **The main guide buries common tasks.** Keep installation, one complete
    exchange, type-specific input limits, privacy and recovery instructions
    together. Move server ownership commands, exact sampling statistics,
    tuple-ranking derivations and CI recipes out of the
    [user journey](../README.md#browser-tool). Link the format reference
    once. The useful distinction in [type identity](../doc/type-identity.md)
    between representability, capacity and playback deserves more prominence.
    In [tune documentation](../doc/tunes.md#what-divisions-by-two-and-three-mean),
    qualify the claim that tying always works. Two allowed durations of
    2¹²⁸ beats each sum to 2¹²⁹, exceeding the duration weight limit of 512.

33. **Distribution and platform checks miss user-visible failures.**
    [The sdist list](../pyproject.toml) includes `scripts/` but omits
    `script/deploy.py` and `doc/`, leaving README targets absent from the
    source archive. The singular and plural directories are easy to confuse.
    [CI](../.github/workflows/check.yml) runs only on Ubuntu and checks the
    installed wheel with a single decode whose output is never asserted.
    Verify a known result and the installed browser assets. In particular,
    [browser_build.py](../nmr/browser_build.py#L18) reads and rewrites UTF-8
    HTML and JavaScript with the system text encoding and native newlines.
    Windows legacy code pages can reject bundled symbols or change bytes
    covered by asset tests. Check a Windows build and a macOS checkout.

34. **Two browser checks can miss real regressions.**
    [The smoke test](../test/browser_smoke.cjs#L25) asserts index 86401
    while Count is running. Pause before editing so slow machines cannot
    advance it mid-assertion. The workflow step says it checks local-only
    conversions, but the test collects page errors and never inspects
    requests. Verify that changing a distinctive value sends no conversion
    request after startup, separately from the documented URL reload.

## Review boundaries

No lock cycle was apparent in [CountWords](../nmr/count_words.py). Its
single lock protects table extension and calls no external callbacks.
No project-owned native pointer arithmetic, manual frees or confirmed
use-after-free surfaced. The concrete lifetime risks are queued promises,
audio resources, mutable cached data and large allocations. Vendored VexFlow,
browser internals and third-party native implementations were outside this
source review. No heap profile, live timing trace or cross-platform run was
performed.

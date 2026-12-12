# nmr issue review

Reviewed main at `2909b3a` on 2026-12-12. This is a static review of the Python
code, browser, tests, build, deployment and documentation. The examples below
are regression cases derived from the source. Timing and resource risks still
need measurement. No application, deployment or test suite was run.

## Fix first

1. **Resolved.** Name checks qualified prefixes against the selector before
   decoding. Unknown and conflicting prefixes return an error without an object.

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

4. **Resolved.** String encoding rejects layers whose preceding letters alone
   exceed the vocabulary. The 100,000-letter regression checks this limit.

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

6. **Resolved.** Invalid bookmarks keep the incoming URL and rejected text.
   Back clears the old object. Invalid paste reports an error without editing.

7. **Resolved.** Pasting a completed duplicate now fails before suffix matching,
   including the bundled article alias.

8. **Resolved.** A partial flag and the raw typed tokens preserve the acceptance
   boundary across reloads. Ordinary complete links still work.

9. **Resolved.** CLI export rejects source aliases and replaces the target only
   after writing a complete sibling file. Tests cover hard links and disk failure.

10. **Resolved.** Vocabulary policy and lookup tables are read-only. Validated
    tune notes reject list edits. Tests cover identity and indexing after attempts.

11. **Resolved.** Decoding retains the selected slots. Ambiguous leaf names keep
    their qualifiers. Both branches of a reused integer codec round-trip.

12. **Resolved.** Grouped UPCs are recognized, fractional times report the whole-second
    rule, and the README documents forced types and precedence.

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

20. **Resolved.** Name and Count share display settings and the same renderer.
    Tests compare both tune and chord scores in 3/4.

21. **Resolved.** Playback and notation share exact events and pitch validation.
    Preview JSON is produced once at the bridge boundary.

22. **Resolved.** Go replay checks only the requested point until the final board.
    Tests compare a long 19x19 replay with full ordered enumeration and
    exercise captures, passes and superko.

23. **Resolved.** PGN parsing skips variations with BoardBuilder and limits plies
    during parsing. Negative chess indices fail immediately.

24. **Resolved.** Both word checks normalize each token once. Ranking uses binary
    search over sorted used positions without copying prefixes. The exhaustive
    small vocabulary test checks all lengths. Sorted insertion still costs
    linear time per word. No more complex tree was introduced.

25. **Resolved.** Cached coefficients are tuples with read-only table mappings.
    Only the production tune table is cached, independently of exploratory limits.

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

28. **Resolved.** Scores use the chord codec's spelling table. Tests cover Unicode
    sharps and flats across B3 and C4. uFor matches configured spellings
    and scale offsets, whereas nmr computes semitone offsets across octaves.
    Keeping nmr's fixed mapping avoids changing existing names.

## Documentation, packaging and verification

29. **Resolved. Six-word capacity restored.** Adding `lime` brings the
    vocabulary to 1,628 words. [The boundary test](../test/test_words.py)
    round-trips the largest unsigned 64-bit index in six words. The README
    explains how to recover values from the preceding 1,627-word list.
    For intentional vocabulary changes, regenerate the examples with
    `uv run --frozen --no-editable python -m scripts.refresh_format` and
    review the fixture diff.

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

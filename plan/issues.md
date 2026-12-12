# nmr issue review

The original review covered main at `2909b3a` on 2026-12-12. These entries
record the fixes and regression checks. Timing tests use simulated clocks
and worker replies. Deployment checks use local fixtures.

## Priority fixes

1. **Resolved.** Name checks qualified prefixes against the selector before
   decoding. Unknown and conflicting prefixes return an error without an object.

2. **Resolved.** Clock allows one conversion and one replaceable reading. Slow
   responses advance the display unless the selection or pause state changed.
   The simulated Clock test holds six ticks and then changes type.

3. **Resolved.** Settings can skip the current tune. Silent timers and voices can
   both be stopped, and only the latest waiting Name selection is retained.

4. **Resolved.** String encoding rejects layers whose preceding letters alone
   exceed the vocabulary. The 100,000-letter regression checks this limit.

5. **Resolved.** Deployment builds in a fresh directory from explicit assets and
   core modules. It checks references, verifies remote files and switches
   the landing page last. Tests cover a stray file, a missing import and
   an interrupted upload. No live release was made.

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

13. **Resolved.** Silent phrases and Count delays pause with time remaining and
    ignore callbacks from canceled timers. Help explains silent previews.

14. **Resolved.** Missing audio uses silent timing. Preview failures report errors
    and progression continues. Tests cover a rejected preview followed by
    a playable number.

15. **Resolved.** Runner generations suppress errors from stopped runs. Object
    actions check revisions on rejection as well as success.

16. **Resolved.** PlaybackWait chunks delays at the browser timer limit. Clock
    keeps its next whole-second deadline across type changes.

17. **Resolved.** Worker requests release failed posts, cap outstanding work at
    32 and terminate on a two-minute stall with reload instructions.

18. **Resolved.** Graph setup registers only a completed player. Failure and page
    disposal close the context. Late voice events cannot finish another tune.

19. **Resolved.** Clock saves a changed URL after conversion. Tick scheduling
    precedes history access. Simulated blocked history no longer stops ticks.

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

26. **Resolved.** The live editor is now the sole shipped editor and the subject
    of the cache and WebAssembly checks. Removed unused intro, tick,
    highlight and scaled-decimal helpers and tests for retired paths.

27. **Resolved.** Count input, clock time, promise resolution and epoch units have
    explicit names. PlaybackWait owns relative timers. full_truename now
    always denotes root words, while time and real:time retain their scopes.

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

30. **Resolved.** README and Help distinguish source indices, object names,
    browsing failures and the effect of Type in each mode.

31. **Resolved.** The docs start with a working birthday exchange. Removed the
    unusable sample configuration and its generator test. Package version
    and vocabulary compatibility are distinguished in the README.

32. **Resolved.** The README links to a separate maintenance guide for deployment,
    exact sampling figures, tuple ordering and CI. The tune guide explains
    the weight limit on ties.

33. **Resolved.** Deployment lives under scripts and the source archive includes
    doc. Browser builds use UTF-8 bytes and preserve newlines. CI adds
    macOS and Windows and checks a known installed decode and browser assets.

34. **Resolved.** The browser check pauses Count before editing, records requests
    during conversion and waits for Clock history before navigating Back.

## Review boundaries

No lock cycle was apparent in [CountWords](../nmr/count_words.py). Its
single lock protects table extension and calls no external callbacks.
No project-owned native pointer arithmetic, manual frees or confirmed
use-after-free surfaced. The concrete lifetime risks are queued promises,
audio resources, mutable cached data and large allocations. Vendored VexFlow,
browser internals and third-party native implementations were outside this
source review. No heap profile, live timing trace or cross-platform run was
performed.

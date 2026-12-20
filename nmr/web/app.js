import "./volume.js";
import "./help.js";
import { configured, request } from "./runtime.js";
import { TruenameEditor } from "./truename-editor.mjs";
import { TunePlayer } from "./tune.js";
import { presentation } from "./presentation.mjs";
import { CountRunner, PlaybackWait } from "./count-runner.mjs";
import { clockReading } from "./clock-time.mjs";
import { ValueDisplay } from "./value-display.mjs";
import { drawScore, highlightScore } from "./music-notation.mjs";

const workspace = document.querySelector("#workspace");
const heading = workspace.querySelector("h1");
const modeToggle = document.querySelector("#mode-toggle");
const modes = ["clock", "count", "name"];
const type = document.querySelector("#type");
const countInput = document.querySelector("#count-value");
const nameField = document.querySelector("#name-editor");
const typed = document.querySelector("#typed");
const guessed = document.querySelector("#guessed");
const clockTimeElement = document.querySelector("#clock-time");
const clockDate = document.querySelector("#clock-date");
const clockHours = document.querySelector("#clock-hours");
const sourceName = document.querySelector("#source-name");
const sound = document.querySelector("#sound-toggle");
const pause = document.querySelector("#pause-toggle");
const increment = document.querySelector("#count-increment");
const delay = document.querySelector("#playback-delay");
const replayFadeInput = document.querySelector("#replay-fade");
const timeOnly = document.querySelector("#clock-time-only");
const displayUTC = document.querySelector("#clock-display-utc");
const retain = document.querySelector("#retain-playback");
const evolve = document.querySelector("#evolve");
const playingName = document.querySelector("#playing-name");
const playbackStatus = document.querySelector("#playback-status");
const objectName = document.querySelector("#object-name-row");
const score = document.querySelector("#playing-score");
const playTuneButton = document.querySelector("#play-tune");
const permalinkIndex = document.querySelector("#permalink-index");
const scoreTop = document.querySelector("#score-top");
const scoreBottom = document.querySelector("#score-bottom");
const color = document.querySelector("#score-highlight-color");
const message = document.querySelector("#message");
let muted = true;
let paused = false;
let clockSnapshot = null;
let resumeAtMs = null;
let nextPhraseEpochSecond = null;
let playbackDelay = Number(delay.value) * 1000;
let replayFade = Number(replayFadeInput.value) / 1000;
let mode = "clock";
let permalink = null;
let editor;
let rejectedName = null;
let version = 0;
let current = null;
let loading = Promise.resolve(null);
let playback = null;
let silentWait = null;
let queuedName = null;
let clockBusy = false;
let clockTimer = null;
let latestReading = null;
let selection = 0;
let pendingPush = false;
let resolvePlayback = null;
let playingBpm = presentation.bpm;
let tuneActive = false;
let shownTune = null;
let replayPending = false;
let manualPlayback = false;
let playbackUnavailable = false;
let ready = false;
let player;
let chordPlayer;
let chordPress;
let soundingChord;
try {
  player = new TunePlayer(() => {
    highlightScore(score, null, playingBpm);
    const resolve = resolvePlayback;
    resolvePlayback = null;
    resolve?.();
    finishPlayback();
  }, (seconds) => highlightScore(score, seconds, playingBpm));
} catch (error) {
  console.error("Audio is unavailable in this browser.", error);
}
const display = new ValueDisplay(document.querySelector("#value-display"), (action) => {
  if (mode === "clock" || !current?.browsed || display.container.inert) return;
  const revision = version;
  const object = current.browsed;
  const byIndex = mode === "count" || permalink?.action === "count";
  display.container.inert = true;
  const pending = byIndex
    ? request("count_action", { value: permalink?.value ?? countInput.value, type_name: type.value, ...action })
    : request("value_action", { type_name: object.type, value: object.value, scope: permalink ? object.type : type.value, ...action });
  pending.then((result) => {
    if (revision !== version) return;
    if (permalink) {
      window.history.pushState(null, "", permalinkHref(byIndex ? result.index : result.truename));
      stopTune();
      clearPlayback();
      readURL();
      return;
    }
    if (mode === "count") countInput.value = result.index;
    else editor.load(result.truename);
    refresh();
  }).catch((error) => {
    if (revision === version) {
      display.container.inert = false;
      report(error);
    }
  });
}, (chord, event) => pressChord(chord, event, display.container));
new ResizeObserver(fitValueText).observe(display.container);
const runner = new CountRunner(playCurrent, () => {
  if (mode !== "count") return;
  countInput.value = String(BigInt(countInput.value) + BigInt(increment.value));
  refresh();
}, report, () => playbackDelay);
player?.setVolume(0, 0);
player?.setEvolution(evolve.checked);

function report(error) { message.textContent = error.message; console.error(error); }
function clearObject() {
  display.clear();
  setDisplayedChord(display.container);
  objectName.textContent = "";
  sourceName.textContent = "";
  sourceName.removeAttribute("href");
  permalinkIndex.textContent = "";
  permalinkIndex.removeAttribute("href");
}
function clearPlayback() {
  shownTune = null;
  playTuneButton.disabled = true;
  playingName.textContent = "";
  score.replaceChildren();
  setDisplayedChord(score);
  updatePlaybackStatus();
}
function updatePlaybackStatus() {
  const status = !playingName.textContent ? "" : playbackUnavailable ? "Audio unavailable"
    : !tuneActive ? "Last played"
    : !manualPlayback && (paused || resumeAtMs !== null) && mode !== "name" ? "Paused"
    : muted ? "Playing (muted)"
    : !player?.playing || player.context.state !== "running" ? "Preview (silent)"
    : "Playing";
  if (playbackStatus.textContent !== status) playbackStatus.textContent = status;
}
function finishPlayback() {
  tuneActive = false;
  manualPlayback = false;
  if (retain.checked || permalink) updatePlaybackStatus();
  else clearPlayback();
}
function displayedTruename(name) {
  const colon = name.lastIndexOf(":");
  if (!type.value || colon < 0) return name;
  const nameType = name.slice(0, colon).split(":").at(-1).toLowerCase();
  return nameType === type.value.split(":").at(-1) ? name.slice(colon + 1).trimStart() : name;
}
function renderName() { typed.textContent = displayedTruename(editor?.text || ""); guessed.textContent = editor?.guessed || ""; }
function fitValueText() {
  const text = display.container.querySelector(".value-text");
  if (!text) return;
  let low = text.classList.contains("single-line") ? 1 : 8;
  let high = Math.floor(Math.min(display.container.clientWidth, display.container.clientHeight, parseFloat(getComputedStyle(heading).fontSize) * 0.8));
  const height = display.container.clientHeight;
  const width = display.container.clientWidth;
  while (low < high) {
    const size = Math.ceil((low + high) / 2);
    text.style.fontSize = `${size}px`;
    if (text.scrollHeight > height || text.scrollWidth > width) high = size - 1;
    else low = size;
  }
  text.style.fontSize = `${low}px`;
}
function settings() {
  return { ...presentation, time_signature: { top: scoreTop.value || "4", bottom: Number(scoreBottom.value) } };
}
function permalinkHref(value) {
  const path = new URL(window.location.href).pathname;
  const base = /^\/nmr(?:\/|$)/.test(path) ? "/nmr/" : "/";
  return base + encodeURIComponent(value).replaceAll("%20", "+");
}
function writeURL(push = false) {
  if (permalink || (mode === "name" && rejectedName !== null)) return;
  const url = new URL(window.location.href);
  url.search = new URLSearchParams({ mode, type: type.value, index: countInput.value || "0", inc: increment.value || "1" });
  if (mode === "name") {
    url.searchParams.set("value", editor.prefix + editor.typed);
    if (editor.current) url.searchParams.set("partial", "1");
  }
  if (url.href === window.location.href) return;
  try {
    window.history[push ? "pushState" : "replaceState"](null, "", url);
  } catch (error) {
    console.error("Could not save this view in browser history", error);
  }
}
function refresh(push = false, reading = null) {
  if (!ready) return;
  if (!reading) {
    selection++;
    latestReading = null;
    queuedName = null;
  }
  if (mode === "clock" && resumeAtMs !== null) return;
  if (mode === "clock") {
    pendingPush ||= push;
    reading ||= paused && clockSnapshot || clockReading(new Date(), timeOnly.checked, displayUTC.checked);
    if (clockBusy) {
      latestReading = reading;
      return;
    }
    clockBusy = true;
  } else writeURL(push);
  const generation = selection;
  const pausedAtRequest = paused;
  const revision = ++version;
  current = null;
  let payload;
  let action;
  if (permalink?.action === "recognize") {
    payload = { mode: "truename", value: permalink.value, ...settings() };
    action = "recognize";
  } else if (mode === "name") {
    if (rejectedName !== null) {
      clearObject();
      typed.textContent = rejectedName;
      guessed.textContent = "";
      message.textContent = "Invalid name. Paste a valid name or start typing again.";
      loading = Promise.resolve(null);
      return;
    }
    renderName();
    payload = { mode: "truename", value: editor.accepted, type_name: type.value, ...settings() };
    if (!payload.value) { clearObject(); message.textContent = ""; loading = Promise.resolve(null); return; }
    action = "recognize";
  } else {
    if (mode === "count" && !/^[0-9]+$/.test(countInput.value)) { clearObject(); message.textContent = ""; loading = Promise.resolve(null); return; }
    payload = { value: permalink?.value ?? countInput.value, type_name: type.value, ...settings() };
    if (mode === "clock") {
      payload.source_type = reading.type;
      payload.source_value = reading.value;
    }
    action = "count";
  }
  loading = request(action, payload).then((result) => {
    if (revision !== version || generation !== selection) return null;
    if (mode === "clock" && paused && !pausedAtRequest) return null;
    const name = result.full_truename || result.truename;
    if (!name) {
      if (mode !== "clock") clearObject();
      message.textContent = result.message || result.browse_error || "";
      return null;
    }
    current = { ...result, truename: name };
    const canonical = result.browsed?.truename;
    const showObjectName = canonical && (mode === "name" || name !== canonical);
    sourceName.textContent = displayedTruename(name);
    if (mode === "clock") {
      clockSnapshot = reading;
      countInput.value = result.index;
      clockDate.textContent = reading.displayDate;
      clockHours.textContent = reading.displayTime;
      clockTimeElement.dateTime = reading.value;
      sourceName.setAttribute("href", permalinkHref(name));
    } else if (permalink) {
      permalinkIndex.textContent = result.index;
      if (permalink.action === "count") sourceName.setAttribute("href", permalinkHref(name));
      else permalinkIndex.setAttribute("href", permalinkHref(result.index));
    }
    display.show(result.display);
    setDisplayedChord(display.container, result.display);
    objectName.textContent = showObjectName ? `Object name · ${canonical}` : "";
    fitValueText();
    if (mode === "clock" || (permalink && !["chess", "go"].includes(result.display?.kind))) {
      for (const button of display.container.querySelectorAll("button:not(.play-score)")) button.disabled = true;
    }
    if (mode === "clock") {
      writeURL(pendingPush);
      pendingPush = false;
    }
    message.textContent = result.browse_error || "";
    if (permalink) {
      previewTune(current, settings()).then((tune) => {
        if (revision === version) showTune(tune);
      }).catch((error) => { if (revision === version) report(error); });
    } else if (mode === "name") playCurrent().catch(report);
    return current;
  }).catch((error) => {
    if (revision === version && generation === selection) {
      if (mode !== "clock") clearObject();
      report(error);
    }
    return null;
  });
  if (reading) loading.then(() => {
    clockBusy = false;
    if (mode !== "clock") return;
    if (generation === selection && !paused && !playback &&
        (nextPhraseEpochSecond === null || reading.second >= nextPhraseEpochSecond)) {
      playCurrent().catch(report);
    }
    const next = latestReading;
    latestReading = null;
    if (next) refresh(false, next);
  });
}
function playCurrent() {
  if (paused && mode !== "name") return Promise.resolve();
  if (mode === "clock" && resumeAtMs !== null) return Promise.resolve();
  const revision = selection;
  if (playback) {
    if (mode === "name") queuedName = revision;
    return playback;
  }
  if (!muted && player?.context.state !== "running") player?.unlock().catch(report);
  const render = settings();
  const prepared = loading.then((item) => {
    if (item && revision === selection && !replayPending) return previewTune(item, render);
  });
  return runPlayback(async () => {
    const tune = await prepared;
    if (tune && revision === selection && !replayPending) return startTune(tune);
  }, revision);
}
async function previewTune(item, render) {
  const music = await request("preview_truename", {
    value: item.truename,
    absolute: !type.value,
    melody: mode === "clock",
    ...render,
  });
  return { name: item.truename, music, bpm: render.bpm };
}
function showTune(tune) {
  const { name, music, bpm } = tune;
  shownTune = tune;
  playingBpm = bpm;
  playingName.textContent = name;
  score.replaceChildren();
  if (music.score) drawScore(score, music.score);
  else score.textContent = music.score_error || "";
  setDisplayedChord(score, music);
  const label = music.kind === "chord" ? "Play this chord" : "Play this tune";
  playTuneButton.setAttribute("aria-label", label);
  playTuneButton.title = label;
  playbackUnavailable = Boolean(music.playback_error);
  playTuneButton.disabled = !player || playbackUnavailable;
  if (playbackUnavailable) {
    updatePlaybackStatus();
    report(new Error(music.playback_error));
  }
}
function startTune(tune, manual = false) {
  const { music, bpm } = tune;
  if (tune !== shownTune) showTune(tune);
  if (music.playback_error) return;
  if (player?.context.state === "running") player.play(music.playback);
  tuneActive = true;
  manualPlayback = manual;
  updatePlaybackStatus();
  if (player?.playing) return new Promise((resolve) => { resolvePlayback = resolve; });

  // Before audio is unlocked, the silent transport also drives score highlighting.
  const duration = Math.max(0, ...music.playback.map((i) => i.onset + i.duration));
  const leadIn = 0.05;
  return new Promise((resolve) => {
    const wait = new PlaybackWait(() => {
      cancelAnimationFrame(frame);
      highlightScore(score, null, bpm);
      silentWait = null;
      finishPlayback();
      resolve();
    }, (duration + leadIn) * 1000);
    const update = () => {
      highlightScore(score, wait.elapsed / 1000 - leadIn, bpm);
      frame = requestAnimationFrame(update);
    };
    silentWait = wait;
    if (!paused || mode === "name" || manual) wait.resume();
    let frame = requestAnimationFrame(update);
  });
}
function runPlayback(start, revision) {
  playback = Promise.resolve().then(start).catch((error) => {
    if (revision === selection) report(error);
  }).finally(() => {
    playback = null;
    if (mode === "clock") nextPhraseEpochSecond = Math.floor((Date.now() + playbackDelay) / 1000) + 1;
    if (!replayPending && mode === "name" && queuedName === selection) {
      queuedName = null;
      playCurrent().catch(report);
    }
  });
  return playback;
}
async function replayTune() {
  const tune = shownTune;
  if (!tune || playTuneButton.disabled || replayPending) return;
  const revision = selection;
  replayPending = true;
  try {
    const previous = playback;
    stopTune(replayFade);
    await player.unlock();
    await previous;
    if (revision !== selection) return;
    if (muted) setMuted(false);
    runPlayback(() => startTune(tune, true), revision);
  } finally {
    replayPending = false;
  }
}
function activate(push = false) {
  scheduleClock();
  if (mode !== "clock") {
    nextPhraseEpochSecond = null;
    pendingPush = false;
  }
  if (paused && mode !== "name") silentWait?.pause();
  else silentWait?.resume();
  if (mode !== "clock" && resumeAtMs !== null) {
    resumeAtMs = null;
    player?.unlock().catch(report);
  }
  runner.stop();
  workspace.dataset.mode = mode;
  heading.hidden = Boolean(permalink);
  permalinkIndex.hidden = !permalink;
  permalinkIndex.removeAttribute("href");
  document.querySelector("#settings-controls").hidden = Boolean(permalink);
  type.hidden = Boolean(permalink);
  if (permalink) {
    document.title = permalink.value;
  } else {
    document.title = "nmr";
    modeToggle.textContent = mode[0].toUpperCase() + mode.slice(1);
    modeToggle.title = `Switch to ${modes[(modes.indexOf(mode) + 1) % modes.length]}`;
  }
  nameField.hidden = mode !== "name";
  countInput.hidden = mode !== "count";
  clockTimeElement.hidden = mode !== "clock";
  if (mode !== "clock") sourceName.removeAttribute("href");
  sourceName.hidden = mode === "name";
  objectName.hidden = mode === "clock" || Boolean(permalink);
  playbackStatus.hidden = mode === "clock" || Boolean(permalink);
  playingName.hidden = mode === "clock" || Boolean(permalink);
  pause.hidden = mode === "name" || Boolean(permalink);
  updatePlaybackStatus();
  if (player && paused) (mode === "name" ? player.unlock() : player.context.suspend()).then(updatePlaybackStatus).catch(report);
  refresh(push);
  if (mode === "count" && ready && !paused && increment.value && increment.validity.valid) runner.start();
}
function readURL() {
  const url = new URL(window.location.href);
  const segment = /^\/(?:nmr\/)?([^/]+)$/.exec(url.pathname)?.[1];
  permalink = null;
  if (segment && segment !== "nmr" && segment !== "index.html") {
    let value = segment;
    try { value = decodeURIComponent(segment.replaceAll("+", " ")); }
    catch (error) { if (!(error instanceof URIError)) throw error; }
    permalink = { value, action: /^[0-9]+$/.test(value) ? "count" : "recognize" };
    mode = "permalink";
    type.value = "";
    activate();
    return;
  }
  const query = url.searchParams;
  mode = modes.includes(query.get("mode")) ? query.get("mode") : "clock";
  type.value = query.get("type") || "";
  const index = query.get("index") || "0";
  countInput.value = /^[0-9]+$/.test(index) ? index : "0";
  const inc = query.get("inc") || "1";
  increment.value = /^[0-9]+$/.test(inc) && BigInt(inc) > 0n ? inc : "1";
  increment.setCustomValidity("");
  if (editor) {
    const value = query.get("value") || "";
    rejectedName = editor.load(value, query.get("partial") === "1") ? null : value;
    if (rejectedName !== null) editor.load("");
  }
  activate();
}
modeToggle.addEventListener("click", () => {
  mode = modes[(modes.indexOf(mode) + 1) % modes.length];
  if (mode === "clock") type.value = "";
  activate(true);
});
type.addEventListener("change", () => {
  if (mode === "name") {
    if (current) editor.load(current.truename);
    editor.prefix = type.value ? type.value.split(":").at(-1) + ": " : "";
  }
  activate(true);
});
function setMuted(value) {
  muted = value;
  sound.setAttribute("aria-pressed", String(muted));
  player?.setVolume(muted ? 0 : 1, 0.02);
  chordPlayer?.setVolume(muted ? 0 : 1, 0.02);
}
function setDisplayedChord(container, value) {
  container.dataset.chord = value?.kind === "chord" ? value.value : "";
  updateChordHighlight(container);
}
function updateChordHighlight(container) {
  container.classList.toggle("playing-chord",
    soundingChord?.container === container && soundingChord.value === container.dataset.chord);
}
function pressChord(chord, event, container) {
  const { type, pointerId, key } = event;
  if (type === "pointerdown") {
    if (event.button !== 0) return;
    // Keep tracking release even if Clock replaces the chord's button.
    workspace.setPointerCapture(pointerId);
  } else if (type === "keydown") {
    if (key !== " " && key !== "Enter") return;
    event.preventDefault();
    if (event.repeat) return;
  } else if (event.detail !== 0) return;

  const press = { key: pointerId ?? key, released: type === "click", started: false, container, value: chord.value };
  chordPress = press;
  playChord(chord.playback, press).catch(report);
}
async function playChord(events, press) {
  if (!chordPlayer) {
    chordPlayer = new TunePlayer(() => {
      const container = soundingChord?.container;
      soundingChord = null;
      if (container) updateChordHighlight(container);
    });
    chordPlayer.setEvolution(evolve.checked);
  }
  if (muted) setMuted(false);
  await chordPlayer.unlock();
  if (press !== chordPress) return;
  chordPlayer.play(events, { held: true });
  soundingChord = press;
  updateChordHighlight(press.container);
  press.started = true;
  if (press.released) chordPlayer.release();
  updatePlaybackStatus();
}
function releaseChord(event) {
  if (!chordPress || chordPress.released) return;
  if (event && event.type !== "blur" && chordPress.key !== (event.pointerId ?? event.key)) return;
  chordPress.released = true;
  if (chordPress.started) chordPlayer.release();
}
sound.addEventListener("click", () => {
  setMuted(!muted);
  if (!muted && !(paused && mode !== "name") && resumeAtMs === null) player.unlock().then(updatePlaybackStatus).catch(report);
  updatePlaybackStatus();
});
function stopTune(fade = 0) {
  silentWait?.finish();
  if (player?.playing) player.stop(fade);
}
document.querySelector("#skip-phrase").addEventListener("click", () => stopTune());
for (const type of ["pointerdown", "keydown", "click"]) {
  playTuneButton.addEventListener(type, (event) => {
    if (shownTune?.music.kind === "chord") {
      if (!playTuneButton.disabled) pressChord(shownTune.music, event, score);
    } else if (type === "click") replayTune().catch(report);
  });
}
for (const type of ["pointerup", "pointercancel", "lostpointercapture", "keyup", "blur"]) {
  window.addEventListener(type, releaseChord);
}
window.addEventListener("pagehide", (event) => {
  releaseChord();
  if (!event.persisted) {
    player?.dispose();
    chordPlayer?.dispose();
  }
});
pause.addEventListener("click", () => {
  paused = !paused;
  scheduleClock();
  pause.setAttribute("aria-pressed", String(paused));
  pause.setAttribute("aria-label", paused ? "Play" : "Pause");
  pause.title = paused ? "Play" : "Pause";
  if (paused) {
    silentWait?.pause();
    if (mode === "clock") {
      selection++;
      latestReading = null;
    }
    resumeAtMs = null;
    runner.pause();
    player?.context.suspend().catch(report);
  } else {
    if (mode === "clock") {
      version++;
      const now = Date.now();
      resumeAtMs = now + 1000 - now % 1000;
    } else if (mode === "count") {
      silentWait?.resume();
      player?.unlock().then(updatePlaybackStatus).catch(report);
      if (runner.running) runner.resume();
      else if (increment.value && increment.validity.valid && /^[0-9]+$/.test(countInput.value)) runner.start();
    }
  }
  updatePlaybackStatus();
});
retain.addEventListener("change", () => { if (!retain.checked && !tuneActive) clearPlayback(); });
evolve.addEventListener("change", () => {
  player?.setEvolution(evolve.checked);
  chordPlayer?.setEvolution(evolve.checked);
});
color.addEventListener("input", () => workspace.style.setProperty("--playing-note-color", color.value));
for (const input of [countInput, increment]) {
  let accepted = input.value;
  input.addEventListener("beforeinput", (event) => { accepted = input.value; if (event.data && /[^0-9]/.test(event.data)) event.preventDefault(); });
  input.addEventListener("input", () => {
    if (/[^0-9]/.test(input.value)) input.value = accepted;
    accepted = input.value;
    increment.setCustomValidity(!increment.value || BigInt(increment.value) === 0n ? "Increment must be positive." : "");
    if (mode === "count") runner.stop();
    refresh();
    if (mode === "count" && !paused && increment.value && increment.validity.valid && /^[0-9]+$/.test(countInput.value)) runner.start();
  });
}
function nameKey(key) {
  if (!editor) return;
  if (rejectedName !== null) {
    if (!/^[a-z]$/.test(key) && key !== "Backspace") return;
    rejectedName = null;
    if (key === "Backspace") { refresh(); return; }
  }
  const changed = key === "ArrowRight" ? editor.right()
    : ["ArrowLeft", "Backspace"].includes(key) ? editor.left()
    : ["ArrowUp", "ArrowDown"].includes(key) ? editor.cycle(key === "ArrowUp" ? -1 : 1)
    : editor.type(key);
  if (changed) refresh();
  else renderName();
}
nameField.addEventListener("keydown", (event) => {
  if (event.key === "Tab" || event.metaKey || event.ctrlKey) return;
  event.preventDefault();
  if (event.key === "Enter") playCurrent().catch(report);
  else nameKey(event.key);
});
nameField.addEventListener("beforeinput", (event) => { event.preventDefault(); nameKey(event.inputType === "deleteContentBackward" ? "Backspace" : event.data || ""); });
nameField.addEventListener("paste", (event) => {
  event.preventDefault();
  if (!editor) return;
  if (!editor.load(event.clipboardData.getData("text/plain"))) {
    message.textContent = "Invalid paste. Check for unknown or repeated words.";
    return;
  }
  rejectedName = null;
  refresh();
});
delay.addEventListener("change", () => {
  if (delay.validity.valid) playbackDelay = Number(delay.value) * 1000;
});
replayFadeInput.addEventListener("change", () => {
  if (replayFadeInput.validity.valid) replayFade = Number(replayFadeInput.value) / 1000;
});
for (const input of [scoreTop, scoreBottom, timeOnly, displayUTC]) input.addEventListener("change", () => {
  if (scoreTop.validity.valid) refresh();
});
for (const input of [document.querySelector("#tune-root"), document.querySelector("#tune-position")]) input.addEventListener("change", () => refresh());
window.addEventListener("popstate", readURL);
function scheduleClock() {
  clearTimeout(clockTimer);
  clockTimer = ready && mode === "clock" && !paused
    ? setTimeout(tick, 1000 - Date.now() % 1000) : null;
}
function tick() {
  scheduleClock();
  if (mode === "clock" && ready && !paused) {
    const resuming = resumeAtMs !== null && Date.now() >= resumeAtMs;
    if (resuming) {
      resumeAtMs = null;
      silentWait?.resume();
      player?.unlock().then(updatePlaybackStatus).catch(report);
    }
    const reading = clockReading(new Date(), timeOnly.checked, displayUTC.checked);
    refresh(false, reading);
  }
}
readURL();
configured.then((info) => {
  for (const [path, detail] of Object.entries(info.types)) {
    const option = document.createElement("option");
    option.value = path;
    option.textContent = path.split(":").at(-1);
    option.title = detail;
    type.append(option);
  }
  editor = new TruenameEditor(info.words, info.article_variants);
  ready = true;
  readURL();
  nameField.dataset.ready = "true";
  sound.disabled = !player;
  pause.disabled = false;
}).catch(report);

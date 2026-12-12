import "./volume.js";
import "./help.js";
import { configured, request } from "./runtime.js";
import { TruenameEditor } from "./truename-editor.mjs";
import { TunePlayer } from "./tune.js";
import { presentation } from "./presentation.mjs";
import { CountRunner } from "./count-runner.mjs";
import { clockReading } from "./clock-time.mjs";
import { ValueDisplay } from "./value-display.mjs";
import { drawScore, highlightScore } from "./music-notation.mjs";

const workspace = document.querySelector("#workspace");
const heading = workspace.querySelector("h1");
const modeToggle = document.querySelector("#mode-toggle");
const modes = ["clock", "count", "name"];
const type = document.querySelector("#type");
const field = document.querySelector("#count-value");
const nameField = document.querySelector("#name-editor");
const typed = document.querySelector("#typed");
const guessed = document.querySelector("#guessed");
const time = document.querySelector("#clock-time");
const clockDate = document.querySelector("#clock-date");
const clockHours = document.querySelector("#clock-hours");
const clockReadingButton = document.querySelector("#clock-reading");
const clockCount = document.querySelector("#clock-count");
const sourceName = document.querySelector("#source-name");
const sound = document.querySelector("#sound-toggle");
const pause = document.querySelector("#pause-toggle");
const increment = document.querySelector("#count-increment");
const delay = document.querySelector("#playback-delay");
const timeOnly = document.querySelector("#clock-time-only");
const displayUTC = document.querySelector("#clock-display-utc");
const retain = document.querySelector("#retain-playback");
const evolve = document.querySelector("#evolve");
const playingName = document.querySelector("#playing-name");
const playbackStatus = document.querySelector("#playback-status");
const objectName = document.querySelector("#object-name-row");
const score = document.querySelector("#playing-score");
const scoreTop = document.querySelector("#score-top");
const scoreBottom = document.querySelector("#score-bottom");
const color = document.querySelector("#score-highlight-color");
const message = document.querySelector("#message");
let muted = true;
let paused = false;
let clockSnapshot = null;
let clockResumeAt = null;
let clockNextSecond = null;
let playbackDelay = Number(delay.value) * 1000;
let mode = "clock";
let editor;
let rejectedName = null;
let version = 0;
let current = null;
let loading = Promise.resolve(null);
let playback = null;
let ended = null;
let playingBpm = presentation.bpm;
let tuneActive = false;
let playbackUnavailable = false;
let ready = false;
let player;
try {
  player = new TunePlayer(() => {
    highlightScore(score, null, playingBpm);
    const resolve = ended;
    ended = null;
    resolve?.();
    finishPlayback();
  }, (seconds) => highlightScore(score, seconds, playingBpm));
} catch (error) {
  console.error("Audio is unavailable in this browser.", error);
}
const display = new ValueDisplay(document.querySelector("#value-display"), (action) => {
  if (mode === "clock" || !current) return;
  const revision = version;
  const object = current.browsed;
  const pending = mode === "count"
    ? request("count_action", { value: field.value, type_name: type.value, ...action })
    : request("value_action", { type_name: object.type, value: object.value, scope: type.value, ...action });
  pending.then((result) => {
    if (revision !== version) return;
    if (mode === "count") field.value = result.index;
    else editor.load(result.truename);
    refresh();
  }).catch(report);
});
new ResizeObserver(fitValueText).observe(display.container);
const runner = new CountRunner(playCurrent, () => {
  if (mode !== "count") return;
  field.value = String(BigInt(field.value) + BigInt(increment.value));
  refresh();
}, report, () => playbackDelay);
player?.setVolume(0, 0);
player?.setEvolution(evolve.checked);

function report(error) { message.textContent = error.message; console.error(error); }
function clearObject() {
  display.clear();
  objectName.textContent = "";
  sourceName.textContent = "";
}
function clearPlayback() { playingName.textContent = ""; score.replaceChildren(); updatePlaybackStatus(); }
function updatePlaybackStatus() {
  const status = !playingName.textContent ? "" : playbackUnavailable ? "Audio unavailable"
    : !tuneActive ? "Last played"
    : (paused || clockResumeAt !== null) && mode !== "name" ? "Paused"
    : muted ? "Playing (muted)"
    : !player.playing || player.context.state !== "running" ? "Preview (silent)"
    : "Playing";
  if (playbackStatus.textContent !== status) playbackStatus.textContent = status;
}
function finishPlayback() {
  tuneActive = false;
  if (retain.checked) updatePlaybackStatus();
  else clearPlayback();
}
function renderName() { typed.textContent = editor?.text || ""; guessed.textContent = editor?.guessed || ""; }
function fitValueText() {
  const text = display.container.querySelector(".value-text");
  if (!text) return;
  let low = 8;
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
function writeURL(push = false) {
  if (mode === "name" && rejectedName !== null) return;
  const url = new URL(window.location.href);
  url.search = new URLSearchParams({ mode, type: type.value, index: field.value || "0", inc: increment.value || "1" });
  if (mode === "name") {
    url.searchParams.set("value", editor.prefix + editor.typed);
    if (editor.current) url.searchParams.set("partial", "1");
  }
  window.history[push ? "pushState" : "replaceState"](null, "", url);
}
function refresh(push = false, reading = null) {
  if (!ready) return;
  if (mode === "clock" && clockResumeAt !== null) return;
  const pausedAtRequest = paused;
  const revision = ++version;
  current = null;
  writeURL(push);
  let payload;
  let action;
  if (mode === "name") {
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
    if (!/^[0-9]+$/.test(field.value)) { clearObject(); message.textContent = ""; loading = Promise.resolve(null); return; }
    payload = { value: field.value, type_name: type.value, ...settings() };
    if (mode === "clock") {
      reading ||= paused && clockSnapshot || clockReading(new Date(), timeOnly.checked, displayUTC.checked);
      payload.source_type = reading.type;
      payload.source_value = reading.value;
    }
    action = "count";
  }
  loading = request(action, payload).then((result) => {
    if (revision !== version) return null;
    if (mode === "clock" && paused && !pausedAtRequest) return null;
    const name = result.full_truename || result.truename;
    if (!name) {
      clearObject();
      message.textContent = result.message || result.browse_error || "";
      return null;
    }
    current = { ...result, truename: name };
    const canonical = result.browsed?.truename;
    sourceName.textContent = name === canonical ? "" : name;
    if (mode === "clock") {
      clockSnapshot = reading;
      field.value = result.index;
      clockCount.textContent = result.index;
      clockDate.textContent = reading.displayDate;
      clockHours.textContent = reading.displayTime;
      time.dateTime = reading.value;
    }
    display.show(result.display);
    objectName.textContent = canonical ? `Object name · ${canonical}` : "";
    fitValueText();
    if (mode === "clock") {
      for (const button of display.container.querySelectorAll("button")) button.disabled = true;
      writeURL();
    }
    if (mode === "name") playCurrent().catch(report);
    message.textContent = result.browse_error || "";
    return current;
  }).catch((error) => {
    if (revision === version) {
      clearObject();
      report(error);
    }
    return null;
  });
}
function playCurrent() {
  if (paused && mode !== "name") return Promise.resolve();
  if (mode === "clock" && clockResumeAt !== null) return Promise.resolve();
  const revision = version;
  if (!player) return Promise.reject(new Error("Audio is unavailable."));
  const unlocked = muted ? Promise.resolve() : player.unlock();
  if (playback) return playback.then(() => revision === version ? playCurrent() : undefined);
  const value = loading;
  const render = settings();
  // Own both preparation and audio completion so concurrent requests cannot overlap.
  playback = Promise.all([value, unlocked]).then(([item]) => {
    if (!item || revision !== version) return null;
    return request("preview_truename", { value: item.truename, absolute: !type.value, ...render })
      .then((music) => ({ item, music }));
  }).then((result) => {
    if (!result || revision !== version) return;
    const { item, music } = result;
    // TunePlayer.play stops its previous voices before starting the new tune.
    if (!music.playback_error && (player.context.state === "running" || paused && mode !== "name")) player.play(music.playback);
    playingBpm = render.bpm;
    playingName.textContent = item.truename;
    score.replaceChildren();
    if (music.score) drawScore(score, music.score);
    else score.textContent = music.score_error || "";
    playbackUnavailable = Boolean(music.playback_error);
    if (playbackUnavailable) {
      updatePlaybackStatus();
      report(new Error(music.playback_error));
      return;
    }
    tuneActive = true;
    updatePlaybackStatus();
    // Browsers suspend audio before the first gesture; muted Count still advances.
    if (player.context.state !== "running" && !(paused && mode !== "name")) {
      const duration = Math.max(0, ...music.playback.map((i) => i.onset + i.duration));
      return new Promise((resolve) => {
        const deadline = performance.now() + (duration + 0.05) * 1000;
        const finish = () => {
          const remaining = deadline - performance.now();
          if (remaining > 0) {
            // Browser timers overflow above a signed 32-bit millisecond delay.
            setTimeout(finish, Math.min(remaining, 2147483647));
            return;
          }
          finishPlayback();
          resolve();
        };
        finish();
      });
    }
    if (!player.playing) { finishPlayback(); return; }
    return new Promise((resolve) => { ended = resolve; });
  }).finally(() => {
    playback = null;
    if (mode === "clock") clockNextSecond = Math.floor((Date.now() + playbackDelay) / 1000) + 1;
  });
  return playback;
}
function activate(push = false) {
  clockNextSecond = null;
  if (mode !== "clock" && clockResumeAt !== null) {
    clockResumeAt = null;
    player?.unlock().catch(report);
  }
  runner.stop();
  workspace.dataset.mode = mode;
  modeToggle.textContent = mode[0].toUpperCase() + mode.slice(1);
  modeToggle.title = `Switch to ${modes[(modes.indexOf(mode) + 1) % modes.length]}`;
  nameField.hidden = mode !== "name";
  field.hidden = mode !== "count";
  clockReadingButton.hidden = mode !== "clock";
  sourceName.hidden = mode === "name";
  pause.hidden = mode === "name";
  updatePlaybackStatus();
  if (player && paused) (mode === "name" ? player.unlock() : player.context.suspend()).then(updatePlaybackStatus).catch(report);
  refresh(push);
  if (mode === "count" && ready && !paused && increment.value && increment.validity.valid) runner.start();
  if (mode === "clock" && ready && !paused && !playback) playCurrent().catch(report);
}
function readURL() {
  const query = new URL(window.location.href).searchParams;
  mode = modes.includes(query.get("mode")) ? query.get("mode") : "clock";
  type.value = query.get("type") || "";
  const index = query.get("index") || "0";
  field.value = /^[0-9]+$/.test(index) ? index : "0";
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
clockReadingButton.addEventListener("click", () => {
  time.hidden = !time.hidden;
  clockCount.hidden = !time.hidden;
  clockReadingButton.setAttribute("aria-label", time.hidden ? "Show date and time" : "Show count");
});
type.addEventListener("change", () => {
  if (mode === "name") {
    if (current) editor.load(current.truename);
    editor.prefix = type.value ? type.value.split(":").at(-1) + ": " : "";
  }
  activate(true);
});
sound.addEventListener("click", () => {
  muted = !muted;
  sound.setAttribute("aria-pressed", String(muted));
  player.setVolume(muted ? 0 : 1, 0.02);
  if (!muted && !(paused && mode !== "name") && clockResumeAt === null) player.unlock().then(updatePlaybackStatus).catch(report);
  updatePlaybackStatus();
});
pause.addEventListener("click", () => {
  paused = !paused;
  pause.setAttribute("aria-pressed", String(paused));
  pause.setAttribute("aria-label", paused ? "Play" : "Pause");
  pause.title = paused ? "Play" : "Pause";
  if (paused) {
    clockResumeAt = null;
    runner.pause();
    player?.context.suspend().catch(report);
  } else {
    if (mode === "clock") {
      version++;
      const now = Date.now();
      clockResumeAt = now + 1000 - now % 1000;
    } else if (mode === "count") {
      player?.unlock().then(updatePlaybackStatus).catch(report);
      if (runner.running) runner.resume();
      else if (increment.value && increment.validity.valid && /^[0-9]+$/.test(field.value)) runner.start();
    }
  }
  updatePlaybackStatus();
});
retain.addEventListener("change", () => { if (!retain.checked && !player?.playing) clearPlayback(); });
evolve.addEventListener("change", () => player?.setEvolution(evolve.checked));
color.addEventListener("input", () => score.style.setProperty("--playing-note-color", color.value));
for (const input of [field, increment]) {
  let accepted = input.value;
  input.addEventListener("beforeinput", (event) => { accepted = input.value; if (event.data && /[^0-9]/.test(event.data)) event.preventDefault(); });
  input.addEventListener("input", () => {
    if (/[^0-9]/.test(input.value)) input.value = accepted;
    accepted = input.value;
    increment.setCustomValidity(!increment.value || BigInt(increment.value) === 0n ? "Increment must be positive." : "");
    if (mode === "count") runner.stop();
    refresh();
    if (mode === "count" && !paused && increment.value && increment.validity.valid && /^[0-9]+$/.test(field.value)) runner.start();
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
for (const input of [scoreTop, scoreBottom, timeOnly, displayUTC]) input.addEventListener("change", () => {
  if (scoreTop.validity.valid) refresh();
});
for (const input of [document.querySelector("#tune-root"), document.querySelector("#tune-position")]) input.addEventListener("change", () => refresh());
window.addEventListener("popstate", readURL);
function tick() {
  if (mode === "clock" && ready && !paused) {
    const resuming = clockResumeAt !== null && Date.now() >= clockResumeAt;
    if (resuming) {
      clockResumeAt = null;
      player?.unlock().then(updatePlaybackStatus).catch(report);
    }
    const reading = clockReading(new Date(), timeOnly.checked, displayUTC.checked);
    refresh(false, reading);
    if (!playback && (resuming || clockNextSecond !== null && reading.second >= clockNextSecond)) {
      clockNextSecond = null;
      playCurrent().catch(report);
    }
  }
  setTimeout(tick, 1000 - Date.now() % 1000);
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
tick();

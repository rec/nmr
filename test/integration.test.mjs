import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import vm from "node:vm";
import { TruenameEditor } from "../nmr/web/truename-editor.mjs";
import { clockReading } from "../nmr/web/clock-time.mjs";
const source = fs.readFileSync(new URL("../nmr/web/app.js", import.meta.url), "utf8").replace(/^import .*;\n/gm, "");
const runnerSource = fs.readFileSync(new URL("../nmr/web/count-runner.mjs", import.meta.url), "utf8").replaceAll("export class", "class");
const flush = () => new Promise(setImmediate);

for (const [path, value, action, truename, index, nameLink, indexLink] of [
  ["/32342", "32342", "count", "be grip", "32342", "/be+grip", undefined],
  ["/nmr/the+three+film", "the three film", "recognize", "the three film", "123", undefined, "/nmr/123"],
  ["/nmr/date%3Aor+music", "date:or music", "recognize", "date:or music", "123", undefined, "/nmr/123"],
]) test(`the ${value} permalink shows a fixed object and plays only on request`, async () => {
  const address = `http://localhost${path}`;
  const app = page(address);
  app.sourceTruename = truename;
  await flush();
  assert.equal(app.url.href, address);
  assert.equal(app.element("#workspace h1").hidden, true);
  assert.equal(app.element("#source-name").textContent, truename);
  assert.equal(app.element("#permalink-index").textContent, index);
  assert.equal(app.element("#source-name").attributes.href, nameLink);
  assert.equal(app.element("#permalink-index").attributes.href, indexLink);
  assert.equal(app.element("#value-display").textContent, "text");
  assert.equal(app.element("#playing-score").textContent, truename);
  assert.deepEqual(app.calls.map((i) => i.action), [action, "preview_truename"]);
  assert.equal(app.calls[0].payload.value, value);
  assert.equal(app.player.plays, 0);
  assert.equal(app.timers.length, 0);
  assert.equal(app.highlights.length, 0);
  app.element("#play-tune").click();
  await flush();
  assert.equal(app.player.plays, 1);
  assert.equal(app.player.volume, 1);
  assert.equal(app.calls.length, 2, "Playing uses the displayed score's tune");
  app.player.finish();
  await flush();
  assert.equal(app.player.plays, 1);
  assert.equal(app.url.href, address);
});

for (const [kind, start, end, workerAction, payload, result] of [
  ["chess", "/nmr/chess%3Athe", "/nmr/chess%3Aof+and", "value_action",
    { type_name: "chess", value: "", scope: "chess", action: "move", move: "e2e4" },
    { truename: "chess:of and" }],
  ["go", "/nmr/42", "/nmr/43", "count_action",
    { value: "42", type_name: "", action: "move", move: "D4" },
    { index: "43" }],
]) test(`playing ${kind} on a permalink opens the next position without autoplay`, async () => {
  const origin = "http://localhost";
  const app = page(origin + start);
  app.object = { type: kind, value: kind === "chess" ? "" : "9x9:" };
  app.actionResult = result;
  await flush();
  const board = app.element("#value-display");
  assert.equal(board.textContent, kind);
  assert.equal(board.buttons[0].disabled, false);

  const move = { action: payload.action, move: payload.move };
  app.fail = workerAction;
  app.playMove(move);
  await flush();
  assert.equal(app.url.pathname, start);
  assert.equal(board.inert, false);

  app.fail = null;
  app.playMove(move);
  app.playMove(move);
  await flush();
  assert.equal(app.calls.filter((i) => i.action === workerAction).length, 2, "Only one request per position can be pending");
  const sent = app.calls.findLast((i) => i.action === workerAction).payload;
  assert.deepEqual({ ...sent }, payload);
  assert.equal(app.url.pathname, end);
  const lookup = app.calls.at(-2);
  assert.equal(lookup.action, kind === "chess" ? "recognize" : "count");
  assert.equal(lookup.payload.value, result.truename ?? result.index);
  assert.equal(board.inert, false);
  assert.equal(app.player.plays, 0);
});

test("the Clock score plays when clicked while transport is paused", async () => {
  const app = page("http://localhost/");
  await flush();
  app.element("#pause-toggle").click();
  app.element("#play-tune").click();
  await flush();
  assert.equal(app.player.plays, 1);
  assert.equal(app.player.volume, 1);
  assert.equal(app.element("#pause-toggle").attributes["aria-pressed"], "true");
  assert.equal(app.calls.filter((i) => i.action === "preview_truename").length, 1);
});
test("Back preserves a rejected name and a partial token", async () => {
  const app = page("http://localhost/?mode=name&value=the"); await flush();
  const bad = "http://localhost/?mode=name&value=the+the";
  app.load(bad); await flush();
  assert.equal(app.url.href, bad);
  assert.equal(app.element("#typed").textContent, "the the");
  assert.match(app.element("#message").textContent, /Invalid name/);
  assert.equal(app.element("#object-name-row").textContent, "");
  app.load("http://localhost/?mode=name&value=the+of&partial=1"); await flush();
  assert.equal(app.calls.filter(i => i.action === "recognize").at(-1).payload.value, "the");
  assert.equal(app.url.searchParams.get("partial"), "1");
});
function page(address = "http://localhost/?mode=count&index=42&inc=1", duration = 0.1, configuration = Promise.resolve({ types: { int: "Integer", cards: "Cards" }, words: ["the", "of", "and"] })) {
  let url = new URL(address);
  const elements = new Map();
  const element = (id) => {
    if (!elements.has(id)) elements.set(id, {
      value: id === "#count-increment" ? "1" : id === "#score-top" || id === "#score-bottom" ? "4" : id === "#playback-delay" ? "2" : id === "#replay-fade" ? "30" : "",
      checked: ["#retain-playback", "#evolve"].includes(id), textContent: "", dataset: {}, validity: { valid: true }, style: { setProperty() {} },
      attributes: {},
      classList: { toggle(name, active) { this[name] = active; }, contains(name) { return this[name] ?? false; } },
      addEventListener(event, fn) { this[event] = fn; }, setAttribute(name, value) { this.attributes[name] = String(value); },
      removeAttribute(name) { delete this.attributes[name]; },
      querySelector(selector) { return selector === ".value-text" ? null : element(id + " " + selector); },
      append() {}, querySelectorAll(selector) { return selector === "button:not(.play-score)" ? this.buttons ?? [] : []; }, replaceChildren() { this.textContent = ""; }, setCustomValidity(value) { this.validity.valid = !value; }, setPointerCapture(id) { this.capturedPointer = id; },
    });
    return elements.get(id);
  };
  const calls = [];
  const timers = [];
  const frames = new Map();
  const highlights = [];
  let nextFrame = 0;
  let now = 0;
  let wallTime = Date.now();
  class ClockDate extends Date {
    constructor(...args) { super(...(args.length ? args : [wallTime])); }
    static now() { return wallTime; }
  }
  const listeners = {};
  const players = [];
  let player;
  let hold;
  const app = { element, calls, timers, listeners, highlights, players,
    get player() { return player; },
    get url() { return url; },
    elapse(milliseconds) { wallTime += milliseconds; },
    frame(milliseconds) {
      now += milliseconds;
      const callbacks = [...frames.values()];
      frames.clear();
      for (const callback of callbacks) callback();
    },
    get date() { return new Date(wallTime); },
    tick() { timers.filter(i => i.name === "tick").at(-1).fn(); },
    switch(mode) { for (let i = 0; i < 3 && element("#workspace").dataset.mode !== mode; i++) element("#mode-toggle").click(); },
    hold(action) { hold = action; },
    load(address) { url = new URL(address); listeners.popstate(); },
  };
  vm.runInNewContext(runnerSource + "\n" + source, {
    document: { querySelector: element, querySelectorAll: () => [], createElement: () => ({}) },
    window: { location: { get href() { return url.href; } }, history: {
      replaceState(a, b, next) { if (app.rejectHistory) throw new Error("blocked"); url = new URL(next); }, pushState(a, b, next) { url = new URL(next, url); },
    }, addEventListener(event, fn) { listeners[event] = fn; } },
    URL, URLSearchParams, Date: ClockDate, console: { error(...args) { app.error = args[0]; } }, TruenameEditor, clockReading,
    ResizeObserver: class { observe() {} },
    requestAnimationFrame(fn) { frames.set(++nextFrame, fn); return nextFrame; },
    cancelAnimationFrame(id) { frames.delete(id); },
    presentation: { root: 53, bpm: 180, position: "middle" },
    configured: configuration,
    request(action, payload) {
      calls.push({ action, payload });
      if (app.fail === action) return Promise.reject(new Error("preview failed"));
      const result = action === "preview_truename" ? { playback: [{ onset: 0, duration }], score: { value: payload.value } }
        : action.endsWith("_action") ? app.actionResult
        : { index: action === "recognize" || payload.source_type ? "123" : payload.value, truename: app.sourceTruename ?? "the", browsed: app.object ?? { type: "int", value: "42", truename: app.browsedName ?? "and" }, display: { kind: app.object?.type ?? "text", value: app.object?.value } };
      if (hold === action) return new Promise((resolve) => { app.release = () => resolve(result); });
      return Promise.resolve(result);
    },
    ValueDisplay: class {
      constructor(container, onAction, onChord) {
        this.container = container;
        app.playMove = onAction;
        app.clickChord = onChord;
      }
      clear() { this.container.textContent = ""; this.container.inert = false; this.container.buttons = []; }
      show(value) {
        this.clear();
        this.container.textContent = value?.kind || "";
        if (["chess", "go", "cards"].includes(value?.kind)) this.container.buttons = [{ disabled: false }];
      }
    },
    TunePlayer: class {
      constructor(onEnded = () => {}) { player ??= this; players.push(this); this.onEnded = onEnded; this.plays = 0; this.playing = false; this.context = { state: "suspended", suspend() { this.state = "suspended"; return Promise.resolve(); } }; }
      unlock() { this.context.state = "running"; return Promise.resolve(); }
      setVolume(value) { this.volume = value; }
      setEvolution(value) { this.evolving = value; }
      play(events, options) { this.onEnded(); this.playing = true; this.plays++; this.events = events; this.held = options?.held; }
      release() { this.released = true; }
      finish() { this.playing = false; this.onEnded(); }
      stop(fade = 0) { this.fade = fade; this.finish(); }
    },
    drawScore(container, value) { container.textContent = value.value; },
    highlightScore(container, seconds) { highlights.push(seconds); },
    performance: { now: () => now },
    setTimeout(fn, delay) {
      if (this !== undefined && !this.document) throw new TypeError("Illegal invocation");
      timers.push({ name: fn.name, fn() { now += delay; fn(); }, delay });
      return timers.length;
    },
    clearTimeout(id) {
      if (this !== undefined && !this.document) throw new TypeError("Illegal invocation");
      if (id) timers[id - 1].canceled = true;
    },
  });
  return app;
}

test("replaying a tune uses the configurable fade on the previous playback", async () => {
  const app = page("http://localhost/?mode=clock");
  await app.player.unlock();
  await flush();
  const click = () => app.element("#play-tune").click();
  await click(); await flush();
  assert.equal(app.player.fade, 0.03);
  assert.equal(app.player.plays, 2);

  const fade = app.element("#replay-fade");
  for (const milliseconds of [75, 0]) {
    fade.value = String(milliseconds);
    fade.change();
    await click(); await flush();
    assert.equal(app.player.fade, milliseconds / 1000);
    assert.equal(app.player.playing, true);
  }
});

test("pressing the Clock chord plays it independently until the matching release", async () => {
  const app = page("http://localhost/?mode=clock");
  app.object = { type: "chord", value: "C4 E4" };
  await app.player.unlock();
  await flush();
  assert.equal(app.player.playing, true);
  const score = app.element("#playing-score").textContent;
  const events = [
    { pitch: 60, onset: 0, duration: 1 / 3, gain: 0.5 },
    { pitch: 64, onset: 0, duration: 1 / 3, gain: 0.5 },
  ];

  const displayedChord = { value: app.object.value, playback: events };
  const chordHighlighted = () => app.element("#value-display").classList.contains("playing-chord");
  app.clickChord(displayedChord, { type: "pointerdown", pointerId: 7, button: 0 });
  await flush();
  const [tune, chord] = app.players;
  assert.equal(chord.events, events);
  assert.equal(chord.playing, true);
  assert.equal(chord.held, true);
  assert.equal(chord.released, undefined);
  assert.equal(chordHighlighted(), true);
  assert.equal(app.element("#workspace").capturedPointer, 7);
  assert.equal(tune.playing, true);
  assert.equal(tune.plays, 1);
  assert.equal(app.element("#playing-score").textContent, score);
  app.listeners.pointerup({ type: "pointerup", pointerId: 8 });
  assert.equal(chord.released, undefined);
  app.listeners.pointerup({ type: "pointerup", pointerId: 7 });
  assert.equal(chord.released, true);
  app.clickChord(displayedChord, { type: "click", detail: 1 });
  assert.equal(chord.plays, 1);
  assert.equal(chordHighlighted(), true, "Releasing the button does not end the minimum beat");

  app.object = { type: "chord", value: "C4 G4" };
  app.tick(); await flush();
  assert.equal(chordHighlighted(), false, "A new reading has a different chord");
  app.object = { type: "chord", value: "C4 E4" };
  app.tick(); await flush();
  assert.equal(chordHighlighted(), true);

  chord.finish();
  await flush();
  assert.equal(chordHighlighted(), false);
  assert.equal(tune.playing, true);
  assert.equal(app.element("#playback-status").textContent, "Playing");
});

test("the one-second timer only runs in an active Clock", async () => {
  const app = page("http://localhost/?mode=name"); await flush();
  const clocks = () => app.timers.filter(i => i.name === "tick" && !i.canceled);
  assert.equal(clocks().length, 0);
  app.switch("clock"); await flush();
  assert.equal(clocks().length, 1);
  app.element("#pause-toggle").click();
  assert.equal(clocks().length, 0);
  app.element("#pause-toggle").click();
  assert.equal(clocks().length, 1);
  app.switch("count"); await flush();
  assert.equal(clocks().length, 0);
});

test("slow Clock coalesces ticks, displays completed work and survives blocked history", async () => {
  const app = page("http://localhost/?mode=clock");
  app.hold("count");
  app.rejectHistory = true;
  await flush();
  for (let i = 0; i < 6; i++) { app.elapse(1200); app.tick(); await flush(); }
  const counts = () => app.calls.filter(i => i.action === "count");
  assert.equal(counts().length, 1);
  app.release(); await flush();
  assert.equal(app.element("#count-value").value, "123");
  assert.equal(counts().length, 2);
  assert.equal(counts()[1].payload.source_value, clockReading(app.date).value);
  assert.ok(app.calls.some(i => i.action === "preview_truename"));
  app.element("#type").value = "cards";
  app.element("#type").change();
  app.hold(null);
  app.release(); await flush();
  assert.equal(counts().at(-1).payload.type_name, "cards");
  app.tick(); await flush();
  assert.equal(counts().length, 4);
});

test("skip ends a long silent tune once and a failed preview cannot stop Count", async () => {
  const app = page(undefined, 86400); await flush();
  const stale = app.timers.find(i => i.name === "finish");
  app.element("#skip-phrase").click(); await flush();
  stale.fn(); await flush();
  assert.equal(app.timers.filter(i => i.delay === 2000).length, 1);
  app.fail = "preview_truename";
  app.timers.at(-1).fn(); await flush();
  assert.equal(app.element("#count-value").value, "43");
  app.fail = null;
  app.timers.at(-1).fn(); await flush();
  assert.equal(app.element("#count-value").value, "44");
  assert.equal(app.timers.at(-1).delay, (86400 + 0.05) * 1000);
});

test("a Clock type change keeps the delay after the current tune", async () => {
  const app = page("http://localhost/?mode=clock"); await flush();
  app.element("#skip-phrase").click(); await flush();
  app.element("#type").value = "int";
  app.element("#type").change(); await flush();
  const previews = () => app.calls.filter(i => i.action === "preview_truename").length;
  assert.equal(previews(), 1);
  app.elapse(3000); app.tick(); await flush();
  assert.equal(previews(), 2);
});
for (const mode of ["clock", "count"]) test(`Chord playback uses the expected projection in ${mode}`, async () => {
  const app = page(`http://localhost/?mode=${mode}&type=play%3Amusic%3Achord`);
  app.sourceTruename = "chord:the";
  await flush();
  const preview = app.calls.filter(i => i.action === "preview_truename").at(-1);
  assert.equal(preview.payload.value, "chord:the");
  assert.equal(preview.payload.absolute, false);
  assert.equal(preview.payload.melody, mode === "clock");
});

test("Type changes preserve the exact count and pending requests cannot start stale music", async () => {
  const app = page("http://localhost/?mode=count&index=123456789012345678901234567890");
  app.hold("preview_truename");
  await flush();
  app.element("#type").value = "cards";
  app.element("#type").change();
  app.release();
  await flush();
  assert.equal(app.player.plays, 0);
  assert.equal(app.element("#count-value").value, "123456789012345678901234567890");
  assert.equal(app.calls.filter((i) => i.action === "count").at(-1).payload.type_name, "cards");
});
test("mode changes let audio finish and retain or clear its snapshot according to Settings", async () => {
  const app = page("http://localhost/?mode=name"); await flush();
  app.element("#sound-toggle").click();
  app.switch("count"); await flush();
  assert.equal(app.player.plays, 1);
  const name = app.element("#playing-name").textContent;
  assert.equal(app.element("#object-name-row").textContent, "Object name · and");
  assert.equal(app.element("#playback-status").textContent, "Playing");
  app.switch("clock"); await flush();
  assert.equal(app.player.playing, true);
  assert.equal(app.element("#playing-name").textContent, name);
  assert.equal(app.calls.at(-1).payload.source_type, "datetime");
  app.switch("name"); await flush();
  app.player.finish(); await flush();
  assert.equal(app.element("#playback-status").textContent, "Last played");
  assert.equal(app.element("#playing-name").textContent, name);
  app.element("#retain-playback").checked = false;
  app.element("#retain-playback").change();
  assert.equal(app.element("#playing-name").textContent, "");
});
test("Count resumes on return without overlapping the finishing tune", async () => {
  const app = page("http://localhost/?mode=name"); await flush();
  app.element("#sound-toggle").click();
  app.switch("count"); await flush();
  app.switch("name"); await flush();
  app.switch("count"); await flush();
  assert.equal(app.player.plays, 1);
  app.player.finish(); await flush();
  assert.ok(app.timers.some((i) => i.delay === 2000));
});
test("Name accepts truenames and Back restores mode, type and exact index", async () => {
  const app = page("http://localhost/?mode=name&type=int&edit=truename&value=the"); await flush();
  assert.equal(app.element("#typed").textContent.trim(), "the");
  const recognition = app.calls.find((i) => i.action === "recognize");
  assert.equal(recognition.payload.mode, "truename");
  assert.equal(recognition.payload.type_name, "int");
  app.element("#type").value = "play:game:cards";
  app.element("#type").change(); await flush();
  assert.equal(app.element("#typed").textContent.trim(), "the");
  assert.equal(app.calls.filter(i => i.action === "recognize").at(-1).payload.value, "cards: the");
  assert.equal(app.url.searchParams.get("value").trim(), "cards: the");
  app.load("http://localhost/?mode=count&type=cards&index=999999999999999999999&inc=7"); await flush();
  assert.equal(app.element("#count-value").value, "999999999999999999999");
  assert.equal(app.element("#count-increment").value, "7");
  assert.equal(app.element("#mode-toggle").textContent, "Count");
  assert.equal(app.element("#source-name").textContent, "the");
});

test("Count advances before audio is unlocked and mute only changes the volume", async () => {
  const app = page(); await flush();
  assert.ifError(app.error);
  assert.equal(app.player.volume, 0);
  assert.equal(app.player.evolving, true);
  app.element("#evolve").checked = false;
  app.element("#evolve").change();
  assert.equal(app.player.evolving, false);
  assert.equal(app.player.volume, 0);
  assert.equal(app.player.plays, 0);
  app.timers.find((i) => Math.abs(i.delay - 150) < 1).fn(); await flush();
  app.timers.find((i) => i.delay === 2000).fn(); await flush();
  assert.equal(app.element("#count-value").value, "43");
  app.element("#sound-toggle").click();
  assert.equal(app.player.volume, 1);
  assert.equal(app.element("#sound-toggle").attributes["aria-pressed"], "false");
  app.element("#sound-toggle").click();
  assert.equal(app.player.volume, 0);
  assert.equal(app.element("#sound-toggle").attributes["aria-pressed"], "true");
  assert.equal(app.element("#count-value").value, "43");
});

test("muted Count waits for a long tune without overflowing browser timers", async () => {
  const duration = 40 * 24 * 60 * 60;
  const app = page(undefined, duration); await flush();
  const first = app.timers.find((i) => i.delay === 2147483647);
  assert.ok(first);
  first.fn(); await flush();
  assert.equal(app.element("#count-value").value, "42");
  assert.equal(app.timers.some((i) => i.delay === 2000), false);
  const remainder = app.timers.at(-1);
  assert.equal(remainder.delay, (duration + 0.05) * 1000 - first.delay);
  remainder.fn(); await flush();
  app.timers.find((i) => i.delay === 2000).fn(); await flush();
  assert.equal(app.element("#count-value").value, "43");
  assert.ok(app.timers.every((i) => i.delay <= 2147483647));
});

test("entering Clock defaults to All types and keeps its index for Count", async () => {
  const app = page("http://localhost/?mode=count&type=int"); await flush();
  app.switch("clock"); await flush();
  assert.equal(app.element("#type").value, "");
  assert.equal(app.calls.filter((i) => i.action === "count").at(-1).payload.type_name, "");
  assert.equal(app.element("#count-value").hidden, true);
  assert.equal(app.element("#clock-time").hidden, false);
  assert.equal(app.element("#count-value").value, "123");
  assert.match(app.element("#clock-date").textContent, /^\d{4}-\d{2}-\d{2}$/);
  assert.match(app.element("#clock-hours").textContent, /^\d{2}:\d{2}:\d{2}$/);
  app.element("#type").value = "cards";
  app.element("#type").change(); await flush();
  assert.equal(app.calls.filter((i) => i.action === "count").at(-1).payload.type_name, "cards");
  app.switch("count"); await flush();
  assert.equal(app.element("#count-value").hidden, false);
  assert.equal(app.element("#count-value").value, "123");
  assert.equal(app.element("#source-name").attributes.href, undefined);
});

for (const [path, base] of [["/", "/"], ["/nmr", "/nmr/"]]) {
  test(`Clock links to the current truename from ${path}`, async () => {
    const app = page(`http://localhost${path}?mode=clock`);
    app.sourceTruename = "the three film";
    await flush();
    const name = app.element("#source-name");
    assert.equal(name.attributes.href, base + "the+three+film");
    app.sourceTruename = "date:or music";
    app.tick(); await flush();
    assert.equal(name.textContent, "date:or music");
    assert.equal(name.attributes.href, base + "date%3Aor+music");
    app.element("#type").value = "real:time:date";
    app.element("#type").change(); await flush();
    assert.equal(name.textContent, "or music");
    assert.equal(name.attributes.href, base + "date%3Aor+music");
  });
}

test("Count shows the source truename and labels only a different object name", async () => {
  const app = page("http://localhost/?mode=count");
  app.browsedName = "the";
  await flush();
  assert.equal(app.element("#source-name").textContent, "the");
  assert.equal(app.element("#object-name-row").textContent, "");

  app.browsedName = "and";
  app.sourceTruename = "cards:the";
  app.element("#type").value = "cards";
  app.element("#type").change(); await flush();
  assert.equal(app.element("#source-name").textContent, "the");
  assert.equal(app.element("#object-name-row").textContent, "Object name · and");
});

test("Clock shows the source truename and score without the other name or status fields", async () => {
  const app = page("http://localhost/?mode=clock");
  app.browsedName = "the";
  await flush();
  assert.equal(app.element("#source-name").textContent, "the");
  app.browsedName = "and";
  app.tick(); await flush();
  assert.equal(app.element("#source-name").textContent, "the");
  assert.equal(app.element("#playing-score").textContent, "the");
  for (const field of ["#object-name-row", "#playing-name", "#playback-status"]) {
    assert.equal(app.element(field).hidden, true);
  }
});

test("the muted Clock highlights notes before audio unlock and freezes the highlight when paused", async () => {
  const app = page("http://localhost/?mode=clock", 1); await flush();
  assert.equal(app.player.context.state, "suspended");
  app.frame(250);
  assert.equal(app.highlights.at(-1), 0.2);
  app.element("#pause-toggle").click();
  app.frame(200);
  assert.equal(app.highlights.at(-1), 0.2);
  app.element("#pause-toggle").click();
  app.elapse(1000);
  app.tick(); await flush();
  app.frame(200);
  assert.equal(app.highlights.at(-1), 0.4);
  app.element("#skip-phrase").click(); await flush();
  assert.equal(app.highlights.at(-1), null);
});

test("a pending or failed clock tick retains the complete previous reading", async () => {
  const app = page("http://localhost/?mode=clock"); await flush();
  const snapshot = () => [
    app.element("#count-value").value,
    ...["#clock-date", "#clock-hours", "#source-name", "#value-display"].map((i) => app.element(i).textContent),
  ];
  const before = snapshot();
  assert.equal(before.at(-1), "text");
  app.hold("count");
  app.elapse(1000);
  app.timers.find((i) => i.delay <= 1000).fn(); await flush();
  assert.deepEqual(snapshot(), before);
  app.release(); await flush();
  assert.equal(app.element("#value-display").textContent, "text");
  const completed = snapshot();
  assert.notDeepEqual(completed, before);
  app.fail = "count";
  app.elapse(1000);
  app.tick(); await flush();
  assert.deepEqual(snapshot(), completed);
  assert.match(app.element("#message").textContent, /failed/);
});

test("pause freezes Count, preserves mute and resumes at its next number", async () => {
  const app = page(); await flush();
  assert.ifError(app.error);
  const pause = app.element("#pause-toggle");
  assert.equal(pause.hidden, false);
  pause.click(); await flush();
  assert.equal(pause.attributes["aria-pressed"], "true");
  assert.equal(app.player.context.state, "suspended");
  const canceled = app.timers.find(i => Math.abs(i.delay - 150) < 1);
  assert.equal(canceled.canceled, true);
  canceled.fn(); await flush();
  assert.ok(!app.timers.some(i => i.delay === 2000));
  assert.equal(app.element("#count-value").value, "42");
  app.element("#sound-toggle").click();
  assert.equal(app.player.context.state, "suspended", "Unmuting cannot resume transport");
  app.element("#sound-toggle").click();
  pause.click(); await flush();
  app.timers.filter(i => Math.abs(i.delay - 150) < 1).at(-1).fn(); await flush();
  app.timers.find(i => i.delay === 2000).fn(); await flush();
  assert.equal(app.element("#count-value").value, "43");
  assert.equal(app.player.volume, 0);
  assert.equal(app.player.context.state, "running");
});

test("Clock freezes pending and periodic updates and catches up on resume", async () => {
  const app = page("http://localhost/?mode=clock"); await flush();
  const fields = ["#clock-date", "#clock-hours", "#source-name"];
  const snapshot = fields.map(i => app.element(i).textContent);
  app.hold("count");
  app.timers.find(i => i.delay <= 1000).fn(); await flush();
  app.element("#pause-toggle").click();
  const requests = app.calls.length;
  app.release(); await flush();
  app.elapse(60000);
  app.tick(); await flush();
  assert.equal(app.calls.length, requests);
  assert.deepEqual(fields.map(i => app.element(i).textContent), snapshot);
  app.hold(null);
  app.element("#pause-toggle").click(); await flush();
  assert.equal(app.calls.length, requests);
  assert.equal(app.player.context.state, "suspended");
  app.elapse(1000 - app.date.getTime() % 1000);
  app.tick(); await flush();
  assert.ok(app.calls.length > requests);
  assert.equal(app.calls.filter(i => i.action === "count").at(-1).payload.source_type, "datetime");
  assert.equal(app.calls.filter(i => i.action === "count").at(-1).payload.source_value, clockReading(app.date, false, false).value);
  assert.equal(app.player.context.state, "running");
});

for (const milliseconds of [0, 1, 500, 999]) test(`Clock resumes on the next second when Play is clicked at ${milliseconds}ms`, async () => {
  const app = page("http://localhost/?mode=clock"); await flush();
  app.element("#pause-toggle").click();
  const before = app.element("#clock-hours").textContent;
  app.elapse(5000 - app.date.getTime() % 1000 + milliseconds);
  const start = app.date.getTime();
  const calls = app.calls.length;
  app.element("#pause-toggle").click(); await flush();
  app.element("#sound-toggle").click();
  assert.equal(app.player.context.state, "suspended");
  assert.equal(app.calls.length, calls);
  assert.equal(app.element("#clock-hours").textContent, before);
  app.elapse(999 - milliseconds);
  app.tick(); await flush();
  assert.equal(app.calls.length, calls, "No update just before the boundary");
  app.elapse(1);
  app.tick(); await flush();
  assert.equal(app.player.context.state, "running");
  const reading = app.calls.filter(i => i.action === "count").at(-1);
  assert.equal(reading.payload.source_value, clockReading(new Date(start + 1000 - milliseconds)).value);
});

test("pausing again cancels a Clock restart waiting for the next second", async () => {
  const app = page("http://localhost/?mode=clock"); await flush();
  app.element("#pause-toggle").click();
  app.element("#pause-toggle").click();
  app.element("#pause-toggle").click();
  const calls = app.calls.length;
  app.elapse(2000);
  app.tick(); await flush();
  assert.equal(app.calls.length, calls);
  assert.equal(app.player.context.state, "suspended");
});

for (const mode of ["name", "count"]) test(`switching to ${mode} cancels a pending Clock resume without leaving audio suspended`, async () => {
  const app = page("http://localhost/?mode=clock"); await flush();
  app.element("#pause-toggle").click();
  app.element("#pause-toggle").click();
  assert.equal(app.player.context.state, "suspended");
  app.switch(mode); await flush();
  assert.equal(app.player.context.state, "running");
  assert.equal(app.element("#workspace").dataset.mode, mode);
  assert.equal(app.player.volume, 0, "Changing mode preserves mute");
});

test("pause is hidden in Name and retained when returning to Count or Clock", async () => {
  const app = page(); await flush();
  app.element("#pause-toggle").click();
  app.switch("name"); await flush();
  assert.equal(app.element("#pause-toggle").hidden, true);
  assert.equal(app.player.context.state, "running");
  app.switch("clock"); await flush();
  assert.equal(app.element("#pause-toggle").hidden, false);
  assert.equal(app.element("#pause-toggle").attributes["aria-pressed"], "true");
  assert.equal(app.player.context.state, "suspended");
  app.switch("count"); await flush();
  assert.ok(!app.timers.some(i => i.name === "tick" && !i.canceled));
  assert.equal(app.element("#count-value").value, "123");
});

for (const mode of ["clock", "count", "name"]) test(`${mode} URL applies its layout before runtime configuration`, async () => {
  let configure;
  const configuration = new Promise(resolve => { configure = resolve; });
  const address = `http://localhost/?mode=${mode}&type=int&index=42&inc=7&value=the`;
  const app = page(address, 0.1, configuration);
  assert.equal(app.element("#mode-toggle").textContent, mode[0].toUpperCase() + mode.slice(1));
  assert.equal(app.element("#workspace").dataset.mode, mode);
  assert.equal(app.element("#name-editor").hidden, mode !== "name");
  assert.equal(app.element("#count-value").hidden, mode !== "count");
  assert.equal(app.element("#clock-time").hidden, mode !== "clock");
  assert.equal(app.element("#pause-toggle").hidden, mode === "name");
  await flush();
  assert.equal(app.url.href, address, "Startup must preserve values until options and editor exist");
  assert.equal(app.calls.length, 0, "No codec requests before configuration");
  configure({ types: { int: "Integer" }, words: ["the", "of", "and"] });
  await flush();
  assert.equal(app.element("#type").value, "int");
  assert.equal(app.element("#count-increment").value, "7");
  if (mode === "name") assert.equal(app.element("#typed").textContent.trim(), "the");
  assert.ok(app.calls.length > 0);
});

for (const seconds of [0, 0.627, 2.5]) test(`Clock finishes a tune, waits ${seconds}s, then selects the next whole second`, async () => {
  const app = page("http://localhost/?mode=clock", 10);
  app.elapse(250 - app.date.getMilliseconds());
  app.element("#playback-delay").value = String(seconds);
  app.element("#playback-delay").change();
  await flush();
  const previews = () => app.calls.filter(i => i.action === "preview_truename").length;
  assert.equal(previews(), 1, "First tune starts without waiting for a boundary");
  for (let i = 0; i < 3; i++) { app.elapse(1000); app.tick(); await flush(); }
  assert.equal(previews(), 1, "Second ticks cannot interrupt a long tune");
  app.elapse(123);
  app.timers.find(i => i.name === "finish").fn(); await flush();
  const next = Math.floor((app.date.getTime() + seconds * 1000) / 1000) * 1000 + 1000;
  app.elapse(next - 1 - app.date.getTime());
  app.tick(); await flush();
  assert.equal(previews(), 1, "No playback before the next new second after the delay");
  app.elapse(1);
  app.tick(); await flush();
  assert.equal(previews(), 2);
  assert.equal(app.calls.filter(i => i.action === "count").at(-1).payload.source_value, clockReading(new Date(next)).value);
});

test("Count uses the same configurable delay after completion", async () => {
  const app = page(); await flush();
  app.element("#playback-delay").value = "3.5";
  app.element("#playback-delay").change();
  app.timers.find(i => i.name === "finish").fn(); await flush();
  assert.ok(app.timers.some(i => i.delay === 3500));
  assert.equal(app.element("#count-value").value, "42");
  app.timers.find(i => i.delay === 3500).fn(); await flush();
  assert.equal(app.element("#count-value").value, "43");
});

test("entering Clock lets an existing tune finish before the shared delay", async () => {
  const app = page(); await flush();
  app.switch("clock"); await flush();
  assert.equal(app.calls.filter(i => i.action === "preview_truename").length, 1);
  app.timers.find(i => i.name === "finish").fn(); await flush();
  app.elapse(3000);
  app.tick(); await flush();
  assert.equal(app.calls.filter(i => i.action === "preview_truename").length, 2);
});

test("A bare URL starts in Clock and the title cycles through Count, Name, and Clock", async () => {
  const app = page("http://localhost/");
  assert.equal(app.element("#mode-toggle").textContent, "Clock");
  assert.equal(app.element("#clock-time").hidden, false);
  await flush();
  for (const mode of ["count", "name", "clock"]) {
    if (mode === "name") {
      app.element("#pause-toggle").click();
      await flush();
      assert.equal(app.element("#playback-status").textContent, "Paused");
    }
    app.element("#mode-toggle").click();
    await flush();
    assert.equal(app.element("#workspace").dataset.mode, mode);
    assert.equal(app.url.searchParams.get("mode"), mode);
    assert.equal(app.element("#pause-toggle").hidden, mode === "name");
  }
  app.listeners.popstate();
  assert.equal(app.element("#mode-toggle").textContent, "Clock");
});

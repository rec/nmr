import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";
import vm from "node:vm";

test("all views share F3 and middle defaults and can select each root note", () => {
  const source = fs.readFileSync(new URL("../nmr/web/presentation.mjs", import.meta.url), "utf8").replace("export const", "const");
  const root = {
    addEventListener(event, callback) { this[event] = callback; },
  };
  const context = { document: { querySelector: () => root } };
  vm.runInNewContext(source + "\nglobalThis.settings = presentation;", context);
  assert.equal(context.settings.root, 53);
  assert.equal(context.settings.position, "middle");
  for (let note = 48; note < 60; note++) {
    root.value = String(note);
    root.change();
    assert.equal(context.settings.root, note);
  }
  assert.equal(context.settings.bpm, 180);
});

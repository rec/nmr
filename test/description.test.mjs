import test from "node:test";
import assert from "node:assert/strict";
import { describeObject } from "../nmr/web/description.mjs";

test("string descriptions preserve whitespace and quote their contents", () => {
  assert.equal(describeObject({type: "string", value: "two, words"}), '"two, words"');
  assert.equal(describeObject({type: "string", value: ""}), '""');
  assert.equal(describeObject({type: "string", value: ' "42" '}), '" \\"42\\" "');
});

test("other scalar descriptions retain their existing formatting", () => {
  assert.equal(describeObject({type: "string", value: "Tom"}), '"Tom"');
  assert.equal(describeObject({type: "chess", value: ""}), '');
  assert.equal(describeObject({type: "frac", value: "-1/2"}), '-1/2');
  assert.equal(describeObject({type: "time", value: "12:34:00"}), '12:34:00');
});

test("UUID, ISBN, UPC, and semantic version descriptions identify the type", () => {
  const uuid = "00000000-0000-0000-0000-000000000123";
  assert.equal(describeObject({type: "uuid", value: uuid}), `uuid:${uuid}`);
  assert.equal(describeObject({type: "isbn", value: "0000000000"}), "isbn:0000000000");
  assert.equal(describeObject({type: "upc", value: "000000000000"}), "upc:000000000000");
  assert.equal(describeObject({type: "semver", value: "1.2.3-rc.1"}), "v1.2.3-rc.1");
});

test("IP descriptions show plain addresses with all eight IPv6 segments", () => {
  for (const [value, expected] of [
    ["192.0.2.1", "192.0.2.1"],
    ["::", "0:0:0:0:0:0:0:0"],
    ["::1", "0:0:0:0:0:0:0:1"],
    ["2001:db8::", "2001:db8:0:0:0:0:0:0"],
    ["2001:db8::1", "2001:db8:0:0:0:0:0:1"],
    ["::ffff:192.0.2.1", "0:0:0:0:0:ffff:c000:201"],
    ["2001:db8:1:2:3:4:5:6", "2001:db8:1:2:3:4:5:6"],
  ]) {
    assert.equal(describeObject({type: "ip", value}), expected);
  }
});

import assert from "node:assert/strict";
import { test } from "node:test";

import { fontSizeToFit } from "../../src/agentboard/web/terminal-fit.js";

test("a big window gets the biggest letter, within the limit", () => {
  assert.equal(fontSizeToFit({ columns: 80, rows: 24, width: 3000, height: 2000 }), 22);
});

test("a tiny window never gets a letter too small to read", () => {
  assert.equal(fontSizeToFit({ columns: 200, rows: 60, width: 400, height: 200 }), 11);
});

test("the width decides when the session is wide", () => {
  const size = fontSizeToFit({ columns: 160, rows: 10, width: 1600, height: 2000 });

  assert.equal(size, Math.floor(1600 / (160 * 0.62)));
});

test("the height decides when the session is tall", () => {
  const size = fontSizeToFit({ columns: 40, rows: 60, width: 3000, height: 900 });

  assert.equal(size, Math.floor(900 / (60 * 1.25)));
});

test("the result is a whole number", () => {
  assert.ok(Number.isInteger(fontSizeToFit({ columns: 97, rows: 31, width: 1111, height: 777 })));
});

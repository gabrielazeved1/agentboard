import assert from "node:assert/strict";
import { test } from "node:test";

import { loadSavedColors, saveColors } from "../../src/cidadolandia/web/colors.js";

const KEY = "cidadolandia.cores";

function fakeStorage(initial = {}) {
  const data = new Map(Object.entries(initial));
  const calls = { getItem: [], setItem: [] };
  return {
    data,
    calls,
    getItem(key) {
      calls.getItem.push(key);
      return data.has(key) ? data.get(key) : null;
    },
    setItem(key, value) {
      calls.setItem.push([key, value]);
      data.set(key, value);
    },
  };
}

test("loadSavedColors reads back what saveColors wrote", () => {
  const storage = fakeStorage();
  const colors = new Map([["api", 3], ["site", 11], ["açaí", 0]]);

  assert.equal(saveColors(storage, colors), true);

  assert.deepEqual([...loadSavedColors(storage)], [...colors]);
});

test("loadSavedColors returns an empty map when the storage is null", () => {
  assert.deepEqual([...loadSavedColors(null)], []);
});

test("loadSavedColors returns an empty map when getItem throws", () => {
  const storage = {
    getItem() {
      throw new Error("bloqueado");
    },
  };

  assert.deepEqual([...loadSavedColors(storage)], []);
});

for (const [description, value] of [
  ["a missing value", null],
  ["bad JSON", "{"],
  ["a list", "[1,2]"],
  ["a text", '"api"'],
  ["a number", "7"],
  ["null", "null"],
]) {
  test(`loadSavedColors returns an empty map for ${description}`, () => {
    const storage = fakeStorage(value === null ? {} : { [KEY]: value });

    assert.deepEqual([...loadSavedColors(storage)], []);
  });
}

test("loadSavedColors drops entries whose index is not a whole number from 0 to 11", () => {
  const stored = { api: 3, site: 12, docs: -1, outro: 2.5, texto: "4", nulo: null, ok: 0 };
  const storage = fakeStorage({ [KEY]: JSON.stringify(stored) });

  assert.deepEqual([...loadSavedColors(storage)], [["api", 3], ["ok", 0]]);
});

test("loadSavedColors keeps a project called __proto__ as an ordinary name", () => {
  const storage = fakeStorage({ [KEY]: '{"__proto__": 4}' });

  assert.deepEqual([...loadSavedColors(storage)], [["__proto__", 4]]);
});

test("saveColors returns false and does not throw when setItem throws", () => {
  const storage = {
    setItem() {
      throw new Error("cheio");
    },
  };

  assert.equal(saveColors(storage, new Map([["api", 1]])), false);
});

test("saveColors returns false when there is no storage", () => {
  assert.equal(saveColors(null, new Map([["api", 1]])), false);
});

test("saveColors writes one key and only names with numbers", () => {
  const storage = fakeStorage();

  saveColors(storage, new Map([["api", 3], ["site", 4]]));

  assert.equal(storage.calls.setItem.length, 1);
  const [key, value] = storage.calls.setItem[0];
  assert.equal(key, KEY);
  assert.deepEqual(JSON.parse(value), { api: 3, site: 4 });
  assert.deepEqual([...storage.data.keys()], [KEY]);
});

test("loadSavedColors reads only the one key", () => {
  const storage = fakeStorage({ [KEY]: "{}" });

  loadSavedColors(storage);

  assert.deepEqual(storage.calls.getItem, [KEY]);
});

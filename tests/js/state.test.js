import assert from "node:assert/strict";
import { test } from "node:test";

import { nextConnection, parseSnapshot, planUpdate } from "../../src/cidadolandia/web/state.js";

const api = { name: "api", state: "working", label: "trabalhando" };
const site = { name: "site", state: "stopped", label: "parado" };

test("parseSnapshot returns the list of a valid snapshot", () => {
  assert.deepEqual(parseSnapshot({ projects: [api, site] }), [api, site]);
});

test("parseSnapshot accepts an empty list", () => {
  assert.deepEqual(parseSnapshot({ projects: [] }), []);
});

test("parseSnapshot ignores extra fields in the items", () => {
  const received = parseSnapshot({ projects: [{ ...api, extra: "x" }] });

  assert.deepEqual(received, [api]);
});

for (const [description, body] of [
  ["null", null],
  ["a list", []],
  ["a text", "texto"],
  ["an object without projects", {}],
  ["projects that is not a list", { projects: "api" }],
  ["an item that is not an object", { projects: ["api"] }],
  ["an item without name", { projects: [{ state: "working", label: "trabalhando" }] }],
  ["an item without state", { projects: [{ name: "api", label: "trabalhando" }] }],
  ["an item without label", { projects: [{ name: "api", state: "working" }] }],
  ["an item with name that is not text", { projects: [{ ...api, name: 1 }] }],
  ["an item with state that is not text", { projects: [{ ...api, state: 1 }] }],
  ["an item with label that is not text", { projects: [{ ...api, label: null }] }],
]) {
  test(`parseSnapshot throws for ${description}`, () => {
    assert.throws(() => parseSnapshot(body));
  });
}

test("planUpdate creates every block when nothing is shown", () => {
  const plan = planUpdate([], [api, site]);

  assert.deepEqual(plan.create, [api, site]);
  assert.deepEqual(plan.update, []);
  assert.deepEqual(plan.remove, []);
  assert.deepEqual(plan.order, ["api", "site"]);
});

test("planUpdate does not touch blocks that are the same as the ones shown", () => {
  const plan = planUpdate([api, site], [api, site]);

  assert.deepEqual(plan.create, []);
  assert.deepEqual(plan.update, []);
  assert.deepEqual(plan.remove, []);
});

test("planUpdate updates only the block whose state changed", () => {
  const waiting = { name: "api", state: "waiting", label: "esperando você" };

  const plan = planUpdate([api, site], [waiting, site]);

  assert.deepEqual(plan.update, [waiting]);
  assert.deepEqual(plan.create, []);
  assert.deepEqual(plan.order, ["api", "site"]);
});

test("planUpdate updates a block whose label alone changed", () => {
  const relabeled = { ...api, label: "outro texto" };

  const plan = planUpdate([api], [relabeled]);

  assert.deepEqual(plan.update, [relabeled]);
});

test("planUpdate creates a block for a new name and removes the one that vanished", () => {
  const plan = planUpdate([api, site], [site, { name: "novo", state: "working", label: "trabalhando" }]);

  assert.deepEqual(plan.create.map((block) => block.name), ["novo"]);
  assert.deepEqual(plan.remove, ["api"]);
  assert.deepEqual(plan.order, ["site", "novo"]);
});

test("planUpdate follows the order received, not the order shown", () => {
  const plan = planUpdate([api, site], [site, api]);

  assert.deepEqual(plan.order, ["site", "api"]);
  assert.deepEqual(plan.update, []);
});

test("planUpdate removes every block when the list received is empty", () => {
  const plan = planUpdate([api, site], []);

  assert.deepEqual(plan.remove, ["api", "site"]);
  assert.deepEqual(plan.order, []);
});

test("planUpdate keeps one block per name", () => {
  const plan = planUpdate([], [api, { ...api, state: "stopped", label: "parado" }]);

  assert.deepEqual(plan.create, [api]);
  assert.deepEqual(plan.order, ["api"]);
});

test("planUpdate turns an unknown state into unknown with the text desconhecido", () => {
  const strange = { name: "api", state: "explodindo", label: "qualquer coisa" };

  const plan = planUpdate([], [strange]);

  assert.deepEqual(plan.create, [{ name: "api", state: "unknown", label: "desconhecido" }]);
});

test("planUpdate does not update a block that is already shown as unknown", () => {
  const shown = { name: "api", state: "unknown", label: "desconhecido" };
  const strange = { name: "api", state: "explodindo", label: "qualquer coisa" };

  const plan = planUpdate([shown], [strange]);

  assert.deepEqual(plan.update, []);
});

test("planUpdate passes names with markup characters through untouched, as text", () => {
  const name = `<b>&"'proj</b>`;

  const plan = planUpdate([], [{ name, state: "working", label: "trabalhando" }]);

  assert.equal(plan.create[0].name, name);
  assert.deepEqual(plan.order, [name]);
});

for (const [current, outcome, expected] of [
  ["connecting", "ok", "connected"],
  ["connecting", "failed", "lost"],
  ["connected", "failed", "lost"],
  ["connected", "ok", "connected"],
  ["lost", "ok", "connected"],
  ["lost", "failed", "lost"],
]) {
  test(`nextConnection goes from ${current} to ${expected} on ${outcome}`, () => {
    assert.equal(nextConnection(current, outcome), expected);
  });
}

test("nextConnection throws for a connection it does not know", () => {
  assert.throws(() => nextConnection("sumida", "ok"));
});

test("nextConnection throws for an outcome it does not know", () => {
  assert.throws(() => nextConnection("connected", "talvez"));
});

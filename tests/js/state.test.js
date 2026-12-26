import assert from "node:assert/strict";
import { test } from "node:test";

import {
  assignColors,
  colorHash,
  countByState,
  nextConnection,
  parseSnapshot,
  planUpdate,
} from "../../src/cidadolandia/web/state.js";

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

// valores calculados fora do código (fnv-1a de 32 bits sobre os caracteres), para o teste não ser circular
const HASHES = [
  ["api", 946514567],
  ["site", 932310606],
  ["docs", 686503122],
  ["cidadolandia", 704638192],
  ["açaí", 2400564487],
  ["", 2166136261],
  ["__proto__", 2238802877],
];

// nomes cujo hash cai todo na mesma cor preferida (3)
const SAME_PREFERRED = [
  "proj7", "proj14", "proj18", "proj25", "proj47", "proj50", "proj69",
  "proj76", "proj90", "proj106", "proj111", "proj120", "proj151", "proj173",
];

function slotsOf(colors) {
  return [...colors.values()];
}

for (const [name, expected] of HASHES) {
  test(`colorHash of ${JSON.stringify(name)} is ${expected}`, () => {
    assert.equal(colorHash(name), expected);
  });
}

test("assignColors gives a color from 0 to 11 to every name", () => {
  const names = ["api", "site", "docs", "cidadolandia", "açaí", "__proto__", ""];

  const colors = assignColors(names, new Map());

  assert.deepEqual([...colors.keys()].sort(), [...names].sort());
  for (const slot of colors.values()) {
    assert.ok(Number.isInteger(slot) && slot >= 0 && slot <= 11, slot);
  }
});

test("assignColors gives a new project the color its hash points to when it is free", () => {
  const colors = assignColors(["api", "cidadolandia"], new Map());

  assert.equal(colors.get("api"), 11);
  assert.equal(colors.get("cidadolandia"), 4);
});

test("assignColors gives a new project the first free color after the one its hash points to", () => {
  // docs e site preferem a cor 6, e docs tem o menor hash, então fica com ela
  const colors = assignColors(["site", "docs"], new Map());

  assert.equal(colors.get("docs"), 6);
  assert.equal(colors.get("site"), 7);
});

test("assignColors skips a color a saved project already uses", () => {
  const colors = assignColors(["outro", "docs"], new Map([["outro", 6]]));

  assert.equal(colors.get("outro"), 6);
  assert.equal(colors.get("docs"), 7);
});

test("assignColors wraps around to color 0 after color 11", () => {
  const colors = assignColors(["outro", "api"], new Map([["outro", 11]]));

  assert.equal(colors.get("outro"), 11);
  assert.equal(colors.get("api"), 0);
});

test("assignColors keeps the color a project already has when another one enters", () => {
  const saved = new Map([["api", 3], ["site", 4]]);

  const colors = assignColors(["api", "site", "docs"], saved);

  assert.equal(colors.get("api"), 3);
  assert.equal(colors.get("site"), 4);
  assert.equal(colors.get("docs"), 6);
});

test("assignColors keeps the color a project already has when another one leaves", () => {
  const saved = new Map([["api", 3], ["site", 4], ["docs", 6]]);

  const colors = assignColors(["site", "docs"], saved);

  assert.deepEqual([...colors], [["site", 4], ["docs", 6]]);
});

test("assignColors drops the names that left the list and frees their color", () => {
  const colors = assignColors(["docs"], new Map([["api", 6], ["docs", 2]]));

  assert.deepEqual([...colors.keys()], ["docs"]);
  assert.equal(colors.get("docs"), 2);
  assert.equal(assignColors(["docs", "site"], colors).get("site"), 6);
});

test("assignColors with no saved map gives the same colors in any order of names", () => {
  const names = ["api", "site", "docs", "cidadolandia", "açaí"];
  const expected = new Map([...assignColors(names, new Map())].sort());

  for (const order of [[...names].reverse(), [names[2], names[0], names[4], names[1], names[3]]]) {
    const colors = assignColors(order, new Map());

    assert.deepEqual(new Map([...colors].sort()), expected);
  }
});

test("assignColors gives distinct colors to 12 names that all point to the same color", () => {
  const colors = assignColors(SAME_PREFERRED.slice(0, 12), new Map());

  assert.equal(new Set(slotsOf(colors)).size, 12);
});

test("assignColors gives distinct colors to every size of list from 1 to 12", () => {
  for (let size = 1; size <= 12; size += 1) {
    const colors = assignColors(SAME_PREFERRED.slice(0, size), new Map());

    assert.equal(new Set(slotsOf(colors)).size, size);
  }
});

test("assignColors lets a color repeat from the 13th project and keeps who already had one", () => {
  const twelve = assignColors(SAME_PREFERRED.slice(0, 12), new Map());

  const thirteen = assignColors(SAME_PREFERRED.slice(0, 13), twelve);

  for (const [name, slot] of twelve) {
    assert.equal(thirteen.get(name), slot);
  }
  assert.equal(thirteen.get(SAME_PREFERRED[12]), 3);
  assert.equal(thirteen.size, 13);
});

test("assignColors does not touch the colors of a long list while it is above 12", () => {
  const saved = new Map(SAME_PREFERRED.slice(0, 13).map((name) => [name, 5]));

  const colors = assignColors(SAME_PREFERRED.slice(0, 13), saved);

  assert.deepEqual(slotsOf(colors), new Array(13).fill(5));
});

test("assignColors undoes a repeated color when the list is 12 or fewer, keeping the lowest hash", () => {
  // site tem o menor hash entre as duas, então fica com a 5, e api volta para a cor que o hash dela indica
  const colors = assignColors(["api", "site"], new Map([["api", 5], ["site", 5]]));

  assert.equal(colors.get("site"), 5);
  assert.equal(colors.get("api"), 11);
});

test("assignColors ignores a saved entry that is not a whole number from 0 to 11", () => {
  const saved = new Map([["api", 12], ["site", -1], ["docs", 2.5], ["cidadolandia", "4"]]);

  const colors = assignColors(["api", "site", "docs", "cidadolandia"], saved);

  // docs tem o menor hash entre os que preferem a cor 6, e site fica com a seguinte
  assert.equal(colors.get("api"), 11);
  assert.equal(colors.get("docs"), 6);
  assert.equal(colors.get("site"), 7);
  assert.equal(colors.get("cidadolandia"), 4);
});

test("assignColors works with names like __proto__, empty and with accents", () => {
  const colors = assignColors(["__proto__", "", "açaí", "constructor"], new Map());

  assert.equal(colors.get("__proto__"), 5);
  assert.equal(colors.get(""), 1);
  assert.equal(colors.get("açaí"), 7);
  assert.equal(colors.get("constructor"), 3);
  assert.equal(colors.size, 4);
});

test("assignColors does not change the saved map it receives", () => {
  const saved = new Map([["api", 3]]);

  assignColors(["api", "site"], saved);

  assert.deepEqual([...saved], [["api", 3]]);
});

test("planUpdate keeps the no_signal state as it is and does not turn it into unknown", () => {
  const silent = { name: "api", state: "no_signal", label: "sem sinal" };

  const plan = planUpdate([], [silent]);

  assert.deepEqual(plan.create, [silent]);
});

const ZERO_COUNTS = { working: 0, waiting: 0, stopped: 0, no_signal: 0, unknown: 0 };

test("countByState returns zero for every state when there are no projects", () => {
  assert.deepEqual(countByState([]), ZERO_COUNTS);
});

test("countByState counts each project in exactly one state and the counts add up to the total", () => {
  const projects = [
    api,
    { name: "b", state: "working", label: "trabalhando" },
    { name: "c", state: "waiting", label: "esperando você" },
    site,
    { name: "d", state: "no_signal", label: "sem sinal" },
  ];

  const counts = countByState(projects);

  assert.deepEqual(counts, { working: 2, waiting: 1, stopped: 1, no_signal: 1, unknown: 0 });
  assert.equal(Object.values(counts).reduce((total, number) => total + number, 0), projects.length);
});

test("countByState puts a state it does not know in unknown", () => {
  const strange = { name: "x", state: "explodindo", label: "qualquer coisa" };

  const counts = countByState([strange, { name: "y", state: "unknown", label: "desconhecido" }, api]);

  assert.deepEqual(counts, { ...ZERO_COUNTS, working: 1, unknown: 2 });
});

test("countByState counts a state called like an object property as unknown", () => {
  const counts = countByState([{ name: "x", state: "constructor", label: "?" }]);

  assert.deepEqual(counts, { ...ZERO_COUNTS, unknown: 1 });
});

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  applyHashChange,
  buildLink,
  openFullscreen,
  parseLink,
  stripToken,
  windowName,
  windowTitle,
} from "../../src/cidadolandia/web/terminal-link.js";

const NOTHING = { project: null, session: null, token: null, embed: false };
const AWKWARD_NAMES = [
  "api",
  "com espaço",
  "ação",
  "a#b",
  "a&b",
  "a=b",
  "100%",
  "a/b",
  "😀 sessão",
  "a+b",
];

test("buildLink puts the project and the session in the fragment", () => {
  assert.equal(buildLink({ project: "api", session: "dev" }), "#project=api&session=dev");
});

test("buildLink adds the token and the embed mark only when asked", () => {
  assert.equal(
    buildLink({ project: "api", session: "dev", token: "abc_-9", embed: true }),
    "#project=api&session=dev&token=abc_-9&embed=1",
  );
  assert.equal(
    buildLink({ project: "api", session: "dev", embed: false }),
    "#project=api&session=dev",
  );
});

test("buildLink encodes every value", () => {
  assert.equal(
    buildLink({ project: "a b", session: "c&d=e#f" }),
    "#project=a%20b&session=c%26d%3De%23f",
  );
});

test("parseLink reads what buildLink wrote, for every awkward name", () => {
  for (const project of AWKWARD_NAMES) {
    for (const session of AWKWARD_NAMES) {
      const link = buildLink({ project, session, token: "t-0_9", embed: true });
      assert.deepEqual(parseLink(link), { project, session, token: "t-0_9", embed: true });
    }
  }
});

test("parseLink turns the missing fields into null and false", () => {
  assert.deepEqual(parseLink("#project=api"), { ...NOTHING, project: "api" });
  assert.deepEqual(parseLink("#session=dev&embed=1"), { ...NOTHING, session: "dev", embed: true });
  assert.deepEqual(parseLink("#embed=0"), NOTHING);
});

test("parseLink never throws and gives nothing for a bad fragment", () => {
  for (const hash of [
    "",
    "#",
    "project=api&session=dev",
    "#project=a&project=b",
    "#project=%E0%A4%A",
    "#project=%",
    undefined,
    null,
  ]) {
    assert.deepEqual(parseLink(hash), NOTHING, String(hash));
  }
});

test("parseLink ignores the fields it does not know", () => {
  assert.deepEqual(parseLink("#project=api&x=1"), { ...NOTHING, project: "api" });
});

test("stripToken removes only the token and keeps the order of the rest", () => {
  assert.equal(
    stripToken("#project=api&session=dev&token=abc&embed=1"),
    "#project=api&session=dev&embed=1",
  );
  assert.equal(stripToken("#token=abc&project=api"), "#project=api");
  assert.equal(stripToken("#project=api&session=dev"), "#project=api&session=dev");
});

test("stripToken leaves nothing when the token was the only field", () => {
  assert.equal(stripToken("#token=abc"), "");
  assert.equal(stripToken(""), "");
  assert.equal(stripToken(undefined), "");
});

test("stripToken keeps the encoded values as they came", () => {
  assert.equal(stripToken("#project=a%20b&token=x&session=c%26d"), "#project=a%20b&session=c%26d");
});

test("windowName is stable and tells the sessions apart", () => {
  assert.equal(windowName("api", "dev"), "cidadolandia:api/dev");
  assert.equal(windowName("a b", "ç/d"), "cidadolandia:a%20b/%C3%A7%2Fd");
  assert.equal(windowName("api", "dev"), windowName("api", "dev"));
  assert.notEqual(windowName("api", "dev"), windowName("api", "testes"));
  assert.notEqual(windowName("a/b", "c"), windowName("a", "b/c"));
});

test("windowTitle names the project and the session", () => {
  assert.equal(windowTitle("api", "dev"), "api · dev — Cidadolândia");
});

const CURRENT = { project: "api", session: "dev", state: "live" };

test("applyHashChange takes the token of the fragment", () => {
  const result = applyHashChange({
    current: CURRENT,
    hash: buildLink({ project: "api", session: "dev", token: "novo" }),
  });

  assert.deepEqual(result, { token: "novo", switchTo: null, reconnect: false });
});

test("applyHashChange asks to switch when the session is another one", () => {
  const result = applyHashChange({
    current: CURRENT,
    hash: buildLink({ project: "api", session: "testes", token: "t" }),
  });

  assert.deepEqual(result, {
    token: "t",
    switchTo: { project: "api", session: "testes" },
    reconnect: false,
  });
  assert.deepEqual(
    applyHashChange({ current: CURRENT, hash: buildLink({ project: "site", session: "dev" }) })
      .switchTo,
    { project: "site", session: "dev" },
  );
});

test("applyHashChange reconnects only with a new token and a page that is not live", () => {
  const hash = buildLink({ project: "api", session: "dev", token: "novo" });

  for (const state of ["stale", "ended", "needs-token"]) {
    const result = applyHashChange({ current: { ...CURRENT, state }, hash });
    assert.deepEqual(result, { token: "novo", switchTo: null, reconnect: true }, state);
  }
  for (const state of ["live", "connecting"]) {
    assert.equal(applyHashChange({ current: { ...CURRENT, state }, hash }).reconnect, false, state);
  }
});

test("applyHashChange does not reconnect without a token", () => {
  const hash = buildLink({ project: "api", session: "dev" });

  assert.deepEqual(applyHashChange({ current: { ...CURRENT, state: "stale" }, hash }), {
    token: null,
    switchTo: null,
    reconnect: false,
  });
});

test("applyHashChange does nothing for an empty or broken fragment", () => {
  for (const hash of ["", "#", "#project=%"]) {
    assert.deepEqual(applyHashChange({ current: CURRENT, hash }), {
      token: null,
      switchTo: null,
      reconnect: false,
    });
  }
});

test("applyHashChange needs both project and session to switch", () => {
  assert.equal(applyHashChange({ current: CURRENT, hash: "#project=site" }).switchTo, null);
  assert.equal(applyHashChange({ current: CURRENT, hash: "#session=x" }).switchTo, null);
});

function fakeOpen(result) {
  const calls = [];
  const open = (...args) => {
    calls.push(args);
    return result;
  };
  return { open, calls };
}

test("openFullscreen opens the terminal page named after the session, with two arguments", () => {
  const win = { focused: 0, focus() { this.focused += 1; } };
  const { open, calls } = fakeOpen(win);

  const result = openFullscreen({ open, project: "api", session: "dev", token: "t0k" });

  assert.equal(result, "opened");
  assert.equal(calls.length, 1);
  assert.equal(calls[0].length, 2);
  assert.equal(calls[0][0], "terminal.html#project=api&session=dev&token=t0k");
  assert.equal(calls[0][1], windowName("api", "dev"));
  assert.equal(win.focused, 1);
});

test("openFullscreen opens the whole page, never the embedded one", () => {
  const { open, calls } = fakeOpen({ focus() {} });

  openFullscreen({ open, project: "api", session: "dev", token: "t" });

  assert.equal(calls[0][0].includes("embed"), false);
});

test("openFullscreen says blocked, and does not throw, when the browser refuses", () => {
  const { open } = fakeOpen(null);

  assert.equal(openFullscreen({ open, project: "api", session: "dev", token: "t" }), "blocked");
});

test("the same session always gets the same tab name and others get another one", () => {
  const first = fakeOpen({ focus() {} });
  const second = fakeOpen({ focus() {} });
  const other = fakeOpen({ focus() {} });

  openFullscreen({ open: first.open, project: "api", session: "dev", token: "a" });
  openFullscreen({ open: second.open, project: "api", session: "dev", token: "b" });
  openFullscreen({ open: other.open, project: "api", session: "testes", token: "a" });

  assert.equal(first.calls[0][1], second.calls[0][1]);
  assert.notEqual(first.calls[0][1], other.calls[0][1]);
});

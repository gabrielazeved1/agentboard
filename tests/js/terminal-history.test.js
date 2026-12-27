import assert from "node:assert/strict";
import { test } from "node:test";

import {
  bindHistory,
  HISTORY_TEXTS,
  historyMessage,
  readHistory,
} from "../../src/agentboard/web/terminal-history.js";

function answer(status, body = "") {
  return async () => ({ status, text: async () => body });
}

test("readHistory asks for the session with the names encoded and no cache", async () => {
  const calls = [];
  const fetchImpl = async (url, options) => {
    calls.push([url, options]);
    return { status: 200, text: async () => "oi" };
  };

  const result = await readHistory({ project: "meu projeto", session: "ação 1", fetchImpl });

  assert.deepEqual(result, { kind: "text", text: "oi" });
  assert.deepEqual(calls, [
    ["/terminals/history?project=meu%20projeto&session=a%C3%A7%C3%A3o%201", { cache: "no-store" }],
  ]);
});

test("readHistory tells empty, no access and failure apart", async () => {
  const ask = (fetchImpl) => readHistory({ project: "api", session: "dev", fetchImpl });

  assert.deepEqual(await ask(answer(200, "  \n")), { kind: "empty" });
  assert.deepEqual(await ask(answer(401)), { kind: "no-access" });
  assert.deepEqual(await ask(answer(404)), { kind: "failed" });
  assert.deepEqual(await ask(answer(502)), { kind: "failed" });
  assert.deepEqual(
    await ask(async () => {
      throw new TypeError("rede");
    }),
    { kind: "failed" },
  );
});

test("historyMessage has a Portuguese text for each result", () => {
  assert.equal(historyMessage({ kind: "text", text: "linha" }), "linha");
  assert.equal(historyMessage({ kind: "empty" }), HISTORY_TEXTS.empty);
  assert.equal(historyMessage({ kind: "no-access" }), HISTORY_TEXTS.noAccess);
  assert.equal(historyMessage({ kind: "failed" }), HISTORY_TEXTS.failed);
});

function fakeElement() {
  const listeners = {};
  return {
    hidden: false,
    textContent: "",
    scrollTop: 0,
    scrollHeight: 500,
    focused: 0,
    addEventListener(name, listener) {
      listeners[name] = listener;
    },
    click() {
      return listeners.click();
    },
    focus() {
      this.focused += 1;
    },
  };
}

function setup(read) {
  const elements = {
    openButton: fakeElement(),
    refreshButton: fakeElement(),
    closeButton: fakeElement(),
    panel: fakeElement(),
    text: fakeElement(),
    terminal: fakeElement(),
  };
  elements.panel.hidden = true;
  const history = bindHistory({
    elements,
    current: () => ({ project: "api", session: "dev" }),
    read,
  });
  return { elements, history };
}

test("opening swaps the terminal for the history, loads it and scrolls to the end", async () => {
  const asked = [];
  const { elements } = setup(async (what) => {
    asked.push(what);
    return { kind: "text", text: "linha 1\nlinha 2" };
  });

  await elements.openButton.click();
  await new Promise((resolve) => setImmediate(resolve));

  assert.equal(elements.terminal.hidden, true);
  assert.equal(elements.panel.hidden, false);
  assert.equal(elements.openButton.hidden, true);
  assert.deepEqual(asked, [{ project: "api", session: "dev" }]);
  assert.equal(elements.text.textContent, "linha 1\nlinha 2");
  assert.equal(elements.text.scrollTop, 500);
  assert.equal(elements.text.focused, 1);
});

test("the text is shown as text, never as markup", async () => {
  const { elements } = setup(async () => ({ kind: "text", text: "<img src=x onerror=alert(1)>" }));

  await elements.openButton.click();
  await new Promise((resolve) => setImmediate(resolve));

  assert.equal(elements.text.textContent, "<img src=x onerror=alert(1)>");
  assert.equal("innerHTML" in elements.text, false);
});

test("closing brings the terminal back and forgets the text", async () => {
  const { elements } = setup(async () => ({ kind: "text", text: "segredo" }));
  await elements.openButton.click();
  await new Promise((resolve) => setImmediate(resolve));

  elements.closeButton.click();

  assert.equal(elements.terminal.hidden, false);
  assert.equal(elements.panel.hidden, true);
  assert.equal(elements.openButton.hidden, false);
  assert.equal(elements.text.textContent, "");
});

test("refresh reads again, and close() from outside does the same as the button", async () => {
  let reads = 0;
  const { elements, history } = setup(async () => ({ kind: "text", text: `leitura ${++reads}` }));
  await elements.openButton.click();
  await new Promise((resolve) => setImmediate(resolve));

  await elements.refreshButton.click();
  assert.equal(elements.text.textContent, "leitura 2");

  history.close();
  assert.equal(elements.panel.hidden, true);
  assert.equal(elements.text.textContent, "");
});

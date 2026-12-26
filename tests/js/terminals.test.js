import assert from "node:assert/strict";
import { test } from "node:test";

import {
  createTerminalPanel,
  MESSAGES,
  nextPanelMode,
  parseTokenInput,
} from "../../src/cidadolandia/web/terminals.js";

const TOKEN = "AbC_-9xyz";

test("parseTokenInput accepts the bare token", () => {
  assert.equal(parseTokenInput(TOKEN), TOKEN);
});

test("parseTokenInput takes the token out of the whole link", () => {
  assert.equal(parseTokenInput(`http://127.0.0.1:8765/#token=${TOKEN}`), TOKEN);
  assert.equal(parseTokenInput(`#token=${TOKEN}`), TOKEN);
  assert.equal(parseTokenInput(`token=${TOKEN}`), TOKEN);
});

test("parseTokenInput ignores spaces and line breaks around the text", () => {
  assert.equal(parseTokenInput(`  ${TOKEN}\n`), TOKEN);
  assert.equal(parseTokenInput(`\n http://127.0.0.1:8765/#token=${TOKEN}  \r\n`), TOKEN);
});

test("parseTokenInput gives null for what is not a token", () => {
  for (const text of ["", "   ", "token=", "#token=", "abc def", "abc\ndef", "ação", null, undefined]) {
    assert.equal(parseTokenInput(text), null, String(text));
  }
});

test("nextPanelMode is disabled when the server says so", () => {
  assert.equal(nextPanelMode({ enabled: false, token: TOKEN, response: 200 }), "disabled");
  assert.equal(nextPanelMode({ enabled: false, token: null, response: null }), "disabled");
});

test("nextPanelMode asks for the token when there is none or the server refused it", () => {
  assert.equal(nextPanelMode({ enabled: true, token: null, response: null }), "needs-token");
  assert.equal(nextPanelMode({ enabled: true, token: "", response: null }), "needs-token");
  assert.equal(nextPanelMode({ enabled: true, token: TOKEN, response: 401 }), "needs-token");
});

test("nextPanelMode is ready when the sessions answered", () => {
  assert.equal(nextPanelMode({ enabled: true, token: TOKEN, response: 200 }), "ready");
});

test("nextPanelMode keeps waiting for any other answer", () => {
  for (const response of [null, 500, 403, 404]) {
    assert.equal(nextPanelMode({ enabled: true, token: TOKEN, response }), "pending", String(response));
  }
});

test("MESSAGES has the exact texts of the contract", () => {
  assert.equal(
    MESSAGES.disabled,
    "A visualização de terminais está desligada. Para ligar, reinicie o servidor com --view-terminals.",
  );
  assert.equal(
    MESSAGES.wrongToken,
    "O token não confere. Copie de novo do terminal onde o servidor foi iniciado.",
  );
  assert.equal(MESSAGES.tokenLabel, "Token do servidor");
  assert.equal(MESSAGES.tokenButton, "Mostrar terminal");
  assert.equal(
    MESSAGES.tokenHelp,
    "Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token.",
  );
});

// um elemento de mentira, só com o que o quadro usa
function fakeElement() {
  const listeners = new Map();
  return {
    hidden: false,
    textContent: "",
    value: "",
    focused: 0,
    addEventListener(type, handler) {
      listeners.set(type, handler);
    },
    dispatch(type, event = {}) {
      return listeners.get(type)({ preventDefault() {}, ...event });
    },
    focus() {
      this.focused += 1;
    },
  };
}

function fakePanel({ enabled = true, hash = "", sessionsStatus = 200 } = {}) {
  const elements = Object.fromEntries(
    ["panel", "project", "close", "message", "form", "input", "error", "session"].map((name) => [
      name,
      fakeElement(),
    ]),
  );
  elements.panel.hidden = true;
  elements.message.hidden = true;
  elements.form.hidden = true;
  elements.error.hidden = true;
  elements.session.hidden = true;
  const calls = { status: 0, sessions: [], replaced: [] };
  const state = { enabled, sessionsStatus };
  const api = {
    async fetchStatus() {
      calls.status += 1;
      return { enabled: state.enabled };
    },
    async fetchSessions(project, token) {
      calls.sessions.push({ project, token });
      return { status: state.sessionsStatus, data: { tmux: "ok", sessions: [] } };
    },
  };
  return {
    elements,
    calls,
    state,
    api,
    options: {
      elements,
      api,
      readHash: () => hash,
      replaceUrl: (next) => calls.replaced.push(next),
    },
  };
}

const settle = () => new Promise((resolve) => setImmediate(resolve));

test("the panel says the view is off and asks for nothing else", async () => {
  const fake = fakePanel({ enabled: false });
  const panel = createTerminalPanel(fake.options);

  await panel.open("api");

  assert.equal(fake.elements.panel.hidden, false);
  assert.equal(fake.elements.project.textContent, "api");
  assert.equal(fake.elements.message.textContent, MESSAGES.disabled);
  assert.equal(fake.elements.message.hidden, false);
  assert.equal(fake.elements.form.hidden, true);
  assert.deepEqual(fake.calls.sessions, []);
});

test("the panel asks for the token when there is none", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);

  await panel.open("api");

  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.hidden, true);
  assert.deepEqual(fake.calls.sessions, []);
});

test("the token of the address is used and taken out of the address", async () => {
  const fake = fakePanel({ hash: `#token=${TOKEN}` });
  const panel = createTerminalPanel(fake.options);

  assert.deepEqual(fake.calls.replaced, [""]);
  await panel.open("api");

  assert.deepEqual(fake.calls.sessions, [{ project: "api", token: TOKEN }]);
  assert.equal(fake.elements.session.hidden, false);
  assert.equal(fake.elements.form.hidden, true);
});

test("an address without a token is left alone", () => {
  const fake = fakePanel({ hash: "#outra-coisa" });
  createTerminalPanel(fake.options);

  assert.deepEqual(fake.calls.replaced, []);
});

test("a token that the server refuses is forgotten and asked for again with a warning", async () => {
  const fake = fakePanel({ hash: `#token=${TOKEN}`, sessionsStatus: 401 });
  const panel = createTerminalPanel(fake.options);

  await panel.open("api");

  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.hidden, false);
  await panel.open("api");
  assert.equal(fake.calls.sessions.length, 1, "o token errado não é enviado de novo");
});

test("typing the token or the whole link in the form shows the sessions", async () => {
  for (const typed of [TOKEN, `http://127.0.0.1:8765/#token=${TOKEN}`]) {
    const fake = fakePanel();
    const panel = createTerminalPanel(fake.options);
    await panel.open("api");

    fake.elements.input.value = typed;
    fake.elements.form.dispatch("submit");
    await settle();

    assert.deepEqual(fake.calls.sessions, [{ project: "api", token: TOKEN }]);
    assert.equal(fake.elements.input.value, "", "o campo não guarda o token");
    assert.equal(fake.elements.session.hidden, false);
    assert.equal(fake.elements.error.hidden, true);
  }
});

test("a text that is not a token shows the warning and sends nothing", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);
  await panel.open("api");

  fake.elements.input.value = "isto não é um token";
  fake.elements.form.dispatch("submit");
  await settle();

  assert.equal(fake.elements.error.hidden, false);
  assert.deepEqual(fake.calls.sessions, []);
});

test("an old answer never overwrites the panel of the project opened later", async () => {
  const fake = fakePanel({ hash: `#token=${TOKEN}` });
  let release;
  fake.api.fetchSessions = (project, token) =>
    new Promise((resolve) => {
      fake.calls.sessions.push({ project, token });
      if (project === "api") {
        release = () => resolve({ status: 401, data: null });
      } else {
        resolve({ status: 200, data: { tmux: "ok", sessions: [] } });
      }
    });
  const panel = createTerminalPanel(fake.options);

  const first = panel.open("api");
  await settle();
  await panel.open("site");
  release();
  await first;

  assert.equal(fake.elements.project.textContent, "site");
  assert.equal(fake.elements.session.hidden, false);
  assert.equal(fake.elements.form.hidden, true);
});

test("closing hides the panel and gives the focus back to the folder", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);
  const folder = fakeElement();
  await panel.open("api", folder);

  fake.elements.close.dispatch("click");

  assert.equal(fake.elements.panel.hidden, true);
  assert.equal(folder.focused, 1);
});

test("opening the panel never moves the focus", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);
  const folder = fakeElement();

  await panel.open("api", folder);

  assert.equal(folder.focused, 0);
});

test("a failing answer leaves the panel as it was and does not throw", async () => {
  const fake = fakePanel();
  fake.api.fetchStatus = async () => {
    throw new Error("sem rede");
  };
  const panel = createTerminalPanel(fake.options);

  await panel.open("api");

  assert.equal(fake.elements.panel.hidden, false);
  assert.equal(fake.elements.message.hidden, true);
  assert.equal(fake.elements.form.hidden, true);
});

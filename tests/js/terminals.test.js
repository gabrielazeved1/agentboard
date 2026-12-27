import assert from "node:assert/strict";
import { test } from "node:test";

import { createAccess, parseTokenInput, REASON_TEXTS } from "../../src/agentboard/web/access.js";
import {
  chooseSession,
  createTerminalPanel,
  MESSAGES,
  nextPanelMode,
  planSessionButtons,
  terminalUrl,
} from "../../src/agentboard/web/terminals.js";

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
  assert.equal(nextPanelMode({ enabled: false, signedIn: true, response: 200 }), "disabled");
  assert.equal(nextPanelMode({ enabled: false, signedIn: false, response: null }), "disabled");
});

test("nextPanelMode asks for the token when there is no access or the server refused it", () => {
  assert.equal(nextPanelMode({ enabled: true, signedIn: false, response: null }), "needs-token");
  assert.equal(nextPanelMode({ enabled: true, signedIn: true, response: 401 }), "needs-token");
});

test("nextPanelMode is ready when the sessions answered", () => {
  assert.equal(nextPanelMode({ enabled: true, signedIn: true, response: 200 }), "ready");
});

test("nextPanelMode keeps waiting for any other answer", () => {
  for (const response of [null, 500, 403, 404]) {
    assert.equal(nextPanelMode({ enabled: true, signedIn: true, response }), "pending", String(response));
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
  assert.equal(MESSAGES.tokenButton, "Entrar");
  assert.equal(
    MESSAGES.tokenHelp,
    "Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token. O acesso vale 8 horas neste navegador.",
  );
});

// um elemento de mentira, só com o que o quadro usa
class FakeNode {
  constructor(tag = "div") {
    this.tag = tag;
    this.children = [];
    this.parent = null;
    this.attributes = new Map();
    this.listeners = new Map();
    this.hidden = false;
    this.textContent = "";
    this.value = "";
    this.focused = 0;
  }

  append(child) {
    child.parent = this;
    this.children.push(child);
  }

  get firstElementChild() {
    return this.children[0] ?? null;
  }

  get nextElementSibling() {
    return this.parent.children[this.parent.children.indexOf(this) + 1] ?? null;
  }

  insertBefore(child, reference) {
    child.parent?.children.splice(child.parent.children.indexOf(child), 1);
    child.parent = this;
    const index = reference === null ? this.children.length : this.children.indexOf(reference);
    this.children.splice(index, 0, child);
  }

  remove() {
    this.parent.children.splice(this.parent.children.indexOf(this), 1);
    this.parent = null;
  }

  cloneNode() {
    const copy = new FakeNode(this.tag);
    for (const child of this.children) {
      copy.append(child.cloneNode());
    }
    return copy;
  }

  querySelector(tag) {
    for (const child of this.children) {
      if (child.tag === tag) {
        return child;
      }
      const inside = child.querySelector(tag);
      if (inside) {
        return inside;
      }
    }
    return null;
  }

  setAttribute(name, value) {
    this.attributes.set(name, String(value));
  }

  getAttribute(name) {
    return this.attributes.get(name) ?? null;
  }

  addEventListener(type, handler) {
    this.listeners.set(type, handler);
  }

  dispatch(type, event = {}) {
    return this.listeners.get(type)({ preventDefault() {}, ...event });
  }

  focus() {
    this.focused += 1;
  }
}

const fakeElement = () => new FakeNode();

function fakeTimers() {
  const timers = [];
  return {
    timers,
    setTimer(callback, delay) {
      const timer = { callback, delay, cancelled: false, fired: false };
      timers.push(timer);
      return timer;
    },
    clearTimer(timer) {
      if (timer) {
        timer.cancelled = true;
      }
    },
    // dispara o próximo temporizador de consulta que ainda está de pé
    fireNextPoll() {
      const timer = timers.find((item) => item.delay === 1000 && !item.cancelled && !item.fired);
      assert.ok(timer, "não há consulta agendada");
      timer.fired = true;
      timer.callback();
    },
    pendingPolls: () => timers.filter((t) => t.delay === 1000 && !t.cancelled && !t.fired).length,
  };
}

const NAMES = [
  "panel",
  "project",
  "close",
  "message",
  "form",
  "input",
  "error",
  "session",
  "fullscreen",
];

function reply(status, body = {}) {
  return { ok: status >= 200 && status < 300, status, json: async () => body };
}

// o acesso de verdade, falando com um servidor de mentira: `state.signedIn` é o cookie do navegador
function fakeAccess(state, calls) {
  const channel = {
    listeners: [],
    posted: [],
    postMessage(message) {
      channel.posted.push(message);
    },
    addEventListener(type, listener) {
      channel.listeners.push(listener);
    },
    hear(data) {
      return Promise.all(channel.listeners.map((listener) => listener({ data })));
    },
  };
  const access = createAccess({
    fetchImpl: async (url, options = {}) => {
      calls.auth.push({ url, options });
      if (url === "/terminals/access") {
        return state.signedIn ? reply(200, { expires_in: 3600 }) : reply(401);
      }
      if (url === "/terminals/login") {
        if (state.loginStatus !== 200) {
          return reply(state.loginStatus, { retry_after: 30 });
        }
        state.signedIn = true;
        return reply(200, { expires_in: 28_800 });
      }
      state.signedIn = false;
      return reply(204);
    },
    channel,
    now: () => 0,
    readHash: () => "",
    replaceUrl: () => assert.fail("o quadro não mexe no endereço"),
  });
  return { access, channel };
}

function fakePanel({
  enabled = true,
  signedIn = false,
  sessionsStatus = 200,
  sessions = SESSIONS,
  loginStatus = 200,
} = {}) {
  const elements = Object.fromEntries(NAMES.map((name) => [name, fakeElement()]));
  elements.buttons = new FakeNode("ul");
  elements.frame = fakeElement();
  const template = new FakeNode("template");
  const item = new FakeNode("li");
  item.append(new FakeNode("button"));
  template.content = { firstElementChild: item };
  elements.buttonTemplate = template;
  for (const name of ["panel", "message", "form", "error", "session"]) {
    elements[name].hidden = true;
  }
  const timers = fakeTimers();
  const calls = { status: 0, sessions: [], auth: [] };
  const state = { enabled, sessionsStatus, sessions, signedIn, loginStatus };
  const api = {
    async fetchStatus() {
      calls.status += 1;
      return { enabled: state.enabled };
    },
    // a lista só recebe o projeto e o sinal de cancelar: nunca um token
    async fetchSessions(project, ...rest) {
      assert.equal(
        rest.some((value) => typeof value === "string"),
        false,
        "a lista não leva token",
      );
      calls.sessions.push({ project });
      if (state.offline) {
        throw new Error("sem rede");
      }
      if (state.sessionsStatus === 401) {
        state.signedIn = false;
      }
      const data = state.sessionsStatus === 200 ? { tmux: "ok", sessions: state.sessions } : null;
      return { status: state.sessionsStatus, data };
    },
  };
  const { access, channel } = fakeAccess(state, calls);
  return {
    elements,
    calls,
    state,
    api,
    timers,
    access,
    channel,
    logins: () => calls.auth.filter((call) => call.url === "/terminals/login"),
    options: {
      elements,
      access,
      api,
      setTimer: timers.setTimer,
      clearTimer: timers.clearTimer,
    },
  };
}

const settle = () => new Promise((resolve) => setImmediate(resolve));

async function openAndSettle(panel, project, opener) {
  await panel.open(project, opener);
  await settle();
}

test("the panel says the view is off and asks for nothing else", async () => {
  const fake = fakePanel({ enabled: false });
  const panel = createTerminalPanel(fake.options);

  await openAndSettle(panel, "api");

  assert.equal(fake.elements.panel.hidden, false);
  assert.equal(fake.elements.project.textContent, "api");
  assert.equal(fake.elements.message.textContent, MESSAGES.disabled);
  assert.equal(fake.elements.message.hidden, false);
  assert.equal(fake.elements.form.hidden, true);
  assert.deepEqual(fake.calls.sessions, []);
});

test("the panel asks for the token when the browser has no access", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);

  await openAndSettle(panel, "api");

  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.hidden, true);
  assert.deepEqual(fake.calls.sessions, []);
  assert.deepEqual(fake.logins(), []);
});

test("with the access of the browser the panel shows the sessions and asks for nothing", async () => {
  const fake = fakePanel({ signedIn: true });
  const panel = createTerminalPanel(fake.options);

  await openAndSettle(panel, "api");

  assert.deepEqual(fake.calls.sessions, [{ project: "api" }]);
  assert.equal(fake.elements.session.hidden, false);
  assert.equal(fake.elements.form.hidden, true);
  assert.deepEqual(fake.logins(), []);
});

test("a 401 on the sessions shows the form with the reason and stops asking", async () => {
  const fake = fakePanel({ signedIn: true, sessionsStatus: 401 });
  const panel = createTerminalPanel(fake.options);

  await openAndSettle(panel, "api");

  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.hidden, false);
  assert.equal(fake.elements.error.textContent, REASON_TEXTS.ended);
  assert.equal(fake.elements.session.hidden, true);
  assert.equal(fake.timers.pendingPolls(), 0);
  assert.equal(fake.access.state(), "signed-out");
  await openAndSettle(panel, "api");
  assert.equal(fake.calls.sessions.length, 1, "sem acesso a lista não é pedida de novo");
});

test("typing the token or the whole link in the form enters once and shows the sessions", async () => {
  for (const typed of [TOKEN, `http://127.0.0.1:8765/#token=${TOKEN}`]) {
    const fake = fakePanel();
    const panel = createTerminalPanel(fake.options);
    await openAndSettle(panel, "api");

    fake.elements.input.value = typed;
    fake.elements.form.dispatch("submit");
    assert.equal(fake.elements.input.value, "", "o campo não guarda o token");
    await settle();
    await settle();

    assert.equal(fake.logins().length, 1);
    assert.equal(fake.logins()[0].options.body, JSON.stringify({ token: TOKEN }));
    assert.deepEqual(fake.calls.sessions, [{ project: "api" }]);
    assert.equal(fake.elements.session.hidden, false);
    assert.equal(fake.elements.form.hidden, true);
    assert.equal(fake.elements.error.hidden, true);
  }
});

test("a text that is not a token shows the warning and sends nothing", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);
  await openAndSettle(panel, "api");

  fake.elements.input.value = "isto não é um token";
  fake.elements.form.dispatch("submit");
  await settle();

  assert.equal(fake.elements.error.hidden, false);
  assert.equal(fake.elements.error.textContent, MESSAGES.wrongToken);
  assert.deepEqual(fake.calls.sessions, []);
  assert.deepEqual(fake.logins(), []);
});

test("each refusal of the login shows its own text and no sessions", async () => {
  const cases = [
    [401, MESSAGES.wrongToken],
    [429, "Muitas tentativas erradas. Espere 30 segundos e tente de novo."],
    [503, REASON_TEXTS.full],
  ];
  for (const [loginStatus, text] of cases) {
    const fake = fakePanel({ loginStatus });
    const panel = createTerminalPanel(fake.options);
    await openAndSettle(panel, "api");

    fake.elements.input.value = TOKEN;
    fake.elements.form.dispatch("submit");
    await settle();

    assert.equal(fake.elements.error.textContent, text, String(loginStatus));
    assert.equal(fake.elements.error.hidden, false);
    assert.equal(fake.elements.error.textContent.includes(TOKEN), false);
    assert.deepEqual(fake.calls.sessions, []);
  }
});

test("leaving closes the terminal of the panel and asks for the token with the focus on it", async () => {
  const fake = fakePanel({ signedIn: true });
  const panel = createTerminalPanel(fake.options);
  await openAndSettle(panel, "api");

  await fake.access.leave();

  assert.equal(fake.elements.frame.getAttribute("src"), "about:blank");
  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.textContent, REASON_TEXTS.ended);
  assert.equal(fake.elements.input.focused, 1);
  assert.equal(fake.timers.pendingPolls(), 0);
  assert.deepEqual(buttonNames(fake), []);
});

test("another tab leaving also closes the terminal of the panel", async () => {
  const fake = fakePanel({ signedIn: true });
  const panel = createTerminalPanel(fake.options);
  await openAndSettle(panel, "api");

  fake.state.signedIn = false;
  await fake.channel.hear("left");

  assert.equal(fake.elements.frame.getAttribute("src"), "about:blank");
  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.textContent, REASON_TEXTS.ended);
});

test("another tab entering shows the sessions without typing anything here", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);
  await openAndSettle(panel, "api");

  fake.state.signedIn = true;
  await fake.channel.hear("entered");
  await settle();

  assert.equal(fake.elements.form.hidden, true);
  assert.equal(fake.elements.session.hidden, false);
  assert.deepEqual(fake.calls.sessions, [{ project: "api" }]);
  assert.deepEqual(fake.logins(), []);
});

test("a 401 after the server stopped answering says the server was restarted", async () => {
  const fake = fakePanel({ signedIn: true });
  const panel = createTerminalPanel(fake.options);
  await openAndSettle(panel, "api");

  fake.state.offline = true;
  fake.timers.fireNextPoll();
  await settle();
  fake.state.offline = false;
  fake.state.sessionsStatus = 401;
  fake.timers.fireNextPoll();
  await settle();

  assert.equal(fake.elements.frame.getAttribute("src"), "about:blank");
  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.textContent, REASON_TEXTS.restarted);
});

test("a 401 with the server answering all along does not say it was restarted", async () => {
  const fake = fakePanel({ signedIn: true });
  const panel = createTerminalPanel(fake.options);
  await openAndSettle(panel, "api");

  fake.state.offline = true;
  fake.timers.fireNextPoll();
  await settle();
  fake.state.offline = false;
  fake.timers.fireNextPoll();
  await settle();
  fake.state.sessionsStatus = 401;
  fake.timers.fireNextPoll();
  await settle();

  assert.equal(fake.elements.form.hidden, false);
  assert.equal(fake.elements.error.textContent, REASON_TEXTS.ended);
});

test("a change of the access with the panel closed does nothing", async () => {
  const fake = fakePanel({ signedIn: true });
  createTerminalPanel(fake.options);

  await fake.access.leave();

  assert.equal(fake.elements.panel.hidden, true);
  assert.equal(fake.elements.form.hidden, true);
  assert.equal(fake.elements.input.focused, 0);
});

test("an old answer never overwrites the panel of the project opened later", async () => {
  const fake = fakePanel({ signedIn: true });
  let release;
  fake.api.fetchSessions = (project) =>
    new Promise((resolve) => {
      fake.calls.sessions.push({ project });
      if (project === "api") {
        release = () => resolve({ status: 500, data: null });
      } else {
        resolve({ status: 200, data: { tmux: "ok", sessions: SESSIONS } });
      }
    });
  const panel = createTerminalPanel(fake.options);

  const first = panel.open("api");
  await settle();
  await openAndSettle(panel, "site");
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
  await openAndSettle(panel, "api", folder);

  fake.elements.close.dispatch("click");

  assert.equal(fake.elements.panel.hidden, true);
  assert.equal(folder.focused, 1);
});

test("opening the panel never moves the focus", async () => {
  const fake = fakePanel();
  const panel = createTerminalPanel(fake.options);
  const folder = fakeElement();

  await openAndSettle(panel, "api", folder);

  assert.equal(folder.focused, 0);
});

test("a failing answer leaves the panel as it was and does not throw", async () => {
  const fake = fakePanel();
  fake.api.fetchStatus = async () => {
    throw new Error("sem rede");
  };
  const panel = createTerminalPanel(fake.options);

  await openAndSettle(panel, "api");

  assert.equal(fake.elements.panel.hidden, false);
  assert.equal(fake.elements.message.hidden, true);
  assert.equal(fake.elements.form.hidden, true);
});

const SESSIONS = [
  { name: "api-dev", columns: 200, rows: 50 },
  { name: "api-testes", columns: 120, rows: 40 },
];

test("planSessionButtons gives one live button per session, in the order received", () => {
  assert.deepEqual(planSessionButtons([], SESSIONS), [
    { name: "api-dev", state: "live" },
    { name: "api-testes", state: "live" },
  ]);
  assert.deepEqual(planSessionButtons([], []), []);
});

test("chooseSession takes the first when nothing is chosen", () => {
  assert.equal(chooseSession(SESSIONS, null), "api-dev");
  assert.equal(chooseSession([], null), null);
});

test("chooseSession keeps the chosen one when a new session shows up", () => {
  const more = [...SESSIONS, { name: "api-novo", columns: 80, rows: 24 }];

  assert.equal(chooseSession(more, "api-testes"), "api-testes");
});

test("terminalUrl is the terminal page with the embed fragment and never a token", () => {
  assert.equal(
    terminalUrl({ project: "api", session: "api-dev", token: TOKEN }),
    `terminal.html#project=api&session=api-dev&embed=1`,
  );
  assert.equal(
    terminalUrl({ project: "a b", session: "ç&d", token: TOKEN }),
    `terminal.html#project=a%20b&session=%C3%A7%26d&embed=1`,
  );
});

function buttonNames(fake) {
  return fake.elements.buttons.children.map((item) => item.firstElementChild.textContent);
}

function pressed(fake) {
  return fake.elements.buttons.children
    .filter((item) => item.firstElementChild.getAttribute("aria-pressed") === "true")
    .map((item) => item.firstElementChild.textContent);
}

async function openWithSessions(sessions) {
  const fake = fakePanel({ signedIn: true, sessions });
  const panel = createTerminalPanel(fake.options);
  await openAndSettle(panel, "api");
  return { fake, panel };
}

test("the panel shows one button per session and the terminal of the first", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  assert.deepEqual(buttonNames(fake), ["api-dev", "api-testes"]);
  assert.deepEqual(pressed(fake), ["api-dev"]);
  assert.equal(fake.elements.session.hidden, false);
  assert.equal(
    fake.elements.frame.getAttribute("src"),
    `terminal.html#project=api&session=api-dev&embed=1`,
  );
});

test("choosing another button switches only the session of the frame", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  fake.elements.buttons.children[1].firstElementChild.dispatch("click");

  assert.deepEqual(pressed(fake), ["api-testes"]);
  assert.equal(
    fake.elements.frame.getAttribute("src"),
    `terminal.html#project=api&session=api-testes&embed=1`,
  );
});

test("a click on the button that is already chosen does not reload the frame", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  fake.elements.frame.setAttribute("src", "marca");

  fake.elements.buttons.children[0].firstElementChild.dispatch("click");

  assert.equal(fake.elements.frame.getAttribute("src"), "marca");
});

test("the sessions are asked again every second while the panel is open", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  assert.equal(fake.calls.sessions.length, 1);

  fake.timers.fireNextPoll();
  await settle();

  assert.equal(fake.calls.sessions.length, 2);
  assert.equal(fake.timers.pendingPolls(), 1);
});

test("a new session gets a button and the chosen one stays", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  fake.elements.buttons.children[1].firstElementChild.dispatch("click");
  const buttonBefore = fake.elements.buttons.children[1];

  fake.state.sessions = [...SESSIONS, { name: "api-novo", columns: 80, rows: 24 }];
  fake.timers.fireNextPoll();
  await settle();

  assert.deepEqual(buttonNames(fake), ["api-dev", "api-testes", "api-novo"]);
  assert.deepEqual(pressed(fake), ["api-testes"]);
  assert.equal(fake.elements.buttons.children[1], buttonBefore, "o botão existente não é recriado");
});

test("a session that sorts in the middle takes its place in the list", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  fake.state.sessions = [SESSIONS[0], { name: "api-meio", columns: 80, rows: 24 }, SESSIONS[1]];
  fake.timers.fireNextPoll();
  await settle();

  assert.deepEqual(buttonNames(fake), ["api-dev", "api-meio", "api-testes"]);
});

test("the frame address has only the fragment and never a token", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  const src = fake.elements.frame.getAttribute("src");

  assert.match(src, /^terminal\.html#/);
  assert.equal(src.includes("?"), false);
  assert.equal(src.includes("token"), false);
});

test("closing the panel stops asking for the sessions", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  fake.elements.close.dispatch("click");

  assert.equal(fake.timers.pendingPolls(), 0);
});

function withOpenWindow(result) {
  const opened = [];
  globalThis.window = {
    open: (...args) => {
      opened.push(args);
      return result;
    },
  };
  return opened;
}

test("the fullscreen button opens the window of the chosen session with no token in the address", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  fake.elements.buttons.children[1].firstElementChild.dispatch("click");
  const win = { focused: 0, focus() { this.focused += 1; } };
  const opened = withOpenWindow(win);

  fake.elements.fullscreen.dispatch("click");

  assert.deepEqual(opened, [
    [
      "terminal.html#project=api&session=api-testes",
      "agentboard:api/api-testes",
      "popup=yes,width=1200,height=800",
    ],
  ]);
  assert.equal(win.focused, 1);
  assert.equal(fake.elements.message.hidden, true);
});

test("a blocked tab shows the warning and the sessions stay on the screen", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  withOpenWindow(null);

  fake.elements.fullscreen.dispatch("click");

  assert.equal(fake.elements.message.hidden, false);
  assert.equal(fake.elements.message.textContent, MESSAGES.blocked);
  assert.equal(fake.elements.session.hidden, false);
});

test("the blocked warning goes away on the next try that works", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  withOpenWindow(null);
  fake.elements.fullscreen.dispatch("click");

  withOpenWindow({ focus() {} });
  fake.elements.fullscreen.dispatch("click");

  assert.equal(fake.elements.message.hidden, true);
});

test("the fullscreen button does nothing while no session is chosen", async () => {
  const { fake } = await openWithSessions([]);
  const opened = withOpenWindow({ focus() {} });

  fake.elements.fullscreen.dispatch("click");

  assert.deepEqual(opened, []);
});

test("closing the panel blanks the frame and clears the session buttons", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  fake.elements.close.dispatch("click");

  assert.equal(fake.elements.frame.getAttribute("src"), "about:blank");
  assert.deepEqual(buttonNames(fake), []);
  assert.equal(fake.elements.panel.hidden, true);
});

test("after closing, no new request for the sessions is made", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  fake.elements.close.dispatch("click");
  const before = fake.calls.sessions.length;

  await settle();

  assert.equal(fake.calls.sessions.length, before);
  assert.equal(fake.timers.pendingPolls(), 0);
});

test("opening the same folder again starts from the first session and asks for the current list", async () => {
  const { fake, panel } = await openWithSessions(SESSIONS);
  fake.elements.buttons.children[1].firstElementChild.dispatch("click");
  fake.elements.close.dispatch("click");
  fake.state.sessions = [{ name: "api-novo", columns: 80, rows: 24 }, ...SESSIONS];
  const before = fake.calls.sessions.length;

  await openAndSettle(panel, "api");

  assert.equal(fake.calls.sessions.length, before + 1);
  assert.deepEqual(buttonNames(fake), ["api-novo", "api-dev", "api-testes"]);
  assert.deepEqual(pressed(fake), ["api-novo"]);
  assert.equal(
    fake.elements.frame.getAttribute("src"),
    `terminal.html#project=api&session=api-novo&embed=1`,
  );
});

test("the access belongs to the browser, so reopening does not ask for the token again", async () => {
  const { fake, panel } = await openWithSessions(SESSIONS);
  fake.elements.close.dispatch("click");

  await openAndSettle(panel, "api");

  assert.equal(fake.elements.form.hidden, true);
  assert.equal(fake.elements.session.hidden, false);
  assert.equal(fake.calls.sessions.length, 2);
  assert.deepEqual(fake.logins(), []);
});

test("opening another folder with the panel open stops the old watch and starts the new one", async () => {
  const { fake, panel } = await openWithSessions(SESSIONS);
  const otherSessions = [{ name: "site-dev", columns: 100, rows: 30 }];

  fake.state.sessions = otherSessions;
  await openAndSettle(panel, "site");

  assert.equal(fake.elements.project.textContent, "site");
  assert.deepEqual(buttonNames(fake), ["site-dev"]);
  assert.equal(fake.timers.pendingPolls(), 1);
  fake.timers.fireNextPoll();
  await settle();
  assert.equal(fake.calls.sessions.at(-1).project, "site");
  assert.equal(fake.calls.sessions.filter((call) => call.project === "api").length, 1);
});

test("the blanked frame keeps no address of the session", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  fake.elements.close.dispatch("click");

  assert.equal(fake.elements.frame.getAttribute("src"), "about:blank");
});

const NO_SESSION_TEXT =
  "Este projeto não tem sessão do tmux. Para abrir uma, abra um terminal na pasta do projeto e rode: tmux new-session -s nome-da-sessão";
const TMUX_OLD_TEXT = "A visualização precisa do tmux 3.2 ou mais novo.";

test("nextPanelMode tells no-session, tmux-old and sessions apart from the answer", () => {
  const mode = (answer) =>
    nextPanelMode({ enabled: true, signedIn: true, response: 200, answer });

  for (const tmux of ["ok", "no_server", "missing"]) {
    assert.equal(mode({ tmux, sessions: [] }), "no-session", tmux);
  }
  assert.equal(mode({ tmux: "old", sessions: [] }), "tmux-old");
  assert.equal(mode({ tmux: "ok", sessions: SESSIONS }), "sessions");
});

test("the no-session and tmux-old texts are exactly the ones of the contract", () => {
  assert.equal(MESSAGES.noSession, NO_SESSION_TEXT);
  assert.equal(MESSAGES.tmuxOld, TMUX_OLD_TEXT);
});

test("no text of the panel carries a path or the name of a folder", () => {
  for (const [name, text] of Object.entries(MESSAGES)) {
    assert.doesNotMatch(text, /[~/]|[A-Za-z]:\\/, name);
  }
  for (const text of [MESSAGES.noSession, MESSAGES.tmuxOld]) {
    assert.equal(text.includes("api"), false);
  }
});

test("a project without sessions shows the explanation and hides the session area", async () => {
  const { fake } = await openWithSessions([]);

  assert.equal(fake.elements.message.hidden, false);
  assert.equal(fake.elements.message.textContent, NO_SESSION_TEXT);
  assert.equal(fake.elements.session.hidden, true);
  assert.equal(fake.elements.frame.getAttribute("src"), "about:blank");
});

test("an old tmux shows its own explanation", async () => {
  const fake = fakePanel({ signedIn: true });
  fake.api.fetchSessions = async () => ({ status: 200, data: { tmux: "old", sessions: [] } });
  const panel = createTerminalPanel(fake.options);

  await openAndSettle(panel, "api");

  assert.equal(fake.elements.message.textContent, TMUX_OLD_TEXT);
  assert.equal(fake.elements.session.hidden, true);
});

test("the panel keeps asking while there is no session and shows the button when one is born", async () => {
  const { fake } = await openWithSessions([]);
  assert.equal(fake.timers.pendingPolls(), 1);

  fake.state.sessions = SESSIONS;
  fake.timers.fireNextPoll();
  await settle();

  assert.equal(fake.elements.message.hidden, true);
  assert.equal(fake.elements.session.hidden, false);
  assert.deepEqual(buttonNames(fake), ["api-dev", "api-testes"]);
  assert.deepEqual(pressed(fake), ["api-dev"]);
});

test("the switch between the explanation and the sessions never moves the focus", async () => {
  const { fake } = await openWithSessions([]);

  fake.state.sessions = SESSIONS;
  fake.timers.fireNextPoll();
  await settle();

  for (const element of Object.values(fake.elements)) {
    assert.equal(element.focused, 0);
  }
});

test("when the sessions disappear after the folder is reopened the explanation comes back", async () => {
  const { fake, panel } = await openWithSessions(SESSIONS);
  fake.elements.close.dispatch("click");
  fake.state.sessions = [];

  await openAndSettle(panel, "api");

  assert.equal(fake.elements.message.textContent, NO_SESSION_TEXT);
  assert.equal(fake.elements.session.hidden, true);
  assert.deepEqual(buttonNames(fake), []);
  assert.equal(fake.timers.pendingPolls(), 1);
});

const API_DEV_ENDED = { name: "api-dev", state: "ended" };
const API_TESTES_LIVE = { name: "api-testes", state: "live" };

test("planSessionButtons marks the chosen session that left the list as ended and keeps it", () => {
  const previous = planSessionButtons([], SESSIONS);

  const plan = planSessionButtons(previous, [SESSIONS[1]], "api-dev");

  assert.deepEqual(plan, [API_TESTES_LIVE, API_DEV_ENDED]);
});

test("planSessionButtons drops a session that left the list when it was not the chosen one", () => {
  const previous = planSessionButtons([], SESSIONS);

  assert.deepEqual(planSessionButtons(previous, [SESSIONS[0]], "api-dev"), [
    { name: "api-dev", state: "live" },
  ]);
});

test("planSessionButtons keeps the ended chosen one until another is chosen", () => {
  const ended = [API_TESTES_LIVE, API_DEV_ENDED];

  assert.deepEqual(planSessionButtons(ended, [SESSIONS[1]], "api-dev"), ended);
  assert.deepEqual(planSessionButtons(ended, [SESSIONS[1]], "api-testes"), [API_TESTES_LIVE]);
});

test("planSessionButtons puts a new session at the end of the live ones without touching the choice", () => {
  const previous = planSessionButtons([], SESSIONS);
  const born = { name: "api-novo", columns: 80, rows: 24 };

  const plan = planSessionButtons(previous, [...SESSIONS, born], "api-testes");

  assert.deepEqual(
    plan.map((item) => item.name),
    ["api-dev", "api-testes", "api-novo"],
  );
  assert.equal(chooseSession([...SESSIONS, born], "api-testes"), "api-testes");
});

test("a session that comes back with the same name is live again", () => {
  const ended = [API_TESTES_LIVE, API_DEV_ENDED];

  assert.deepEqual(planSessionButtons(ended, SESSIONS, "api-dev"), [
    { name: "api-dev", state: "live" },
    API_TESTES_LIVE,
  ]);
});

async function endTheChosenSession(fake) {
  fake.state.sessions = [SESSIONS[1]];
  fake.timers.fireNextPoll();
  await settle();
}

test("the button of the session that ended says so and the frame keeps the last content", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  const frameBefore = fake.elements.frame.getAttribute("src");

  await endTheChosenSession(fake);

  assert.deepEqual(buttonNames(fake), ["api-testes", "api-dev, encerrada"]);
  assert.deepEqual(pressed(fake), ["api-dev, encerrada"]);
  assert.equal(fake.elements.frame.getAttribute("src"), frameBefore);
  assert.equal(fake.elements.message.hidden, true);
});

test("choosing another session drops the ended button", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  await endTheChosenSession(fake);

  fake.elements.buttons.children[0].firstElementChild.dispatch("click");

  assert.deepEqual(buttonNames(fake), ["api-testes"]);
  assert.deepEqual(pressed(fake), ["api-testes"]);
});

test("when the only session being watched ends, its last content stays instead of the explanation", async () => {
  const { fake } = await openWithSessions([SESSIONS[0]]);
  const frameBefore = fake.elements.frame.getAttribute("src");

  fake.state.sessions = [];
  fake.timers.fireNextPoll();
  await settle();

  assert.deepEqual(buttonNames(fake), ["api-dev, encerrada"]);
  assert.equal(fake.elements.frame.getAttribute("src"), frameBefore);
  assert.equal(fake.elements.message.hidden, true);
  assert.equal(fake.timers.pendingPolls(), 1);
});

test("reopening the folder throws the ended buttons away", async () => {
  const { fake, panel } = await openWithSessions(SESSIONS);
  await endTheChosenSession(fake);
  fake.elements.close.dispatch("click");

  await openAndSettle(panel, "api");

  assert.deepEqual(buttonNames(fake), ["api-testes"]);
});

test("the ended button is marked by its text and by an attribute, not only by color", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  await endTheChosenSession(fake);

  const [live, ended] = fake.elements.buttons.children.map((item) => item.firstElementChild);

  assert.equal(live.getAttribute("data-state"), "live");
  assert.equal(ended.getAttribute("data-state"), "ended");
  assert.match(ended.textContent, /, encerrada$/);
});

test("a new session shows its button on the first check after it was born", async () => {
  const { fake } = await openWithSessions(SESSIONS);

  fake.state.sessions = [...SESSIONS, { name: "api-novo", columns: 80, rows: 24 }];
  fake.timers.fireNextPoll();
  await settle();

  assert.deepEqual(buttonNames(fake), ["api-dev", "api-testes", "api-novo"]);
  assert.deepEqual(
    fake.timers.timers.filter((timer) => timer.delay === 1000 && !timer.cancelled).length > 0,
    true,
  );
});

test("the panel keeps asking after a failed answer", async () => {
  const { fake } = await openWithSessions(SESSIONS);
  const original = fake.api.fetchSessions;
  fake.api.fetchSessions = async () => {
    throw new Error("sem rede");
  };

  fake.timers.fireNextPoll();
  await settle();
  fake.api.fetchSessions = original;
  fake.state.sessions = [...SESSIONS, { name: "api-novo", columns: 80, rows: 24 }];
  fake.timers.fireNextPoll();
  await settle();

  assert.deepEqual(buttonNames(fake), ["api-dev", "api-testes", "api-novo"]);
});

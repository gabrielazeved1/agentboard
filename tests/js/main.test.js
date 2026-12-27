import assert from "node:assert/strict";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import path from "node:path";

const MAIN_URL = pathToFileURL(path.resolve("src/agentboard/web/main.js")).href;
const KEY = "agentboard.cores";

// um DOM mínimo, só com o que o main.js usa: assim o teste roda sem navegador e vê o que ele faz de fato
class FakeElement {
  constructor(classes = [], children = []) {
    this.classes = classes;
    this.children = [];
    this.parent = null;
    this.attributes = new Map();
    this.hidden = false;
    this.textContent = "";
    this.dataset = {};
    this.moves = 0;
    this.removed = false;
    this.listeners = new Map();
    this.focused = 0;
    this.value = "";
    for (const child of children) {
      this.append(child);
    }
  }

  append(child) {
    child.parent = this;
    this.children.push(child);
  }

  get firstElementChild() {
    return this.children[0] ?? null;
  }

  get nextElementSibling() {
    const siblings = this.parent.children;
    return siblings[siblings.indexOf(this) + 1] ?? null;
  }

  get content() {
    return { firstElementChild: this.children[0] };
  }

  addEventListener(type, handler) {
    this.listeners.set(type, handler);
  }

  // o navegador chama o ouvinte com o evento: o teste faz o mesmo e devolve o que o ouvinte marcou
  dispatch(type, event = {}) {
    const seen = { prevented: false, ...event, preventDefault: () => (seen.prevented = true) };
    this.listeners.get(type)?.(seen);
    return seen;
  }

  focus() {
    this.focused += 1;
  }

  setAttribute(name, value) {
    this.attributes.set(name, String(value));
  }

  getAttribute(name) {
    return this.attributes.get(name) ?? null;
  }

  descendants() {
    return this.children.flatMap((child) => [child, ...child.descendants()]);
  }

  querySelector(selector) {
    return this.querySelectorAll(selector)[0] ?? null;
  }

  querySelectorAll(selector) {
    const wanted = selector.startsWith(".") ? selector.slice(1) : null;
    return this.descendants().filter((item) =>
      wanted === null ? item.tag === selector : item.classes.includes(wanted),
    );
  }

  insertBefore(child, reference) {
    child.parent?.children.splice(child.parent.children.indexOf(child), 1);
    child.parent = this;
    this.children.splice(reference === null ? this.children.length : this.children.indexOf(reference), 0, child);
    child.moves += 1;
  }

  remove() {
    this.parent.children.splice(this.parent.children.indexOf(this), 1);
    this.parent = null;
    this.removed = true;
  }

  cloneNode() {
    const copy = new FakeElement(this.classes, this.children.map((child) => child.cloneNode()));
    copy.tag = this.tag;
    return copy;
  }
}

function tagged(tag, classes = []) {
  const element = new FakeElement(classes);
  element.tag = tag;
  return element;
}

function buildPage() {
  const folderTemplate = tagged("li", ["folder"]);
  folderTemplate.append(tagged("span", ["folder-name"]));
  folderTemplate.append(tagged("span", ["badge-label"]));
  folderTemplate.append(tagged("use"));
  const template = new FakeElement();
  template.append(folderTemplate);

  const counts = new FakeElement();
  const countItems = {};
  for (const state of ["working", "waiting", "stopped", "no_signal", "unknown"]) {
    const item = tagged("li", ["count"]);
    item.setAttribute("data-state", state);
    item.append(tagged("span", ["count-number"]));
    item.hidden = state === "unknown";
    counts.append(item);
    countItems[state] = item;
  }
  counts.hidden = true;

  const statusMessage = new FakeElement();
  statusMessage.textContent = "Conectando ao servidor…";
  const panelElements = Object.fromEntries(
    [
      "terminal-panel",
      "terminal-project",
      "terminal-close",
      "terminal-message",
      "token-form",
      "token-input",
      "token-error",
      "terminal-session",
      "terminal-fullscreen",
      "access",
      "access-until",
      "access-leave",
    ].map((id) => [id, Object.assign(new FakeElement(), { hidden: id !== "terminal-project" })]),
  );
  panelElements["terminal-project"].hidden = false;
  const sessionTemplate = tagged("li");
  sessionTemplate.append(tagged("button"));
  const sessionTemplateHolder = new FakeElement();
  sessionTemplateHolder.append(sessionTemplate);
  return {
    ...panelElements,
    "session-buttons": tagged("ul"),
    "session-template": sessionTemplateHolder,
    "terminal-frame": new FakeElement(),
    folders: new FakeElement(),
    "folder-template": template,
    counts,
    "status-message": statusMessage,
    "connection-banner": Object.assign(new FakeElement(), { hidden: true }),
    countItems,
  };
}

function fakeStorage(initial = {}) {
  const data = new Map(Object.entries(initial));
  const writes = [];
  return {
    data,
    writes,
    getItem: (key) => (data.has(key) ? data.get(key) : null),
    setItem(key, value) {
      writes.push(value);
      data.set(key, value);
    },
  };
}

function project(name, state = "stopped", label = state) {
  return { name, state, label };
}

let instance = 0;

// abre a tela com o main.js de verdade, num navegador de mentira, e devolve o que o teste precisa para
// mudar o que o servidor responde e esperar a próxima consulta
async function openScreen({ storage = fakeStorage(), snapshot = [], hash = "" } = {}) {
  const page = buildPage();
  const timers = new Set();
  const state = {
    snapshot,
    failing: false,
    terminals: { enabled: true, sessionsStatus: 200 },
    asked: [],
    replaced: [],
    // o cookie do acesso, do lado do servidor de mentira
    signedIn: false,
    auth: [],
    order: [],
    posted: [],
  };
  const body = { dataset: {} };
  globalThis.document = {
    getElementById: (id) => page[id],
    body,
    visibilityState: "visible",
    addEventListener() {},
  };
  const location = { hash, pathname: "/", search: "" };
  const history = {
    replaceState: (...args) => {
      state.replaced.push(args);
      state.order.push("replace");
    },
  };
  globalThis.BroadcastChannel = class {
    constructor(name) {
      this.name = name;
    }
    postMessage(message) {
      state.posted.push(message);
    }
    addEventListener() {}
  };
  globalThis.window =
    storage instanceof Error
      ? {
          get localStorage() {
            throw storage;
          },
          location,
          history,
        }
      : { localStorage: storage, location, history };
  globalThis.fetch = async (url, options) => {
    if (state.failing) {
      throw new Error("sem rede");
    }
    if (["/terminals/access", "/terminals/login", "/terminals/logout"].includes(url)) {
      state.auth.push({ url, options });
      state.order.push(`fetch ${url}`);
      if (url === "/terminals/login") {
        state.signedIn = true;
      } else if (url === "/terminals/logout") {
        state.signedIn = false;
      }
      const status = state.signedIn || url === "/terminals/logout" ? 200 : 401;
      return { ok: status === 200, status, json: async () => ({ expires_in: 28_800 }) };
    }
    if (url === "/terminals/status") {
      state.asked.push({ url, options });
      return { ok: true, status: 200, json: async () => ({ enabled: state.terminals.enabled }) };
    }
    if (url.startsWith("/terminals/sessions")) {
      state.asked.push({ url, options });
      const status = state.terminals.sessionsStatus;
      return {
        ok: status === 200,
        status,
        json: async () => ({ tmux: "ok", sessions: [] }),
      };
    }
    return { ok: true, json: async () => ({ projects: state.snapshot }) };
  };
  globalThis.setTimeout = (callback, delay) => {
    const timer = { callback, delay };
    timers.add(timer);
    return timer;
  };
  globalThis.clearTimeout = (timer) => timers.delete(timer);

  instance += 1;
  await import(`${MAIN_URL}?instance=${instance}`);
  await settle();

  return {
    page,
    body,
    state,
    folderNames: () => page.folders.children.map((folder) => folder.getAttribute("data-name")),
    folder: (name) => page.folders.children.find((item) => item.getAttribute("data-name") === name),
    number: (stateName) => page.countItems[stateName].querySelector(".count-number").textContent,
    async poll(next) {
      if (next !== undefined) {
        state.snapshot = next;
      }
      const due = [...timers].find((timer) => timer.delay === 1000);
      timers.delete(due);
      due.callback();
      await settle();
    },
  };
}

function settle() {
  return new Promise((resolve) => setImmediate(resolve));
}

test("the folders appear in the order received, with name, state, label, icon, color and counts", async () => {
  const screen = await openScreen({
    snapshot: [project("api", "working", "trabalhando"), project("site", "waiting", "esperando você")],
  });

  assert.deepEqual(screen.folderNames(), ["api", "site"]);
  const api = screen.folder("api");
  assert.equal(api.getAttribute("data-state"), "working");
  assert.equal(api.querySelector(".badge-label").textContent, "trabalhando");
  assert.equal(api.querySelector("use").getAttribute("href"), "#icon-working");
  assert.equal(api.querySelector(".folder-name").textContent, "api");
  assert.match(api.getAttribute("data-color"), /^(\d|1[01])$/);
  assert.equal(screen.number("working"), "1");
  assert.equal(screen.number("waiting"), "1");
  assert.equal(screen.number("stopped"), "0");
  assert.equal(screen.page.counts.hidden, false);
});

test("a folder that only changed state is updated in place: same element, never moved", async () => {
  const screen = await openScreen({ snapshot: [project("api"), project("site"), project("docs")] });
  const before = screen.page.folders.children.slice();
  before.forEach((folder) => {
    folder.moves = 0;
  });

  await screen.poll([project("api"), project("site", "waiting", "esperando você"), project("docs")]);

  assert.deepEqual(screen.page.folders.children, before);
  assert.deepEqual(before.map((folder) => folder.moves), [0, 0, 0]);
  assert.equal(screen.folder("site").getAttribute("data-state"), "waiting");
  assert.equal(screen.folder("site").querySelector("use").getAttribute("href"), "#icon-waiting");
  assert.equal(screen.number("waiting"), "1");
  assert.equal(screen.number("stopped"), "2");
});

test("a folder changes color only when the set of names changes, never with a state change", async () => {
  const screen = await openScreen({ snapshot: [project("api"), project("site")] });
  const colors = () => screen.page.folders.children.map((folder) => folder.getAttribute("data-color"));
  const first = colors();

  await screen.poll([project("api", "working"), project("site", "waiting")]);
  await screen.poll([project("api", "stopped"), project("site", "no_signal")]);

  assert.deepEqual(colors(), first);
});

test("a new project does not change the color of the ones that were already there", async () => {
  const screen = await openScreen({ snapshot: [project("api"), project("site")] });
  const apiColor = screen.folder("api").getAttribute("data-color");
  const siteColor = screen.folder("site").getAttribute("data-color");

  await screen.poll([project("api"), project("site"), project("docs")]);

  assert.equal(screen.folder("api").getAttribute("data-color"), apiColor);
  assert.equal(screen.folder("site").getAttribute("data-color"), siteColor);
  assert.equal(new Set(screen.page.folders.children.map((f) => f.getAttribute("data-color"))).size, 3);
});

test("the color map is written only when it changed", async () => {
  const storage = fakeStorage();
  const screen = await openScreen({ storage, snapshot: [project("api")] });
  assert.equal(storage.writes.length, 1);

  await screen.poll([project("api", "working")]);
  await screen.poll([project("api", "waiting")]);
  assert.equal(storage.writes.length, 1);

  await screen.poll([project("api", "waiting"), project("site")]);
  assert.equal(storage.writes.length, 2);
  assert.deepEqual(Object.keys(JSON.parse(storage.data.get(KEY))).sort(), ["api", "site"]);
});

test("a color saved before is used when the screen opens", async () => {
  const storage = fakeStorage({ [KEY]: JSON.stringify({ api: 7 }) });

  const screen = await openScreen({ storage, snapshot: [project("api")] });

  assert.equal(screen.folder("api").getAttribute("data-color"), "7");
  assert.equal(storage.writes.length, 0);
});

test("a color another tab saved wins over the one in memory when the names change", async () => {
  const storage = fakeStorage();
  const screen = await openScreen({ storage, snapshot: [project("api")] });
  storage.data.set(KEY, JSON.stringify({ api: 2 }));

  await screen.poll([project("api"), project("site")]);

  assert.equal(screen.folder("api").getAttribute("data-color"), "2");
});

test("a removed project leaves the list, the counts and the saved map, and frees its color", async () => {
  const storage = fakeStorage();
  const screen = await openScreen({ storage, snapshot: [project("api"), project("site")] });
  const gone = screen.folder("site");

  await screen.poll([project("api")]);

  assert.equal(gone.removed, true);
  assert.deepEqual(screen.folderNames(), ["api"]);
  assert.equal(screen.number("stopped"), "1");
  assert.deepEqual(Object.keys(JSON.parse(storage.data.get(KEY))), ["api"]);
});

test("a new order from the server moves the folders without creating them again", async () => {
  const screen = await openScreen({ snapshot: [project("api"), project("site"), project("docs")] });
  const elements = Object.fromEntries(screen.folderNames().map((name) => [name, screen.folder(name)]));

  await screen.poll([project("docs"), project("api"), project("site")]);

  assert.deepEqual(screen.folderNames(), ["docs", "api", "site"]);
  assert.equal(screen.folder("api"), elements.api);
  assert.equal(screen.folder("docs"), elements.docs);
});

test("the unknown count and the whole strip stay hidden until there is something to show", async () => {
  const screen = await openScreen({ snapshot: [] });
  assert.equal(screen.page.counts.hidden, true);

  await screen.poll([project("api", "working")]);
  assert.equal(screen.page.counts.hidden, false);
  assert.equal(screen.page.countItems.unknown.hidden, true);

  await screen.poll([project("api", "explodindo", "qualquer coisa")]);
  assert.equal(screen.page.countItems.unknown.hidden, false);
  assert.equal(screen.number("unknown"), "1");
  assert.equal(screen.folder("api").getAttribute("data-state"), "unknown");
  assert.equal(screen.folder("api").querySelector("use").getAttribute("href"), "#icon-unknown");

  await screen.poll([]);
  assert.equal(screen.page.counts.hidden, true);
});

test("the status message follows the connection and the list", async () => {
  const screen = await openScreen({ snapshot: [] });
  const message = screen.page["status-message"];
  assert.equal(message.textContent, "Nenhum projeto cadastrado.");
  assert.equal(message.hidden, false);

  await screen.poll([project("api")]);
  assert.equal(message.hidden, true);
});

test("with the server gone the folders stay, the banner shows, and it hides again on recovery", async () => {
  const screen = await openScreen({ snapshot: [project("api", "working")] });
  assert.equal(screen.body.dataset.connection, "connected");
  assert.equal(screen.page["connection-banner"].hidden, true);

  screen.state.failing = true;
  await screen.poll();
  assert.equal(screen.body.dataset.connection, "lost");
  assert.equal(screen.page["connection-banner"].hidden, false);
  assert.deepEqual(screen.folderNames(), ["api"]);
  assert.equal(screen.number("working"), "1");

  screen.state.failing = false;
  await screen.poll();
  assert.equal(screen.body.dataset.connection, "connected");
  assert.equal(screen.page["connection-banner"].hidden, true);
});

test("without a usable storage the colors still come out of the names, with no error", async () => {
  for (const blocked of [null, new Error("bloqueado")]) {
    const screen = await openScreen({ storage: blocked, snapshot: [project("api"), project("site")] });

    const colors = screen.page.folders.children.map((folder) => folder.getAttribute("data-color"));
    assert.equal(new Set(colors).size, 2);
    assert.equal(screen.folder("api").getAttribute("data-color"), "11");
  }
});

test("a storage that fails to write does not stop the screen", async () => {
  const storage = fakeStorage();
  storage.setItem = () => {
    throw new Error("cheio");
  };

  const screen = await openScreen({ storage, snapshot: [project("api", "working")] });

  assert.deepEqual(screen.folderNames(), ["api"]);
  assert.equal(screen.number("working"), "1");
});

const TOKEN = "AbC_-9xyz";
const PROJECTS = [project("api", "working"), project("site", "stopped")];

test("a click on a folder opens the terminal panel of that project", async () => {
  const screen = await openScreen({ snapshot: PROJECTS, hash: `#token=${TOKEN}` });

  screen.folder("site").dispatch("click");
  await settle();

  assert.equal(screen.page["terminal-panel"].hidden, false);
  assert.equal(screen.page["terminal-project"].textContent, "site");
  const sessions = screen.state.asked.find((call) => call.url.startsWith("/terminals/sessions"));
  assert.equal(sessions.url, "/terminals/sessions?project=site");
  assert.equal(sessions.options.headers, undefined, "a lista vai só com o cookie do navegador");
  assert.equal(JSON.stringify(sessions).includes(TOKEN), false);
});

test("Enter and Space open the panel and the page does not scroll with the space", async () => {
  const screen = await openScreen({ snapshot: PROJECTS });

  for (const key of ["Enter", " "]) {
    screen.page["terminal-panel"].hidden = true;
    const event = screen.folder("api").dispatch("keydown", { key });
    await settle();

    assert.equal(event.prevented, true, JSON.stringify(key));
    assert.equal(screen.page["terminal-panel"].hidden, false, JSON.stringify(key));
  }
});

test("no other key opens the panel", async () => {
  const screen = await openScreen({ snapshot: PROJECTS });

  for (const key of ["a", "Tab", "Escape", "ArrowDown", "Shift"]) {
    const event = screen.folder("api").dispatch("keydown", { key });

    assert.equal(event.prevented, false, key);
  }
  await settle();
  assert.equal(screen.page["terminal-panel"].hidden, true);
  assert.deepEqual(screen.state.asked, []);
});

test("opening and closing the panel leaves the focus on the folder and never moves a folder", async () => {
  const screen = await openScreen({ snapshot: PROJECTS });
  const folder = screen.folder("api");
  const movesBefore = screen.page.folders.children.map((item) => item.moves);

  folder.dispatch("click");
  await settle();
  assert.equal(folder.focused, 0, "abrir não leva o foco para o quadro");

  screen.page["terminal-close"].dispatch("click");
  assert.equal(screen.page["terminal-panel"].hidden, true);
  assert.equal(folder.focused, 1, "fechar devolve o foco à pasta");
  assert.deepEqual(
    screen.page.folders.children.map((item) => item.moves),
    movesBefore,
  );
  assert.deepEqual(screen.folderNames(), ["api", "site"]);
});

test("the token of the link is taken out of the address of the page before it is sent", async () => {
  const screen = await openScreen({ snapshot: PROJECTS, hash: `#token=${TOKEN}` });

  assert.deepEqual(screen.state.replaced, [[null, "", "/"]]);
  assert.deepEqual(screen.state.order.slice(0, 2), ["replace", "fetch /terminals/login"]);
  assert.equal(screen.state.auth[0].options.body, JSON.stringify({ token: TOKEN }));
  assert.equal(screen.state.auth.filter((call) => call.url === "/terminals/login").length, 1);
});

test("the token never goes to the storage, to a cookie or to the other tabs", async () => {
  const storage = fakeStorage();
  const screen = await openScreen({ storage, snapshot: PROJECTS, hash: `#token=${TOKEN}` });

  screen.folder("api").dispatch("click");
  await settle();

  assert.equal(
    storage.writes.some((value) => value.includes(TOKEN)),
    false,
  );
  assert.equal("cookie" in globalThis.document, false);
  assert.deepEqual(screen.state.posted, ["entered"]);
});

test("without a token in the address the page only asks if there is an access", async () => {
  const screen = await openScreen({ snapshot: PROJECTS });

  assert.deepEqual(
    screen.state.auth.map((call) => call.url),
    ["/terminals/access"],
  );
  assert.deepEqual(screen.state.replaced, []);
  assert.equal(screen.page.access.hidden, true);
});

test("with an access the bar shows until when, and leaving hides it and tells the other tabs", async () => {
  const screen = await openScreen({ snapshot: PROJECTS, hash: `#token=${TOKEN}` });

  assert.equal(screen.page.access.hidden, false);
  assert.match(screen.page["access-until"].textContent, /^Acesso até (amanhã, )?\d\d:\d\d$/);

  screen.page["access-leave"].dispatch("click");
  await settle();

  assert.equal(screen.page.access.hidden, true);
  assert.deepEqual(screen.state.posted, ["entered", "left"]);
  assert.equal(screen.state.auth.at(-1).url, "/terminals/logout");
});

test("with the view off the folder click shows the message and asks for no sessions", async () => {
  const screen = await openScreen({ snapshot: PROJECTS });
  screen.state.terminals.enabled = false;

  screen.folder("api").dispatch("click");
  await settle();

  assert.equal(screen.page["terminal-message"].hidden, false);
  assert.match(screen.page["terminal-message"].textContent, /--view-terminals/);
  assert.equal(
    screen.state.asked.some((call) => call.url.startsWith("/terminals/sessions")),
    false,
  );
});

test("the sessions of the project become buttons and the first one loads in the frame", async () => {
  const screen = await openScreen({ snapshot: PROJECTS, hash: `#token=${TOKEN}` });
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async (url, options) => {
    if (url.startsWith("/terminals/sessions")) {
      return {
        ok: true,
        status: 200,
        json: async () => ({
          tmux: "ok",
          sessions: [{ name: "api-dev", columns: 200, rows: 50 }],
        }),
      };
    }
    return originalFetch(url, options);
  };

  screen.folder("api").dispatch("click");
  await settle();

  const buttons = screen.page["session-buttons"].children;
  assert.equal(buttons.length, 1);
  assert.equal(buttons[0].firstElementChild.textContent, "api-dev");
  assert.equal(
    screen.page["terminal-frame"].getAttribute("src"),
    "terminal.html#project=api&session=api-dev&embed=1",
  );
});

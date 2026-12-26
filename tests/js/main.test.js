import assert from "node:assert/strict";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import path from "node:path";

const MAIN_URL = pathToFileURL(path.resolve("src/cidadolandia/web/main.js")).href;
const KEY = "cidadolandia.cores";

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
  return {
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
async function openScreen({ storage = fakeStorage(), snapshot = [] } = {}) {
  const page = buildPage();
  const timers = new Set();
  const state = { snapshot, failing: false };
  const body = { dataset: {} };
  globalThis.document = {
    getElementById: (id) => page[id],
    body,
    visibilityState: "visible",
    addEventListener() {},
  };
  globalThis.window = storage instanceof Error ? { get localStorage() { throw storage; } } : { localStorage: storage };
  globalThis.fetch = async () => {
    if (state.failing) {
      throw new Error("sem rede");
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

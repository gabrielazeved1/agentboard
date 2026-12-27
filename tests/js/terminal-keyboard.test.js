import assert from "node:assert/strict";
import { test } from "node:test";

import {
  bindKeyboard,
  cleanPaste,
  createKeyboardModel,
  EXIT_KEY,
  isExitKey,
  isTerminalReport,
  keyboardState,
  keyboardText,
  PASTE_MAX_CHARS,
  renderKeyboard,
} from "../../src/cidadolandia/web/terminal-keyboard.js";

const CONNECTIONS = ["connecting", "live", "stale", "ended", "left", "refused", "needs-token"];
const CONTROLS = ["unknown", "off", "on"];
const STATES = ["typing", "unfocused", "view-only", "offline", "ended", "left", "waiting"];

test("an ended connection is ended, whatever else is true", () => {
  for (const control of CONTROLS) {
    for (const focused of [true, false]) {
      assert.equal(keyboardState({ connection: "ended", control, focused }), "ended");
    }
  }
});

test("a connection that left the project is left, whatever else is true", () => {
  for (const control of CONTROLS) {
    for (const focused of [true, false]) {
      assert.equal(keyboardState({ connection: "left", control, focused }), "left");
    }
  }
});

test("a stale connection is offline", () => {
  for (const control of CONTROLS) {
    for (const focused of [true, false]) {
      assert.equal(keyboardState({ connection: "stale", control, focused }), "offline");
    }
  }
});

test("connecting, needing the token or refused is waiting", () => {
  for (const connection of ["connecting", "needs-token", "refused"]) {
    for (const control of CONTROLS) {
      for (const focused of [true, false]) {
        assert.equal(keyboardState({ connection, control, focused }), "waiting");
      }
    }
  }
});

test("a live connection with the control still unknown is waiting", () => {
  assert.equal(keyboardState({ connection: "live", control: "unknown", focused: true }), "waiting");
  assert.equal(keyboardState({ connection: "live", control: "unknown", focused: false }), "waiting");
});

test("a live connection with the control off is view-only, focused or not", () => {
  assert.equal(keyboardState({ connection: "live", control: "off", focused: true }), "view-only");
  assert.equal(keyboardState({ connection: "live", control: "off", focused: false }), "view-only");
});

test("a live connection with the control on is typing when focused and unfocused otherwise", () => {
  assert.equal(keyboardState({ connection: "live", control: "on", focused: true }), "typing");
  assert.equal(keyboardState({ connection: "live", control: "on", focused: false }), "unfocused");
});

test("exactly one combination of connection, control and focus is typing", () => {
  const typing = [];
  for (const connection of CONNECTIONS) {
    for (const control of CONTROLS) {
      for (const focused of [true, false]) {
        if (keyboardState({ connection, control, focused }) === "typing") {
          typing.push({ connection, control, focused });
        }
      }
    }
  }
  assert.deepEqual(typing, [{ connection: "live", control: "on", focused: true }]);
});

test("a connection state nobody knows never types", () => {
  assert.equal(keyboardState({ connection: "other", control: "on", focused: true }), "waiting");
});

test("every combination gives one of the seven states", () => {
  for (const connection of CONNECTIONS) {
    for (const control of CONTROLS) {
      for (const focused of [true, false]) {
        assert.ok(STATES.includes(keyboardState({ connection, control, focused })));
      }
    }
  }
});

test("keyboardText gives the exact text of each state", () => {
  const where = "api · dev";
  assert.equal(
    keyboardText("typing", "api", "dev"),
    `Digitando em ${where}. Para sair do terminal, aperte Shift+Esc.`,
  );
  assert.equal(
    keyboardText("unfocused", "api", "dev"),
    `O teclado não está indo ao terminal. Clique no terminal para digitar em ${where}.`,
  );
  assert.equal(
    keyboardText("view-only", "api", "dev"),
    `${where}: só para ver, o controle está desligado. Para digitar, reinicie o servidor com --view-terminals --control-terminals.`,
  );
  assert.equal(
    keyboardText("offline", "api", "dev"),
    `${where}: sem conexão com o servidor, nada que você digitar será enviado.`,
  );
  assert.equal(
    keyboardText("ended", "api", "dev"),
    `${where}: sessão encerrada, nada que você digitar será enviado.`,
  );
  assert.equal(
    keyboardText("left", "api", "dev"),
    `${where}: a sessão saiu da pasta do projeto, nada que você digitar será enviado.`,
  );
  assert.equal(
    keyboardText("waiting", "api", "dev"),
    `${where}: aguardando a conexão, nada será enviado.`,
  );
});

test("the seven texts are different and each one names the project and the session", () => {
  const texts = STATES.map((state) => keyboardText(state, "meu-projeto", "minha-sessão"));
  assert.equal(new Set(texts).size, STATES.length);
  for (const text of texts) {
    assert.ok(text.includes("meu-projeto · minha-sessão"), text);
  }
});

test("the model starts connecting, with the control unknown and without focus", () => {
  const model = createKeyboardModel(() => {});
  assert.equal(model.state(), "waiting");
  assert.equal(model.canSend(), false);
});

test("only a live connection with the control on and the focus can send", () => {
  const model = createKeyboardModel(() => {});
  model.setConnection("live");
  model.setControl("on");
  assert.equal(model.canSend(), false);
  model.setFocused(true);
  assert.equal(model.state(), "typing");
  assert.equal(model.canSend(), true);
  model.setFocused(false);
  assert.equal(model.canSend(), false);
});

test("the model says the control is off, on or unknown", () => {
  const model = createKeyboardModel(() => {});
  model.setConnection("live");
  model.setControl("off");
  assert.equal(model.state(), "view-only");
  model.setControl("on");
  assert.equal(model.state(), "unfocused");
  model.setControl("unknown");
  assert.equal(model.state(), "waiting");
});

test("isControlOn says only whether the server turned the control on", () => {
  const model = createKeyboardModel(() => {});
  assert.equal(model.isControlOn(), false);
  model.setConnection("live");
  model.setControl("off");
  assert.equal(model.isControlOn(), false);
  model.setControl("on");
  assert.equal(model.isControlOn(), true);
  model.setConnection("stale");
  assert.equal(model.isControlOn(), false);
});

test("onChange is called only when the computed state changes", () => {
  const seen = [];
  const model = createKeyboardModel((state) => seen.push(state));
  model.setConnection("connecting");
  model.setFocused(false);
  model.setControl("unknown");
  assert.deepEqual(seen, []);
  model.setConnection("live");
  model.setControl("on");
  model.setControl("on");
  model.setFocused(true);
  model.setFocused(true);
  assert.deepEqual(seen, ["unfocused", "typing"]);
});

test("a change of the inputs that keeps the same state is not announced", () => {
  const seen = [];
  const model = createKeyboardModel((state) => seen.push(state));
  model.setConnection("live");
  model.setControl("off");
  model.setFocused(true);
  model.setFocused(false);
  assert.deepEqual(seen, ["view-only"]);
});

test("leaving typing and coming back keeps nothing", () => {
  const seen = [];
  const model = createKeyboardModel((state) => seen.push(state));
  model.setConnection("live");
  model.setControl("on");
  model.setFocused(true);
  model.setConnection("stale");
  assert.equal(model.state(), "offline");
  assert.equal(model.canSend(), false);
  model.setConnection("live");
  model.setControl("on");
  assert.equal(model.state(), "typing");
  assert.deepEqual(seen, ["unfocused", "typing", "offline", "waiting", "typing"]);
});

// a resposta do servidor sobre o controle vale para uma conexão só: a nova tem de responder de novo
test("a connection that is not live forgets what the server said about the control", () => {
  const model = createKeyboardModel(() => {});
  model.setConnection("live");
  model.setControl("on");
  model.setFocused(true);
  model.setConnection("connecting");
  model.setConnection("live");
  assert.equal(model.state(), "waiting");
  assert.equal(model.canSend(), false);
});


// um elemento de mentira que guarda os ouvintes, para o teste disparar eventos e contar o que sobrou
class FakeTarget {
  constructor() {
    this.listeners = [];
    this.added = 0;
    this.removed = 0;
  }

  addEventListener(type, listener, options) {
    this.added += 1;
    this.listeners.push({ type, listener, options });
  }

  removeEventListener(type, listener) {
    const index = this.listeners.findIndex((l) => l.type === type && l.listener === listener);
    if (index >= 0) {
      this.removed += 1;
      this.listeners.splice(index, 1);
    }
  }

  dispatch(type, event = {}) {
    for (const { listener } of this.listeners.filter((l) => l.type === type)) {
      listener({ type, preventDefault() {}, stopPropagation() {}, ...event });
    }
  }
}

// o xterm de mentira: só o que a página usa dele
class FakeTerminal {
  constructor() {
    this.textarea = new FakeTarget();
    this.dataListeners = [];
    this.wheelHandler = null;
    this.keyHandler = null;
    this.focused = 0;
    this.blurred = 0;
    this.pasted = [];
  }

  onData(listener) {
    this.dataListeners.push(listener);
    return {
      dispose: () => {
        this.dataListeners = this.dataListeners.filter((l) => l !== listener);
      },
    };
  }

  emit(data) {
    for (const listener of this.dataListeners) {
      listener(data);
    }
  }

  attachCustomWheelEventHandler(handler) {
    this.wheelHandler = handler;
  }

  attachCustomKeyEventHandler(handler) {
    this.keyHandler = handler;
  }

  focus() {
    this.focused += 1;
  }

  blur() {
    this.blurred += 1;
  }

  paste(text) {
    this.pasted.push(text);
  }
}

function keyboardSetup({ sendResult = true } = {}) {
  const terminal = new FakeTerminal();
  const container = new FakeTarget();
  const win = new FakeTarget();
  const doc = new FakeTarget();
  doc.visibilityState = "visible";
  const model = createKeyboardModel(() => {});
  const sent = [];
  const notices = [];
  const dispose = bindKeyboard({
    terminal,
    container,
    model,
    send: (text) => {
      sent.push(text);
      return sendResult;
    },
    notify: (kind) => notices.push(kind),
    focusStatus: () => {},
    win,
    doc,
  });
  return { terminal, container, win, doc, model, sent, notices, dispose };
}

function readyToType(context) {
  context.model.setConnection("live");
  context.model.setControl("on");
  context.terminal.textarea.dispatch("focus");
}

test("in typing what the terminal gives is sent", () => {
  const context = keyboardSetup();
  readyToType(context);

  context.terminal.emit("ls\r");

  assert.equal(context.model.state(), "typing");
  assert.deepEqual(context.sent, ["ls\r"]);
});

test("in any other state nothing is sent and nothing is kept for later", () => {
  const context = keyboardSetup();
  const steps = [
    () => {},
    () => context.model.setConnection("live"),
    () => context.model.setControl("off"),
    () => context.model.setControl("on"),
    () => context.model.setConnection("stale"),
    () => context.model.setConnection("ended"),
    () => context.model.setConnection("left"),
  ];
  for (const step of steps) {
    step();
    context.terminal.emit("guardado?");
  }
  assert.deepEqual(context.sent, []);

  context.model.setConnection("live");
  context.model.setControl("on");
  context.terminal.textarea.dispatch("focus");
  context.terminal.emit("agora");

  assert.deepEqual(context.sent, ["agora"]);
});

test("the unfocused state sends nothing", () => {
  const context = keyboardSetup();
  context.model.setConnection("live");
  context.model.setControl("on");

  context.terminal.emit("a");

  assert.equal(context.model.state(), "unfocused");
  assert.deepEqual(context.sent, []);
});

test("a send that did not go out is told once", () => {
  const context = keyboardSetup({ sendResult: false });
  readyToType(context);

  context.terminal.emit("a");

  assert.deepEqual(context.notices, ["input-failed"]);
});

const REPORTS = [
  "\x1b[<0;10;5M",
  "\x1b[<0;10;5m",
  "\x1b[<64;1;1M",
  "\x1b[32;10;5M",
  "\x1b[M !!",
  "\x1b[M#\x7f\x7f",
  "\x1b[I",
  "\x1b[O",
  "\x1b[<35;1;1M\x1b[<35;2;1M",
];
const NOT_REPORTS = [
  "a",
  "\r",
  "\x1b[A",
  "\x1b[1;5C",
  "\x1b[Z",
  "\x03",
  "\x1b",
  "\x1bOP",
  "\x1b[15~",
  "ls \x1b[<0;10;5M",
  "\x1b[<0;10;5Mls",
  "\x1b[200~texto\x1b[201~",
  "",
];

test("isTerminalReport knows a whole mouse or focus report", () => {
  for (const report of REPORTS) {
    assert.equal(isTerminalReport(report), true, JSON.stringify(report));
  }
});

test("isTerminalReport refuses keys, text and a report mixed with something else", () => {
  for (const data of NOT_REPORTS) {
    assert.equal(isTerminalReport(data), false, JSON.stringify(data));
  }
});

test("a whole report is never sent, even while typing", () => {
  const context = keyboardSetup();
  readyToType(context);

  for (const report of REPORTS) {
    context.terminal.emit(report);
  }

  assert.deepEqual(context.sent, []);
});

test("the wheel is given to a handler that refuses it", () => {
  const context = keyboardSetup();

  assert.equal(typeof context.terminal.wheelHandler, "function");
  assert.equal(context.terminal.wheelHandler({}), false);
});

test("the focus of the terminal's textarea is what makes it typing", () => {
  const context = keyboardSetup();
  context.model.setConnection("live");
  context.model.setControl("on");

  context.terminal.textarea.dispatch("focus");
  assert.equal(context.model.state(), "typing");
  context.terminal.textarea.dispatch("blur");
  assert.equal(context.model.state(), "unfocused");
});

test("binding the keyboard does not take the focus", () => {
  const context = keyboardSetup();

  assert.equal(context.terminal.focused, 0);
  assert.equal(context.model.state(), "waiting");
});

test("dispose removes every listener it added and stops the data", () => {
  const context = keyboardSetup();
  readyToType(context);

  context.dispose();
  context.terminal.emit("depois");

  assert.deepEqual(context.sent, []);
  assert.equal(context.terminal.dataListeners.length, 0);
  for (const target of [context.terminal.textarea, context.container, context.win, context.doc]) {
    assert.equal(target.removed, target.added);
    assert.equal(target.listeners.length, 0);
  }
});


function fakeElements() {
  const attributes = {};
  return {
    keyboardState: { textContent: "" },
    page: { dataset: {} },
    readonlyTag: { hidden: false },
    terminal: {
      setAttribute: (name, value) => {
        attributes[name] = value;
      },
      attributes,
    },
  };
}

test("renderKeyboard writes the text of the state and marks the body", () => {
  const elements = fakeElements();

  renderKeyboard({ state: "typing", project: "api", session: "dev", elements });

  assert.equal(elements.keyboardState.textContent, keyboardText("typing", "api", "dev"));
  assert.equal(elements.page.dataset.keyboard, "typing");
});

test("the read-only tag shows only while view-only or still waiting", () => {
  for (const state of STATES) {
    const elements = fakeElements();
    renderKeyboard({ state, project: "api", session: "dev", elements });
    const visible = state === "view-only" || state === "waiting";
    assert.equal(elements.readonlyTag.hidden, !visible, state);
  }
});

test("the terminal is named by its session and project, with the way out when one can type", () => {
  const expected = {
    typing: "Terminal da sessão dev do projeto api. Aperte Shift+Esc para sair.",
    unfocused: "Terminal da sessão dev do projeto api. Aperte Shift+Esc para sair.",
    "view-only": "Terminal da sessão dev do projeto api",
    offline: "Terminal da sessão dev do projeto api",
    ended: "Terminal da sessão dev do projeto api",
    left: "Terminal da sessão dev do projeto api",
    waiting: "Terminal da sessão dev do projeto api",
  };
  for (const state of STATES) {
    const elements = fakeElements();
    renderKeyboard({ state, project: "api", session: "dev", elements });
    assert.equal(elements.terminal.attributes["aria-label"], expected[state], state);
  }
});

test("two projects and two sessions give their own texts in every state", () => {
  for (const state of STATES) {
    for (const [project, session] of [
      ["site", "build"],
      ["api", "testes longos"],
    ]) {
      const elements = fakeElements();
      renderKeyboard({ state, project, session, elements });
      assert.ok(elements.keyboardState.textContent.includes(`${project} · ${session}`), state);
      assert.ok(elements.terminal.attributes["aria-label"].includes(session), state);
      assert.ok(elements.terminal.attributes["aria-label"].includes(project), state);
    }
  }
});

test("only what is typed in typing is sent, and nothing typed stays in the model", () => {
  const context = keyboardSetup();
  context.terminal.emit("SEGREDO-ESPERANDO");
  context.model.setConnection("live");
  context.model.setControl("off");
  context.terminal.emit("SEGREDO-SO-VER");
  context.model.setControl("on");
  context.terminal.emit("SEGREDO-SEM-FOCO");
  context.terminal.textarea.dispatch("focus");
  context.terminal.emit("enviado");
  context.model.setConnection("stale");
  context.terminal.emit("SEGREDO-SEM-CONEXAO");

  assert.deepEqual(context.sent, ["enviado"]);
  const kept = JSON.stringify([Object.keys(context.model), context.model.state()]);
  for (const text of ["SEGREDO", "enviado"]) {
    assert.equal(kept.includes(text), false, text);
  }
});


test("cleanPaste removes the invisible control characters and keeps tab, line breaks and the rest", () => {
  assert.equal(cleanPaste("ls\x1b[201~; echo X"), "ls[201~; echo X");
  assert.equal(cleanPaste("a\tb\nc\r\nd"), "a\tb\nc\r\nd");
  assert.equal(cleanPaste("\x00\x07\x08\x0b\x0c\x0e\x1f\x7f\x80\x9f"), "");
  assert.equal(cleanPaste("ação ñ 🙂 $(x) `y`"), "ação ñ 🙂 $(x) `y`");
});

test("the paste limit is 20000 characters", () => {
  assert.equal(PASTE_MAX_CHARS, 20000);
});

function pasteEvent(text) {
  const event = {
    prevented: 0,
    stopped: 0,
    clipboardData: { getData: (kind) => (kind === "text/plain" ? text : "") },
    preventDefault() {
      this.prevented += 1;
    },
    stopPropagation() {
      this.stopped += 1;
    },
  };
  return event;
}

function paste(context, text) {
  const event = pasteEvent(text);
  for (const { type, listener } of context.container.listeners) {
    if (type === "paste") {
      listener(event);
    }
  }
  return event;
}

test("the paste is heard on the container, in the capture phase", () => {
  const context = keyboardSetup();

  const listener = context.container.listeners.find((l) => l.type === "paste");

  assert.ok(listener);
  assert.equal(listener.options?.capture, true);
});

test("a paste while typing is cleaned and given to the terminal once, and the page does not paste", () => {
  const context = keyboardSetup();
  readyToType(context);

  const event = paste(context, "echo\x1b oi\n");

  assert.deepEqual(context.terminal.pasted, ["echo oi\n"]);
  assert.equal(event.prevented, 1);
  assert.equal(event.stopped, 1);
  assert.deepEqual(context.notices, []);
});

test("a paste of exactly 20000 characters goes, and one more is refused whole with a notice", () => {
  const context = keyboardSetup();
  readyToType(context);

  paste(context, "a".repeat(20000));
  const refused = paste(context, "a".repeat(20001));

  assert.equal(context.terminal.pasted.length, 1);
  assert.equal(context.terminal.pasted[0].length, 20000);
  assert.deepEqual(context.notices, ["paste-too-large"]);
  assert.equal(refused.prevented, 1);
});

test("the limit counts characters, so 20000 emoji still go", () => {
  const context = keyboardSetup();
  readyToType(context);

  paste(context, "🙂".repeat(20000));

  assert.equal(context.terminal.pasted.length, 1);
});

test("a paste outside typing is cancelled and neither pasted nor told", () => {
  const context = keyboardSetup();
  context.model.setConnection("live");
  context.model.setControl("on");

  const event = paste(context, "nao cola");

  assert.equal(event.prevented, 1);
  assert.deepEqual(context.terminal.pasted, []);
  assert.deepEqual(context.notices, []);
});

test("what the terminal gives for a protected paste is sent whole and is not a report", () => {
  const context = keyboardSetup();
  readyToType(context);
  const given = "\x1b[200~linha 1\rlinha 2\r\x1b[201~";

  context.terminal.emit(given);

  assert.equal(isTerminalReport(given), false);
  assert.deepEqual(context.sent, [given]);
});


test("a send that went out is told, so an old notice can go away", () => {
  const terminal = new FakeTerminal();
  const model = createKeyboardModel(() => {});
  const told = [];
  bindKeyboard({
    terminal,
    container: new FakeTarget(),
    model,
    send: (text) => text !== "falha",
    notify: (kind) => told.push(kind),
    onSent: () => told.push("sent"),
    focusStatus: () => {},
    win: new FakeTarget(),
    doc: new FakeTarget(),
  });
  model.setConnection("live");
  model.setControl("on");
  terminal.textarea.dispatch("focus");

  terminal.emit("falha");
  terminal.emit("ok");

  assert.deepEqual(told, ["input-failed", "sent"]);
});


function key(overrides) {
  return {
    type: "keydown",
    key: "Escape",
    shiftKey: false,
    ctrlKey: false,
    altKey: false,
    metaKey: false,
    ...overrides,
  };
}

test("the way out is Shift+Esc and only Shift+Esc pressed down", () => {
  assert.deepEqual(EXIT_KEY, { key: "Escape", shiftKey: true });
  assert.equal(isExitKey(key({ shiftKey: true })), true);
  for (const other of [
    key({}),
    key({ key: "Tab", shiftKey: true }),
    key({ shiftKey: true, ctrlKey: true }),
    key({ shiftKey: true, altKey: true }),
    key({ shiftKey: true, metaKey: true }),
    key({ shiftKey: true, type: "keyup" }),
    key({ shiftKey: true, type: "keypress" }),
  ]) {
    assert.equal(isExitKey(other), false, JSON.stringify(other));
  }
});

test("Shift+Esc leaves the terminal, moves the focus to the status and sends nothing", () => {
  const terminal = new FakeTerminal();
  const model = createKeyboardModel(() => {});
  const sent = [];
  let statusFocused = 0;
  bindKeyboard({
    terminal,
    container: new FakeTarget(),
    model,
    send: (text) => sent.push(text) > 0,
    notify: () => {},
    focusStatus: () => {
      statusFocused += 1;
    },
    win: new FakeTarget(),
    doc: new FakeTarget(),
  });
  model.setConnection("live");
  model.setControl("on");
  terminal.textarea.dispatch("focus");

  const goesOn = terminal.keyHandler(key({ shiftKey: true }));

  assert.equal(goesOn, false);
  assert.equal(terminal.blurred, 1);
  assert.equal(statusFocused, 1);
  assert.equal(model.state(), "unfocused");
  assert.deepEqual(sent, []);
});

test("Tab, Esc, Enter, arrows, Ctrl+C and the other keys go on to the terminal and keep the focus", () => {
  const context = keyboardSetup();
  readyToType(context);

  for (const event of [
    key({ key: "Tab" }),
    key({ key: "Tab", shiftKey: true }),
    key({}),
    key({ key: "Enter" }),
    key({ key: "ArrowUp" }),
    key({ key: "c", ctrlKey: true }),
    key({ key: "F1" }),
    key({ key: "b", altKey: true }),
    key({ shiftKey: true, type: "keyup" }),
  ]) {
    assert.equal(context.terminal.keyHandler(event), true, JSON.stringify(event));
  }
  assert.equal(context.terminal.blurred, 0);
  assert.equal(context.model.state(), "typing");
});

test("a window that loses the focus takes it from the terminal, and coming back sends nothing", () => {
  const context = keyboardSetup();
  readyToType(context);

  context.win.dispatch("blur");
  assert.equal(context.terminal.blurred, 1);
  assert.equal(context.model.state(), "unfocused");

  context.win.dispatch("focus");
  context.terminal.emit("depois de voltar");
  assert.equal(context.model.state(), "unfocused");
  assert.deepEqual(context.sent, []);

  context.terminal.textarea.dispatch("focus");
  context.terminal.emit("com clique");
  assert.deepEqual(context.sent, ["com clique"]);
});

test("a hidden tab takes the focus from the terminal and a visible one does not give it back", () => {
  const context = keyboardSetup();
  readyToType(context);

  context.doc.visibilityState = "hidden";
  context.doc.dispatch("visibilitychange");
  assert.equal(context.terminal.blurred, 1);
  assert.equal(context.model.state(), "unfocused");

  context.doc.visibilityState = "visible";
  context.doc.dispatch("visibilitychange");
  assert.equal(context.terminal.blurred, 1);
  assert.equal(context.model.state(), "unfocused");
});

test("clicking out of the terminal takes the focus", () => {
  const context = keyboardSetup();
  readyToType(context);

  context.terminal.textarea.dispatch("blur");

  assert.equal(context.model.state(), "unfocused");
});

test("the keyboard only hears the terminal, its textarea and the container, so the token field sends nothing", () => {
  const context = keyboardSetup();

  assert.deepEqual(
    context.terminal.textarea.listeners.map((l) => l.type).sort(),
    ["blur", "focus"],
  );
  assert.deepEqual(context.container.listeners.map((l) => l.type), ["paste"]);
  assert.deepEqual(context.win.listeners.map((l) => l.type), ["blur"]);
  assert.deepEqual(context.doc.listeners.map((l) => l.type), ["visibilitychange"]);
  assert.equal(context.terminal.dataListeners.length, 1);
});


test("a session that left the project sends nothing", () => {
  const context = keyboardSetup();
  readyToType(context);

  context.model.setConnection("left");
  context.terminal.emit("a");

  assert.equal(context.model.state(), "left");
  assert.deepEqual(context.sent, []);
});

test("nothing typed while offline goes out when the connection comes back", () => {
  const context = keyboardSetup();
  readyToType(context);
  context.model.setConnection("stale");
  context.terminal.emit("na queda");
  assert.equal(context.model.state(), "offline");

  context.model.setConnection("live");
  context.model.setControl("on");
  context.terminal.textarea.dispatch("focus");
  context.terminal.emit("depois");

  assert.deepEqual(context.sent, ["depois"]);
});

test("nothing typed while the token is wrong goes out with the new token", () => {
  const context = keyboardSetup();
  readyToType(context);
  context.model.setConnection("needs-token");
  assert.equal(context.model.state(), "waiting");
  context.terminal.emit("sem token");
  context.model.setConnection("refused");
  assert.equal(context.model.state(), "waiting");
  context.terminal.emit("recusado");

  context.model.setConnection("live");
  context.model.setControl("on");
  context.terminal.textarea.dispatch("focus");
  context.terminal.emit("com o token novo");

  assert.deepEqual(context.sent, ["com o token novo"]);
});

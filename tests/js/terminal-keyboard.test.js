import assert from "node:assert/strict";
import { test } from "node:test";

import {
  createKeyboardModel,
  keyboardState,
  keyboardText,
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

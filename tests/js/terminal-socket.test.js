import assert from "node:assert/strict";
import { test } from "node:test";

import * as socketModule from "../../src/agentboard/web/terminal-socket.js";

const { eventForClose, nextTerminalState, openTerminalSocket, socketUrl } = socketModule;
const TOKEN = "AbC_-9xyz";

// um WebSocket de mentira: o teste faz o que a rede faria
class FakeSocket {
  constructor(url) {
    this.url = url;
    this.sent = [];
    this.closed = false;
    this.binaryType = "blob";
  }

  send(message) {
    this.sent.push(message);
  }

  close() {
    this.closed = true;
  }

  open() {
    this.onopen();
  }

  receive(data) {
    this.onmessage({ data });
  }

  // o que a rede faz quando a conexão acaba, com ou sem fechamento limpo
  drop(code = 1006) {
    this.onclose({ code });
  }

  receiveText(object) {
    this.receive(JSON.stringify(object));
  }
}

function fakeTimers() {
  const timers = [];
  return {
    timers,
    setTimer(callback, delay) {
      const timer = { callback, delay, cancelled: false };
      timers.push(timer);
      return timer;
    },
    clearTimer(timer) {
      if (timer) {
        timer.cancelled = true;
      }
    },
    pending: () => timers.filter((timer) => !timer.cancelled && !timer.fired),
    fire() {
      const [timer] = timers.filter((item) => !item.cancelled && !item.fired);
      assert.ok(timer, "não há tentativa agendada");
      timer.fired = true;
      timer.callback();
    },
  };
}

function setup(overrides = {}) {
  const sockets = [];
  const events = { ready: [], data: [], resize: [], ended: [], state: [], lost: [], refused: [] };
  const handle = openTerminalSocket({
    url: "ws://127.0.0.1:8765/terminals/ws",
    createSocket: (url) => {
      const socket = new FakeSocket(url);
      sockets.push(socket);
      return socket;
    },
    project: "api",
    session: "api-dev",
    onReady: (columns, rows) => events.ready.push([columns, rows]),
    onOutput: (bytes) => events.data.push(bytes),
    onResize: (columns, rows) => events.resize.push([columns, rows]),
    onEnded: () => events.ended.push(true),
    onState: (state) => events.state.push(state),
    onAccessRefused: (reason) => events.lost.push(reason),
    onRefused: (code) => events.refused.push(code),
    setTimer: () => 1,
    clearTimer: () => {},
    ...overrides,
  });
  return { sockets, events, handle, socket: () => sockets[0] };
}

test("the state starts as connecting", () => {
  const { events } = setup();

  assert.deepEqual(events.state, ["connecting"]);
});

test("the socket goes to the address it was given and receives binary as arraybuffer", () => {
  const { socket } = setup();

  assert.equal(socket().url, "ws://127.0.0.1:8765/terminals/ws");
  assert.equal(socket().binaryType, "arraybuffer");
});

test("socketUrl always points to the same host and port as the page", () => {
  assert.equal(socketUrl({ host: "127.0.0.1:8765" }), "ws://127.0.0.1:8765/terminals/ws");
  assert.equal(socketUrl({ host: "localhost:9100" }), "ws://localhost:9100/terminals/ws");
});

test("on open it sends one text message with the three fields and never a token", () => {
  const { socket } = setup({ token: TOKEN });

  socket().open();

  assert.equal(socket().sent.length, 1);
  assert.deepEqual(JSON.parse(socket().sent[0]), {
    type: "open",
    project: "api",
    session: "api-dev",
  });
  assert.equal(socket().sent[0].includes(TOKEN), false);
});

test("nothing else is ever sent, whatever the server does", () => {
  const { socket } = setup();

  socket().open();
  socket().receiveText({ type: "ready", columns: 200, rows: 51 });
  socket().receive(new Uint8Array([104, 105]).buffer);
  socket().receiveText({ type: "resize", columns: 100, rows: 30 });
  socket().receiveText({ type: "ended" });

  assert.equal(socket().sent.length, 1);
});

test("ready gives the size to the page and the state becomes live", () => {
  const { socket, events } = setup();

  socket().open();
  socket().receiveText({ type: "ready", columns: 200, rows: 51 });

  assert.deepEqual(events.ready, [[200, 51]]);
  assert.deepEqual(events.state, ["connecting", "live"]);
});

test("a binary frame reaches the page as bytes", () => {
  const { socket, events } = setup();

  socket().receive(new Uint8Array([27, 91, 109]).buffer);

  assert.equal(events.data.length, 1);
  assert.ok(events.data[0] instanceof Uint8Array);
  assert.deepEqual([...events.data[0]], [27, 91, 109]);
});

test("resize and ended reach the page", () => {
  const { socket, events } = setup();

  socket().receiveText({ type: "resize", columns: 90, rows: 20 });
  socket().receiveText({ type: "ended" });

  assert.deepEqual(events.resize, [[90, 20]]);
  assert.deepEqual(events.ended, [true]);
});

test("a message the page does not know is ignored without an error", () => {
  const { socket, events } = setup();

  socket().receiveText({ type: "desconhecida" });
  socket().receive("isto não é json");

  assert.deepEqual(events.ready, []);
  assert.deepEqual(events.data, []);
});

test("the module exports nothing that sends and the handle only stops or sends input", () => {
  const { handle } = setup();

  for (const name of Object.keys(socketModule)) {
    assert.doesNotMatch(name, /send|write|input|type|key/i, name);
  }
  assert.deepEqual(Object.keys(handle), ["stop", "sendInput"]);
  assert.equal(JSON.stringify(handle).includes(TOKEN), false);
  assert.equal(handle.sendInput("x"), false);
});

test("stop closes the socket", () => {
  const { socket, handle } = setup();

  handle.stop();

  assert.equal(socket().closed, true);
});

const TRANSITIONS = [
  ["connecting", "ready", "live"],
  ["live", "dropped", "stale"],
  ["connecting", "dropped", "stale"],
  ["stale", "dropped", "stale"],
  ["stale", "retry", "connecting"],
  ["live", "ended", "ended"],
  ["connecting", "ended", "ended"],
  ["connecting", "refused", "refused"],
  ["live", "refused", "refused"],
  ["stale", "refused", "refused"],
];

for (const [from, event, to] of TRANSITIONS) {
  test(`nextTerminalState: ${from} + ${event} -> ${to}`, () => {
    assert.equal(nextTerminalState(from, event), to);
  });
}

test("ended and refused are final: no event leaves them", () => {
  for (const state of ["ended", "refused"]) {
    for (const event of ["ready", "dropped", "retry", "ended", "refused"]) {
      assert.equal(nextTerminalState(state, event), state, `${state} + ${event}`);
    }
  }
});

test("each close code becomes the event of the model", () => {
  assert.equal(eventForClose(1000), "ended");
  assert.equal(eventForClose(4401), "access-refused");
  assert.equal(eventForClose(4402), "access-expired");
  assert.equal(eventForClose(4410), "access-ended");
  for (const code of [4403, 4404, 1008, 1009, 4400]) {
    assert.equal(eventForClose(code), "refused", String(code));
  }
  for (const code of [4500, 1006, 1001, 1011, 1012]) {
    assert.equal(eventForClose(code), "dropped", String(code));
  }
});

test("ended does not reconnect: the close that follows it schedules nothing", () => {
  const timers = fakeTimers();
  const { socket, events } = setup(timers);

  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });
  socket().receiveText({ type: "ended" });
  socket().drop(1000);

  assert.equal(events.state.at(-1), "ended");
  assert.deepEqual(events.ended, [true]);
  assert.equal(timers.pending().length, 0);
});

test("a close with code 1000 but without the ended message is also the end", () => {
  const timers = fakeTimers();
  const { socket, events } = setup(timers);

  socket().open();
  socket().drop(1000);

  assert.equal(events.state.at(-1), "ended");
  assert.deepEqual(events.ended, [true]);
  assert.equal(timers.pending().length, 0);
});

test("a drop without a clean close goes stale and retries in 1 s", () => {
  const timers = fakeTimers();
  const { socket, sockets, events } = setup(timers);

  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });
  socket().drop(1006);

  assert.equal(events.state.at(-1), "stale");
  assert.deepEqual(
    timers.pending().map((timer) => timer.delay),
    [1000],
  );
  assert.equal(sockets.length, 1);

  timers.fire();

  assert.equal(sockets.length, 2);
  assert.equal(events.state.at(-1), "connecting");
});

test("the delay doubles up to 8 s and goes back to 1 s after a ready", () => {
  const timers = fakeTimers();
  const { sockets } = setup(timers);
  const delays = [];

  sockets[0].open();
  for (let attempt = 0; attempt < 6; attempt += 1) {
    sockets.at(-1).drop(1006);
    delays.push(timers.pending()[0].delay);
    timers.fire();
    sockets.at(-1).open();
  }
  assert.deepEqual(delays, [1000, 2000, 4000, 8000, 8000, 8000]);

  sockets.at(-1).receiveText({ type: "ready", columns: 80, rows: 24 });
  sockets.at(-1).drop(1006);

  assert.equal(timers.pending()[0].delay, 1000);
});

test("each attempt sends one open message and nothing else", () => {
  const timers = fakeTimers();
  const { sockets } = setup(timers);

  for (let attempt = 0; attempt < 3; attempt += 1) {
    sockets.at(-1).open();
    sockets.at(-1).receiveText({ type: "ready", columns: 80, rows: 24 });
    sockets.at(-1).drop(1006);
    timers.fire();
  }

  sockets.at(-1).open();
  for (const socket of sockets) {
    assert.equal(socket.sent.length, 1);
    assert.deepEqual(Object.keys(JSON.parse(socket.sent[0])), ["type", "project", "session"]);
  }
});

test("4500 is a drop on the server side and also retries", () => {
  const timers = fakeTimers();
  const { socket, events } = setup(timers);

  socket().open();
  socket().drop(4500);

  assert.equal(events.state.at(-1), "stale");
  assert.equal(timers.pending().length, 1);
});

// 4401 sem acesso, 4402 o acesso venceu, 4410 o acesso foi encerrado (Sair, ou trocado por um novo)
for (const [code, reason] of [
  [4401, "refused"],
  [4402, "expired"],
  [4410, "ended"],
]) {
  test(`${code} stops the retries and tells the page the access is ${reason}`, () => {
    const timers = fakeTimers();
    const { socket, events } = setup(timers);

    socket().open();
    socket().drop(code);

    assert.equal(events.state.at(-1), "refused");
    assert.deepEqual(events.lost, [reason]);
    assert.deepEqual(events.refused, []);
    assert.equal(timers.pending().length, 0);
  });

  test(`${code} on a terminal that was live also stops it for good`, () => {
    const timers = fakeTimers();
    const { socket, events } = setup(timers);

    socket().open();
    socket().receiveText({ type: "ready", columns: 80, rows: 24 });
    socket().drop(code);

    assert.equal(events.state.at(-1), "refused");
    assert.equal(events.lost.length, 1);
    assert.equal(timers.pending().length, 0);
  });
}

test("the page reconnects after entering again by opening another socket, with no token", () => {
  const sockets = [];
  const open = () =>
    openTerminalSocket({
      url: "ws://127.0.0.1:8765/terminals/ws",
      createSocket: (url) => {
        const socket = new FakeSocket(url);
        sockets.push(socket);
        return socket;
      },
      project: "api",
      session: "api-dev",
      onReady() {},
      onOutput() {},
      onResize() {},
      onEnded() {},
      onState() {},
      onAccessRefused: () => open(),
      onRefused() {},
      setTimer: () => 1,
      clearTimer() {},
    });

  open();
  sockets[0].open();
  sockets[0].drop(4401);
  sockets[1].open();

  assert.equal(sockets.length, 2);
  assert.deepEqual(JSON.parse(sockets[1].sent[0]), {
    type: "open",
    project: "api",
    session: "api-dev",
  });
});

for (const code of [4403, 4404, 1008, 1009, 4400]) {
  test(`${code} is refused for good: the page gets the code and nothing retries`, () => {
    const timers = fakeTimers();
    const { socket, events } = setup(timers);

    socket().open();
    socket().drop(code);

    assert.equal(events.state.at(-1), "refused");
    assert.deepEqual(events.refused, [code]);
    assert.deepEqual(events.lost, []);
    assert.equal(timers.pending().length, 0);
  });
}

test("stop cancels the pending retry and ignores what the old socket still says", () => {
  const timers = fakeTimers();
  const { socket, sockets, handle, events } = setup(timers);
  socket().open();
  socket().drop(1006);
  assert.equal(timers.pending().length, 1);

  handle.stop();
  const statesBefore = events.state.length;

  assert.equal(timers.pending().length, 0);
  assert.equal(sockets.length, 1);
  socket().drop(1006);
  assert.equal(events.state.length, statesBefore);
  assert.equal(timers.pending().length, 0);
});

test("stop on a live socket closes it and its own close does not start a retry", () => {
  const timers = fakeTimers();
  const { socket, handle } = setup(timers);
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });

  handle.stop();
  socket().drop(1000);

  assert.equal(socket().closed, true);
  assert.equal(timers.pending().length, 0);
});

test("a late message from a socket that was already replaced is ignored", () => {
  const timers = fakeTimers();
  const { sockets, events } = setup(timers);
  sockets[0].open();
  sockets[0].drop(1006);
  timers.fire();

  sockets[0].receiveText({ type: "ready", columns: 99, rows: 99 });

  assert.deepEqual(events.ready, []);
});

test("with the mode control the open message carries it", () => {
  const { socket } = setup({ mode: "control" });

  socket().open();

  assert.deepEqual(JSON.parse(socket().sent[0]), {
    type: "open",
    project: "api",
    session: "api-dev",
    mode: "control",
  });
});

test("with the mode view the open message carries it", () => {
  const { socket } = setup({ mode: "view" });

  socket().open();

  assert.equal(JSON.parse(socket().sent[0]).mode, "view");
});

test("without a mode the open message is the same as always, with no mode field", () => {
  const { socket } = setup();

  socket().open();

  assert.deepEqual(Object.keys(JSON.parse(socket().sent[0])), ["type", "project", "session"]);
});

test("the control frame reaches the page as true or false", () => {
  const controls = [];
  const { socket } = setup({ mode: "control", onControl: (enabled) => controls.push(enabled) });
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });

  socket().receiveText({ type: "control", enabled: true });
  socket().receiveText({ type: "control", enabled: false });

  assert.deepEqual(controls, [true, false]);
});

test("a control frame that does not say true is taken as off", () => {
  const controls = [];
  const { socket } = setup({ mode: "control", onControl: (enabled) => controls.push(enabled) });
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });

  socket().receiveText({ type: "control", enabled: "true" });
  socket().receiveText({ type: "control", enabled: 1 });
  socket().receiveText({ type: "control" });

  assert.deepEqual(controls, [false, false, false]);
});

test("a control frame before ready is ignored", () => {
  const controls = [];
  const { socket } = setup({ mode: "control", onControl: (enabled) => controls.push(enabled) });
  socket().open();

  socket().receiveText({ type: "control", enabled: true });

  assert.deepEqual(controls, []);
});

test("a control frame on a connection that was replaced is ignored", () => {
  const controls = [];
  const timers = fakeTimers();
  const { sockets } = setup({
    ...timers,
    mode: "control",
    onControl: (enabled) => controls.push(enabled),
  });
  sockets[0].open();
  sockets[0].drop(1006);
  timers.fire();

  sockets[0].receiveText({ type: "control", enabled: true });

  assert.deepEqual(controls, []);
});

test("every new connection must hear ready again before its control frame counts", () => {
  const controls = [];
  const timers = fakeTimers();
  const { sockets } = setup({
    ...timers,
    mode: "control",
    onControl: (enabled) => controls.push(enabled),
  });
  sockets[0].open();
  sockets[0].receiveText({ type: "ready", columns: 80, rows: 24 });
  sockets[0].receiveText({ type: "control", enabled: true });
  sockets[0].drop(1006);
  timers.fire();
  sockets[1].open();

  sockets[1].receiveText({ type: "control", enabled: true });
  assert.deepEqual(controls, [true]);

  sockets[1].receiveText({ type: "ready", columns: 80, rows: 24 });
  sockets[1].receiveText({ type: "control", enabled: true });
  assert.deepEqual(controls, [true, true]);
});

test("a page that does not listen to the control frame does not break", () => {
  const { socket } = setup({ mode: "control" });
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });

  assert.doesNotThrow(() => socket().receiveText({ type: "control", enabled: true }));
});


// a conexão pronta para digitar: aberta, com `ready` e com o controle ligado pelo servidor
function typingSetup(overrides = {}) {
  const context = setup({ mode: "control", ...overrides });
  context.socket().open();
  context.socket().receiveText({ type: "ready", columns: 80, rows: 24 });
  context.socket().receiveText({ type: "control", enabled: true });
  return context;
}

test("sendInput sends the input message and says it did", () => {
  const { socket, handle } = typingSetup();

  assert.equal(handle.sendInput("ls\r"), true);

  assert.equal(socket().sent.length, 2);
  assert.deepEqual(JSON.parse(socket().sent[1]), { type: "input", data: "ls\r" });
});

test("sendInput gives back only true or false, never the socket", () => {
  const { handle } = typingSetup();

  assert.equal(typeof handle.sendInput("a"), "boolean");
});

test("sendInput sends nothing before ready", () => {
  const { socket, handle } = setup({ mode: "control" });
  socket().open();
  socket().receiveText({ type: "control", enabled: true });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing before the control frame", () => {
  const { socket, handle } = setup({ mode: "control" });
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing when the server says the control is off", () => {
  const { socket, handle } = setup({ mode: "control" });
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });
  socket().receiveText({ type: "control", enabled: false });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing after the server turns the control off", () => {
  const { socket, handle } = typingSetup();
  socket().receiveText({ type: "control", enabled: false });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing on a connection opened only to view, even with the control on", () => {
  const { socket, handle } = typingSetup({ mode: "view" });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing on a connection opened without a mode", () => {
  const { socket, handle } = setup();
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });
  socket().receiveText({ type: "control", enabled: true });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing after stop", () => {
  const { socket, handle } = typingSetup();
  handle.stop();

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing after the session ended", () => {
  const { socket, handle } = typingSetup();
  socket().receiveText({ type: "ended" });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

test("sendInput sends nothing after a drop until the new connection hears ready and control", () => {
  const timers = fakeTimers();
  const { sockets, handle } = typingSetup(timers);
  sockets[0].drop(1006);

  assert.equal(handle.sendInput("perdido na queda"), false);
  timers.fire();
  sockets[1].open();
  assert.equal(handle.sendInput("perdido na volta"), false);
  sockets[1].receiveText({ type: "ready", columns: 80, rows: 24 });
  assert.equal(handle.sendInput("perdido antes do control"), false);
  sockets[1].receiveText({ type: "control", enabled: true });
  assert.equal(handle.sendInput("depois"), true);

  assert.equal(sockets[0].sent.length, 1);
  assert.deepEqual(
    sockets[1].sent.map((message) => JSON.parse(message).type),
    ["open", "input"],
  );
  assert.equal(JSON.parse(sockets[1].sent[1]).data, "depois");
});

test("each attempt still sends the open message only once", () => {
  const timers = fakeTimers();
  const { sockets } = typingSetup(timers);
  sockets[0].drop(1006);
  timers.fire();
  sockets[1].open();

  assert.equal(sockets[0].sent.filter((m) => JSON.parse(m).type === "open").length, 1);
  assert.equal(sockets[1].sent.filter((m) => JSON.parse(m).type === "open").length, 1);
});


test("left moves to a final state, tells the page and is not ended afterwards", () => {
  const timers = fakeTimers();
  const left = [];
  const { socket, events } = setup({ ...timers, mode: "control", onLeft: () => left.push(true) });
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });

  socket().receiveText({ type: "left" });
  socket().drop(1000);

  assert.deepEqual(left, [true]);
  assert.equal(events.state.at(-1), "left");
  assert.deepEqual(events.ended, []);
  assert.equal(timers.pending().length, 0);
});

test("left is final: no event takes the terminal out of it", () => {
  for (const event of ["ready", "dropped", "retry", "ended", "refused", "left"]) {
    assert.equal(nextTerminalState("left", event), "left", event);
  }
  assert.equal(nextTerminalState("live", "left"), "left");
});

test("input_failed tells the page and does not change the state", () => {
  const failed = [];
  const { socket, events } = setup({ mode: "control", onInputFailed: () => failed.push(true) });
  socket().open();
  socket().receiveText({ type: "ready", columns: 80, rows: 24 });
  const statesBefore = [...events.state];

  socket().receiveText({ type: "input_failed" });

  assert.deepEqual(failed, [true]);
  assert.deepEqual(events.state, statesBefore);
  assert.equal(socket().sent.length, 1);
});

test("after left nothing can be sent", () => {
  const { socket, handle } = typingSetup();

  socket().receiveText({ type: "left" });

  assert.equal(handle.sendInput("a"), false);
  assert.equal(socket().sent.length, 1);
});

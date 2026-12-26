import assert from "node:assert/strict";
import { test } from "node:test";

import * as socketModule from "../../src/cidadolandia/web/terminal-socket.js";

const { openTerminalSocket, socketUrl } = socketModule;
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

  receiveText(object) {
    this.receive(JSON.stringify(object));
  }
}

function setup(overrides = {}) {
  const sockets = [];
  const events = { ready: [], data: [], resize: [], ended: [], state: [] };
  const handle = openTerminalSocket({
    url: "ws://127.0.0.1:8765/terminals/ws",
    createSocket: (url) => {
      const socket = new FakeSocket(url);
      sockets.push(socket);
      return socket;
    },
    project: "api",
    session: "api-dev",
    token: TOKEN,
    onReady: (columns, rows) => events.ready.push([columns, rows]),
    onOutput: (bytes) => events.data.push(bytes),
    onResize: (columns, rows) => events.resize.push([columns, rows]),
    onEnded: () => events.ended.push(true),
    onState: (state) => events.state.push(state),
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

test("on open it sends one text message with the four fields", () => {
  const { socket } = setup();

  socket().open();

  assert.equal(socket().sent.length, 1);
  assert.deepEqual(JSON.parse(socket().sent[0]), {
    type: "open",
    token: TOKEN,
    project: "api",
    session: "api-dev",
  });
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

test("the module exports nothing that sends and the handle only stops", () => {
  const { handle } = setup();

  for (const name of Object.keys(socketModule)) {
    assert.doesNotMatch(name, /send|write|input|type|key/i, name);
  }
  assert.deepEqual(Object.keys(handle), ["stop"]);
  assert.equal(JSON.stringify(handle).includes(TOKEN), false);
});

test("stop closes the socket", () => {
  const { socket, handle } = setup();

  handle.stop();

  assert.equal(socket().closed, true);
});

import assert from "node:assert/strict";
import { test } from "node:test";

import { startWatcher } from "../../src/cidadolandia/web/watcher.js";

const api = { name: "api", state: "working", label: "trabalhando" };
const snapshot = { projects: [api] };

// deixa as promessas pendentes terminarem antes da próxima conferência
const settle = () => new Promise((resolve) => setImmediate(resolve));

function createFakeTimers() {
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
    pending: () => timers.filter((timer) => !timer.cancelled && !timer.fired),
    fireNext() {
      const timer = timers.find((candidate) => !candidate.cancelled && !candidate.fired);
      assert.ok(timer, "não há temporizador pendente");
      timer.fired = true;
      timer.callback();
    },
  };
}

// cada consulta fica pendente até o teste responder
function createFakeFetch() {
  const calls = [];
  return {
    calls,
    fetchSnapshot(signal) {
      return new Promise((resolve, reject) => {
        calls.push({ signal, resolve, reject });
      });
    },
  };
}

function setup() {
  const timers = createFakeTimers();
  const remote = createFakeFetch();
  const snapshots = [];
  const failures = [];
  const watcher = startWatcher({
    fetchSnapshot: remote.fetchSnapshot,
    onSnapshot: (projects) => snapshots.push(projects),
    onFailure: (error) => failures.push(error),
    setTimer: timers.setTimer,
    clearTimer: timers.clearTimer,
  });
  return { timers, remote, snapshots, failures, watcher };
}

test("the first poll happens right away, without waiting for the interval", () => {
  const { remote, timers } = setup();

  assert.equal(remote.calls.length, 1);
  assert.equal(timers.timers.length, 0);
});

test("the next poll is scheduled 1000 ms after the end of the previous one", async () => {
  const { remote, timers } = setup();

  assert.equal(timers.pending().length, 0);
  remote.calls[0].resolve(snapshot);
  await settle();

  assert.equal(timers.pending().length, 1);
  assert.equal(timers.pending()[0].delay, 1000);
});

test("each valid answer reaches onSnapshot already parsed", async () => {
  const { remote, snapshots } = setup();

  remote.calls[0].resolve(snapshot);
  await settle();

  assert.deepEqual(snapshots, [[api]]);
});

test("a timer firing starts the next poll", async () => {
  const { remote, timers } = setup();
  remote.calls[0].resolve(snapshot);
  await settle();

  timers.fireNext();

  assert.equal(remote.calls.length, 2);
});

test("a slow poll never overlaps with another one", async () => {
  const { remote, timers } = setup();

  await settle();
  await settle();

  assert.equal(remote.calls.length, 1);
  assert.equal(timers.pending().length, 0);
});

test("pollNow during a poll in progress does not start a second one", async () => {
  const { remote, watcher } = setup();

  watcher.pollNow();
  watcher.pollNow();

  assert.equal(remote.calls.length, 1);
});

test("pollNow polls at once and cancels the pending schedule", async () => {
  const { remote, timers, watcher } = setup();
  remote.calls[0].resolve(snapshot);
  await settle();
  const scheduled = timers.pending()[0];

  watcher.pollNow();

  assert.equal(remote.calls.length, 2);
  assert.equal(scheduled.cancelled, true);
  assert.equal(timers.pending().length, 0);
});

test("stop cancels the schedule and no new poll starts", async () => {
  const { remote, timers, watcher } = setup();
  remote.calls[0].resolve(snapshot);
  await settle();

  watcher.stop();
  watcher.pollNow();

  assert.equal(timers.pending().length, 0);
  assert.equal(remote.calls.length, 1);
});

test("stop during a poll in progress does not schedule another one", async () => {
  const { remote, timers, watcher } = setup();

  watcher.stop();
  remote.calls[0].resolve(snapshot);
  await settle();

  assert.equal(timers.pending().length, 0);
  assert.equal(remote.calls.length, 1);
});

test("a failed poll reports the error, is never swallowed, and the loop goes on", async () => {
  const { remote, timers, failures, snapshots } = setup();
  const error = new Error("rede caiu");

  remote.calls[0].reject(error);
  await settle();

  assert.deepEqual(failures, [error]);
  assert.deepEqual(snapshots, []);
  assert.equal(timers.pending().length, 1);
  assert.equal(timers.pending()[0].delay, 1000);
  timers.fireNext();
  assert.equal(remote.calls.length, 2);
});

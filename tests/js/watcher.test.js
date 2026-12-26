import assert from "node:assert/strict";
import { test } from "node:test";

import { startWatcher } from "../../src/cidadolandia/web/watcher.js";

const api = { name: "api", state: "working", label: "trabalhando" };
const snapshot = { projects: [api] };
const SCHEDULE = 1000;
const TIMEOUT = 2000;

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
    // a agenda da consulta seguinte (1000 ms) e o limite de tempo (2000 ms) usam o mesmo settimer
    pending: (delay) =>
      timers.filter((timer) => !timer.cancelled && !timer.fired && timer.delay === delay),
    fireNext(delay) {
      const timer = this.pending(delay)[0];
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
  assert.equal(timers.pending(SCHEDULE).length, 0);
});

test("the next poll is scheduled 1000 ms after the end of the previous one", async () => {
  const { remote, timers } = setup();

  assert.equal(timers.pending(SCHEDULE).length, 0);
  remote.calls[0].resolve(snapshot);
  await settle();

  assert.equal(timers.pending(SCHEDULE).length, 1);
  assert.equal(timers.pending(SCHEDULE)[0].delay, 1000);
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

  timers.fireNext(SCHEDULE);

  assert.equal(remote.calls.length, 2);
});

test("a slow poll never overlaps with another one", async () => {
  const { remote, timers } = setup();

  await settle();
  await settle();

  assert.equal(remote.calls.length, 1);
  assert.equal(timers.pending(SCHEDULE).length, 0);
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
  const scheduled = timers.pending(SCHEDULE)[0];

  watcher.pollNow();

  assert.equal(remote.calls.length, 2);
  assert.equal(scheduled.cancelled, true);
  assert.equal(timers.pending(SCHEDULE).length, 0);
});

test("stop cancels the schedule and no new poll starts", async () => {
  const { remote, timers, watcher } = setup();
  remote.calls[0].resolve(snapshot);
  await settle();

  watcher.stop();
  watcher.pollNow();

  assert.equal(timers.pending(SCHEDULE).length, 0);
  assert.equal(remote.calls.length, 1);
});

test("stop during a poll in progress does not schedule another one", async () => {
  const { remote, timers, watcher } = setup();

  watcher.stop();
  remote.calls[0].resolve(snapshot);
  await settle();

  assert.equal(timers.pending(SCHEDULE).length, 0);
  assert.equal(remote.calls.length, 1);
});

test("a failed poll reports the error, is never swallowed, and the loop goes on", async () => {
  const { remote, timers, failures, snapshots } = setup();
  const error = new Error("rede caiu");

  remote.calls[0].reject(error);
  await settle();

  assert.deepEqual(failures, [error]);
  assert.deepEqual(snapshots, []);
  assert.equal(timers.pending(SCHEDULE).length, 1);
  assert.equal(timers.pending(SCHEDULE)[0].delay, 1000);
  timers.fireNext(SCHEDULE);
  assert.equal(remote.calls.length, 2);
});

test("a body outside the contract is a failure and never reaches onSnapshot", async () => {
  const { remote, failures, snapshots, timers } = setup();

  remote.calls[0].resolve({ items: [] });
  await settle();

  assert.equal(failures.length, 1);
  assert.deepEqual(snapshots, []);
  assert.equal(timers.pending(SCHEDULE).length, 1);
});

test("an incomplete item is a failure too", async () => {
  const { remote, failures, snapshots } = setup();

  remote.calls[0].resolve({ projects: [{ name: "api" }] });
  await settle();

  assert.equal(failures.length, 1);
  assert.deepEqual(snapshots, []);
});

test("a poll that goes past 2000 ms fails, is aborted and the next one is scheduled", () => {
  const { remote, failures, timers } = setup();
  const [firstCall] = remote.calls;
  assert.equal(firstCall.signal.aborted, false);

  timers.fireNext(TIMEOUT);

  assert.equal(failures.length, 1);
  assert.equal(firstCall.signal.aborted, true);
  assert.equal(timers.pending(SCHEDULE).length, 1);
});

test("an answer that arrives after the limit is ignored", async () => {
  const { remote, failures, snapshots, timers } = setup();
  timers.fireNext(TIMEOUT);

  remote.calls[0].resolve(snapshot);
  await settle();

  assert.deepEqual(snapshots, []);
  assert.equal(failures.length, 1);
  assert.equal(timers.pending(SCHEDULE).length, 1);
});

test("a late failure after the limit does not report a second failure", async () => {
  const { remote, failures, timers } = setup();
  timers.fireNext(TIMEOUT);

  remote.calls[0].reject(new Error("abortada"));
  await settle();

  assert.equal(failures.length, 1);
});

test("an answer in time cancels the time limit", async () => {
  const { remote, timers } = setup();

  remote.calls[0].resolve(snapshot);
  await settle();

  assert.equal(timers.pending(TIMEOUT).length, 0);
});

test("the first good answer after failures reaches onSnapshot and the loop goes on", async () => {
  const { remote, failures, snapshots, timers } = setup();
  remote.calls[0].reject(new Error("fora do ar"));
  await settle();
  timers.fireNext(SCHEDULE);
  remote.calls[1].reject(new Error("fora do ar"));
  await settle();
  timers.fireNext(SCHEDULE);

  remote.calls[2].resolve(snapshot);
  await settle();

  assert.equal(failures.length, 2);
  assert.deepEqual(snapshots, [[api]]);
  assert.equal(timers.pending(SCHEDULE)[0].delay, SCHEDULE);
});

test("repeated failures never leave more than one poll in progress", () => {
  const { remote, timers } = setup();

  for (let attempt = 0; attempt < 3; attempt += 1) {
    timers.fireNext(TIMEOUT);
    timers.fireNext(SCHEDULE);
  }

  assert.equal(remote.calls.length, 4);
  const inProgress = remote.calls.filter((call) => !call.signal.aborted);
  assert.equal(inProgress.length, 1);
});

test("the parse given by the caller replaces the default one", async () => {
  const timers = createFakeTimers();
  const answers = [];
  startWatcher({
    fetchSnapshot: async () => ({ qualquer: "coisa" }),
    parse: (raw) => ({ visto: raw.qualquer }),
    onSnapshot: (parsed) => answers.push(parsed),
    onFailure: (error) => assert.fail(error.message),
    setTimer: timers.setTimer,
    clearTimer: timers.clearTimer,
  });
  await settle();

  assert.deepEqual(answers, [{ visto: "coisa" }]);
});

test("without a parse the snapshot is still read as always", async () => {
  const { remote, snapshots } = setup();

  remote.calls[0].resolve(snapshot);
  await settle();

  assert.deepEqual(snapshots, [[api]]);
});

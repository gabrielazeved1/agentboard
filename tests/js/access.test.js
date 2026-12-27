import assert from "node:assert/strict";
import { test } from "node:test";

import {
  ACCESS_CHANNEL,
  createAccess,
  reasonText,
  REASON_TEXTS,
  showAccessBar,
  untilText,
} from "../../src/agentboard/web/access.js";

const TOKEN = "AbC_-9xyz";
const NOW = new Date(2026, 11, 27, 10, 30).getTime();

function reply(status, body = null, headers = {}) {
  return { ok: status >= 200 && status < 300, status, headers, json: async () => body };
}

function fakeChannel() {
  const channel = {
    posted: [],
    listeners: [],
    postMessage(message) {
      channel.posted.push(message);
    },
    addEventListener(type, listener) {
      assert.equal(type, "message");
      channel.listeners.push(listener);
    },
    // outra aba avisou
    hear(data) {
      return Promise.all(channel.listeners.map((listener) => listener({ data })));
    },
  };
  return channel;
}

// o servidor de mentira: `answers` diz o que cada rota responde, `calls` anota tudo o que foi pedido
function fakeAccess({ hash = "", answers = {} } = {}) {
  const calls = [];
  const replaced = [];
  const order = [];
  const channel = fakeChannel();
  const routes = {
    "/terminals/access": () => reply(401, { detail: "sem acesso" }),
    "/terminals/login": () => reply(200, { expires_in: 28_800 }),
    "/terminals/logout": () => reply(204),
    ...answers,
  };
  const access = createAccess({
    fetchImpl: async (url, options = {}) => {
      calls.push({ url, options });
      order.push(`fetch ${url}`);
      return routes[url](options);
    },
    channel,
    now: () => NOW,
    readHash: () => hash,
    replaceUrl: (next) => {
      replaced.push(next);
      order.push("replace");
    },
  });
  return { access, calls, replaced, order, channel };
}

test("the channel has the name of the contract", () => {
  assert.equal(ACCESS_CHANNEL, "agentboard-access");
});

test("before asking, the access is unknown", () => {
  const { access } = fakeAccess();

  assert.equal(access.state(), "unknown");
  assert.equal(access.expiresAt(), null);
});

test("check asks the server without cache and is signed in with the time left", async () => {
  const { access, calls } = fakeAccess({
    answers: { "/terminals/access": () => reply(200, { expires_in: 600 }) },
  });

  assert.equal(await access.check(), "signed-in");

  assert.deepEqual(calls, [{ url: "/terminals/access", options: { cache: "no-store" } }]);
  assert.equal(access.state(), "signed-in");
  assert.equal(access.expiresAt(), NOW + 600_000);
});

test("check without an access is signed out", async () => {
  const { access } = fakeAccess();

  assert.equal(await access.check(), "signed-out");
  assert.equal(access.expiresAt(), null);
});

test("check with the view off is signed out", async () => {
  const { access } = fakeAccess({
    answers: { "/terminals/access": () => reply(403, { detail: "visualização desligada" }) },
  });

  assert.equal(await access.check(), "signed-out");
});

test("check without an answer keeps what it knew", async () => {
  const { access } = fakeAccess({
    answers: {
      "/terminals/access": () => {
        throw new Error("sem rede");
      },
    },
  });

  assert.equal(await access.check(), "unknown");
});

test("entering sends the token once, by POST, as json, and tells the other tabs", async () => {
  const { access, calls, channel } = fakeAccess();

  const outcome = await access.enter(TOKEN);

  assert.deepEqual(outcome, { reason: null });
  assert.equal(calls.length, 1);
  assert.equal(calls[0].url, "/terminals/login");
  assert.equal(calls[0].options.method, "POST");
  assert.equal(calls[0].options.headers["Content-Type"], "application/json");
  assert.equal(calls[0].options.body, JSON.stringify({ token: TOKEN }));
  assert.equal(access.state(), "signed-in");
  assert.equal(access.expiresAt(), NOW + 28_800_000);
  assert.deepEqual(channel.posted, ["entered"]);
});

test("entering takes the token out of the whole link, with spaces around", async () => {
  const { access, calls } = fakeAccess();

  await access.enter(`  http://127.0.0.1:8765/#token=${TOKEN}\n`);

  assert.equal(calls[0].options.body, JSON.stringify({ token: TOKEN }));
});

test("a text that is not a token is wrong and nothing is sent", async () => {
  const { access, calls } = fakeAccess();

  for (const text of ["", "isto não é um token", "#token="]) {
    assert.deepEqual(await access.enter(text), { reason: "wrong" });
  }
  assert.deepEqual(calls, []);
});

test("each refusal of the server has its reason and tells no other tab", async () => {
  const cases = [
    [reply(401, { detail: "token inválido" }), { reason: "wrong" }],
    [
      reply(429, { detail: "muitas tentativas", retry_after: 42 }, { "Retry-After": "42" }),
      { reason: "locked", retryAfter: 42 },
    ],
    [reply(503, { detail: "muitos acessos abertos" }), { reason: "full" }],
    [reply(403, { detail: "origem não permitida" }), { reason: "refused" }],
    [reply(500, null), { reason: "refused" }],
  ];
  for (const [answer, expected] of cases) {
    const { access, channel } = fakeAccess({ answers: { "/terminals/login": () => answer } });

    assert.deepEqual(await access.enter(TOKEN), expected);
    assert.notEqual(access.state(), "signed-in");
    assert.deepEqual(channel.posted, []);
  }
});

test("entering without an answer says there is no connection", async () => {
  const { access } = fakeAccess({
    answers: {
      "/terminals/login": () => {
        throw new Error("sem rede");
      },
    },
  });

  assert.deepEqual(await access.enter(TOKEN), { reason: "offline" });
});

test("a wrong token keeps the access that was already open", async () => {
  const { access } = fakeAccess({
    answers: {
      "/terminals/access": () => reply(200, { expires_in: 100 }),
      "/terminals/login": () => reply(401, { detail: "token inválido" }),
    },
  });
  await access.check();

  await access.enter("errado");

  assert.equal(access.state(), "signed-in");
});

test("the token of the address leaves the address before anything is sent", async () => {
  const { access, order, replaced, calls } = fakeAccess({
    hash: `#project=api&token=${TOKEN}&session=dev`,
  });

  const outcome = await access.takeTokenFromAddress();

  assert.deepEqual(order, ["replace", "fetch /terminals/login"]);
  assert.deepEqual(replaced, ["#project=api&session=dev"]);
  assert.equal(calls[0].options.body, JSON.stringify({ token: TOKEN }));
  assert.deepEqual(outcome, { reason: null });
});

test("an address without a token is left alone and nothing is sent", async () => {
  const { access, calls, replaced } = fakeAccess({ hash: "#project=api&session=dev" });

  assert.equal(await access.takeTokenFromAddress(), null);
  assert.deepEqual(calls, []);
  assert.deepEqual(replaced, []);
});

test("leaving ends the access, tells the other tabs and says it was ended", async () => {
  const { access, calls, channel } = fakeAccess({
    answers: { "/terminals/access": () => reply(200, { expires_in: 100 }) },
  });
  await access.check();
  const changes = [];
  access.onChange((change) => changes.push(change));

  assert.deepEqual(await access.leave(), { reason: null });

  assert.deepEqual(calls.at(-1), {
    url: "/terminals/logout",
    options: { method: "POST", cache: "no-store" },
  });
  assert.equal(access.state(), "signed-out");
  assert.deepEqual(channel.posted, ["left"]);
  assert.deepEqual(changes, [{ state: "signed-out", reason: "ended" }]);
});

test("leaving without an answer keeps the access and says there is no connection", async () => {
  const { access, channel } = fakeAccess({
    answers: {
      "/terminals/access": () => reply(200, { expires_in: 100 }),
      "/terminals/logout": () => {
        throw new Error("sem rede");
      },
    },
  });
  await access.check();

  assert.deepEqual(await access.leave(), { reason: "offline" });
  assert.equal(access.state(), "signed-in");
  assert.deepEqual(channel.posted, []);
});

test("entering tells who listens on this page", async () => {
  const { access } = fakeAccess();
  const changes = [];
  access.onChange((change) => changes.push(change));

  await access.enter(TOKEN);

  assert.deepEqual(changes, [{ state: "signed-in", reason: null }]);
});

test("a message of another tab makes the page ask the server again", async () => {
  let open = false;
  const { access, calls, channel } = fakeAccess({
    answers: {
      "/terminals/access": () =>
        open ? reply(200, { expires_in: 100 }) : reply(401, { detail: "sem acesso" }),
    },
  });
  const changes = [];
  access.onChange((change) => changes.push(change));

  open = true;
  await channel.hear("entered");
  open = false;
  await channel.hear("left");

  assert.deepEqual(
    calls.map((call) => call.url),
    ["/terminals/access", "/terminals/access"],
  );
  assert.deepEqual(changes, [
    { state: "signed-in", reason: null },
    { state: "signed-out", reason: "ended" },
  ]);
});

test("any other message of the channel is ignored", async () => {
  const { access, calls, channel } = fakeAccess();
  const changes = [];
  access.onChange((change) => changes.push(change));

  for (const data of ["outra", { token: TOKEN }, null, 1]) {
    await channel.hear(data);
  }

  assert.deepEqual(calls, []);
  assert.deepEqual(changes, []);
});

test("losing the access says why and who listens hears it", async () => {
  const { access } = fakeAccess({
    answers: { "/terminals/access": () => reply(200, { expires_in: 100 }) },
  });
  await access.check();
  const changes = [];
  access.onChange((change) => changes.push(change));

  access.lose("expired");

  assert.equal(access.state(), "signed-out");
  assert.deepEqual(changes, [{ state: "signed-out", reason: "expired" }]);
});

test("a listener that stops listening hears nothing more", async () => {
  const { access } = fakeAccess();
  const changes = [];
  const stop = access.onChange((change) => changes.push(change));

  stop();
  await access.enter(TOKEN);

  assert.deepEqual(changes, []);
});

test("untilText says the local time, and tomorrow when it ends on the next day", () => {
  const morning = new Date(2026, 11, 27, 10, 30).getTime();
  const night = new Date(2026, 11, 27, 23, 15).getTime();

  assert.equal(untilText(morning, new Date(2026, 11, 27, 18, 30).getTime()), "Acesso até 18:30");
  assert.equal(untilText(morning, new Date(2026, 11, 27, 10, 35).getTime()), "Acesso até 10:35");
  assert.equal(
    untilText(night, new Date(2026, 11, 28, 7, 5).getTime()),
    "Acesso até amanhã, 07:05",
  );
});

test("the texts of each reason are exactly the ones of the contract", () => {
  assert.deepEqual(REASON_TEXTS, {
    wrong: "O token não confere. Copie de novo do terminal onde o servidor foi iniciado.",
    full: "Há acessos demais abertos. Saia em outro navegador ou espere algum vencer.",
    expired: "O acesso venceu. Entre de novo com o token.",
    ended: "O acesso foi encerrado. Entre de novo com o token para ver os terminais.",
    restarted:
      "O servidor foi reiniciado. Entre com o token novo, que aparece no terminal onde ele foi iniciado.",
    offline: "Sem conexão com o servidor. Tente de novo em instantes.",
    refused: "O servidor recusou o pedido deste terminal. Recarregue a página.",
  });
  assert.equal(
    reasonText({ reason: "locked", retryAfter: 42 }),
    "Muitas tentativas erradas. Espere 42 segundos e tente de novo.",
  );
  assert.equal(reasonText({ reason: "expired" }), REASON_TEXTS.expired);
  assert.equal(reasonText({ reason: null }), null);
  assert.equal(reasonText(null), null);
});

test("no text says the token that was typed", async () => {
  const { access } = fakeAccess({
    answers: { "/terminals/login": () => reply(401, { detail: "token inválido" }) },
  });
  const outcome = await access.enter(TOKEN);

  assert.equal(reasonText(outcome).includes(TOKEN), false);
});

test("nothing of the access keeps the token after entering", async () => {
  const { access } = fakeAccess();

  await access.enter(TOKEN);

  const seen = JSON.stringify({
    state: access.state(),
    expiresAt: access.expiresAt(),
    keys: Object.keys(access),
  });
  assert.equal(seen.includes(TOKEN), false);
});

test("the access bar shows the time only with an access", async () => {
  const { access } = fakeAccess({
    answers: { "/terminals/access": () => reply(200, { expires_in: 3600 }) },
  });
  const bar = { hidden: true };
  const until = { textContent: "" };

  showAccessBar({ access, bar, until, now: () => NOW });
  assert.equal(bar.hidden, true);

  await access.check();
  showAccessBar({ access, bar, until, now: () => NOW });
  assert.equal(bar.hidden, false);
  assert.equal(until.textContent, "Acesso até 11:30");

  access.lose("ended");
  showAccessBar({ access, bar, until, now: () => NOW });
  assert.equal(bar.hidden, true);
});

test("losing the access without a reason says expired when the time is up, else ended", async () => {
  let clock = NOW;
  const reasons = [];
  const access = createAccess({
    fetchImpl: async () => reply(200, { expires_in: 60 }),
    channel: fakeChannel(),
    now: () => clock,
    readHash: () => "",
    replaceUrl: () => {},
  });
  access.onChange((change) => reasons.push(change.reason));

  await access.check();
  clock = NOW + 59_000;
  access.lose();
  await access.check();
  clock += 60_000;
  access.lose();

  assert.deepEqual(reasons, ["ended", "expired"]);
});

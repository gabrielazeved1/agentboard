import assert from "node:assert/strict";
import { test } from "node:test";

import {
  applyHashChange,
  buildLink,
  openFullscreen,
  WINDOW_FEATURES,
  parseLink,
  reactToAccess,
  refusalReason,
  stripToken,
  windowName,
  windowTitle,
} from "../../src/agentboard/web/terminal-link.js";
import { reasonText } from "../../src/agentboard/web/access.js";

const NOTHING = { project: null, session: null, token: null, embed: false };
const AWKWARD_NAMES = [
  "api",
  "com espaço",
  "ação",
  "a#b",
  "a&b",
  "a=b",
  "100%",
  "a/b",
  "😀 sessão",
  "a+b",
];

test("buildLink puts the project and the session in the fragment", () => {
  assert.equal(buildLink({ project: "api", session: "dev" }), "#project=api&session=dev");
});

// o acesso é do navegador: nenhum endereço que a página monta leva o token, nem se alguém o passar
test("buildLink adds the embed mark only when asked and never a token", () => {
  assert.equal(
    buildLink({ project: "api", session: "dev", token: "abc_-9", embed: true }),
    "#project=api&session=dev&embed=1",
  );
  assert.equal(
    buildLink({ project: "api", session: "dev", embed: false }),
    "#project=api&session=dev",
  );
});

test("buildLink encodes every value", () => {
  assert.equal(
    buildLink({ project: "a b", session: "c&d=e#f" }),
    "#project=a%20b&session=c%26d%3De%23f",
  );
});

test("parseLink reads what buildLink wrote, for every awkward name", () => {
  for (const project of AWKWARD_NAMES) {
    for (const session of AWKWARD_NAMES) {
      const link = buildLink({ project, session, embed: true });
      assert.deepEqual(parseLink(link), { project, session, token: null, embed: true });
      // o link do servidor ainda traz o token: ele continua sendo lido, para sair do endereço
      assert.deepEqual(parseLink(`${link}&token=t-0_9`), {
        project,
        session,
        token: "t-0_9",
        embed: true,
      });
    }
  }
});

test("parseLink turns the missing fields into null and false", () => {
  assert.deepEqual(parseLink("#project=api"), { ...NOTHING, project: "api" });
  assert.deepEqual(parseLink("#session=dev&embed=1"), { ...NOTHING, session: "dev", embed: true });
  assert.deepEqual(parseLink("#embed=0"), NOTHING);
});

test("parseLink never throws and gives nothing for a bad fragment", () => {
  for (const hash of [
    "",
    "#",
    "project=api&session=dev",
    "#project=a&project=b",
    "#project=%E0%A4%A",
    "#project=%",
    undefined,
    null,
  ]) {
    assert.deepEqual(parseLink(hash), NOTHING, String(hash));
  }
});

test("parseLink ignores the fields it does not know", () => {
  assert.deepEqual(parseLink("#project=api&x=1"), { ...NOTHING, project: "api" });
});

test("stripToken removes only the token and keeps the order of the rest", () => {
  assert.equal(
    stripToken("#project=api&session=dev&token=abc&embed=1"),
    "#project=api&session=dev&embed=1",
  );
  assert.equal(stripToken("#token=abc&project=api"), "#project=api");
  assert.equal(stripToken("#project=api&session=dev"), "#project=api&session=dev");
});

test("stripToken leaves nothing when the token was the only field", () => {
  assert.equal(stripToken("#token=abc"), "");
  assert.equal(stripToken(""), "");
  assert.equal(stripToken(undefined), "");
});

test("stripToken keeps the encoded values as they came", () => {
  assert.equal(stripToken("#project=a%20b&token=x&session=c%26d"), "#project=a%20b&session=c%26d");
});

test("windowName is stable and tells the sessions apart", () => {
  assert.equal(windowName("api", "dev"), "agentboard:api/dev");
  assert.equal(windowName("a b", "ç/d"), "agentboard:a%20b/%C3%A7%2Fd");
  assert.equal(windowName("api", "dev"), windowName("api", "dev"));
  assert.notEqual(windowName("api", "dev"), windowName("api", "testes"));
  assert.notEqual(windowName("a/b", "c"), windowName("a", "b/c"));
});

test("windowTitle names the project and the session", () => {
  assert.equal(windowTitle("api", "dev"), "api · dev — Agentboard");
});

const CURRENT = { project: "api", session: "dev", state: "live" };

// entrar pelo link é do access.js: a troca de fragmento só decide a sessão
test("applyHashChange leaves the token of the fragment to the access", () => {
  const result = applyHashChange({
    current: CURRENT,
    hash: "#project=api&session=dev&token=novo",
  });

  assert.deepEqual(result, { switchTo: null });
});

test("applyHashChange asks to switch when the session is another one", () => {
  const result = applyHashChange({
    current: CURRENT,
    hash: "#project=api&session=testes&token=t",
  });

  assert.deepEqual(result, { switchTo: { project: "api", session: "testes" } });
  assert.deepEqual(
    applyHashChange({ current: CURRENT, hash: buildLink({ project: "site", session: "dev" }) })
      .switchTo,
    { project: "site", session: "dev" },
  );
});

test("applyHashChange never asks to reconnect the same session, whatever its state", () => {
  const hash = "#project=api&session=dev&token=novo";

  for (const state of ["stale", "ended", "needs-token", "live", "connecting"]) {
    assert.deepEqual(applyHashChange({ current: { ...CURRENT, state }, hash }), { switchTo: null });
  }
});

test("applyHashChange does nothing for an empty or broken fragment", () => {
  for (const hash of ["", "#", "#project=%"]) {
    assert.deepEqual(applyHashChange({ current: CURRENT, hash }), { switchTo: null });
  }
});

test("applyHashChange needs both project and session to switch", () => {
  assert.equal(applyHashChange({ current: CURRENT, hash: "#project=site" }).switchTo, null);
  assert.equal(applyHashChange({ current: CURRENT, hash: "#session=x" }).switchTo, null);
});

function fakeOpen(result) {
  const calls = [];
  const open = (...args) => {
    calls.push(args);
    return result;
  };
  return { open, calls };
}

test("openFullscreen opens the terminal page named after the session, as a popup window", () => {
  const win = { focused: 0, focus() { this.focused += 1; } };
  const { open, calls } = fakeOpen(win);

  const result = openFullscreen({ open, project: "api", session: "dev", token: "t0k" });

  assert.equal(result, "opened");
  assert.equal(calls.length, 1);
  assert.equal(calls[0].length, 3);
  assert.equal(calls[0][0], "terminal.html#project=api&session=dev");
  assert.equal(calls[0][1], windowName("api", "dev"));
  assert.equal(calls[0][2], WINDOW_FEATURES);
  assert.match(WINDOW_FEATURES, /\bpopup=yes\b/);
  assert.doesNotMatch(WINDOW_FEATURES, /noopener|noreferrer/);
  assert.equal(win.focused, 1);
});

test("openFullscreen opens the whole page, never the embedded one", () => {
  const { open, calls } = fakeOpen({ focus() {} });

  openFullscreen({ open, project: "api", session: "dev" });

  assert.equal(calls[0][0].includes("embed"), false);
});

test("openFullscreen says blocked, and does not throw, when the browser refuses", () => {
  const { open } = fakeOpen(null);

  assert.equal(openFullscreen({ open, project: "api", session: "dev" }), "blocked");
});

test("the same session always gets the same tab name and others get another one", () => {
  const first = fakeOpen({ focus() {} });
  const second = fakeOpen({ focus() {} });
  const other = fakeOpen({ focus() {} });

  openFullscreen({ open: first.open, project: "api", session: "dev" });
  openFullscreen({ open: second.open, project: "api", session: "dev" });
  openFullscreen({ open: other.open, project: "api", session: "testes" });

  assert.equal(first.calls[0][1], second.calls[0][1]);
  assert.notEqual(first.calls[0][1], other.calls[0][1]);
});

// a página do terminal e a mudança do acesso (aqui ou noutra aba): entrar reconecta sem recarregar,
// sair para o terminal. o teclado da 006 espera enquanto não há acesso, e nada digitado antes sai
test("reactToAccess connects when an access opens while the page asks for the token", () => {
  assert.equal(reactToAccess({ access: "signed-in", connection: "needs-token" }), "connect");
});

test("reactToAccess leaves alone a terminal that already has its access", () => {
  for (const connection of ["connecting", "live", "stale", "ended", "refused"]) {
    assert.equal(reactToAccess({ access: "signed-in", connection }), null, connection);
  }
});

test("reactToAccess asks for the token when the access ends on any terminal", () => {
  for (const connection of ["connecting", "live", "stale", "ended", "refused"]) {
    assert.equal(reactToAccess({ access: "signed-out", connection }), "ask", connection);
  }
});

test("reactToAccess does nothing when the token is already asked or the access is unknown", () => {
  assert.equal(reactToAccess({ access: "signed-out", connection: "needs-token" }), null);
  assert.equal(reactToAccess({ access: "unknown", connection: "live" }), null);
  assert.equal(reactToAccess({ access: "unknown", connection: "needs-token" }), null);
});

// o servidor recusou o acesso de uma conexão: o motivo que a página mostra
test("refusalReason only asks for the token when the first connection is refused", () => {
  assert.equal(refusalReason({ socketReason: "refused", wasLive: false }), null);
});

test("refusalReason says the server was restarted when a terminal that was live is refused", () => {
  assert.equal(refusalReason({ socketReason: "refused", wasLive: true }), "restarted");
});

test("refusalReason keeps expired and ended as they are", () => {
  for (const wasLive of [false, true]) {
    assert.equal(refusalReason({ socketReason: "expired", wasLive }), "expired");
    assert.equal(refusalReason({ socketReason: "ended", wasLive }), "ended");
  }
});

test("the texts of a refused terminal are the ones of the contract", () => {
  assert.equal(
    reasonText({ reason: refusalReason({ socketReason: "refused", wasLive: true }) }),
    "O servidor foi reiniciado. Entre com o token novo, que aparece no terminal onde ele foi iniciado.",
  );
  assert.equal(
    reasonText({ reason: refusalReason({ socketReason: "expired", wasLive: true }) }),
    "O acesso venceu. Entre de novo com o token.",
  );
  assert.equal(reasonText({ reason: refusalReason({ socketReason: "refused", wasLive: false }) }), null);
});

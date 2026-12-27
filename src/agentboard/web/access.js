import { parseLink, stripToken } from "./terminal-link.js";

const TOKEN_PATTERN = /^[A-Za-z0-9_-]+$/;
const TOKEN_IN_LINK = /token=([^&]*)/;

// as abas da mesma página só contam umas às outras que alguém entrou ou saiu: nunca o token
export const ACCESS_CHANNEL = "agentboard-access";
const CHANNEL_MESSAGES = new Set(["entered", "left"]);

// aceita o token puro ou o link inteiro que o servidor mostra, com espaços em volta
export function parseTokenInput(text) {
  if (typeof text !== "string") {
    return null;
  }
  const value = text.trim();
  if (/\s/.test(value)) {
    return null;
  }
  const inLink = TOKEN_IN_LINK.exec(value);
  const candidate = inLink ? inLink[1] : value;
  return TOKEN_PATTERN.test(candidate) ? candidate : null;
}

export const REASON_TEXTS = {
  wrong: "O token não confere. Copie de novo do terminal onde o servidor foi iniciado.",
  full: "Há acessos demais abertos. Saia em outro navegador ou espere algum vencer.",
  expired: "O acesso venceu. Entre de novo com o token.",
  ended: "O acesso foi encerrado. Entre de novo com o token para ver os terminais.",
  restarted:
    "O servidor foi reiniciado. Entre com o token novo, que aparece no terminal onde ele foi iniciado.",
  offline: "Sem conexão com o servidor. Tente de novo em instantes.",
  refused: "O servidor recusou o pedido deste terminal. Recarregue a página.",
};

export function reasonText(outcome) {
  if (!outcome || outcome.reason === null) {
    return null;
  }
  if (outcome.reason === "locked") {
    return `Muitas tentativas erradas. Espere ${outcome.retryAfter} segundos e tente de novo.`;
  }
  return REASON_TEXTS[outcome.reason];
}

const pad = (number) => String(number).padStart(2, "0");

// o acesso dura no máximo 8 horas: se não vence hoje, vence amanhã
export function untilText(now, expiresAt) {
  const end = new Date(expiresAt);
  const time = `${pad(end.getHours())}:${pad(end.getMinutes())}`;
  const sameDay = new Date(now).toDateString() === end.toDateString();
  return sameDay ? `Acesso até ${time}` : `Acesso até amanhã, ${time}`;
}

// a barra só muda quando o acesso muda: não há relógio contando
export function showAccessBar({ access, bar, until, now = () => Date.now() }) {
  const signedIn = access.state() === "signed-in";
  bar.hidden = !signedIn;
  until.textContent = signedIn ? untilText(now(), access.expiresAt()) : "";
}

// o acesso é um cookie que o servidor guarda e que este script nem lê. aqui só fica o estado, para a
// tela, e a hora em que vence. o token passa por uma variável local de quem entra, e só
export function createAccess({
  fetchImpl = (url, options) => fetch(url, options),
  channel = new BroadcastChannel(ACCESS_CHANNEL),
  now = () => Date.now(),
  readHash = () => window.location.hash,
  replaceUrl = (hash) =>
    window.history.replaceState(null, "", window.location.pathname + window.location.search + hash),
}) {
  let state = "unknown";
  let expiresAt = null;
  const listeners = new Set();

  function signIn(expiresIn) {
    state = "signed-in";
    expiresAt = now() + expiresIn * 1000;
  }

  function signOut() {
    state = "signed-out";
    expiresAt = null;
  }

  function tell(reason) {
    for (const listener of [...listeners]) {
      listener({ state, reason });
    }
  }

  // sem resposta, fica o que já se sabia
  async function check() {
    let response;
    try {
      response = await fetchImpl("/terminals/access", { cache: "no-store" });
    } catch {
      return state;
    }
    if (response.status === 200) {
      signIn((await response.json()).expires_in);
    } else {
      signOut();
    }
    return state;
  }

  async function sendToken(token) {
    let response;
    try {
      response = await fetchImpl("/terminals/login", {
        method: "POST",
        cache: "no-store",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      });
    } catch {
      return { reason: "offline" };
    }
    if (response.status === 200) {
      signIn((await response.json()).expires_in);
      channel.postMessage("entered");
      tell(null);
      return { reason: null };
    }
    if (response.status === 429) {
      return { reason: "locked", retryAfter: (await response.json()).retry_after };
    }
    if (response.status === 401) {
      return { reason: "wrong" };
    }
    if (response.status === 503) {
      return { reason: "full" };
    }
    return { reason: "refused" };
  }

  // devolve o motivo da recusa, ou `{ reason: null }` quando entrou
  function enter(text) {
    const token = parseTokenInput(text);
    if (token === null) {
      return Promise.resolve({ reason: "wrong" });
    }
    return sendToken(token);
  }

  // o link que o servidor mostra traz o token no endereço: ele sai de lá antes de qualquer pedido
  function takeTokenFromAddress() {
    const hash = readHash();
    const token = parseLink(hash).token;
    if (token === null) {
      return Promise.resolve(null);
    }
    replaceUrl(stripToken(hash));
    return sendToken(token);
  }

  // sem resposta, o acesso continua aberto no servidor: a página não finge que saiu
  async function leave() {
    try {
      await fetchImpl("/terminals/logout", { method: "POST", cache: "no-store" });
    } catch {
      return { reason: "offline" };
    }
    signOut();
    channel.postMessage("left");
    tell("ended");
    return { reason: null };
  }

  // o servidor recusou o acesso. sem motivo dito, a hora diz se venceu ou se foi encerrado
  function lose(reason = null) {
    const said = reason ?? (expiresAt !== null && now() >= expiresAt ? "expired" : "ended");
    signOut();
    tell(said);
  }

  channel.addEventListener("message", async (event) => {
    if (!CHANNEL_MESSAGES.has(event.data)) {
      return;
    }
    await check();
    tell(state === "signed-in" ? null : "ended");
  });

  return {
    check,
    enter,
    takeTokenFromAddress,
    leave,
    lose,
    state: () => state,
    expiresAt: () => expiresAt,
    onChange(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

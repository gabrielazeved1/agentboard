import { parseLink, stripToken } from "./terminal-link.js";

const TOKEN_PATTERN = /^[A-Za-z0-9_-]+$/;
const TOKEN_IN_LINK = /token=([^&]*)/;

export const MESSAGES = {
  disabled:
    "A visualização de terminais está desligada. Para ligar, reinicie o servidor com --view-terminals.",
  wrongToken: "O token não confere. Copie de novo do terminal onde o servidor foi iniciado.",
  tokenLabel: "Token do servidor",
  tokenButton: "Mostrar terminal",
  tokenHelp: "Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token.",
};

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

// qualquer outra resposta (queda, erro do servidor) deixa o quadro como está: o aviso de conexão é o da tela
export function nextPanelMode({ enabled, token, response }) {
  if (!enabled) {
    return "disabled";
  }
  if (!token || response === 401) {
    return "needs-token";
  }
  return response === 200 ? "ready" : "pending";
}

export async function fetchTerminalStatus(signal) {
  const response = await fetch("/terminals/status", { cache: "no-store", signal });
  if (!response.ok) {
    throw new Error(`o servidor respondeu ${response.status}`);
  }
  return response.json();
}

// o token vai só no cabeçalho, nunca na URL
export async function fetchTerminalSessions(project, token, signal) {
  const response = await fetch(
    `/terminals/sessions?project=${encodeURIComponent(project)}`,
    { cache: "no-store", signal, headers: { Authorization: `Bearer ${token}` } },
  );
  const data = response.ok ? await response.json() : null;
  return { status: response.status, data };
}

// o token fica só nesta variável: nunca vai ao armazenamento, ao cookie nem ao histórico
export function createTerminalPanel({
  elements,
  readHash,
  replaceUrl,
  api = { fetchStatus: fetchTerminalStatus, fetchSessions: fetchTerminalSessions },
}) {
  let token = takeTokenFromAddress();
  let current = null;
  let attempt = 0;
  let controller = null;

  // o link que o servidor mostra traz o token no endereço: guarda e tira de lá na hora
  function takeTokenFromAddress() {
    const hash = readHash();
    const found = parseLink(hash).token;
    if (found !== null) {
      replaceUrl(stripToken(hash));
    }
    return found;
  }

  function showMessage(text) {
    elements.message.textContent = text;
    elements.message.hidden = false;
    elements.form.hidden = true;
    elements.session.hidden = true;
  }

  function showTokenForm(failed) {
    elements.message.hidden = true;
    elements.form.hidden = false;
    elements.error.hidden = !failed;
    elements.session.hidden = true;
  }

  function showReady() {
    elements.message.hidden = true;
    elements.form.hidden = true;
    elements.session.hidden = false;
  }

  function begin() {
    attempt += 1;
    controller?.abort();
    controller = new AbortController();
    return { mine: attempt, signal: controller.signal };
  }

  async function refresh({ mine, signal }) {
    if (current === null) {
      return;
    }
    let status;
    let answer = { status: null, data: null };
    try {
      status = await api.fetchStatus(signal);
      if (status.enabled && token) {
        answer = await api.fetchSessions(current.project, token, signal);
      }
    } catch {
      // sem resposta o quadro fica como está: quem avisa da queda é o banner da tela principal
      return;
    }
    if (mine !== attempt) {
      return;
    }
    const mode = nextPanelMode({ enabled: status.enabled, token, response: answer.status });
    if (mode === "disabled") {
      showMessage(MESSAGES.disabled);
    } else if (mode === "needs-token") {
      const refused = answer.status === 401;
      token = refused ? null : token;
      showTokenForm(refused);
    } else if (mode === "ready") {
      showReady();
    }
  }

  function open(project, opener = null) {
    current = { project, opener };
    elements.project.textContent = project;
    elements.panel.hidden = false;
    elements.message.hidden = true;
    elements.form.hidden = true;
    elements.session.hidden = true;
    return refresh(begin());
  }

  function close() {
    begin();
    elements.panel.hidden = true;
    const opener = current?.opener;
    current = null;
    opener?.focus();
  }

  elements.close.addEventListener("click", close);
  elements.form.addEventListener("submit", (event) => {
    event.preventDefault();
    const entered = parseTokenInput(elements.input.value);
    elements.input.value = "";
    if (entered === null) {
      showTokenForm(true);
      return;
    }
    token = entered;
    refresh(begin());
  });

  return { open, close };
}

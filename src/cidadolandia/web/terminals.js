import { buildLink, openFullscreen, parseLink, stripToken } from "./terminal-link.js";
import { startWatcher } from "./watcher.js";

const TOKEN_PATTERN = /^[A-Za-z0-9_-]+$/;
const TOKEN_IN_LINK = /token=([^&]*)/;

export const MESSAGES = {
  disabled:
    "A visualização de terminais está desligada. Para ligar, reinicie o servidor com --view-terminals.",
  wrongToken: "O token não confere. Copie de novo do terminal onde o servidor foi iniciado.",
  tokenLabel: "Token do servidor",
  tokenButton: "Mostrar terminal",
  tokenHelp: "Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token.",
  blocked:
    "O navegador bloqueou a abertura da aba. Permita pop-ups para este endereço e clique de novo.",
  noSession:
    "Este projeto não tem sessão do tmux. Para abrir uma, abra um terminal na pasta do projeto e rode: tmux new-session -s nome-da-sessão",
  tmuxOld: "A visualização precisa do tmux 3.2 ou mais novo.",
  sessionGone:
    "Esta sessão do tmux não foi encontrada. Ela pode ter sido encerrada: escolha outra ou reabra a pasta.",
  refused: "O servidor recusou o pedido deste terminal. Recarregue a página.",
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
// com a resposta da lista (`answer`), o modo diz o que mostrar: as sessões, o aviso de que não há
// nenhuma ou o de tmux antigo. sem ela, 200 só diz que a lista chegou
export function nextPanelMode({ enabled, token, response, answer }) {
  if (!enabled) {
    return "disabled";
  }
  if (!token || response === 401) {
    return "needs-token";
  }
  if (response !== 200) {
    return "pending";
  }
  if (answer === undefined) {
    return "ready";
  }
  if (answer.tmux === "old") {
    return "tmux-old";
  }
  return answer.sessions.length === 0 ? "no-session" : "sessions";
}

// um botão por sessão, na ordem que o servidor mandou
// um botão por sessão da lista, na ordem do servidor. a sessão que estou vendo e some da lista fica
// ali como "encerrada", com o último conteúdo, até eu escolher outra. as outras que somem saem
export function planSessionButtons(previous, sessions, chosen = null) {
  const live = sessions.map((session) => ({ name: session.name, state: "live" }));
  const ended = previous
    .filter((planned) => planned.name === chosen && !sessions.some((s) => s.name === chosen))
    .map((planned) => ({ name: planned.name, state: "ended" }));
  return [...live, ...ended];
}

// a sessão escolhida não muda quando entra outra: só a primeira é escolhida sozinha
export function chooseSession(sessions, current) {
  return current ?? sessions[0]?.name ?? null;
}

export function terminalUrl({ project, session, token }) {
  return `terminal.html${buildLink({ project, session, token, embed: true })}`;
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
  setTimer = (callback, delay) => setTimeout(callback, delay),
  clearTimer = (timer) => clearTimeout(timer),
}) {
  let token = takeTokenFromAddress();
  let current = null;
  let attempt = 0;
  let controller = null;
  let sessionsWatcher = null;
  let plan = [];
  let chosen = null;
  // nome da sessão -> o <li> do botão que está na tela
  const buttons = new Map();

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

  function showSessions() {
    elements.message.hidden = true;
    elements.form.hidden = true;
    elements.session.hidden = false;
  }

  function stopSessionsWatcher() {
    sessionsWatcher?.stop();
    sessionsWatcher = null;
  }

  function begin() {
    attempt += 1;
    controller?.abort();
    controller = new AbortController();
    stopSessionsWatcher();
    return { mine: attempt, signal: controller.signal };
  }

  function showChosenSession() {
    elements.frame.setAttribute(
      "src",
      terminalUrl({ project: current.project, session: chosen, token }),
    );
  }

  function choose(name) {
    if (name === chosen) {
      return;
    }
    chosen = name;
    plan = plan.filter((planned) => planned.state === "live" || planned.name === chosen);
    showButtons(plan);
    showChosenSession();
  }

  function markPressedButton() {
    for (const [name, item] of buttons) {
      item.button.setAttribute("aria-pressed", String(name === chosen));
    }
  }

  function createButton(name) {
    const item = elements.buttonTemplate.content.firstElementChild.cloneNode(true);
    const button = item.querySelector("button");
    button.addEventListener("click", () => choose(name));
    return { item, button };
  }

  // a marca de encerrada vai no texto e num atributo, então não depende só da cor
  function labelOf(planned) {
    return planned.state === "ended" ? `${planned.name}, encerrada` : planned.name;
  }

  // só mexe no que mudou: o botão que tem o foco nunca é recriado
  function showButtons(next) {
    for (const [name, entry] of buttons) {
      if (!next.some((planned) => planned.name === name)) {
        entry.item.remove();
        buttons.delete(name);
      }
    }
    let cursor = elements.buttons.firstElementChild;
    for (const planned of next) {
      if (!buttons.has(planned.name)) {
        buttons.set(planned.name, createButton(planned.name));
      }
      const { item, button } = buttons.get(planned.name);
      button.textContent = labelOf(planned);
      button.setAttribute("data-state", planned.state);
      if (item === cursor) {
        cursor = cursor.nextElementSibling;
      } else {
        elements.buttons.insertBefore(item, cursor);
      }
    }
    markPressedButton();
  }

  function handleSessions(answer, mine) {
    if (mine !== attempt) {
      return;
    }
    const mode = nextPanelMode({
      enabled: true,
      token,
      response: answer.status,
      answer: answer.data ?? undefined,
    });
    if (mode === "needs-token") {
      token = null;
      stopSessionsWatcher();
      showTokenForm(true);
    } else if (mode === "tmux-old") {
      clearSessions();
      showMessage(MESSAGES.tmuxOld);
    } else if (mode === "no-session" || mode === "sessions") {
      showSessionsOrExplanation(answer.data.sessions);
    }
  }

  // a consulta continua nos dois casos: o botão aparece sozinho quando uma sessão nascer
  function showSessionsOrExplanation(sessions) {
    plan = planSessionButtons(plan, sessions, chosen);
    if (plan.length === 0) {
      clearSessions();
      showMessage(MESSAGES.noSession);
      return;
    }
    showSessions();
    showButtons(plan);
    choose(chooseSession(sessions, chosen));
  }

  function watchSessions(project, mine, signal) {
    sessionsWatcher = startWatcher({
      fetchSnapshot: () => api.fetchSessions(project, token, signal),
      parse: (answer) => answer,
      onSnapshot: (answer) => handleSessions(answer, mine),
      // sem resposta o quadro fica como está: quem avisa da queda é o banner da tela principal
      onFailure: () => {},
      setTimer,
      clearTimer,
    });
  }

  async function refresh({ mine, signal }) {
    if (current === null) {
      return;
    }
    let status;
    try {
      status = await api.fetchStatus(signal);
    } catch {
      // sem resposta o quadro fica como está: quem avisa da queda é o banner da tela principal
      return;
    }
    if (mine !== attempt) {
      return;
    }
    const mode = nextPanelMode({ enabled: status.enabled, token, response: null });
    if (mode === "disabled") {
      showMessage(MESSAGES.disabled);
    } else if (mode === "needs-token") {
      showTokenForm(false);
    } else {
      watchSessions(current.project, mine, signal);
    }
  }

  // o iframe volta a uma página vazia: o terminal da sessão e o token no endereço dele saem da tela
  function clearSessions() {
    for (const entry of buttons.values()) {
      entry.item.remove();
    }
    buttons.clear();
    plan = [];
    chosen = null;
    elements.frame.setAttribute("src", "about:blank");
  }

  function open(project, opener = null) {
    current = { project, opener };
    clearSessions();
    elements.project.textContent = project;
    elements.panel.hidden = false;
    elements.message.hidden = true;
    elements.form.hidden = true;
    elements.session.hidden = true;
    return refresh(begin());
  }

  // o token fica na memória: reabrir o quadro na mesma página não pede de novo
  function close() {
    begin();
    clearSessions();
    elements.panel.hidden = true;
    const opener = current?.opener;
    current = null;
    opener?.focus();
  }

  // a aba de tela cheia é a mesma para a mesma sessão: o segundo clique só a traz à frente
  elements.fullscreen.addEventListener("click", () => {
    elements.message.hidden = true;
    if (current === null || chosen === null) {
      return;
    }
    const opened = openFullscreen({ project: current.project, session: chosen, token });
    if (opened === "blocked") {
      elements.message.textContent = MESSAGES.blocked;
      elements.message.hidden = false;
    }
  });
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

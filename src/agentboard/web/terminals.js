import { REASON_TEXTS, reasonText } from "./access.js";
import { buildLink, openFullscreen } from "./terminal-link.js";
import { startWatcher } from "./watcher.js";

export const MESSAGES = {
  disabled:
    "A visualização de terminais está desligada. Para ligar, reinicie o servidor com --view-terminals.",
  wrongToken: REASON_TEXTS.wrong,
  tokenLabel: "Token do servidor",
  tokenButton: "Entrar",
  tokenHelp:
    "Copie o link que o servidor mostra no terminal onde ele foi iniciado, ou só o token. O acesso vale 8 horas neste navegador.",
  blocked:
    "O navegador bloqueou a abertura da aba. Permita pop-ups para este endereço e clique de novo.",
  noSession:
    "Este projeto não tem sessão do tmux. Para abrir uma, abra um terminal na pasta do projeto e rode: tmux new-session -s nome-da-sessão",
  tmuxOld: "A visualização precisa do tmux 3.2 ou mais novo.",
  sessionGone:
    "Esta sessão do tmux não foi encontrada. Ela pode ter sido encerrada: escolha outra ou reabra a pasta.",
  refused: REASON_TEXTS.refused,
};

// qualquer outra resposta (queda, erro do servidor) deixa o quadro como está: o aviso de conexão é o da tela
// com a resposta da lista (`answer`), o modo diz o que mostrar: as sessões, o aviso de que não há
// nenhuma ou o de tmux antigo. sem ela, 200 só diz que a lista chegou
export function nextPanelMode({ enabled, signedIn, response, answer }) {
  if (!enabled) {
    return "disabled";
  }
  if (!signedIn || response === 401) {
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

export function terminalUrl({ project, session }) {
  return `terminal.html${buildLink({ project, session, embed: true })}`;
}

export async function fetchTerminalStatus(signal) {
  const response = await fetch("/terminals/status", { cache: "no-store", signal });
  if (!response.ok) {
    throw new Error(`o servidor respondeu ${response.status}`);
  }
  return response.json();
}

// o acesso vai no cookie, que o navegador manda sozinho: o pedido não leva nada além do projeto
export async function fetchTerminalSessions(project, signal) {
  const response = await fetch(`/terminals/sessions?project=${encodeURIComponent(project)}`, {
    cache: "no-store",
    signal,
  });
  const data = response.ok ? await response.json() : null;
  return { status: response.status, data };
}

// o quadro não guarda token nenhum: pergunta ao acesso do navegador e reage quando ele muda
export function createTerminalPanel({
  elements,
  access,
  api = { fetchStatus: fetchTerminalStatus, fetchSessions: fetchTerminalSessions },
  setTimer = (callback, delay) => setTimeout(callback, delay),
  clearTimer = (timer) => clearTimeout(timer),
}) {
  let current = null;
  let attempt = 0;
  let controller = null;
  let sessionsWatcher = null;
  let plan = [];
  let chosen = null;
  // a última consulta da lista ficou sem resposta
  let unanswered = false;
  // nome da sessão -> o <li> do botão que está na tela
  const buttons = new Map();

  function showMessage(text) {
    elements.message.textContent = text;
    elements.message.hidden = false;
    elements.form.hidden = true;
    elements.session.hidden = true;
  }

  // `text` diz por que o token é pedido, ou null quando ainda não houve tentativa
  function showTokenForm(text) {
    elements.message.hidden = true;
    elements.form.hidden = false;
    elements.error.textContent = text ?? "";
    elements.error.hidden = text === null;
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
      terminalUrl({ project: current.project, session: chosen }),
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
      signedIn: true,
      response: answer.status,
      answer: answer.data ?? undefined,
    });
    const cameBack = unanswered;
    unanswered = false;
    if (mode === "needs-token") {
      // quem mostra a tela de entrar é a reação à mudança do acesso, logo abaixo. o servidor que
      // voltou de uma queda sem conhecer o acesso foi reiniciado
      access.lose(cameBack ? "restarted" : null);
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
    unanswered = false;
    sessionsWatcher = startWatcher({
      fetchSnapshot: () => api.fetchSessions(project, signal),
      parse: (answer) => answer,
      onSnapshot: (answer) => handleSessions(answer, mine),
      // sem resposta o quadro fica como está: quem avisa da queda é o banner da tela principal
      onFailure: () => {
        unanswered = true;
      },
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
    if (status.enabled && access.state() !== "signed-in") {
      await access.check();
      if (mine !== attempt) {
        return;
      }
    }
    const signedIn = access.state() === "signed-in";
    const mode = nextPanelMode({ enabled: status.enabled, signedIn, response: null });
    if (mode === "disabled") {
      showMessage(MESSAGES.disabled);
    } else if (mode === "needs-token") {
      showTokenForm(null);
    } else {
      watchSessions(current.project, mine, signal);
    }
  }

  // o iframe volta a uma página vazia: o terminal da sessão sai da tela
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

  // o acesso é do navegador: reabrir o quadro não pede o token de novo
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
    const opened = openFullscreen({ project: current.project, session: chosen });
    if (opened === "blocked") {
      elements.message.textContent = MESSAGES.blocked;
      elements.message.hidden = false;
    }
  });
  elements.close.addEventListener("click", close);
  // o campo é limpo antes do pedido. quem entrou segue pela reação à mudança do acesso
  elements.form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const typed = elements.input.value;
    elements.input.value = "";
    const outcome = await access.enter(typed);
    if (outcome.reason !== null && current !== null) {
      showTokenForm(reasonText(outcome));
    }
  });

  // entrar (aqui ou noutra aba) segue para as sessões. perder o acesso fecha o terminal do quadro e
  // pede o token com o motivo, com o foco no campo
  access.onChange(({ state, reason }) => {
    if (current === null) {
      return;
    }
    if (state === "signed-in") {
      if (!elements.form.hidden) {
        refresh(begin());
      }
      return;
    }
    begin();
    clearSessions();
    showTokenForm(reasonText({ reason }));
    elements.input.focus();
  });

  return { open, close };
}

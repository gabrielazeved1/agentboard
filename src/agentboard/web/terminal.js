import { Terminal } from "./xterm.mjs";
import { createAccess, reasonText, showAccessBar } from "./access.js";
import {
  applyHashChange,
  openFullscreen,
  parseLink,
  reactToAccess,
  refusalReason,
  windowTitle,
} from "./terminal-link.js";
import {
  bindKeyboard,
  createKeyboardModel,
  KEYBOARD_NOTICES,
  renderKeyboard,
} from "./terminal-keyboard.js";
import { fontSizeToFit } from "./terminal-fit.js";
import { bindHistory } from "./terminal-history.js";
import { openTerminalSocket, socketUrl } from "./terminal-socket.js";
import { MESSAGES } from "./terminals.js";

const STATE_TEXTS = {
  connecting: "Conectando…",
  live: "Ao vivo",
  stale: "Desatualizado",
  ended: "Encerrada",
  refused: "Recusada",
  left: "Fora do projeto",
  "needs-token": "Conectando…",
};

// 4403: a visualização foi desligada, 4404: a sessão acabou. o resto é um pedido que o servidor não aceita
const REFUSAL_MESSAGES = { 4403: MESSAGES.disabled, 4404: MESSAGES.sessionGone };

const container = document.getElementById("terminal");
const stateLabel = document.getElementById("terminal-state");
const keyboardLabel = document.getElementById("keyboard-state");
const embedHint = document.getElementById("embed-hint");
const readonlyTag = document.querySelector("#terminal-bar .readonly-tag");
const nameLabel = document.getElementById("terminal-name");
const banner = document.getElementById("connection-banner");
const message = document.getElementById("terminal-message");
const form = document.getElementById("token-form");
const tokenInput = document.getElementById("token-input");
const tokenError = document.getElementById("token-error");
const accessBar = document.getElementById("access");
const accessUntil = document.getElementById("access-until");
const accessLeave = document.getElementById("access-leave");
// o respiro de 0,5rem de cada lado da área do terminal (terminal.css)
const FIT_PADDING = 16;

// o acesso é um cookie do servidor, que esta página nem lê: ela não guarda token nenhum
const access = createAccess({});
let current = { project: null, session: null, state: "connecting", wasLive: false };
let socket = null;
let terminal = null;
let unbindKeyboard = null;

const history = bindHistory({
  elements: {
    openButton: document.getElementById("history-open"),
    refreshButton: document.getElementById("history-refresh"),
    closeButton: document.getElementById("history-close"),
    panel: document.getElementById("history-panel"),
    text: document.getElementById("history-text"),
    terminal: container,
  },
  current: () => ({ project: current.project, session: current.session }),
});

// na aba de tela cheia a letra se ajusta para as colunas e as linhas da sessão caberem na janela
function fitFont() {
  const width = container.clientWidth - FIT_PADDING;
  const height = container.clientHeight - FIT_PADDING;
  if (terminal === null || document.body.dataset.mode !== "full" || width <= 0 || height <= 0) {
    return;
  }
  terminal.options.fontSize = fontSizeToFit({
    columns: terminal.cols,
    rows: terminal.rows,
    width,
    height,
  });
}

// diz onde o teclado vai: tudo vem do estado calculado pelo modelo, e do projeto e da sessão de agora
function showKeyboardState() {
  const state = keyboardModel.state();
  renderKeyboard({
    state,
    project: current.project,
    session: current.session,
    elements: {
      keyboardState: keyboardLabel,
      page: document.body,
      readonlyTag,
      terminal: container,
    },
  });
  // no quadro ninguém digita: com o controle ligado ele só explica como chegar à tela cheia
  embedHint.hidden = !(document.body.dataset.mode === "embed" && state === "unfocused");
}

const keyboardModel = createKeyboardModel(showKeyboardState);

function setState(state) {
  current.state = state;
  current.wasLive ||= state === "live";
  // fora do projeto usa o mesmo contorno duplo de encerrada, com texto próprio
  document.body.dataset.state = state === "left" ? "ended" : state;
  stateLabel.textContent = STATE_TEXTS[state];
  keyboardModel.setConnection(state);
  // na aba de tela cheia a queda também aparece como aviso. no quadro, quem avisa é a página principal
  banner.hidden = !(state === "stale" && document.body.dataset.mode === "full");
}

// o link do servidor traz o token no endereço: o acesso o tira de lá antes de entrar com ele. se não
// confere, quem já tinha acesso continua com ele, e a tela diz uma vez que o token não confere
async function enterFromAddress() {
  const outcome = await access.takeTokenFromAddress();
  if (outcome !== null && outcome.reason !== null) {
    message.textContent = reasonText(outcome);
    message.hidden = false;
  }
}

function stopKeyboard() {
  unbindKeyboard?.();
  unbindKeyboard = null;
}

function disposeTerminal() {
  stopKeyboard();
  terminal?.dispose();
  terminal = null;
}

let keyboardNoticeShown = false;

function showKeyboardNotice(kind) {
  message.textContent = KEYBOARD_NOTICES[kind];
  message.hidden = false;
  keyboardNoticeShown = true;
}

// só o aviso do teclado some quando um envio dá certo: uma recusa do servidor continua na tela
function hideKeyboardNotice() {
  if (keyboardNoticeShown) {
    message.hidden = true;
    keyboardNoticeShown = false;
  }
}

// só a aba de tela cheia digita, e só depois de o servidor dizer que o controle está ligado. quem
// ouve e envia é o módulo do teclado: esta página só lhe entrega o jeito de enviar
function startKeyboard() {
  stopKeyboard();
  if (document.body.dataset.mode === "full" && keyboardModel.isControlOn() && terminal !== null) {
    unbindKeyboard = bindKeyboard({
      terminal,
      container,
      model: keyboardModel,
      send: socket.sendInput,
      notify: showKeyboardNotice,
      onSent: hideKeyboardNotice,
      focusStatus: () => keyboardLabel.focus(),
      win: window,
      doc: document,
    });
  }
}

// o xterm só emite dados com o controle ligado e na tela cheia. o textarea que ele cria só entra na
// ordem do teclado nesse caso. sem rolagem própria
function applyControl(enabled) {
  keyboardModel.setControl(enabled ? "on" : "off");
  const typingAllowed = enabled && document.body.dataset.mode === "full";
  if (terminal !== null) {
    terminal.options.disableStdin = !typingAllowed;
    terminal.textarea.tabIndex = typingAllowed ? 0 : -1;
  }
  startKeyboard();
}

// um terminal novo nasce sem entrada: o quadro `control` desta conexão chega depois do `ready`
function createTerminal(columns, rows) {
  disposeTerminal();
  terminal = new Terminal({
    cols: columns,
    rows,
    scrollback: 0,
    disableStdin: !keyboardModel.isControlOn(),
    cursorBlink: false,
    cursorStyle: "block",
    cursorInactiveStyle: "block",
    convertEol: false,
    allowProposedApi: false,
  });
  terminal.open(container);
  terminal.textarea.tabIndex = -1;
  fitFont();
}

// `text` diz por que o token é pedido, ou null quando ainda não houve tentativa
function showTokenForm(text) {
  form.hidden = false;
  tokenError.textContent = text ?? "";
  tokenError.hidden = text === null;
}

// sem acesso, o terminal para, o teclado espera (nada digitado é guardado) e a tela pede o token
function askToEnter(reason) {
  stopCurrent();
  setState("needs-token");
  showTokenForm(reasonText({ reason }));
  if (document.body.dataset.mode === "full") {
    tokenInput.focus();
  }
}

function onAccessRefused(socketReason) {
  const reason = refusalReason({ socketReason, wasLive: current.wasLive });
  askToEnter(reason);
  access.lose(reason ?? "ended");
}

function showRefusal(code) {
  message.textContent = REFUSAL_MESSAGES[code] ?? MESSAGES.refused;
  message.hidden = false;
}

function connect() {
  form.hidden = true;
  message.hidden = true;
  socket?.stop();
  socket = openTerminalSocket({
    url: socketUrl(window.location),
    project: current.project,
    session: current.session,
    // a tela cheia pede o controle, e o quadro da pasta só vê
    mode: document.body.dataset.mode === "embed" ? "view" : "control",
    onControl: applyControl,
    onInputFailed: () => showKeyboardNotice("input-failed"),
    onReady: createTerminal,
    onOutput: (bytes) => terminal?.write(bytes),
    onResize: (columns, rows) => {
      terminal.reset();
      terminal.resize(columns, rows);
      fitFont();
    },
    onEnded: () => setState("ended"),
    onState: setState,
    onAccessRefused,
    onRefused: showRefusal,
  });
}

function stopCurrent() {
  socket?.stop();
  socket = null;
  disposeTerminal();
}

async function start(project, session) {
  stopCurrent();
  history.close();
  const asked = { project, session, state: "connecting", wasLive: false };
  current = asked;
  document.title = windowTitle(project, session);
  nameLabel.textContent = `${project} · ${session}`;
  setState("connecting");
  showKeyboardState();
  if (access.state() !== "signed-in") {
    await access.check();
  }
  // outra sessão foi pedida enquanto o acesso era conferido
  if (current !== asked) {
    return;
  }
  if (access.state() === "signed-in") {
    connect();
  } else {
    setState("needs-token");
    showTokenForm(null);
  }
}

// o campo é limpo antes do pedido. quem entrou segue pela reação à mudança do acesso
form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const typed = tokenInput.value;
  tokenInput.value = "";
  const outcome = await access.enter(typed);
  if (outcome.reason !== null) {
    showTokenForm(reasonText(outcome));
  }
});

// sem resposta, o acesso continua aberto no servidor, e a tela diz que não houve conexão
accessLeave.addEventListener("click", async () => {
  const outcome = await access.leave();
  if (outcome.reason !== null) {
    message.textContent = reasonText(outcome);
    message.hidden = false;
  }
});

// entrar (aqui ou noutra aba) reconecta sem recarregar. sair (aqui ou noutra aba) fecha o terminal
access.onChange(({ state, reason }) => {
  showAccessBar({ access, bar: accessBar, until: accessUntil });
  if (current.project === null) {
    return;
  }
  const reaction = reactToAccess({ access: state, connection: current.state });
  if (reaction === "connect") {
    connect();
  } else if (reaction === "ask") {
    askToEnter(reason);
  }
});

// no quadro, clicar no terminal abre a tela cheia noutra aba. quem só selecionou texto não abre nada.
// o clique não manda nada à sessão: o socket só lê
function openFullscreenTab() {
  if (current.project === null || window.getSelection().toString() !== "") {
    return;
  }
  message.hidden = true;
  const opened = openFullscreen({ project: current.project, session: current.session });
  if (opened === "blocked") {
    message.textContent = MESSAGES.blocked;
    message.hidden = false;
  }
}

// a aba de tela cheia não precisa da página que a abriu. o Firefox devolve a referência quando outro
// clique reaproveita a aba pelo nome, então ela é solta de novo a cada troca de fragmento
function forgetOpener() {
  if (document.body.dataset.mode === "full") {
    window.opener = null;
  }
}

window.addEventListener("resize", fitFont);

// a tela cheia abre como janela, e fechá-la é voltar. se o navegador não deixar fechar (a página foi
// aberta direto pelo endereço), o próprio link segue para a tela de pastas
document.getElementById("back-link").addEventListener("click", () => window.close());

// trocar só o fragmento não recarrega a página: é assim que o quadro troca de sessão no iframe
window.addEventListener("hashchange", async () => {
  forgetOpener();
  const change = applyHashChange({ current, hash: window.location.hash });
  await enterFromAddress();
  if (change.switchTo) {
    start(change.switchTo.project, change.switchTo.session);
  }
});

const link = parseLink(window.location.hash);
document.body.dataset.mode = link.embed ? "embed" : "full";
if (link.embed) {
  container.addEventListener("click", openFullscreenTab);
}
forgetOpener();
showAccessBar({ access, bar: accessBar, until: accessUntil });
await enterFromAddress();
if (link.project !== null && link.session !== null) {
  start(link.project, link.session);
}

import { Terminal } from "./xterm.mjs";
import {
  applyHashChange,
  openFullscreen,
  parseLink,
  stripToken,
  windowTitle,
} from "./terminal-link.js";
import {
  bindKeyboard,
  createKeyboardModel,
  KEYBOARD_NOTICES,
  renderKeyboard,
} from "./terminal-keyboard.js";
import { openTerminalSocket, socketUrl } from "./terminal-socket.js";
import { MESSAGES, parseTokenInput } from "./terminals.js";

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

// o token vive só nesta variável: nunca vai ao armazenamento, ao cookie nem ao histórico
let token = null;
let current = { project: null, session: null, state: "connecting" };
let socket = null;
let terminal = null;
let unbindKeyboard = null;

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
  // fora do projeto usa o mesmo contorno duplo de encerrada, com texto próprio
  document.body.dataset.state = state === "left" ? "ended" : state;
  stateLabel.textContent = STATE_TEXTS[state];
  keyboardModel.setConnection(state);
  // na aba de tela cheia a queda também aparece como aviso. no quadro, quem avisa é a página principal
  banner.hidden = !(state === "stale" && document.body.dataset.mode === "full");
}

// o endereço da aba nunca mostra o token: ele é lido do fragmento e sai de lá na hora
function takeTokenFromAddress() {
  const hash = window.location.hash;
  const found = parseLink(hash).token;
  if (found !== null) {
    token = found;
    window.history.replaceState(null, "", window.location.pathname + stripToken(hash));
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
}

function showTokenForm(failed) {
  form.hidden = false;
  tokenError.hidden = !failed;
}

// o servidor não aceitou o token (ele foi reiniciado): pede o novo e reconecta, sem pedir em queda simples
function askForTheTokenAgain() {
  token = null;
  setState("needs-token");
  showTokenForm(true);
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
    token,
    // a tela cheia pede o controle, e o quadro da pasta só vê
    mode: document.body.dataset.mode === "embed" ? "view" : "control",
    onControl: applyControl,
    onInputFailed: () => showKeyboardNotice("input-failed"),
    onReady: createTerminal,
    onOutput: (bytes) => terminal?.write(bytes),
    onResize: (columns, rows) => {
      terminal.reset();
      terminal.resize(columns, rows);
    },
    onEnded: () => setState("ended"),
    onState: setState,
    onTokenRejected: askForTheTokenAgain,
    onRefused: showRefusal,
  });
}

function stopCurrent() {
  socket?.stop();
  socket = null;
  disposeTerminal();
}

function start(project, session) {
  stopCurrent();
  current = { project, session, state: "connecting" };
  document.title = windowTitle(project, session);
  nameLabel.textContent = `${project} · ${session}`;
  if (token === null) {
    setState("needs-token");
    showTokenForm(false);
  } else {
    setState("connecting");
    connect();
  }
  showKeyboardState();
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const entered = parseTokenInput(tokenInput.value);
  tokenInput.value = "";
  if (entered === null) {
    showTokenForm(true);
    return;
  }
  token = entered;
  connect();
});

// no quadro, clicar no terminal abre a tela cheia noutra aba. quem só selecionou texto não abre nada.
// o clique não manda nada à sessão: o socket só lê
function openFullscreenTab() {
  if (current.project === null || token === null || window.getSelection().toString() !== "") {
    return;
  }
  message.hidden = true;
  const opened = openFullscreen({ project: current.project, session: current.session, token });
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

// trocar só o fragmento não recarrega a página: é assim que o quadro troca de sessão no iframe
window.addEventListener("hashchange", () => {
  forgetOpener();
  const change = applyHashChange({ current, hash: window.location.hash });
  takeTokenFromAddress();
  if (change.switchTo) {
    start(change.switchTo.project, change.switchTo.session);
  } else if (change.reconnect) {
    stopCurrent();
    connect();
  }
});

const link = parseLink(window.location.hash);
document.body.dataset.mode = link.embed ? "embed" : "full";
if (link.embed) {
  container.addEventListener("click", openFullscreenTab);
}
forgetOpener();
takeTokenFromAddress();
if (link.project !== null && link.session !== null) {
  start(link.project, link.session);
}

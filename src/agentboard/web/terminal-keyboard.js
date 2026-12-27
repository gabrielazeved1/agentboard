// o teclado da aba do terminal: o único arquivo que ouve teclas, colagem e roda. só o estado `typing`
// deixa uma tecla ir à sessão, e nada aqui guarda o que se digita

const TEXTS = {
  typing: (where) => `Digitando em ${where}. Para sair do terminal, aperte Shift+Esc.`,
  unfocused: (where) =>
    `O teclado não está indo ao terminal. Clique no terminal para digitar em ${where}.`,
  "view-only": (where) =>
    `${where}: só para ver, o controle está desligado. Para digitar, reinicie o servidor com --view-terminals --control-terminals.`,
  offline: (where) => `${where}: sem conexão com o servidor, nada que você digitar será enviado.`,
  ended: (where) => `${where}: sessão encerrada, nada que você digitar será enviado.`,
  left: (where) =>
    `${where}: a sessão saiu da pasta do projeto, nada que você digitar será enviado.`,
  waiting: (where) => `${where}: aguardando a conexão, nada será enviado.`,
};

export const PASTE_MAX_CHARS = 20000;
// caracteres de controle que ninguém vê numa colagem e que o terminal executaria (o esc, por
// exemplo, fecharia a colagem protegida). tabulação e quebras de linha ficam
const INVISIBLE_CONTROLS = /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f]/g;

export function cleanPaste(text) {
  return text.replace(INVISIBLE_CONTROLS, "");
}

// avisos soltos da aba: nenhum repete o que foi digitado
export const KEYBOARD_NOTICES = {
  "paste-too-large": "Texto grande demais para colar (mais de 20.000 caracteres). Nada foi enviado.",
  "input-failed": "Não foi possível enviar o que você digitou à sessão. Nada foi reenviado.",
};

// a primeira regra que valer, de cima para baixo. quem não é conhecido espera: nunca digita
export function keyboardState({ connection, control, focused }) {
  if (connection === "ended") {
    return "ended";
  }
  if (connection === "left") {
    return "left";
  }
  if (connection === "stale") {
    return "offline";
  }
  if (connection !== "live" || control === "unknown") {
    return "waiting";
  }
  if (control === "off") {
    return "view-only";
  }
  return focused ? "typing" : "unfocused";
}

export function keyboardText(state, project, session) {
  return TEXTS[state](`${project} · ${session}`);
}

const WAY_OUT_STATES = new Set(["typing", "unfocused"]);
const READONLY_TAG_STATES = new Set(["view-only", "waiting"]);

// mostra o estado do teclado: o texto (que o leitor de tela anuncia com o projeto e a sessão), a
// marca no body para o destaque, a tag de somente leitura e o nome acessível do terminal
export function renderKeyboard({ state, project, session, elements }) {
  elements.keyboardState.textContent = keyboardText(state, project, session);
  elements.page.dataset.keyboard = state;
  elements.readonlyTag.hidden = !READONLY_TAG_STATES.has(state);
  const name = `Terminal da sessão ${session} do projeto ${project}`;
  const label = WAY_OUT_STATES.has(state) ? `${name}. Aperte Shift+Esc para sair.` : name;
  elements.terminal.setAttribute("aria-label", label);
}

// guarda só de onde vem o estado: a conexão, o controle e o foco. o estado é sempre calculado
// na hora, e `onChange` só é chamado quando ele muda
export function createKeyboardModel(onChange) {
  let connection = "connecting";
  let control = "unknown";
  let focused = false;
  let announced = keyboardState({ connection, control, focused });

  function state() {
    return keyboardState({ connection, control, focused });
  }

  function update() {
    const next = state();
    if (next !== announced) {
      announced = next;
      onChange(next);
    }
  }

  return {
    state,
    canSend: () => state() === "typing",
    isControlOn: () => control === "on",
    // o que o servidor disse sobre o controle vale para uma conexão só: uma nova responde de novo
    setConnection(value) {
      connection = value;
      if (connection !== "live") {
        control = "unknown";
      }
      update();
    },
    setControl(value) {
      control = value;
      update();
    },
    setFocused(value) {
      focused = value;
      update();
    },
  };
}

// relatórios que o próprio terminal gera para o mouse e para o foco da janela: sgr, urxvt, x10 e
// foco. só um texto feito inteiro deles é descartado, nunca uma tecla
const TERMINAL_REPORTS =
  /^(?:\x1b\[<\d+;\d+;\d+[Mm]|\x1b\[\d+;\d+;\d+M|\x1b\[M[\x20-\uffff]{3}|\x1b\[[IO])+$/;

export function isTerminalReport(data) {
  return TERMINAL_REPORTS.test(data);
}

// tab e esc vão à sessão, então a saída do terminal precisa de outra tecla
export const EXIT_KEY = { key: "Escape", shiftKey: true };

export function isExitKey(event) {
  return (
    event.type === "keydown" &&
    event.key === EXIT_KEY.key &&
    event.shiftKey === EXIT_KEY.shiftKey &&
    !event.ctrlKey &&
    !event.altKey &&
    !event.metaKey
  );
}

// liga o teclado ao terminal e devolve como desligar. não pede foco: digitar começa com um clique
export function bindKeyboard({
  terminal,
  container,
  model,
  send,
  notify,
  focusStatus,
  win,
  doc,
  onSent = () => {},
}) {
  const data = terminal.onData((text) => {
    if (isTerminalReport(text) || !model.canSend()) {
      return;
    }
    if (send(text)) {
      onSent();
    } else {
      notify("input-failed");
    }
  });
  // a colagem é tratada aqui, antes do xterm: acima do limite nada vai, e o que vai é limpo. o
  // xterm põe as marcas de colagem protegida e entrega pelo mesmo caminho das teclas
  const pasted = (event) => {
    event.preventDefault();
    event.stopPropagation();
    if (!model.canSend()) {
      return;
    }
    const text = event.clipboardData?.getData("text/plain") ?? "";
    if (Array.from(text).length > PASTE_MAX_CHARS) {
      notify("paste-too-large");
      return;
    }
    terminal.paste(cleanPaste(text));
  };
  container.addEventListener("paste", pasted, { capture: true });
  const leave = () => {
    terminal.blur();
    model.setFocused(false);
  };
  // shift+esc não vai à sessão: tira o foco do terminal e o leva ao texto de estado
  terminal.attachCustomKeyEventHandler((event) => {
    if (!isExitKey(event)) {
      return true;
    }
    leave();
    focusStatus();
    return false;
  });
  // janela sem foco ou aba escondida: ao voltar, digitar só recomeça com um novo clique
  const hidden = () => {
    if (doc.visibilityState === "hidden") {
      leave();
    }
  };
  win.addEventListener("blur", leave);
  doc.addEventListener("visibilitychange", hidden);
  // a roda viraria setas para a sessão: o xterm a ignora e a página rola como sempre
  terminal.attachCustomWheelEventHandler(() => false);
  const focused = () => model.setFocused(true);
  const unfocused = () => model.setFocused(false);
  terminal.textarea.addEventListener("focus", focused);
  terminal.textarea.addEventListener("blur", unfocused);

  return function dispose() {
    data.dispose();
    container.removeEventListener("paste", pasted, { capture: true });
    win.removeEventListener("blur", leave);
    doc.removeEventListener("visibilitychange", hidden);
    terminal.textarea.removeEventListener("focus", focused);
    terminal.textarea.removeEventListener("blur", unfocused);
    model.setFocused(false);
  };
}

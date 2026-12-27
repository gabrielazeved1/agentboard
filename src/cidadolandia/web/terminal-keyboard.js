// o estado do teclado na aba do terminal: só `typing` deixa uma tecla ir à sessão. nada aqui
// guarda o que se digita, e nada aqui toca em window nem em document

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

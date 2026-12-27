const SOCKET_PATH = "/terminals/ws";
const FIRST_RETRY_MILLISECONDS = 1000;
const LAST_RETRY_MILLISECONDS = 8000;
const REFUSED_CODES = new Set([4400, 4403, 4404, 1008, 1009]);
// sem acesso, acesso vencido e acesso encerrado (Sair, ou trocado por um novo): entrar de novo resolve
const ACCESS_EVENTS = new Map([
  [4401, "access-refused"],
  [4402, "access-expired"],
  [4410, "access-ended"],
]);
const ACCESS_REASONS = new Map([
  ["access-refused", "refused"],
  ["access-expired", "expired"],
  ["access-ended", "ended"],
]);
const NORMAL_CLOSE_CODE = 1000;

// sempre o mesmo endereço e a mesma porta da página: o terminal nunca fala com outro lugar
export function socketUrl(location) {
  return `ws://${location.host}${SOCKET_PATH}`;
}

const FINAL_STATES = new Set(["ended", "refused", "left"]);

// o estado do terminal na página. `ended`, `refused` e `left` (a sessão saiu da pasta do projeto)
// são finais: nada os tira de lá
export function nextTerminalState(state, event) {
  if (FINAL_STATES.has(state)) {
    return state;
  }
  if (event === "ready") {
    return state === "connecting" ? "live" : state;
  }
  if (event === "dropped") {
    return "stale";
  }
  if (event === "retry") {
    return state === "stale" ? "connecting" : state;
  }
  if (FINAL_STATES.has(event)) {
    return event;
  }
  return state;
}

// o que cada código de fechamento do servidor quer dizer para a conexão
export function eventForClose(code) {
  if (code === NORMAL_CLOSE_CODE) {
    return "ended";
  }
  if (ACCESS_EVENTS.has(code)) {
    return ACCESS_EVENTS.get(code);
  }
  return REFUSED_CODES.has(code) ? "refused" : "dropped";
}

// este é o único arquivo que abre um WebSocket. ele manda só duas coisas: a primeira mensagem de
// cada tentativa e, numa conexão aberta com o controle, o `input` que o módulo do teclado lhe passa
export function openTerminalSocket({
  url,
  createSocket = (address) => new WebSocket(address),
  project,
  session,
  mode,
  onReady,
  onOutput,
  onResize,
  onEnded,
  onState,
  onAccessRefused,
  onRefused,
  onControl,
  onLeft,
  onInputFailed,
  setTimer = (callback, delay) => setTimeout(callback, delay),
  clearTimer = (timer) => clearTimeout(timer),
}) {
  let state = "connecting";
  let delay = FIRST_RETRY_MILLISECONDS;
  let current = null;
  let retryTimer = null;
  let stopped = false;
  // quem não pede um modo abre como sempre, sem o campo
  const modeField = mode === undefined ? {} : { mode };
  // o quadro `control` só vale depois do `ready` da mesma conexão
  let readyHeard = false;
  // verdadeiro só entre o `control` ligado desta conexão e o próximo fechamento: nada é guardado
  let controlEnabled = false;
  onState(state);

  function moveTo(event) {
    const next = nextTerminalState(state, event);
    if (next !== state) {
      state = next;
      onState(state);
    }
  }

  // a sessão que saiu do projeto já terminou: o fechamento que vem depois não a dá por encerrada
  function finish() {
    if (state !== "ended" && state !== "left") {
      moveTo("ended");
      onEnded();
    }
  }

  function scheduleRetry() {
    retryTimer = setTimer(() => {
      retryTimer = null;
      moveTo("retry");
      connect();
    }, delay);
    delay = Math.min(delay * 2, LAST_RETRY_MILLISECONDS);
  }

  function handleClose(code) {
    controlEnabled = false;
    const event = eventForClose(code);
    if (event === "ended") {
      finish();
    } else if (ACCESS_REASONS.has(event)) {
      moveTo("refused");
      onAccessRefused(ACCESS_REASONS.get(event));
    } else if (event === "refused") {
      moveTo("refused");
      onRefused(code);
    } else {
      moveTo("dropped");
      scheduleRetry();
    }
  }

  function handleMessage(data) {
    if (typeof data !== "string") {
      onOutput(new Uint8Array(data));
      return;
    }
    let message;
    try {
      message = JSON.parse(data);
    } catch {
      // o servidor só manda json válido: um texto que não é json não é dele e não vale nada
      return;
    }
    if (message.type === "ready") {
      readyHeard = true;
      delay = FIRST_RETRY_MILLISECONDS;
      onReady(message.columns, message.rows);
      moveTo("ready");
    } else if (message.type === "control") {
      if (readyHeard) {
        controlEnabled = mode === "control" && message.enabled === true;
        onControl?.(message.enabled === true);
      }
    } else if (message.type === "resize") {
      onResize(message.columns, message.rows);
    } else if (message.type === "ended") {
      finish();
    } else if (message.type === "left") {
      controlEnabled = false;
      moveTo("left");
      onLeft?.();
    } else if (message.type === "input_failed") {
      onInputFailed?.();
    }
  }

  // o que um socket antigo ainda diz depois de trocado ou parado não vale nada
  function connect() {
    const socket = createSocket(url);
    current = socket;
    readyHeard = false;
    controlEnabled = false;
    const alive = () => current === socket && !stopped;
    socket.binaryType = "arraybuffer";
    socket.onopen = () => {
      if (alive()) {
        socket.send(JSON.stringify({ type: "open", project, session, ...modeField }));
      }
    };
    socket.onmessage = (event) => {
      if (alive()) {
        handleMessage(event.data);
      }
    };
    socket.onclose = (event) => {
      if (alive()) {
        handleClose(event.code);
      }
    };
  }

  connect();

  return {
    stop() {
      stopped = true;
      controlEnabled = false;
      clearTimer(retryTimer);
      retryTimer = null;
      current.close();
    },
    // devolve se enviou. sem o controle ligado nesta conexão, ou fora do ar, não envia nem guarda
    sendInput(text) {
      if (!controlEnabled || stopped || state !== "live") {
        return false;
      }
      current.send(JSON.stringify({ type: "input", data: text }));
      return true;
    },
  };
}

const SOCKET_PATH = "/terminals/ws";
const FIRST_RETRY_MILLISECONDS = 1000;
const LAST_RETRY_MILLISECONDS = 8000;
const REFUSED_CODES = new Set([4400, 4403, 4404, 1008, 1009]);
const TOKEN_REFUSED_CODE = 4401;
const NORMAL_CLOSE_CODE = 1000;

// sempre o mesmo endereço e a mesma porta da página: o terminal nunca fala com outro lugar
export function socketUrl(location) {
  return `ws://${location.host}${SOCKET_PATH}`;
}

// o estado do terminal na página. `ended` e `refused` são finais: nada os tira de lá
export function nextTerminalState(state, event) {
  if (state === "ended" || state === "refused") {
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
  if (event === "ended" || event === "refused") {
    return event;
  }
  return state;
}

// o que cada código de fechamento do servidor quer dizer para a conexão
export function eventForClose(code) {
  if (code === NORMAL_CLOSE_CODE) {
    return "ended";
  }
  if (code === TOKEN_REFUSED_CODE) {
    return "token-rejected";
  }
  return REFUSED_CODES.has(code) ? "refused" : "dropped";
}

// este é o único arquivo que abre um WebSocket e o único `send` da tela inteira é o da primeira
// mensagem de cada tentativa. nada que o usuário digita ou cola chega aqui: o servidor também
// fecharia a conexão
export function openTerminalSocket({
  url,
  createSocket = (address) => new WebSocket(address),
  project,
  session,
  token,
  mode,
  onReady,
  onOutput,
  onResize,
  onEnded,
  onState,
  onTokenRejected,
  onRefused,
  onControl,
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
  onState(state);

  function moveTo(event) {
    const next = nextTerminalState(state, event);
    if (next !== state) {
      state = next;
      onState(state);
    }
  }

  function finish() {
    if (state !== "ended") {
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
    const event = eventForClose(code);
    if (event === "ended") {
      finish();
    } else if (event === "token-rejected") {
      moveTo("refused");
      onTokenRejected();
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
        onControl?.(message.enabled === true);
      }
    } else if (message.type === "resize") {
      onResize(message.columns, message.rows);
    } else if (message.type === "ended") {
      finish();
    }
  }

  // o que um socket antigo ainda diz depois de trocado ou parado não vale nada
  function connect() {
    const socket = createSocket(url);
    current = socket;
    readyHeard = false;
    const alive = () => current === socket && !stopped;
    socket.binaryType = "arraybuffer";
    socket.onopen = () => {
      if (alive()) {
        socket.send(JSON.stringify({ type: "open", token, project, session, ...modeField }));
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
      clearTimer(retryTimer);
      retryTimer = null;
      current.close();
    },
  };
}

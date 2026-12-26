const SOCKET_PATH = "/terminals/ws";

// sempre o mesmo endereço e a mesma porta da página: o terminal nunca fala com outro lugar
export function socketUrl(location) {
  return `ws://${location.host}${SOCKET_PATH}`;
}

// o estado do terminal na página. por enquanto só o caminho feliz: a reconexão vem depois
export function nextTerminalState(state, event) {
  return state === "connecting" && event === "ready" ? "live" : state;
}

// este é o único arquivo que abre um WebSocket e o único `send` da tela inteira é o da primeira
// mensagem. nada que o usuário digita ou cola chega aqui: o servidor também fecharia a conexão
export function openTerminalSocket({
  url,
  createSocket = (address) => new WebSocket(address),
  project,
  session,
  token,
  onReady,
  onOutput,
  onResize,
  onEnded,
  onState,
}) {
  let state = "connecting";
  onState(state);

  function moveTo(event) {
    state = nextTerminalState(state, event);
    onState(state);
  }

  const socket = createSocket(url);
  socket.binaryType = "arraybuffer";
  socket.onopen = () => {
    socket.send(JSON.stringify({ type: "open", token, project, session }));
  };
  socket.onmessage = (event) => {
    if (typeof event.data !== "string") {
      onOutput(new Uint8Array(event.data));
      return;
    }
    let message;
    try {
      message = JSON.parse(event.data);
    } catch {
      // o servidor só manda json válido: um texto que não é json não é dele e não vale nada
      return;
    }
    if (message.type === "ready") {
      onReady(message.columns, message.rows);
      moveTo("ready");
    } else if (message.type === "resize") {
      onResize(message.columns, message.rows);
    } else if (message.type === "ended") {
      onEnded();
    }
  };

  return { stop: () => socket.close() };
}

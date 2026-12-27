// o fragmento (#) leva o projeto e a sessão à página do terminal. o servidor nunca o recebe. o link que
// o servidor mostra ainda traz o token: ele é lido daqui só para sair do endereço
const NO_LINK = { project: null, session: null, token: null, embed: false };

// o acesso é do navegador, num cookie: nenhum endereço montado aqui leva o token
export function buildLink({ project, session, embed }) {
  const fields = [
    ["project", project],
    ["session", session],
  ];
  if (embed) {
    fields.push(["embed", "1"]);
  }
  return `#${fields.map(([key, value]) => `${key}=${encodeURIComponent(value)}`).join("&")}`;
}

function splitFields(hash) {
  if (typeof hash !== "string" || !hash.startsWith("#")) {
    return [];
  }
  return hash
    .slice(1)
    .split("&")
    .filter((field) => field !== "")
    .map((field) => {
      const separator = field.indexOf("=");
      return separator === -1
        ? [field, ""]
        : [field.slice(0, separator), field.slice(separator + 1)];
    });
}

// um fragmento repetido ou com % quebrado não vale nada: melhor recusar tudo do que adivinhar
export function parseLink(hash) {
  const fields = splitFields(hash);
  const keys = fields.map(([key]) => key);
  if (new Set(keys).size !== keys.length) {
    return { ...NO_LINK };
  }
  try {
    const values = new Map(fields.map(([key, value]) => [key, decodeURIComponent(value)]));
    return {
      project: values.get("project") ?? null,
      session: values.get("session") ?? null,
      token: values.get("token") ?? null,
      embed: values.get("embed") === "1",
    };
  } catch {
    return { ...NO_LINK };
  }
}

export function stripToken(hash) {
  const kept = splitFields(hash).filter(([key]) => key !== "token");
  if (kept.length === 0) {
    return "";
  }
  return `#${kept.map(([key, value]) => `${key}=${value}`).join("&")}`;
}

// o mesmo nome faz o navegador reaproveitar a aba da sessão em vez de abrir outra
export function windowName(project, session) {
  return `agentboard:${encodeURIComponent(project)}/${encodeURIComponent(session)}`;
}

export function windowTitle(project, session) {
  return `${project} · ${session} — Agentboard`;
}

export function applyHashChange({ current, hash }) {
  const link = parseLink(hash);
  const asksForAnotherSession =
    link.project !== null &&
    link.session !== null &&
    (link.project !== current.project || link.session !== current.session);
  const switchTo = asksForAnotherSession ? { project: link.project, session: link.session } : null;
  return { switchTo };
}

// o que a página do terminal faz quando o acesso muda, aqui ou noutra aba: "connect" quando um
// acesso abre enquanto ela pede o token, "ask" quando ele acaba, ou null
export function reactToAccess({ access, connection }) {
  if (access === "signed-in") {
    return connection === "needs-token" ? "connect" : null;
  }
  if (access === "signed-out") {
    return connection === "needs-token" ? null : "ask";
  }
  return null;
}

// o motivo que a página mostra quando o servidor recusa o acesso de uma conexão. a recusa logo na
// primeira só pede o token. depois de um terminal ao vivo, só um servidor reiniciado esquece o acesso:
// sair e entrar de novo fecham com "ended"
export function refusalReason({ socketReason, wasLive }) {
  if (socketReason === "refused") {
    return wasLive ? "restarted" : null;
  }
  return socketReason;
}

// `popup` faz o navegador abrir uma janela de verdade, sem barra de abas, em vez de uma aba
export const WINDOW_FEATURES = "popup=yes,width=1200,height=800";

// o mesmo nome faz o navegador trazer à frente a janela da sessão em vez de abrir outra. ela não é
// isolada da página que a abriu, porque o nome só acha janelas do mesmo grupo
export function openFullscreen({
  open = (url, name, features) => window.open(url, name, features),
  project,
  session,
}) {
  const win = open(
    `terminal.html${buildLink({ project, session })}`,
    windowName(project, session),
    WINDOW_FEATURES,
  );
  if (!win) {
    return "blocked";
  }
  win.focus();
  return "opened";
}

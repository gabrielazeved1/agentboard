// o fragmento (#) leva o projeto, a sessão e o token à página do terminal. o servidor nunca o recebe
const NO_LINK = { project: null, session: null, token: null, embed: false };
const RECONNECTABLE_STATES = ["stale", "ended", "needs-token"];

export function buildLink({ project, session, token, embed }) {
  const fields = [
    ["project", project],
    ["session", session],
  ];
  if (token) {
    fields.push(["token", token]);
  }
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
  return `cidadolandia:${encodeURIComponent(project)}/${encodeURIComponent(session)}`;
}

export function windowTitle(project, session) {
  return `${project} · ${session} — Cidadolândia`;
}

export function applyHashChange({ current, hash }) {
  const link = parseLink(hash);
  const asksForAnotherSession =
    link.project !== null &&
    link.session !== null &&
    (link.project !== current.project || link.session !== current.session);
  const switchTo = asksForAnotherSession ? { project: link.project, session: link.session } : null;
  const reconnect =
    link.token !== null && switchTo === null && RECONNECTABLE_STATES.includes(current.state);
  return { token: link.token, switchTo, reconnect };
}

// o mesmo nome faz o navegador trazer à frente a aba da sessão em vez de abrir outra. a aba não é
// isolada da página que a abriu, porque o nome só acha abas do mesmo grupo. o token vai só no fragmento
export function openFullscreen({
  open = (url, name) => window.open(url, name),
  project,
  session,
  token,
}) {
  const win = open(
    `terminal.html${buildLink({ project, session, token })}`,
    windowName(project, session),
  );
  if (!win) {
    return "blocked";
  }
  win.focus();
  return "opened";
}

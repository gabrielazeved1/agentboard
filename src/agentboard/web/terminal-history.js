export const HISTORY_TEXTS = {
  loading: "Carregando o histórico…",
  empty: "Ainda não há nada escrito nesta sessão.",
  failed: "Não foi possível ler o histórico. Tente de novo.",
  noAccess: "Sem acesso. Entre de novo com o token.",
};

// lê o que a sessão já mostrou. o texto só é exibido (nunca vira HTML) e não é guardado em lugar nenhum
export async function readHistory({ project, session, fetchImpl = (url, options) => fetch(url, options) }) {
  let response;
  try {
    response = await fetchImpl(
      `/terminals/history?project=${encodeURIComponent(project)}&session=${encodeURIComponent(session)}`,
      { cache: "no-store" },
    );
  } catch {
    return { kind: "failed" };
  }
  if (response.status === 401) {
    return { kind: "no-access" };
  }
  if (response.status !== 200) {
    return { kind: "failed" };
  }
  const text = await response.text();
  return text.trim() === "" ? { kind: "empty" } : { kind: "text", text };
}

export function historyMessage(result) {
  if (result.kind === "text") {
    return result.text;
  }
  return { empty: HISTORY_TEXTS.empty, "no-access": HISTORY_TEXTS.noAccess }[result.kind] ?? HISTORY_TEXTS.failed;
}

// liga o painel de histórico: abrir busca o texto, e o painel e o terminal se alternam na mesma área
export function bindHistory({ elements, current, read = readHistory }) {
  const { openButton, refreshButton, closeButton, panel, text, terminal } = elements;

  async function load() {
    text.textContent = HISTORY_TEXTS.loading;
    const result = await read(current());
    text.textContent = historyMessage(result);
    text.scrollTop = text.scrollHeight;
  }

  function open() {
    terminal.hidden = true;
    panel.hidden = false;
    openButton.hidden = true;
    load();
    text.focus();
  }

  function close() {
    panel.hidden = true;
    terminal.hidden = false;
    openButton.hidden = false;
    text.textContent = "";
  }

  openButton.addEventListener("click", open);
  refreshButton.addEventListener("click", load);
  closeButton.addEventListener("click", close);
  return { close };
}

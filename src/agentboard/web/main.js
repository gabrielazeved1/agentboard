import { createAccess, reasonText, showAccessBar } from "./access.js";
import { loadSavedColors, saveColors } from "./colors.js";
import { assignColors, countByState, nextConnection, planUpdate } from "./state.js";
import { createTerminalPanel } from "./terminals.js";
import { startWatcher } from "./watcher.js";

const list = document.getElementById("folders");
const template = document.getElementById("folder-template");
const counts = document.getElementById("counts");
const statusMessage = document.getElementById("status-message");
const banner = document.getElementById("connection-banner");

let connection = "connecting";

// o navegador pode bloquear o armazenamento até para quem só o consulta: sem ele a cor sai só do nome
function openStorage() {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

const storage = openStorage();

// o acesso aos terminais é um cookie do servidor, que esta página nem lê
const access = createAccess({});
const accessBar = document.getElementById("access");
const accessUntil = document.getElementById("access-until");

function showAccess() {
  showAccessBar({ access, bar: accessBar, until: accessUntil });
}

const panel = createTerminalPanel({
  elements: {
    panel: document.getElementById("terminal-panel"),
    project: document.getElementById("terminal-project"),
    close: document.getElementById("terminal-close"),
    message: document.getElementById("terminal-message"),
    form: document.getElementById("token-form"),
    input: document.getElementById("token-input"),
    error: document.getElementById("token-error"),
    session: document.getElementById("terminal-session"),
    fullscreen: document.getElementById("terminal-fullscreen"),
    buttons: document.getElementById("session-buttons"),
    buttonTemplate: document.getElementById("session-template"),
    frame: document.getElementById("terminal-frame"),
  },
  access,
});

access.onChange(showAccess);

// sem resposta, o acesso continua aberto no servidor: a barra diz que não houve conexão
document.getElementById("access-leave").addEventListener("click", async () => {
  const outcome = await access.leave();
  if (outcome.reason !== null) {
    accessUntil.textContent = reasonText(outcome);
  }
});

// o link do servidor traz o token no endereço: ele sai de lá antes de qualquer pedido. se não confere,
// quem já tinha acesso continua com ele, e a barra diz uma vez que o token não confere
async function startAccess() {
  const outcome = await access.takeTokenFromAddress();
  if (outcome === null) {
    await access.check();
  }
  showAccess();
  if (outcome !== null && outcome.reason !== null && access.state() === "signed-in") {
    accessUntil.textContent = reasonText(outcome);
  }
}

// nome do projeto -> índice da cor, o que está guardado e o que está na tela
let colors = new Map();

const countItems = new Map(
  [...counts.querySelectorAll(".count")].map((item) => [item.getAttribute("data-state"), item]),
);

// nome do projeto -> o que está na tela para ele
const folders = new Map();

function createFolder(project) {
  // o modelo já traz o ícone e a marca de desatualizado: a pasta só ganha nome e estado
  const element = template.content.firstElementChild.cloneNode(true);
  element.setAttribute("data-name", project.name);
  element.querySelector(".folder-name").textContent = project.name;
  // a pasta é um <li>, então só o teclado que o navegador entrega aqui a ativa. o foco fica nela
  element.addEventListener("click", () => panel.open(project.name, element));
  element.addEventListener("keydown", (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      panel.open(project.name, element);
    }
  });
  return {
    element,
    label: element.querySelector(".badge-label"),
    icon: element.querySelector("use"),
    name: project.name,
  };
}

function sameColors(first, second) {
  return first.size === second.size && [...first].every(([name, slot]) => second.get(name) === slot);
}

// roda quando o conjunto de nomes muda. lê o mapa de novo para pegar o que outra aba tenha gravado
function updateColors(names) {
  const stored = loadSavedColors(storage);
  colors = assignColors(names, new Map([...colors, ...stored]));
  for (const [name, slot] of colors) {
    const folder = folders.get(name);
    if (folder.color !== slot) {
      folder.color = slot;
      folder.element.setAttribute("data-color", String(slot));
    }
  }
  if (!sameColors(colors, stored)) {
    saveColors(storage, colors);
  }
}

// conta a partir das pastas mostradas, então os números sempre batem com elas
function showCounts() {
  const totals = countByState([...folders.values()]);
  for (const [state, item] of countItems) {
    item.querySelector(".count-number").textContent = String(totals[state]);
  }
  countItems.get("unknown").hidden = totals.unknown === 0;
  counts.hidden = folders.size === 0;
}

function showState(folder, project) {
  folder.state = project.state;
  folder.text = project.label;
  folder.element.setAttribute("data-state", project.state);
  folder.icon.setAttribute("href", `#icon-${project.state}`);
  folder.label.textContent = project.label;
}

// só move o que está fora do lugar, para pastas sem mudança não serem tocadas (e o foco ficar onde está)
function arrange(order) {
  let cursor = list.firstElementChild;
  for (const name of order) {
    const { element } = folders.get(name);
    if (element === cursor) {
      cursor = cursor.nextElementSibling;
    } else {
      list.insertBefore(element, cursor);
    }
  }
}

function render(projects) {
  const shown = [...folders.values()].map(({ name, state, text }) => ({
    name,
    state,
    label: text,
  }));
  const plan = planUpdate(shown, projects);

  for (const name of plan.remove) {
    folders.get(name).element.remove();
    folders.delete(name);
  }
  for (const project of plan.create) {
    const folder = createFolder(project);
    showState(folder, project);
    folders.set(project.name, folder);
  }
  for (const project of plan.update) {
    showState(folders.get(project.name), project);
  }
  if (plan.create.length > 0 || plan.remove.length > 0) {
    updateColors(plan.order);
  }
  arrange(plan.order);
  showCounts();
}

function showStatusMessage() {
  if (connection === "connecting") {
    statusMessage.textContent = "Conectando ao servidor…";
    statusMessage.hidden = false;
  } else if (connection === "connected" && folders.size === 0) {
    statusMessage.textContent = "Nenhum projeto cadastrado.";
    statusMessage.hidden = false;
  } else {
    statusMessage.hidden = true;
  }
}

// com a conexão perdida as pastas ficam como estavam, só marcadas como desatualizadas pelo css
function setConnection(outcome) {
  connection = nextConnection(connection, outcome);
  document.body.dataset.connection = connection;
  banner.hidden = connection !== "lost";
  showStatusMessage();
}

async function fetchSnapshot(signal) {
  const response = await fetch("/state", { cache: "no-store", signal });
  if (!response.ok) {
    throw new Error(`o servidor respondeu ${response.status}`);
  }
  return response.json();
}

const watcher = startWatcher({
  fetchSnapshot,
  onSnapshot: (projects) => {
    render(projects);
    setConnection("ok");
  },
  onFailure: () => setConnection("failed"),
  setTimer: (callback, delay) => setTimeout(callback, delay),
  clearTimer: (timer) => clearTimeout(timer),
});

// as pastas aparecem sem esperar pelo acesso aos terminais
startAccess();

// com a aba em segundo plano o navegador atrasa os temporizadores
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") {
    watcher.pollNow();
  }
});

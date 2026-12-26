import { nextConnection, planUpdate } from "./state.js";
import { startWatcher } from "./watcher.js";

const list = document.getElementById("blocks");
const statusMessage = document.getElementById("status-message");
const banner = document.getElementById("connection-banner");

let connection = "connecting";

// nome do projeto -> o que está na tela para ele
const blocks = new Map();

function createBlock(project) {
  const element = document.createElement("li");
  element.className = "block";
  element.dataset.name = project.name;
  const name = document.createElement("span");
  name.className = "block-name";
  name.textContent = project.name;
  const label = document.createElement("span");
  label.className = "block-label";
  // só aparece com a conexão perdida, pelo css
  const staleTag = document.createElement("span");
  staleTag.className = "stale-tag";
  staleTag.textContent = "desatualizado";
  element.append(name, label, staleTag);
  return { element, label, name: project.name };
}

function showState(block, project) {
  block.state = project.state;
  block.text = project.label;
  block.element.dataset.state = project.state;
  block.label.textContent = project.label;
}

// só move o que está fora do lugar, para blocos sem mudança não serem tocados
function arrange(order) {
  let cursor = list.firstElementChild;
  for (const name of order) {
    const { element } = blocks.get(name);
    if (element === cursor) {
      cursor = cursor.nextElementSibling;
    } else {
      list.insertBefore(element, cursor);
    }
  }
}

function render(projects) {
  const shown = [...blocks.values()].map(({ name, state, text }) => ({
    name,
    state,
    label: text,
  }));
  const plan = planUpdate(shown, projects);

  for (const name of plan.remove) {
    blocks.get(name).element.remove();
    blocks.delete(name);
  }
  for (const project of plan.create) {
    const block = createBlock(project);
    showState(block, project);
    blocks.set(project.name, block);
  }
  for (const project of plan.update) {
    showState(blocks.get(project.name), project);
  }
  arrange(plan.order);
}

function showStatusMessage() {
  if (connection === "connecting") {
    statusMessage.textContent = "Conectando ao servidor…";
    statusMessage.hidden = false;
  } else if (connection === "connected" && blocks.size === 0) {
    statusMessage.textContent = "Nenhum projeto cadastrado.";
    statusMessage.hidden = false;
  } else {
    statusMessage.hidden = true;
  }
}

// com a conexão perdida os blocos ficam como estavam, só marcados como desatualizados pelo css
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

// com a aba em segundo plano o navegador atrasa os temporizadores
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible") {
    watcher.pollNow();
  }
});

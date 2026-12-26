import { nextConnection, planUpdate } from "./state.js";
import { startWatcher } from "./watcher.js";

const list = document.getElementById("city");
const statusMessage = document.getElementById("status-message");
const banner = document.getElementById("connection-banner");

let connection = "connecting";

// nome do projeto -> o que está na tela para ele
const buildings = new Map();

function createDiv(className) {
  const element = document.createElement("div");
  element.className = className;
  return element;
}

function createBuilding(project) {
  const element = document.createElement("li");
  element.className = "building";
  element.dataset.name = project.name;
  // o desenho é enfeite: quem lê a tela lê só a placa
  const lot = createDiv("lot");
  lot.setAttribute("aria-hidden", "true");
  // as duas camadas já nascem no DOM: a de desatualizado precisa estar carregada antes de o servidor cair
  lot.append(createDiv("art art-state"), createDiv("art art-stale"));
  const plate = createDiv("plate");
  const name = document.createElement("span");
  name.className = "building-name";
  name.textContent = project.name;
  const label = document.createElement("span");
  label.className = "building-label";
  // só aparece com a conexão perdida, pelo css
  const staleTag = document.createElement("span");
  staleTag.className = "stale-tag";
  staleTag.textContent = "desatualizado";
  plate.append(name, label, staleTag);
  element.append(lot, plate);
  return { element, label, name: project.name };
}

function showState(building, project) {
  building.state = project.state;
  building.text = project.label;
  building.element.dataset.state = project.state;
  building.label.textContent = project.label;
}

// só move o que está fora do lugar, para prédios sem mudança não serem tocados
function arrange(order) {
  let cursor = list.firstElementChild;
  for (const name of order) {
    const { element } = buildings.get(name);
    if (element === cursor) {
      cursor = cursor.nextElementSibling;
    } else {
      list.insertBefore(element, cursor);
    }
  }
}

function render(projects) {
  const shown = [...buildings.values()].map(({ name, state, text }) => ({
    name,
    state,
    label: text,
  }));
  const plan = planUpdate(shown, projects);

  for (const name of plan.remove) {
    buildings.get(name).element.remove();
    buildings.delete(name);
  }
  for (const project of plan.create) {
    const building = createBuilding(project);
    showState(building, project);
    buildings.set(project.name, building);
  }
  for (const project of plan.update) {
    showState(buildings.get(project.name), project);
  }
  arrange(plan.order);
}

function showStatusMessage() {
  if (connection === "connecting") {
    statusMessage.textContent = "Conectando ao servidor…";
    statusMessage.hidden = false;
  } else if (connection === "connected" && buildings.size === 0) {
    statusMessage.textContent = "Nenhum projeto cadastrado.";
    statusMessage.hidden = false;
  } else {
    statusMessage.hidden = true;
  }
}

// com a conexão perdida os prédios ficam como estavam, só marcados como desatualizados pelo css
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

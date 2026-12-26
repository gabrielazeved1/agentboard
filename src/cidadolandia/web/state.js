const KNOWN_STATES = ["working", "waiting", "stopped", "no_signal"];
const UNKNOWN = { state: "unknown", label: "desconhecido" };

function parseProject(item) {
  if (item === null || typeof item !== "object") {
    throw new Error("item do estado fora do formato");
  }
  for (const field of ["name", "state", "label"]) {
    if (typeof item[field] !== "string") {
      throw new Error(`campo ${field} do estado fora do formato`);
    }
  }
  return { name: item.name, state: item.state, label: item.label };
}

export function parseSnapshot(body) {
  if (body === null || typeof body !== "object" || !Array.isArray(body.projects)) {
    throw new Error("corpo do estado fora do formato");
  }
  return body.projects.map(parseProject);
}

// um estado que a tela não conhece não derruba nada: vira um bloco neutro
function toBlock(project) {
  if (KNOWN_STATES.includes(project.state)) {
    return project;
  }
  return { name: project.name, ...UNKNOWN };
}

export function planUpdate(shown, received) {
  const wanted = new Map();
  for (const project of received) {
    if (!wanted.has(project.name)) {
      wanted.set(project.name, toBlock(project));
    }
  }
  const shownByName = new Map(shown.map((block) => [block.name, block]));

  const create = [];
  const update = [];
  for (const block of wanted.values()) {
    const current = shownByName.get(block.name);
    if (current === undefined) {
      create.push(block);
    } else if (current.state !== block.state || current.label !== block.label) {
      update.push(block);
    }
  }
  const remove = shown.map((block) => block.name).filter((name) => !wanted.has(name));
  return { create, update, remove, order: [...wanted.keys()] };
}

// um número por estado, e o que a tela não conhece conta como desconhecido: a soma é sempre o total
export function countByState(projects) {
  const counts = { working: 0, waiting: 0, stopped: 0, no_signal: 0, unknown: 0 };
  for (const project of projects) {
    counts[KNOWN_STATES.includes(project.state) ? project.state : "unknown"] += 1;
  }
  return counts;
}

export const PALETTE_SIZE = 12;

// fnv-1a de 32 bits: é igual em qualquer navegador, então a cor que um nome indica nunca muda
export function colorHash(name) {
  let hash = 2166136261;
  for (let index = 0; index < name.length; index += 1) {
    hash ^= name.charCodeAt(index);
    hash = Math.imul(hash, 16777619);
  }
  return hash >>> 0;
}

function isSlot(value) {
  return Number.isInteger(value) && value >= 0 && value < PALETTE_SIZE;
}

function byHashThenName(first, second) {
  const difference = colorHash(first) - colorHash(second);
  if (difference !== 0) {
    return difference;
  }
  return first < second ? -1 : Number(first > second);
}

// quem já tem cor guardada fica com ela. quem é novo recebe a primeira cor livre a partir da que o hash
// do nome indica, e só repete quando as 12 já estão em uso. não depende da ordem dos nomes recebidos
export function assignColors(names, saved) {
  const assigned = new Map();
  for (const name of names) {
    if (isSlot(saved.get(name))) {
      assigned.set(name, saved.get(name));
    }
  }

  // com 12 nomes ou menos não pode haver cor repetida: fica quem tem o menor hash, e os outros viram novos
  if (names.length <= PALETTE_SIZE) {
    const holders = new Set();
    for (const name of [...assigned.keys()].sort(byHashThenName)) {
      if (holders.has(assigned.get(name))) {
        assigned.delete(name);
      } else {
        holders.add(assigned.get(name));
      }
    }
  }

  const used = new Set(assigned.values());
  for (const name of names.filter((item) => !assigned.has(item)).sort(byHashThenName)) {
    let slot = colorHash(name) % PALETTE_SIZE;
    if (used.size < PALETTE_SIZE) {
      while (used.has(slot)) {
        slot = (slot + 1) % PALETTE_SIZE;
      }
    }
    assigned.set(name, slot);
    used.add(slot);
  }
  return new Map(names.map((name) => [name, assigned.get(name)]));
}

// connecting: antes da primeira resposta. connected: a última consulta funcionou. lost: falhou
const CONNECTIONS = ["connecting", "connected", "lost"];

export function nextConnection(current, outcome) {
  if (!CONNECTIONS.includes(current)) {
    throw new Error(`conexão desconhecida: ${current}`);
  }
  if (outcome === "ok") {
    return "connected";
  }
  if (outcome === "failed") {
    return "lost";
  }
  throw new Error(`resultado desconhecido: ${outcome}`);
}

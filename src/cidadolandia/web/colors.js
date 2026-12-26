import { PALETTE_SIZE } from "./state.js";

const KEY = "cidadolandia.cores";

// o mapa nome -> cor é a única coisa que a tela guarda no navegador. qualquer falha ao ler vira mapa vazio,
// e a cor volta a sair só do nome
export function loadSavedColors(storage) {
  const colors = new Map();
  if (storage === null || storage === undefined) {
    return colors;
  }
  let text;
  try {
    text = storage.getItem(KEY);
  } catch {
    return colors;
  }
  if (text === null) {
    return colors;
  }

  let stored;
  try {
    stored = JSON.parse(text);
  } catch {
    return colors;
  }
  if (stored === null || typeof stored !== "object" || Array.isArray(stored)) {
    return colors;
  }
  for (const [name, slot] of Object.entries(stored)) {
    if (Number.isInteger(slot) && slot >= 0 && slot < PALETTE_SIZE) {
      colors.set(name, slot);
    }
  }
  return colors;
}

// devolve false em vez de lançar: sem lugar para guardar (cheio, bloqueado) a tela segue com as cores só
// em memória, e não há nada útil para mostrar a quem a olha
export function saveColors(storage, colors) {
  try {
    storage.setItem(KEY, JSON.stringify(Object.fromEntries(colors)));
    return true;
  } catch {
    return false;
  }
}

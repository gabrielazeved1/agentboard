import { parseSnapshot } from "./state.js";

// o navegador e os temporizadores chegam por parâmetro: assim o laço roda sem navegador nos testes
export function startWatcher({
  fetchSnapshot,
  onSnapshot,
  onFailure,
  setTimer,
  clearTimer,
  intervalMs = 1000,
}) {
  let timer = null;
  let polling = false;
  let stopped = false;

  async function poll() {
    if (polling || stopped) {
      return;
    }
    clearTimer(timer);
    timer = null;
    polling = true;
    try {
      const projects = parseSnapshot(await fetchSnapshot(new AbortController().signal));
      if (!stopped) {
        onSnapshot(projects);
      }
    } catch (error) {
      if (!stopped) {
        onFailure(error);
      }
    } finally {
      polling = false;
      // o intervalo conta do fim da consulta, então nunca há duas ao mesmo tempo
      if (!stopped) {
        timer = setTimer(poll, intervalMs);
      }
    }
  }

  function stop() {
    stopped = true;
    clearTimer(timer);
    timer = null;
  }

  poll();
  return { pollNow: poll, stop };
}

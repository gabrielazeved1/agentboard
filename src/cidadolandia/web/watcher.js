import { parseSnapshot } from "./state.js";

// o navegador e os temporizadores chegam por parâmetro: assim o laço roda sem navegador nos testes
export function startWatcher({
  fetchSnapshot,
  onSnapshot,
  onFailure,
  setTimer,
  clearTimer,
  intervalMs = 1000,
  timeoutMs = 2000,
  parse = parseSnapshot,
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
    const controller = new AbortController();
    let finished = false;

    // quem chegar primeiro, a resposta ou o limite de tempo, encerra a consulta. o resto é ignorado
    function finish(outcome) {
      if (finished) {
        return;
      }
      finished = true;
      clearTimer(timeoutTimer);
      polling = false;
      if (stopped) {
        return;
      }
      // o intervalo conta do fim da consulta, então nunca há duas ao mesmo tempo
      timer = setTimer(poll, intervalMs);
      if (outcome.error) {
        onFailure(outcome.error);
      } else {
        onSnapshot(outcome.projects);
      }
    }

    const timeoutTimer = setTimer(() => {
      controller.abort();
      finish({ error: new Error("a consulta passou do limite de tempo") });
    }, timeoutMs);

    try {
      finish({ projects: parse(await fetchSnapshot(controller.signal)) });
    } catch (error) {
      finish({ error });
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

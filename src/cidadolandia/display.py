import asyncio
import logging
import sys
from datetime import datetime

from cidadolandia.tracker import ProjectState

logger = logging.getLogger(__name__)

LABELS = {
    ProjectState.WORKING: "trabalhando",
    ProjectState.WAITING: "esperando você",
    ProjectState.STOPPED: "parado",
    ProjectState.NO_SIGNAL: "sem sinal",
}

COLORS = {
    ProjectState.WORKING: "\x1b[36m",
    ProjectState.WAITING: "\x1b[1;33m",
    ProjectState.STOPPED: "\x1b[32m",
    ProjectState.NO_SIGNAL: "\x1b[90m",
}

RESET = "\x1b[0m"
CLEAR_SCREEN = "\x1b[2J\x1b[H"


def render(states, now, notice=None):
    name_width = max((len(name) for name in states), default=0)
    lines = [f"Cidadolândia - {now:%H:%M:%S}", ""]
    for name, state in states.items():
        lines.append(f"{name:<{name_width}}  {COLORS[state]}{LABELS[state]}{RESET}")
    text = "\n".join(lines) + "\n"
    return text if notice is None else f"{text}\n{notice}\n"


def write_to_terminal(text):
    sys.stdout.write(CLEAR_SCREEN + text)
    sys.stdout.flush()


async def run_display(get_states, write, interval=1.0, notice=None):
    while True:
        try:
            text = render(get_states(), datetime.now(), notice)
            # numa thread para um terminal travado não parar o servidor
            await asyncio.to_thread(write, text)
        except Exception as error:
            logger.error("falha ao desenhar a tela: %s", type(error).__name__)
        await asyncio.sleep(interval)
